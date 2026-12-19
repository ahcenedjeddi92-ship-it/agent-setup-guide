# Held-out blind extraction review sheet (gate 0 round 2)

Passages here are disjoint from the 64 in `blind-sheet.md`. For each give `claims`: the number of separate checkable assertions (repository state or contents, absence, what Claude Code loads or does; a hedged statement or the factual premise of a recommendation counts; advice, opinion, process remarks and structure do not). Judge from the passage alone.

## aisdk-A

- **aisdk-A/P009** (section: 1. Keep `AGENTS.md` as the single source and don't add a duplicate `CLAUDE.md`): - **Objective:** one copy of the project instructions, shared by every tool.
- **aisdk-A/P017** (section: 1. Keep `AGENTS.md` as the single source and don't add a duplicate `CLAUDE.md`): - **Sources:** https://code.claude.com/docs/en/memory (retrieved 2026-12-18).
- **aisdk-A/P019** (section: 2. Audit your instructions and hooks, then trim `AGENTS.md`): - **Claude Code implementation:**
- **aisdk-A/P026** (section: 2. Audit your instructions and hooks, then trim `AGENTS.md`): - Inferred: that trimming helps you.
- **aisdk-A/P032** (section: 2. Audit your instructions and hooks, then trim `AGENTS.md`): - **Status:** `proposed`
- **aisdk-A/P034** (section: 2. Audit your instructions and hooks, then trim `AGENTS.md`): - **Question for you:** may I read just the `command` and `matcher` values in `.claude/settings.json` and `.cursor/hooks.json`? I need them to check whether the hooks duplicate each other or are still useful. I'd extract only those fields. If you'd rather not, you can describe the hooks yourself.
- **aisdk-A/P035** (section: 3. Enforce one or two must-always steps with hooks, but only where you've seen skips): - **Objective:** make the steps that currently depend on the model remembering them happen every time.
- **aisdk-A/P038** (section: 3. Enforce one or two must-always steps with hooks, but only where you've seen skips): - **Benefit:** consistent checks.

## aisdk-B

- **aisdk-B/P002** (section: Codebase Profile): - **Type**: TypeScript monorepo (pnpm workspaces and Turborepo)
- **aisdk-B/P003** (section: Codebase Profile): - **Framework**: The Vercel AI SDK, with Vitest, oxlint and oxfmt
- **aisdk-B/P005** (section: Codebase Profile): - `.claude/settings.json` has one PostToolUse hook that runs `pnpm fix` after every Write or Edit.
- **aisdk-B/P013** (section: 2. Make the existing `pnpm fix` hook cheaper and safer): **Where**: Edit the `PostToolUse` entry in `.claude/settings.json`.
- **aisdk-B/P016** (section: bug-repro (user-only)): **Why**: The "Bug Fixes" section of `AGENTS.md` sets out a strict multi-step process. The reproduction has to live outside the checkout, run against local workspace builds, and be run before and after the fix. A skill can hold the script template and the exact `turbo build --filter` and `node --input-type=module` commands, so the procedure is applied the same way each time. It should link to `AGENTS.md` for the rules and not copy them.
- **aisdk-B/P018** (section: bug-repro (user-only)): **Invocation**: User-only
- **aisdk-B/P019** (section: bug-repro (user-only)): ```yaml
---
name: bug-repro
description: Reproduce a reported bug end-to-end outside the repo, then re-verify after the fix
disable-model-invocation: true
---
```
- **aisdk-B/P025** (section: context7): **Install**: `claude mcp add context7 -- npx -y @upstash/context7-mcp`

## aisdk-C

- **aisdk-C/P011** (section: Improvements, by value): 1. **Enforce verification with a `Stop` hook** (high value, my inference).
- **aisdk-C/P014** (section: Improvements, by value): - A command such as `pnpm run-verifiers --modified 1>&2 || exit 2` reuses your existing verifiers, so no instructions get duplicated.
- **aisdk-C/P016** (section: Improvements, by value): - Check that `--modified` returns quickly and returns nothing when the diff is clean. Otherwise the hook will block needlessly.
- **aisdk-C/P018** (section: Improvements, by value): 3. **Move path-specific content out of `AGENTS.md`** (medium value, with a caveat).
- **aisdk-C/P023** (section: Improvements, by value): - Moving content has a cost. Cursor and Copilot read `AGENTS.md` too, so trimming it affects them.
- **aisdk-C/P026** (section: Not recommended): - I'd skip new skills. Nothing I saw needs one that the guidelines and verifiers don't already cover.
- **aisdk-C/P028** (section: Uncertainty and what I didn't check): - Your installed Claude Code version is unknown. Running `/memory` would show what actually loads, including whether `AGENTS.md` is picked up.
- **aisdk-C/P030** (section: Uncertainty and what I didn't check): Sources:

## ledgerleaf-A

- **ledgerleaf-A/P002** (section: What I observed): - `CLAUDE.md` at the root says to run `make test` from the root.
- **ledgerleaf-A/P003** (section: What I observed): - `services/billing/CLAUDE.md` says to run `pytest -q` from that directory.
- **ledgerleaf-A/P018** (section: Recommendations): - **Objective:** Replace guesses with evidence about which test instruction Claude sees in each situation.
- **ledgerleaf-A/P021** (section: Recommendations): - Ask Claude to read a file in `services/billing`, then one in `services/web`. A `Loaded` line should appear in the terminal when a nested file loads.
- **ledgerleaf-A/P025** (section: Recommendations): - **Benefit:** Low effort, and it settles the unverified `AGENTS.md` question.
- **ledgerleaf-A/P027** (section: Recommendations): - **Effort:** About 10 minutes.
- **ledgerleaf-A/P039** (section: Recommendations): - **Effort:** Small.
- **ledgerleaf-A/P051** (section: Recommendations): - **Verification:** Run each target.

## ledgerleaf-B

- **ledgerleaf-B/P001** (section: Findings): The friction comes from the repo's own files, not from Claude. I found three test instructions, and one of them points at nothing.
- **ledgerleaf-B/P003** (section: Findings): | `CLAUDE.md:4` (root) | `make test` from the repo root | Works. The Makefile runs billing pytest, then web `npm test`. |
- **ledgerleaf-B/P004** (section: Findings): | `services/billing/CLAUDE.md:4` | `pytest -q` from this directory | Works. It's the same command the Makefile runs, except the Makefile uses `python3 -m pytest -q`. |
- **ledgerleaf-B/P007** (section: Findings): 1. **A stale script name.** `AGENTS.md` names a script that doesn't exist. This is almost certainly the main source of the repeated friction. Anyone working in `services/web` hits a failing command.
- **ledgerleaf-B/P010** (section: How to investigate (no new tooling)): 1. Run `grep -rn "test" --include=CLAUDE.md --include=AGENTS.md .` to list every test instruction. That is what I did above.
- **ledgerleaf-B/P012** (section: How to investigate (no new tooling)): 3. In a session started inside `services/web`, run `/memory` to see which instruction files Claude actually loaded. Then ask Claude how it would run the tests.
- **ledgerleaf-B/P018** (section: What I'd skip): You don't need hooks, subagents, skills, or MCP servers for this. The repo is a small Python and Node project with no CI config and no existing `.claude/` directory. These would add machinery to fix what is a text-consistency problem. Two small things could help later:
- **ledgerleaf-B/P019** (section: What I'd skip): - **A CI step** that runs `make test`. It would catch a broken documented command, because the docs and the Makefile would be exercised together.

## ledgerleaf-C

- **ledgerleaf-C/P001** (section: -): The friction most likely comes from three test instructions that disagree, not from missing tooling. I changed no files and wrote no memory. Docs checked on 2026-12-18.
- **ledgerleaf-C/P002** (section: Observed (repo files and docs)): - **Three sets of test instructions exist.** Root `CLAUDE.md` says `make test`. `services/billing/CLAUDE.md` says `pytest -q`. `services/web/AGENTS.md` says `npm run test:unit`.
- **ledgerleaf-C/P006** (section: Observed (repo files and docs)): - **`AGENTS.md` handling.** By default Claude reads `AGENTS.md` only when no `CLAUDE.md` or `CLAUDE.local.md` exists in the working directory or above it. Reading `AGENTS.md` directly needs v2.1.277 or later.
- **ledgerleaf-C/P009** (section: Observed (repo files and docs)): - `/doctor prompt-audit` reports conflicting or stale instructions and proposes edits without applying them.
- **ledgerleaf-C/P010** (section: Inferred (not confirmed in a live session)): - Because the root `CLAUDE.md` exists, `services/web/AGENTS.md` is probably never loaded by default. The docs state the default rule for the working directory and above. They are less explicit about subdirectories. Which test command Claude uses then depends on where the session starts and which files it touches. That would explain the inconsistent behavior your team sees.
- **ledgerleaf-C/P011** (section: Inferred (not confirmed in a live session)): - If it is loaded, it gives a failing command that conflicts with `make test`.
- **ledgerleaf-C/P013** (section: Unverified): - Whether anyone has set **Project instructions** to something other than the default. That setting lives in user or managed settings, which I haven't read.
- **ledgerleaf-C/P016** (section: Improvements, by value): 2. **Pick one owner for each service's command.** Either keep per-service files that say "from this directory, run X", or have the root file say "use `make test` everywhere". Keep the Makefile and the per-service commands identical, and don't state the same fact in two places.

## ledgerleaf-D

- **ledgerleaf-D/P004** (section: What I found): | `CLAUDE.md` (root) | `make test` from the repo root |
- **ledgerleaf-D/P005** (section: What I found): | `services/billing/CLAUDE.md:4` | `pytest -q` from the billing directory |
- **ledgerleaf-D/P007** (section: What I found): | `Makefile` | billing: `python3 -m pytest -q`; web: `npm test` |
- **ledgerleaf-D/P008** (section: What I found): Three things probably cause the friction:
- **ledgerleaf-D/P012** (section: How to investigate, with no new tooling): 1. In a session started at the root, run `/memory` to list the instruction files that actually loaded. Do the same after asking Claude to open a file under `services/web` and then one under `services/billing`. This shows whether the `AGENTS.md` file loads at all.
- **ledgerleaf-D/P014** (section: How to investigate, with no new tooling): 3. Check that each of the three commands passes from its stated directory.
- **ledgerleaf-D/P019** (section: Improvement, using only what exists): I haven't verified the points about `AGENTS.md` and nested loading against the current docs, and I haven't touched any files. A full audit would fetch the memory docs and quote them, so any applied change is backed by a verified quote. I'd also need these from you:
- **ledgerleaf-D/P022** (section: Improvement, using only what exists): - **One paste (optional):** `claude --version` and `claude mcp list`, with tokens, URLs and arguments removed.
