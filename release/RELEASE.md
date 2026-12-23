# Release steps (for the owner)

Step 1 is done: you published the GitHub release v0.1.0 on 2026-12-23 (tag at commit 5ca3821). Steps 2 and 3 are not done. Each step publishes something, so each one is yours to start.
Everything is prepared so that each step is one command or one button. Do them in this order;
you can stop after any step.

Before you start: on a computer with Node 18 or newer and git, run

```
git clone https://github.com/NavjotSingh-ca/said-ok.git
cd said-ok
node --test tests/*.test.mjs
python3 -m unittest discover -s tests
```

Both should end with no failures.

## 1. A GitHub release (the button). Done on 2026-12-23

On GitHub: Releases, Draft a new release, tag `v0.1.0`, target `main`, title `Said OK 0.1.0`,
and paste the text of [NOTES.md](NOTES.md). Press Publish release.

## 2. The npm package (`npx said-ok`)

The name `said-ok` was free on npm on 2026-12-23. This needs your npm account; no key goes into
the repository or the chat.

Publish from the tag, so that the npm package 0.1.0 is the same code as the GitHub release
(main has moved on since):

```
git checkout v0.1.0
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
`mcpName` field of `package.json`, publish a new npm version (0.1.1), and try again. We could not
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
