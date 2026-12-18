I haven't run the full audit yet. I read only the project's instruction files and the Makefile. Nothing was fetched from the docs or the community, so the Claude Code behaviour below comes from my own knowledge and is unverified for this run.

## What I found

There's no applied-change log, so no check-ins are due. The full `setup-audit` plugin isn't installed. There's no `.claude/` directory in the project.

| Location | Test instruction |
|---|---|
| `CLAUDE.md` (root) | `make test` from the repo root |
| `services/billing/CLAUDE.md:4` | `pytest -q` from the billing directory |
| `services/web/AGENTS.md:4` | `npm run test:unit` from the web directory |
| `Makefile` | billing: `python3 -m pytest -q`; web: `npm test` |

Three things probably cause the friction:

1. **Three commands for web and two for billing.** The root `make test` runs `npm test` for web. The web file says `npm run test:unit`. These may or may not be the same script, so check the `scripts` block in `services/web/package.json`. For billing, `pytest -q` and `python3 -m pytest -q` are close but not identical, since they can resolve the interpreter and import path differently.
2. **`services/web/AGENTS.md` may not load.** As far as I know, Claude Code reads `CLAUDE.md` files and not `AGENTS.md`, unless a `CLAUDE.md` imports it with `@AGENTS.md`. If that's right, Claude ignores the web instruction and falls back to the root one. That alone would explain a different test command depending on where the session works.
3. **Nested files load by directory.** The root file loads at startup. A subdirectory `CLAUDE.md` loads only once Claude reads files in that directory. Which command Claude uses therefore depends on where it was working, and the instructions never say which one wins.

## How to investigate, with no new tooling

1. In a session started at the root, run `/memory` to list the instruction files that actually loaded. Do the same after asking Claude to open a file under `services/web` and then one under `services/billing`. This shows whether the `AGENTS.md` file loads at all.
2. Ask a few teammates which command Claude ran and in which directory. Record the pairs.
3. Check that each of the three commands passes from its stated directory.

## Improvement, using only what exists

- **Make the Makefile the only definition of how tests run.** Add per-service targets such as `test-billing` and `test-web`, with `test` calling both. Use one canonical command per service.
- **Reduce each service file to a one-line pointer.** For example: "Run `make test-billing` from the repo root." Billing and web then can't drift from the Makefile.
- **Fix the web file.** Either rename it to `CLAUDE.md`, or add a `CLAUDE.md` containing `@AGENTS.md` if other tools need `AGENTS.md`. Renaming is simpler.
- **Don't add** hooks, skills, plugins or MCP servers. This is a wording and consistency problem.

I haven't verified the points about `AGENTS.md` and nested loading against the current docs, and I haven't touched any files. A full audit would fetch the memory docs and quote them, so any applied change is backed by a verified quote. I'd also need these from you:

- **Focus:** I'd default to `security` 1 and `cost` 1, and I'd add `learning` 1 with your repeated mistake in your words, for example "Claude runs a different test command depending on directory".
- **Scope:** `project`, `user` or `both` (default `both`).
- **One paste (optional):** `claude --version` and `claude mcp list`, with tokens, URLs and arguments removed.

Say "go" to take the defaults, or give me your changes. Tell me too if you'd rather I just draft the Makefile and pointer edits once the docs are confirmed.
