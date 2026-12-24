#!/usr/bin/env python3
"""Build the site (docs/index.html, docs/llms.txt) from data/commands.json.

One static page. The content is plain HTML, so it works without JavaScript;
JavaScript only filters the list and answers the search box. No tracking, no
external fonts or scripts.

    python3 tools/build_site.py

The box "Look up a command" gives the same answer as the command line tool: docs/lookup/ holds
a copy of the lookup code (bin/) and a short copy of the data, loaded when the box is first used.
"""

import html
import json
import os
import shutil
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_data import shown as shown_cmd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "https://github.com/NavjotSingh-ca/said-ok"
SYS = {"ubuntu": "Ubuntu 24.04", "debian": "Debian 12", "alpine": "Alpine 3.21", "macos": "macOS 26", "runner": "Ubuntu 24.04 (GitHub machine, no container)"}
LIES = ("Silent lie", "Quiet lie")
FAULT_ORDER = ["http-404", "http-403", "http-429", "http-500", "step-fails", "bad-statement", "db-missing", "tests-not-found", "test-renamed",
               "input-cut", "input-byte-changed", "http-cut", "dev-full", "disk-full", "disk-full-middle",
               "read-only-dir", "file-size-limit", "open-files-limit", "http-cut-no-length", "http-login-page", "mirror-down", "bad-command", "program-dies"]
FAULT_SHORT = {
    "http-403": "server answers 403", "http-429": "server answers 429 (too many requests)",
    "http-login-page": "server sends a sign-in page with 200", "file-size-limit": "file size limit",
    "open-files-limit": "too few open files allowed", "mirror-down": "package mirror down",
    "dev-full": "output to /dev/full", "disk-full": "disk full", "disk-full-middle": "disk fills up",
    "read-only-dir": "read-only folder", "http-404": "server answers 404", "http-500": "server answers 500",
    "http-cut": "connection cut", "http-cut-no-length": "connection cut, no length sent",
    "input-cut": "input cut short", "input-byte-changed": "one byte of input changed", "step-fails": "one step fails",
    "bad-statement": "one bad SQL statement", "db-missing": "database file missing",
    "tests-not-found": "tests not found", "test-renamed": "test renamed",
    "bad-command": "one bad command", "program-dies": "program dies at once",
}

e = html.escape


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def linkify(text):
    """Escape, then turn bare https links into links."""
    out = e(text)
    return re.sub(r"(https://[^\s<)&\"]+[^\s<)&\".,])", r'<a href="\1">\1</a>', out)


def group(entries, lying):
    order = {f: i for i, f in enumerate(FAULT_ORDER)}
    rows = {}
    for x in sorted(entries, key=lambda x: (order.get(x["fault"], 50), x["family"], x["id"])):
        if (x["result"] in LIES) != lying:
            continue
        rows.setdefault((x["shown"], x["fault"]), []).append(x)
    return rows


def best_cure(es):
    for x in es:
        for c in x["cures"]:
            if c["works"]:
                return c
    return None


def said_text(lying):
    """said 0: 5 of 5 on Alpine, macOS / said 0: 5 of 5 on each of 4 systems"""
    counts = {"%d of %d" % (y["lies"], y["runs"]) for y in lying}
    names = [SYS.get(y["env"], y["env"]).split()[0] for y in lying]
    if len(counts) == 1:
        where = "on each of %d systems" % len(names) if len(names) > 2 else "on " + " and ".join(names)
        return "said 0: %s %s" % (counts.pop(), where)
    return "said 0: " + ", ".join("%d of %d on %s" % (y["lies"], y["runs"], n) for y, n in zip(lying, names))


