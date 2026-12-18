## Findings

The friction comes from the repo's own files, not from Claude. I found three test instructions, and one of them points at nothing.

| Location | Says | Reality |
|---|---|---|
| `CLAUDE.md:4` (root) | `make test` from the repo root | Works. The Makefile runs billing pytest, then web `npm test`. |
| `services/billing/CLAUDE.md:4` | `pytest -q` from this directory | Works. It's the same command the Makefile runs, except the Makefile uses `python3 -m pytest -q`. |
| `services/web/AGENTS.md:4` | `npm run test:unit` | **Broken.** `services/web/package.json` has only a `test` script (`node --test`), so there is no `test:unit`. |

There are two separate problems:

1. **A stale script name.** `AGENTS.md` names a script that doesn't exist. This is almost certainly the main source of the repeated friction. Anyone working in `services/web` hits a failing command.
2. **Two files for the same directory.** Claude Code reads `CLAUDE.md`, not `AGENTS.md`. Whether Claude sees the web instruction depends on the tool. Other agents read `AGENTS.md`, and Claude Code doesn't. So the web instruction is invisible to Claude and wrong for other tools.

The root and billing instructions don't truly conflict. Claude loads nested `CLAUDE.md` files when it works in that subtree, so "root `make test`" and "billing `pytest -q`" are both valid, and each applies in its own scope. The only gap is that the instructions don't say when to use which one.

## How to investigate (no new tooling)

1. Run `grep -rn "test" --include=CLAUDE.md --include=AGENTS.md .` to list every test instruction. That is what I did above.
2. Check that each command works by running it from the directory it names. This would have caught `test:unit` immediately.
3. In a session started inside `services/web`, run `/memory` to see which instruction files Claude actually loaded. Then ask Claude how it would run the tests.
4. Ask the team where the friction shows up, for example web-only changes or cross-service changes. That tells you whether the problem is the broken script or the unclear scope.

## Recommended fixes (smallest first)

1. **Fix the web instruction.** Change `npm run test:unit` to `npm test`. Alternatively, add a `test:unit` script if you want that name. Don't do both.
2. **Pick one filename per directory.** Move the web instructions into `services/web/CLAUDE.md`. If other agent tools need `AGENTS.md`, make it a one-line pointer to the same content. Don't keep two copies.
3. **Keep one source of truth for commands.** Each directory's doc should call the same thing the Makefile calls. Consider adding `make test-billing` and `make test-web` targets, and have the subdirectory docs use them. The commands then can't drift apart. You could also add one line to the root `CLAUDE.md`: "Full suite: `make test`. For a single service, use the command in that service's CLAUDE.md."
4. **Make the billing command match.** Use `python3 -m pytest -q` in both places, or pytest in both. A bare `pytest` may not be on PATH where `python3 -m pytest` works.

## What I'd skip

You don't need hooks, subagents, skills, or MCP servers for this. The repo is a small Python and Node project with no CI config and no existing `.claude/` directory. These would add machinery to fix what is a text-consistency problem. Two small things could help later:

- **A CI step** that runs `make test`. It would catch a broken documented command, because the docs and the Makefile would be exercised together.
- **A short review note**, such as "if you change a test command, update every doc that names it", added to the root `CLAUDE.md`.

I didn't change any files, since this skill is read-only. I can make fixes 1–4 if you'd like.
