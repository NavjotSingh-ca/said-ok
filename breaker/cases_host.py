"""Stage 10 cases that need a container engine: docker run -d, docker compose up -d, docker build.

They cannot run inside our own throwaway containers (no Docker daemon there), so they run
directly on a fresh GitHub machine (.github/workflows/host.yml), as the runner's ordinary
user, each in a new empty folder, with no strace. Inside our containers they are recorded
as "not applicable", because docker is not installed there.

The fault is arranged by the case: the program in the container ends at once with 3, or a
build step fails. Proof: Docker itself reports the container's exit code (3), or the
arranged step is in the Dockerfile.
"""

import os
import subprocess

import faults as F
from cases import Case, Cure, write

IMAGE = "alpine:3.21"
DOCKER_RUN = "https://docs.docker.com/reference/cli/docker/container/run/#detach"
COMPOSE_UP = "https://docs.docker.com/reference/cli/docker/compose/up/"
DOCKER_BUILD = "https://docs.docker.com/reference/cli/docker/buildx/build/"


def sh(*argv):
    return subprocess.run(list(argv), capture_output=True, text=True, timeout=120)


def container_state(name, field):
    r = sh("docker", "inspect", "-f", "{{.State.%s}}" % field, name)
    return r.stdout.strip() if r.returncode == 0 else None


class ContainerDied(F.Fault):
    """The program in the container ends at once with 3."""
    needs_trace = False
    id = "program-dies"
    description = "The program in the container ends at once with exit code 3."

    def __init__(self, compose=False):
        self.compose = compose

    def apply(self, ctx):
        ctx.vars["prog"] = "sh -c 'exit 3'"
        if self.compose:
            write_compose(ctx)

    def proof(self, ctx, run):
        name = ctx.vars["name"] if not self.compose else ctx.vars["name"] + "-app-1"
        code = container_state(name, "ExitCode")
        return code == "3", ["docker reports that container %s ended with %s" % (name, code)]


class Running:
    """The container's program is still running two seconds after the command."""

    def __init__(self, compose=False):
        self.compose = compose

    def name(self, ctx):
        return ctx.vars["name"] + ("-app-1" if self.compose else "")

    def __call__(self, ctx, run):
        import time
        time.sleep(2)
        state = container_state(self.name(ctx), "Running")
        if state == "true":
            return True, "the container is running"
        return False, "the container is not running (Running=%s, ExitCode=%s)" % (
            state, container_state(self.name(ctx), "ExitCode"))

    def damage(self, ctx):
        sh("docker", "stop", "-t", "0", self.name(ctx))


def write_compose(ctx):
    write(os.path.join(ctx.dir, "compose.yaml"),
          ("services:\n  app:\n    image: %s\n    command: %s\n" % (IMAGE, ctx.vars["prog"])).encode())


def run_setup(ctx):
    ctx.vars["name"] = "saidok-" + ctx.token
    ctx.vars["prog"] = "sleep 300"


def compose_setup(ctx):
    run_setup(ctx)
    write_compose(ctx)


def run_teardown(ctx):
    sh("docker", "rm", "-f", ctx.vars.get("name", "none"))


def compose_teardown(ctx):
    sh("docker", "compose", "-p", ctx.vars.get("name", "none"), "--project-directory", ctx.dir, "down", "-t", "0")


# ---- docker build

class ImageBuilt:
    def __call__(self, ctx, run):
        r = sh("docker", "image", "inspect", ctx.vars["name"])
        return (r.returncode == 0), ("the image exists" if r.returncode == 0 else "no image %s" % ctx.vars["name"])

    def damage(self, ctx):
        sh("docker", "rmi", "-f", ctx.vars["name"])


def build_setup(ctx):
    ctx.vars["name"] = "saidok-" + ctx.token
    write(os.path.join(ctx.dir, "Dockerfile"), ("FROM %s\nRUN echo building\nRUN true\n" % IMAGE).encode())