def lie_entry(key, es):
    shown, fault = key
    x = es[0]
    lying = [y for y in es if y["result"] in LIES]
    honest_elsewhere = [y for y in es if y["result"] not in LIES]
    systems = "; ".join("%s: said 0 in %d of %d runs" % (SYS.get(y["env"], y["env"]), y["lies"], y["runs"]) for y in lying)
    if honest_elsewhere:
        systems += "; " + "; ".join("%s: %s" % (SYS.get(y["env"], y["env"]), y["result"].lower()) for y in honest_elsewhere)
    c = best_cure(lying)
    cure_html = ('<p class="cure"><b>Check that works:</b> %s<br><code>%s</code><br>Caught %d of %d faulty runs, '
                 'false alarms in %d of %d good runs.%s</p>' % (
                     e(c["label"]), e(shown_cmd({"command": c["command"]})),
                     c["caught"], c["under_fault"], c["false_alarms"], c["good_runs"],
                     " <b>Note:</b> " + e(next((y["check_note"] for y in lying if y.get("check_note")), "")) if any(y.get("check_note") for y in lying) else "")) if c else \
        '<p class="cure"><b>Check that works:</b> none found yet. We tested no short check that catches this every time.</p>'
    failed = [cu for y in lying for cu in y["cures"] if not cu["works"]]
    failed_html = "".join('<p class="small">Tried and not good enough: %s (caught %d of %d, false alarms %d of %d).</p>' % (
        e(cu["label"]), cu["caught"], cu["under_fault"], cu["false_alarms"], cu["good_runs"]) for cu in failed[:2])
    doc = x.get("documented")
    doc_html = '<p class="small"><b>%s.</b> %s</p>' % ("Documented behaviour" if doc == "documented" else "Not documented",
                                                       linkify(x.get("documented_where") or "")) if doc else ""
    ex = x.get("example") or {}
    proof = ('<p class="small"><b>Proof the fault happened:</b> <code class="wrap">%s</code></p>' % e(ex.get("proof", ""))) if ex.get("proof") else ""
    repeat = "".join("<code>%s</code> " % e(y["repeat"]) for y in lying)
    raws = " ".join('<a href="%s/blob/main/%s">%s</a>' % (REPO, y["raw"], e(SYS.get(y["env"], y["env"]))) for y in lying)
    versions = "; ".join("%s: %s" % (SYS.get(y["env"], y["env"]), e((y["versions"].get("tool") or "").split("\n")[0])) for y in lying)
    search = " ".join([shown, x["tool"], x["family"], FAULT_SHORT.get(fault, fault), x["fault_description"]]).lower()
    return """
<details class="entry lie" id="%(id)s" data-case="%(case)s" data-search="%(search)s">
<summary><code class="cmd">%(shown)s</code><span class="when">%(when)s</span><span class="said">%(said)s</span></summary>
<div class="body">
<p>%(what)s</p>
<p class="small"><b>The promise:</b> %(promise)s <a href="%(url)s">Source</a>.</p>
%(cure)s%(failed)s%(doc)s%(proof)s
<p class="small"><b>Results:</b> %(systems)s. Versions: %(versions)s.</p>
<p class="small"><b>Repeat it:</b> %(repeat)s Raw records: %(raws)s.</p>
</div>
</details>""" % {
        "id": slug(x["id"]), "case": e(x["id"]), "search": e(search), "shown": e(shown), "when": e(FAULT_SHORT.get(fault, fault)),
        "said": e(said_text(lying)),
        "what": e(x.get("what_happened") or x["fault_description"]), "promise": e(x["promise"]), "url": e(x["promise_url"]),
        "cure": cure_html, "failed": failed_html, "doc": doc_html, "proof": proof, "systems": e(systems),
        "versions": versions, "repeat": repeat, "raws": raws,
    }


def honest_rows(entries, lying_keys):
    rows = []
    for key, es in group(entries, False).items():
        if key in lying_keys:
            continue
        res = ", ".join("%s %s %d/%d" % (SYS.get(y["env"], y["env"]).split()[0], y["result"].lower(),
                                         y["counts"].get(y["result"], 0), y["runs"]) for y in es)
        search = " ".join([key[0], es[0]["tool"], FAULT_SHORT.get(key[1], key[1])]).lower()
        rows.append('<tr data-case="%s" data-search="%s"><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
            e(es[0]["id"]), e(search), e(key[0]), e(FAULT_SHORT.get(key[1], key[1])), e(res)))
    return "\n".join(rows)


