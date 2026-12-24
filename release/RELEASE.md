# Release steps (for the owner)

The GitHub release v0.1.0 is out (2026-12-23). Version 0.2.0 is ready in the repository and not
released. Nothing has to be done: the site, the plugin and `npx github:NavjotSingh-ca/said-ok` all
use the main branch. The steps below only make a new release and add the npm package and the MCP
registry. Each step publishes something, so each one is yours to start. You can stop after any step.

Before you start: on a computer with Node 18 or newer and git, run

```
git clone https://github.com/NavjotSingh-ca/said-ok.git
cd said-ok
node --test tests/*.test.mjs
python3 -m unittest discover -s tests
```

Both should end with no failures.

## 1. A GitHub release (the button)

First look at the `check` workflow for the newest commit on main: it should be green.

On GitHub: Releases, Draft a new release, tag `v0.2.0`, target `main`, title `Said OK 0.2.0`,
and paste the text of [NOTES.md](NOTES.md). Press Publish release.

## 2. The npm package (`npx said-ok`)

The name `said-ok` was free on npm on 2026-12-23. This needs your npm account; no key goes into
the repository or the chat. Publish from the tag, so that the package is the same code as the release:

```
git fetch --tags
git checkout v0.2.0
npm login
npm publish --access public
```

Check: `npx said-ok "curl -s -o f URL"` prints a line that starts with `curl`.

## 3. The MCP registry

Needs step 2 first (the registry reads `mcpName` from the npm package). `server.json` is ready.
Install `mcp-publisher` as in the registry's quickstart
(https://modelcontextprotocol.io/registry/quickstart), then:

```
mcp-publisher login github
mcp-publisher publish
```

The server name is `io.github.NavjotSingh-ca/said-ok`. If the registry refuses the name because
of its letter case, change it to `io.github.navjotsingh-ca/said-ok` in both `server.json` and the
`mcpName` field of `package.json`, raise the version, publish it to npm again, and try once more. We could not
test this step without publishing.

## 4. The Claude Code plugin

No publishing step: anyone can add it from this repository.

```
/plugin marketplace add NavjotSingh-ca/said-ok
/plugin install said-ok@said-ok
```

Listing it in another marketplace or directory means writing to someone else's project, so that is
left as a draft in `drafts/` if you want it.

`claude plugin validate .` passes (checked on every push in `.github/workflows/check.yml`, from a
clean copy of the repository). It gives two warnings that matter only for Anthropic's plugin
directory, not for installing from this repository: there is no icon, and the directory does not
accept plugins with files in `bin/`. Before a directory submission, add a square icon and move the
files out of `bin/`.

## What is not prepared

- No Docker Hub image: the images are built from `images/*/Dockerfile` on each machine.
- No PyPI package: the breaker runs from the repository.
- The maker reports in `drafts/` are not sent.