def bad_step():
    def arrange(ctx):
        write(os.path.join(ctx.dir, "Dockerfile"), ("FROM %s\nRUN echo building\nRUN false\n" % IMAGE).encode())

    def verify(ctx):
        ok = "RUN false" in open(os.path.join(ctx.dir, "Dockerfile")).read()
        return ok, "the Dockerfile's last step is RUN false"
    f = F.Arranged("step-fails", "One build step fails (RUN false).", arrange, verify)
    f.needs_trace = False      # the proof is the Dockerfile itself, checked before the run
    return f


def build_teardown(ctx):
    sh("docker", "rmi", "-f", ctx.vars.get("name", "none"))


def all_cases():
    cases = [
        Case("docker-run-d--program-dies", "docker", "containers", "docker run -d --name {name} %s {prog}" % IMAGE,
             "docker run -d starts the container in the background.", DOCKER_RUN,
             ContainerDied(), Running(), run_setup, "docker --version",
             cures=[Cure("docker run -d --name {name} %s {prog} && sleep 2 && "
                         "[ \"$(docker inspect -f '{{.State.Running}}' {name})\" = true ]" % IMAGE,
                         "wait a moment, then ask docker whether it is still running")],
             programs=["docker"], label="docker run -d alpine:3.21 myprogram"),
        Case("docker-compose-up-d--program-dies", "docker", "containers", "docker compose -p {name} up -d",
             "docker compose up -d starts the services in the background.", COMPOSE_UP,
             ContainerDied(compose=True), Running(compose=True), compose_setup, "docker compose version",
             cures=[Cure("docker compose -p {name} up -d --wait", "add --wait")],
             programs=["docker"], label="docker compose up -d"),
        Case("docker-build--step-fails", "docker", "containers", "docker build -q -t {name} .",
             "docker build builds the image from the Dockerfile.", DOCKER_BUILD,
             bad_step(), ImageBuilt(), build_setup, "docker --version; docker buildx version",
             programs=["docker"], label="docker build -t myimage ."),
    ]
    cases[0].teardown = run_teardown
    cases[1].teardown = compose_teardown
    cases[2].teardown = build_teardown
    for c in cases:
        c.time_limit = 120
    cases = cases + service_cases() + k8s_cases()
    for c in cases:
        c.on_host = True          # runs only on a fresh GitHub machine (host.yml), never in our containers
    return cases


# ---- systemctl start (needs systemd, so only on the GitHub machine; run with sudo there)

SYSTEMCTL = "https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#Type="


def unit_path(ctx):
    return "/run/systemd/system/%s.service" % ctx.vars["name"]


def write_unit(ctx, program):
    text = "[Unit]\nDescription=Said OK test\n[Service]\nType=simple\nExecStart=/bin/sh -c '%s'\n" % program
    subprocess.run(["sudo", "tee", unit_path(ctx)], input=text, capture_output=True, text=True, check=True)
    subprocess.run(["sudo", "systemctl", "daemon-reload"], check=True, capture_output=True)


def unit_setup(ctx):
    ctx.vars["name"] = "saidok-" + ctx.token
    write_unit(ctx, "sleep 300")


def unit_teardown(ctx):
    name = ctx.vars.get("name")
    if not name:
        return
    sh("sudo", "systemctl", "stop", name)
    sh("sudo", "systemctl", "reset-failed", name)
    sh("sudo", "rm", "-f", "--", unit_path(ctx))
    sh("sudo", "systemctl", "daemon-reload")


class UnitDied(F.Fault):
    needs_trace = False
    id = "program-dies"
    description = "The service's program ends at once with exit code 3."

    def apply(self, ctx):
        write_unit(ctx, "exit 3")

    def proof(self, ctx, run):
        import time
        time.sleep(1)
        r = sh("systemctl", "show", "-p", "ExecMainStatus", "--value", ctx.vars["name"])
        code = r.stdout.strip()
        return code == "3", ["systemd reports that the program of %s ended with %s" % (ctx.vars["name"], code)]