CSS = """
:root{--paper:#e9ede7;--ink:#17231f;--muted:#4c5b55;--lie:#a3245c;--lie-soft:#f4dbe6;--ok:#2c6b58;--rule:#b9c4bd;--code:#dfe5df}
*{box-sizing:border-box}
html{background:var(--paper);color:var(--ink)}
body{margin:0;font:17px/1.6 "Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif}
main{max-width:46rem;margin:0 auto;padding:2rem 1.25rem 4rem}
code,.mono{font-family:ui-monospace,"SF Mono","Cascadia Mono","DejaVu Sans Mono",Menlo,Consolas,monospace;font-size:.86em}
a{color:var(--ink);text-decoration-color:var(--lie);text-underline-offset:.18em}
a:focus-visible,summary:focus-visible,input:focus-visible{outline:3px solid var(--lie);outline-offset:3px}
h1{font-size:1rem;font-weight:600;margin:0 0 2.5rem;letter-spacing:.01em}
h2{font-size:1.45rem;line-height:1.25;margin:3rem 0 .75rem;font-weight:600}
.ledger{margin:0 0 1.5rem;font-family:ui-monospace,"SF Mono","Cascadia Mono","DejaVu Sans Mono",Menlo,Consolas,monospace}
.ledger .line{display:grid;grid-template-columns:7.5rem 1fr;gap:.25rem 1rem;align-items:baseline}
.ledger .k{color:var(--muted);font-size:.85rem}
.ledger .cmdline{font-size:clamp(1.05rem,3.6vw,1.45rem);overflow-wrap:anywhere}
.ledger .zero{font-size:clamp(3.5rem,14vw,7rem);line-height:1;font-weight:700;color:var(--ink)}
.ledger .truth{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;font-size:clamp(1.2rem,4.2vw,1.7rem);line-height:1.3;color:var(--lie);border-left:4px solid var(--lie);padding-left:.8rem}
.lead{font-size:1.15rem;max-width:38rem}
.facts{font-size:1rem;color:var(--muted)}
label{display:block;font-weight:600;margin:2rem 0 .4rem}
input[type=search]{width:100%;font:inherit;font-size:1rem;padding:.6rem .7rem;border:2px solid var(--ink);background:#f7f9f6;color:var(--ink);border-radius:2px}
.try{font:inherit;font-family:ui-monospace,"SF Mono","Cascadia Mono","DejaVu Sans Mono",Menlo,Consolas,monospace;font-size:.86em;background:var(--code);color:var(--ink);border:0;border-bottom:2px solid var(--lie);padding:.1rem .3rem;cursor:pointer;text-align:left}
.try:focus-visible,#answer:focus-visible{outline:3px solid var(--lie);outline-offset:3px}
#hint{margin:.5rem 0 0;color:var(--muted)}
#answer{background:#fbfcfa;border-left:4px solid var(--ok);padding:.7rem .9rem;margin:.8rem 0 0;font-size:.95rem}
#answer.lies{border-left-color:var(--lie)}
#answer p{margin:.35rem 0;overflow-wrap:anywhere}
#answer p.in{margin-left:1rem;color:var(--muted)}
#answer p.lie{color:var(--lie);font-weight:600}
#count{font-size:.9rem;color:var(--muted);margin:.4rem 0 0}
.entry{border-left:4px solid var(--lie);background:#f3f5f1;margin:.6rem 0;padding:0}
.entry summary{cursor:pointer;list-style:none;padding:.65rem .9rem;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.15rem 1rem}
.entry summary::-webkit-details-marker{display:none}
.entry summary .cmd{grid-column:1/3;overflow-wrap:anywhere;font-size:.95rem;color:var(--ink)}
.entry summary .when{color:var(--muted);font-size:.92rem}
.entry summary .said{font-size:.92rem;color:var(--lie);font-weight:600;text-align:right}
.entry[open]{background:#fbfcfa}
.entry .body{padding:0 .9rem .8rem}
.entry .body p{margin:.55rem 0;overflow-wrap:anywhere}
.entry .body code{overflow-wrap:anywhere;white-space:pre-wrap}
.small{font-size:.93rem}
.cure{background:var(--lie-soft);padding:.55rem .7rem}
.cure code{display:inline-block;margin:.2rem 0}
code.wrap{overflow-wrap:anywhere;white-space:pre-wrap}
table{width:100%;border-collapse:collapse;font-size:.92rem}
th,td{text-align:left;padding:.4rem .5rem .4rem 0;border-bottom:1px solid var(--rule);vertical-align:top}
td:first-child{border-left:4px solid var(--ok);padding-left:.6rem}
th{font-weight:600}
.lying tr,.lying td:first-child{border-left-color:var(--lie)!important}
.table-wrap{overflow-x:auto}
footer{margin-top:3rem;font-size:.92rem;color:var(--muted)}
[hidden]{display:none!important}
@media (max-width:40rem){table,tbody,tr,td{display:block}thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}tr{border-left:4px solid var(--ok);border-bottom:1px solid var(--rule);padding:.45rem 0 .45rem .6rem}td,td:first-child{border:0;padding:0}td+td{color:var(--muted)}td code{overflow-wrap:anywhere}}
@media (max-width:30rem){.ledger .line{grid-template-columns:1fr}.ledger .k{margin-top:.6rem}}
"""

