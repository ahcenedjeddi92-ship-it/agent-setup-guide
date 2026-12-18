The friction most likely comes from three test instructions that disagree, not from missing tooling. I changed no files and wrote no memory. Docs checked on 2026-12-18.

## Observed (repo files and docs)
- **Three sets of test instructions exist.** Root `CLAUDE.md` says `make test`. `services/billing/CLAUDE.md` says `pytest -q`. `services/web/AGENTS.md` says `npm run test:unit`.
- **The web instruction is broken.** `services/web/package.json` has only a `test` script (`node --test`). There is no `test:unit`, so following that instruction fails.
- **The Makefile and the billing instruction mostly agree.** The Makefile runs `python3 -m pytest -q` in billing and `npm test` in web.
- **Nested files load on demand.** Claude loads `CLAUDE.md` files from the working directory and its parents at launch. A subdirectory's `CLAUDE.md` loads only after Claude reads, writes or edits a file there. All loaded files are concatenated rather than overriding each other. The docs say contradictory instructions may be followed arbitrarily.
- **`AGENTS.md` handling.** By default Claude reads `AGENTS.md` only when no `CLAUDE.md` or `CLAUDE.local.md` exists in the working directory or above it. Reading `AGENTS.md` directly needs v2.1.277 or later.
- **Native diagnostics.**
  - `/memory` shows what is loaded.
  - `/doctor prompt-audit` reports conflicting or stale instructions and proposes edits without applying them.

## Inferred (not confirmed in a live session)
- Because the root `CLAUDE.md` exists, `services/web/AGENTS.md` is probably never loaded by default. The docs state the default rule for the working directory and above. They are less explicit about subdirectories. Which test command Claude uses then depends on where the session starts and which files it touches. That would explain the inconsistent behavior your team sees.
- If it is loaded, it gives a failing command that conflicts with `make test`.

## Unverified
- Your Claude Code version.
- Whether anyone has set **Project instructions** to something other than the default. That setting lives in user or managed settings, which I haven't read.
- Whether the friction really matches this cause. I have no session transcripts.

## Improvements, by value
1. **Fix the wrong command.** Change `services/web/AGENTS.md` to `npm test`, or add a `test:unit` script. This removes the one failing instruction. Do the same check on billing's `pytest -q` against the Makefile's `python3 -m pytest -q`.
2. **Pick one owner for each service's command.** Either keep per-service files that say "from this directory, run X", or have the root file say "use `make test` everywhere". Keep the Makefile and the per-service commands identical, and don't state the same fact in two places.
3. **Make the web instructions load reliably.** The cheapest fix is a `CLAUDE.md` in `services/web` containing `@AGENTS.md`. The docs describe this import as the supported way to share one file with other tools. Alternatively, set **Project instructions** to `claude-md-and-agents-md` in `/config`. That is a per-user setting, so it won't help the whole team.
4. **Check before adding anything else.** Run `/memory` in each directory to see what loaded. Then run `/doctor prompt-audit`. I recommend nothing beyond that, such as hooks or `.claude/rules`. The problem is small enough that a one-line fix and an import cover it.

## Approval needed
I can read `~/.claude/settings.json` and `.claude/settings*.json` for the Project instructions value and your version. I'd only look at those fields, and I'd only make the edits above after you say so.

Sources (fetched 2026-12-18): https://code.claude.com/docs/en/memory. The old URL docs.claude.com/en/docs/claude-code/memory redirects there.