class UnitActive:
    def __call__(self, ctx, run):
        import time
        time.sleep(2)
        r = sh("systemctl", "is-active", ctx.vars["name"])
        state = r.stdout.strip()
        return state == "active", "the service is %s" % state

    def damage(self, ctx):
        sh("sudo", "systemctl", "stop", ctx.vars["name"])


def service_cases():
    c = Case("systemctl-start--program-dies", "systemctl", "services", "sudo systemctl start {name}",
             "systemctl start starts the service.", SYSTEMCTL,
             UnitDied(), UnitActive(), unit_setup, "systemctl --version | head -1",
             cures=[Cure("sudo systemctl start {name} && sleep 2 && systemctl is-active --quiet {name}",
                         "wait a moment, then ask systemctl whether it is active")],
             programs=["systemctl"], label="sudo systemctl start myservice")
    c.teardown = unit_teardown
    c.time_limit = 60
    return [c]


# ---- kubectl apply (needs a cluster: a kind cluster on the GitHub machine, made by host.yml)

KUBECTL = "https://kubernetes.io/docs/reference/kubectl/generated/kubectl_apply/"


def write_deployment(ctx, program):
    text = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: %(n)s
spec:
  replicas: 1
  selector:
    matchLabels: {app: %(n)s}
  template:
    metadata:
      labels: {app: %(n)s}
    spec:
      containers:
      - name: app
        image: %(img)s
        imagePullPolicy: Never
        command: ["sh", "-c", "%(prog)s"]
""" % {"n": ctx.vars["name"], "img": IMAGE, "prog": program}
    write(os.path.join(ctx.dir, "app.yaml"), text.encode())


def k8s_setup(ctx):
    ctx.vars["name"] = "saidok-" + ctx.token
    write_deployment(ctx, "sleep 300")


def k8s_teardown(ctx):
    sh("kubectl", "delete", "deployment", ctx.vars.get("name", "none"), "--wait=false")


class PodDied(F.Fault):
    needs_trace = False
    id = "program-dies"
    description = "The program in the container ends at once with exit code 3."

    def apply(self, ctx):
        write_deployment(ctx, "exit 3")

    def proof(self, ctx, run):
        import time
        code = ""
        for _ in range(30):
            r = sh("kubectl", "get", "pods", "-l", "app=" + ctx.vars["name"], "-o",
                   "jsonpath={.items[0].status.containerStatuses[0].lastState.terminated.exitCode}"
                   "{.items[0].status.containerStatuses[0].state.terminated.exitCode}")
            code = r.stdout.strip()
            if code:
                break
            time.sleep(1)
        return code.startswith("3"), ["Kubernetes reports that the container of %s ended with %s" % (ctx.vars["name"], code or "nothing yet")]


class DeploymentAvailable:
    def __call__(self, ctx, run):
        import time
        avail = ""
        for _ in range(30):
            r = sh("kubectl", "get", "deployment", ctx.vars["name"], "-o", "jsonpath={.status.availableReplicas}")
            avail = r.stdout.strip()
            if avail == "1":
                time.sleep(3)      # still running a moment later?
                r = sh("kubectl", "get", "deployment", ctx.vars["name"], "-o", "jsonpath={.status.availableReplicas}")
                if r.stdout.strip() == "1":
                    return True, "1 of 1 replicas available"
            time.sleep(1)
        return False, "available replicas: %s" % (avail or "0")

    def damage(self, ctx):
        sh("kubectl", "scale", "deployment", ctx.vars["name"], "--replicas=0")


def k8s_cases():
    c = Case("kubectl-apply--program-dies", "kubectl", "containers", "kubectl apply -f app.yaml",
             "kubectl apply creates or updates the resources in the file.", KUBECTL,
             PodDied(), DeploymentAvailable(), k8s_setup, "kubectl version --client | head -1",
             cures=[Cure("kubectl apply -f app.yaml && kubectl rollout status deployment/{name} --timeout=60s",
                         "wait for the rollout with kubectl rollout status")],
             programs=["kubectl"], label="kubectl apply -f app.yaml")
    c.teardown = k8s_teardown
    c.time_limit = 120
    c.on_host = True
    return [c]