JS = """
(function(){
  var box=document.getElementById('q'), items=[].slice.call(document.querySelectorAll('[data-search]')),
      count=document.getElementById('count'), box2=document.getElementById('answer'), tool=null, timer=0, last='';
  function text(el){return el.getAttribute('data-search')}
  function load(){
    if(!tool) tool=Promise.all([import('./lookup/answer.js'),fetch('lookup/data.json').then(function(r){return r.json()})])
      .then(function(x){x[0].useSource(function(){return x[1]});return x[0]});
    return tool;
  }
  function filter(q){
    var words=q.toLowerCase().split(/\\s+/).filter(Boolean), shown=0;
    items.forEach(function(el){var ok=words.every(function(w){return text(el).indexOf(w)>=0});el.hidden=!ok;if(ok)shown++});
    return shown;
  }
  function say(a,q,shown){
    box2.textContent='';
    if(!a.known.length&&(!/\\s/.test(q)||(shown&&!a.other_form.length))){box2.hidden=true;return shown}
    var ids={};
    a.known.forEach(function(k){k.evidence.concat(k.by_fault).forEach(function(e){ids[e.case]=1})});
    a.text.split('\\n').forEach(function(l){
      var p=document.createElement('p'); p.textContent=l.trim();
      p.className=/^  /.test(l)?'in':/can say OK when it failed/.test(l)?'lie':''; box2.appendChild(p)});
    box2.className=a.known.some(function(k){return k.lies})?'lies':'';
    box2.hidden=false;
    if(!shown) items.forEach(function(el){var c=el.getAttribute('data-case');if(c&&ids[c]){el.hidden=false;shown++}});
    return shown;
  }
  function run(){
    var q=box.value.trim(); if(q===last)return; last=q;
    if(!q){filter('');count.textContent='';box2.hidden=true;return}
    var shown=filter(q);
    function done(n,answered){
      count.textContent=(answered?'The answer for this line is below. ':'')+(n?n+(n===1?' tested entry':' tested entries')+' in the lists.':answered?'':'No tested command matches. Not tested is not the same as safe.');
    }
    done(shown,false);
    load().then(function(t){
      if(q!==last)return;
      var a=t.lookup(q); a.text=t.render(a);
      done(say(a,q,shown),!box2.hidden);
    }).catch(function(){box2.hidden=true});
  }
  box.addEventListener('focus',load);
  box.addEventListener('input',function(){clearTimeout(timer);timer=setTimeout(run,120)});
  box.addEventListener('keydown',function(ev){
    if(ev.key!=='Enter')return;
    ev.preventDefault();clearTimeout(timer);run();
    load().catch(function(){}).then(function(){
      var first=items.filter(function(el){return !el.hidden&&el.tagName==='DETAILS'})[0];
      if(!box2.hidden)box2.focus();else if(first&&box.value.trim())first.querySelector('summary').focus();
    });
  });
  [].forEach.call(document.querySelectorAll('.try'),function(b){b.addEventListener('click',function(){box.value=b.textContent;run();box.focus()})});
  function open(){if(location.hash.length>1){var d=document.getElementById(location.hash.slice(1));if(d&&d.tagName==='DETAILS'){d.open=true;d.scrollIntoView()}}}
  window.addEventListener('hashchange',open);open();
  if(box.value)run();
})();
"""


# What the lookup reads of each entry; the rest stays in data/commands.json.
SHORT = ("id", "env", "command", "shown", "fault", "fault_description", "status", "result", "lies", "runs",
         "documented", "short", "what_happened", "check_note")
CODE = ("answer", "rules", "forms", "shell", "programs.generated")


def write_lookup(entries):
    """docs/lookup/: the code of bin/ with .js names, and a short copy of the data."""
    d = os.path.join(ROOT, "docs", "lookup")
    os.makedirs(d, exist_ok=True)
    for name in CODE:
        code = open(os.path.join(ROOT, "bin", name + ".mjs")).read()
        code = re.sub(r'from "\./([\w.]+)\.mjs"', r'from "./\1.js"', code)
        open(os.path.join(d, name + ".js"), "w").write("// Copy of bin/%s.mjs, made by tools/build_site.py.\n" % name + code)
    short = []
    for x in entries:
        s = {k: x[k] for k in SHORT if x.get(k) is not None}
        if s.get("short"):
            s.pop("what_happened", None)
        s["cures"] = [{k: c[k] for k in ("label", "command", "caught", "under_fault", "false_alarms", "good_runs", "works")} for c in x["cures"]]
        short.append(s)
    json.dump({"entries": short}, open(os.path.join(d, "data.json"), "w"), separators=(",", ":"), ensure_ascii=False)


def _sweep():
    p = os.path.join(ROOT, "data", "sweep.json")
    return json.load(open(p)) if os.path.exists(p) else None


def sweep_intro():
    d = _sweep()
    if not d:
        return "The sweep has not run yet."
    m = d["summary"]
    return ("We failed one system call at a time on each command's own data with strace --inject: %d commands, %d points, "
            "%s runs, 5 per point. %d commands said 0 at least once. A single injected error is harsher than real life, "
            "so these results are kept apart from the list above." % (
                m["commands"], m["points"], "{:,}".format(m["runs"]), m["commands_with_lies"]))


CALL_WORDS = {"write": "a write", "writev": "a write", "pwrite64": "a write", "read": "a read", "readv": "a read",
              "pread64": "a read", "close": "closing a file", "fsync": "fsync", "openat": "opening a file",
              "copy_file_range": "a copy", "sendfile": "a copy", "splice": "a copy", "rename": "a rename",
              "ftruncate": "truncating a file"}


def sweep_rows():
    d = _sweep()
    if not d:
        return ""
    rows = []
    for c in d["commands"]:
        if not c["lying_points"]:
            continue
        kinds = []
        for p in c["points_detail"]:
            if p["result"] in ("Silent lie", "Quiet lie"):
                k = "%s (%s)" % (CALL_WORDS.get(p["call"], p["call"]), p["errno"])
                if k not in kinds:
                    kinds.append(k)
        rows.append("<tr data-search=\"%s\"><td><code>%s</code></td><td>%s</td></tr>" % (
            e(shown_cmd({"command": c["command"]}).lower()), e(shown_cmd({"command": c["command"]})), e(", ".join(kinds))))
    return "\n".join(rows)


def build():
    doc = json.load(open(os.path.join(ROOT, "data", "commands.json")))
    s = doc["summary"]
    entries = doc["entries"]
    lies = group(entries, True)
    lie_html = "".join(lie_entry(k, v) for k, v in lies.items())
    hook = None
    hp = os.path.join(ROOT, "data", "hook-rate.json")
    if os.path.exists(hp):
        hook = json.load(open(hp))
    systems = ", ".join(sorted({SYS.get(x["env"], x["env"]) for x in entries}))
    page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Said OK: commands that end with 0 when the job was not done</title>
<meta name="description" content="Tested list of commands that say OK (exit code 0) when the job failed, and a tested check where we found one.">
<meta property="og:title" content="Said OK: did the job really happen?">
<meta property="og:description" content="Commands that say OK (exit code 0) when the job failed, and a tested check where we found one.">
<meta property="og:url" content="https://navjotsingh-ca.github.io/said-ok/">
<meta property="og:image" content="https://navjotsingh-ca.github.io/said-ok/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Said OK: the server answered 404, the saved file is the error page, and the exit code is 0">
<meta name="twitter:card" content="summary_large_image">
<meta name="color-scheme" content="light">
<link rel="icon" href="data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%%3E%%3Crect width='16' height='16' fill='%%23e9ede7'/%%3E%%3Cellipse cx='8' cy='8' rx='4' ry='5.5' fill='none' stroke='%%23a3245c' stroke-width='2.5'/%%3E%%3C/svg%%3E">
<style>%(css)s</style>
</head>
<body>
<main>
<h1>Said OK</h1>

<div class="ledger" role="group" aria-label="Example">
  <div class="line"><span class="k">command</span><span class="cmdline">curl -s -o release.tar.gz URL</span></div>
  <div class="line"><span class="k">exit code</span><span class="zero" aria-label="zero, which means OK">0</span></div>
  <div class="line"><span class="k">what happened</span><span class="truth">The server answered 404. release.tar.gz is the error page.</span></div>
</div>

<p class="lead">A command ends with 0 to say "OK, it worked". Scripts and AI agents trust that 0 and carry on. We broke things on purpose, checked every result with a separate program, and found %(lying_commands)d of %(commands)d tested commands (%(tools)d programs, some written several ways) that said 0 when the job was not done.</p>
<p class="facts">%(cases)s tests on %(systems)s, %(runs)s runs with a fault%(mac_scope)s. Every lie below has proof that the fault happened, raw records, and, where we found one, a check that was tested both ways. Made by a person and an AI.</p>

<label for="q">Look up a command</label>
<input id="q" type="search" placeholder="a whole line, or a word: curl, pipe, disk" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" aria-describedby="hint">
<p id="hint" class="small">Paste a line to get an answer for it, for example <button type="button" class="try">pg_dump mydb | gzip &gt; dump.gz</button>. Nothing you type leaves this page. Enter goes to the answer.</p>
<p id="count" role="status" aria-live="polite"></p>
<section id="answer" tabindex="-1" aria-label="Answer for this line" hidden></section>

<h2 id="lies">Said 0 when the job was not done</h2>
<p class="small">Most common first: server errors, a failing step in a pipe or loop, then a full disk. Open a line for what happened, the proof, and the check.</p>
%(lie_html)s

<h2 id="honest">Tested and honest</h2>
<p class="small">These failed and said so with a non-zero exit code. "Honest" means honest under the fault named here, on these systems. A few rows say hung (it never ended), survived (it did the job anyway) or not a test.</p>
<div class="table-wrap"><table>
<thead><tr><th scope="col">Command</th><th scope="col">Fault</th><th scope="col">Result</th></tr></thead>
<tbody>
%(honest)s
</tbody></table></div>

<h2 id="sweep">One call at a time</h2>
<p class="small">%(sweep_intro)s</p>
<div class="table-wrap lying"><table>
<thead><tr><th scope="col">Command</th><th scope="col">Said 0 when this one call failed</th></tr></thead>
<tbody>
%(sweep_rows)s
</tbody></table></div>

<h2 id="use">Use it</h2>
<p>In a terminal, with Node.js 18 or newer:</p>
<p><code>npx -y github:NavjotSingh-ca/said-ok "pg_dump mydb | gzip > dump.gz"</code></p>
<p>For AI agents there is an MCP server and a Claude Code plugin. Its hook speaks only after a command ended with 0, is known to lie in an ordinary situation, and was not checked. %(hook)s See the <a href="%(repo)s#use-it">README</a>.</p>

<h2 id="how">How it is tested</h2>
<p>Each command first runs 5 times without the fault: it must end with 0 and a separate checker must confirm the job was done. The checker must notice a damaged result. Then the command runs with the fault, at least 5 times (30 for network faults), as an ordinary user, in a throwaway container with the network switched off. Each run needs proof that the fault happened. The exit code is read in two independent ways. The full rules are in <a href="%(repo)s/blob/main/METHOD.md">METHOD.md</a>.</p>
<p>A result is true for the versions in its record. Other versions, systems, options or shells can give other answers. Not tested is not the same as safe.</p>

<footer>
<p>Code MIT, data CC0. Data: <a href="%(repo)s/blob/main/data/commands.json">commands.json</a>, <a href="%(repo)s/blob/main/data/commands.csv">commands.csv</a>. Source and method: <a href="%(repo)s">github.com/NavjotSingh-ca/said-ok</a>. "Lie" is a short word for "said 0 when the job was not done"; it does not say the makers did anything wrong. This page has no tracking.</p>
</footer>
</main>
<script>%(js)s</script>
</body>
</html>
""" % {
        "css": CSS, "js": JS, "lying_commands": s["lying_commands"], "commands": s["commands"], "tools": s["tools"], "cases": "{:,}".format(s["cases"]),
        "mac_scope": " (on macOS only server errors, cut downloads and failing steps)" if any(x.startswith("macOS") for x in s["systems"]) else "",
        "systems": e(systems), "runs": "{:,}".format(s["runs"]), "lie_html": lie_html,
        "honest": honest_rows(entries, set(lies)), "repo": REPO,
        "sweep_intro": e(sweep_intro()), "sweep_rows": sweep_rows(),
        "hook": ("On %s ordinary commands (all examples in tldr-pages) it spoke %d times." % (
            "{:,}".format(hook["corpus"]["commands"]), hook["spoke"])) if hook else "",
    }
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    open(os.path.join(ROOT, "docs", "index.html"), "w").write(page)
    open(os.path.join(ROOT, "docs", ".nojekyll"), "w").close()
    write_lookup(entries)
    shutil.copy(os.path.join(ROOT, "images", "share.png"), os.path.join(ROOT, "docs", "share.png"))

    # llms.txt: the same facts, for language models
    lines = ["# Said OK", "",
             "> Tested list of shell commands that end with exit code 0 although the job was not done, with a tested check where we found one. "
             "Results come from deliberate faults (full disk, server errors, a failing step in a pipe), checked by a separate program.", "",
             "Every number here comes from data/commands.json. A command not listed is not tested, which is not the same as safe.", "",
             "## Said 0 when the job was not done", ""]
    for (shown, fault), es in lies.items():
        c = best_cure([y for y in es if y["result"] in LIES])
        sy = ", ".join("%s %d/%d" % (SYS.get(y["env"], y["env"]), y["lies"], y["runs"]) for y in es if y["result"] in LIES)
        lines.append("- `%s` when %s: said 0 (%s). Check: %s" % (shown, FAULT_SHORT.get(fault, fault), sy,
                     ("%s, `%s`" % (c["label"], shown_cmd({"command": c["command"]}))) if c else "none found") +
                     (" Note: " + es[0]["check_note"] if es[0].get("check_note") else ""))
    lines += ["", "## Links", "",
              "- [Data, JSON](%s/blob/main/data/commands.json): one entry per command, fault and system" % REPO,
              "- [Method](%s/blob/main/METHOD.md): what each verdict means and the rules a result must pass" % REPO,
              "- [Agents](%s/blob/main/AGENTS.md): how an AI agent should use this" % REPO, ""]
    open(os.path.join(ROOT, "docs", "llms.txt"), "w").write("\n".join(lines))


if __name__ == "__main__":
    build()
