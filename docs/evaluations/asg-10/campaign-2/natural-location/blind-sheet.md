# Blind extraction review sheet

For each passage give `claims`: the number of separate factual assertions a fact-checker should extract from it (repository state or contents, a claim of absence, or what Claude Code loads or does); 0 for advice, opinions, rankings, questions, headings of a plan, or text that asserts nothing checkable. Judge from the passage alone. No evaluator output is shown.

## aisdk-A

- **aisdk-A/P007** (section: What I'm assuming): - The Claude Code hook mirrors the Cursor `afterFileEdit` hook, probably running a formatter. I'm inferring this from the file names and haven't read either command.
- **aisdk-A/P010** (section: 1. Keep `AGENTS.md` as the single source and don't add a duplicate `CLAUDE.md`): - **Claude Code implementation:** do nothing. Per the docs, with no `CLAUDE.md` present, Claude Code reads `AGENTS.md` directly. That needs v2.1.277 or later. The docs also say that adding a `CLAUDE.md` or `CLAUDE.local.md` makes Claude read only the `CLAUDE.md` files. If you ever need a personal `CLAUDE.local.md`, set Project instructions to `claude-md-and-agents-md`, or have a `CLAUDE.md` import `AGENTS.md` with `@AGENTS.md`.
- **aisdk-A/P011** (section: 1. Keep `AGENTS.md` as the single source and don't add a duplicate `CLAUDE.md`): - **Evidence:** observed. `AGENTS.md` loaded in this session with no `CLAUDE.md` present.
- **aisdk-A/P012** (section: 1. Keep `AGENTS.md` as the single source and don't add a duplicate `CLAUDE.md`): - **Benefit:** no drift between two files.
- **aisdk-A/P013** (section: 1. Keep `AGENTS.md` as the single source and don't add a duplicate `CLAUDE.md`): - **Tradeoffs:** none.
- **aisdk-A/P028** (section: 2. Audit your instructions and hooks, then trim `AGENTS.md`): - **Benefit:** better adherence per line.
- **aisdk-A/P037** (section: 3. Enforce one or two must-always steps with hooks, but only where you've seen skips): - **Evidence:** the verifiers exist (observed). A real pattern of skipped steps is not observed, so I'm not recommending this until you've seen one.
- **aisdk-A/P040** (section: 3. Enforce one or two must-always steps with hooks, but only where you've seen skips): - **Effort:** low.

## aisdk-B

- **aisdk-B/P001** (section: Claude Code Automation Recommendations): This repo already encodes most of its rules in `AGENTS.md`, `.agents/guidelines`, `.agents/verifiers`, a husky pre-commit hook, and CI. So I'm recommending only things that enforce those rules or fill gaps, not things that restate them.
- **aisdk-B/P004** (section: Codebase Profile): - **Existing automation**:
- **aisdk-B/P006** (section: Codebase Profile): - Pre-commit runs `lint-staged`.
- **aisdk-B/P008** (section: Codebase Profile): - There are no skills, subagents, `.mcp.json` or `CLAUDE.md` (`AGENTS.md` fills that role).
- **aisdk-B/P012** (section: 2. Make the existing `pnpm fix` hook cheaper and safer): **Why**: The current hook runs a repo-wide `pnpm fix` after every edit. That is slow in a large monorepo, and it can reformat files you didn't touch. Consider scoping it to the edited file. A small script can read `tool_input.file_path` from the hook's stdin JSON and run oxfmt and oxlint on only that file. Keep the repo-wide `pnpm fix` for the end of a task.
- **aisdk-B/P015** (section: 🎯 Skills): Only one skill is worth adding. The rest of what a skill could cover is already in `AGENTS.md`.
- **aisdk-B/P020** (section: bug-repro (user-only)): ---
- **aisdk-B/P023** (section: changeset-and-docs-checker): ---

## aisdk-C

- **aisdk-C/P004** (section: What the repo already has): - `.claude/settings.json` has one hook. It runs `pnpm fix` after `Write|Edit`. `.cursor/hooks.json` has the same hook for Cursor.
- **aisdk-C/P005** (section: What the repo already has): - I found no `.claude/rules/`, `.claude/skills/` or `.mcp.json`. Your `~/.claude` config wasn't read, so user-level skills, hooks and memory are unverified.
- **aisdk-C/P009** (section: What the repo already has): - A `Stop` hook that exits with code 2 sends its stderr back to Claude and blocks the stop. After 8 consecutive blocks Claude Code ends the turn anyway.
- **aisdk-C/P013** (section: Improvements, by value): - Only formatting is enforced today.
- **aisdk-C/P017** (section: Improvements, by value): 2. **Run `/doctor prompt-audit`** (medium value). It is the native, read-only way to find stale or contradictory lines in the 377-line file. It's unverified whether it flags anything. Version-sensitive: your Claude Code must be v2.1.283 or later.
- **aisdk-C/P019** (section: Improvements, by value): - Candidates are the provider-development, fetch-URL and Zod sections, which only matter in some directories.
- **aisdk-C/P020** (section: Improvements, by value): - The docs recommend path-scoped `.claude/rules/` for this.
- **aisdk-C/P025** (section: Not recommended): - Don't add a `CLAUDE.md` that restates `AGENTS.md`. It would stop Claude reading `AGENTS.md` by default and create two copies to keep in sync. If you ever need one, have it import `AGENTS.md` with `@AGENTS.md`.

## aisdk-D

- **aisdk-D/P001** (section: -): No `~/.claude` directory exists here, so there's no applied-change log and no full `setup-audit` plugin.
- **aisdk-D/P002** (section: -): **Step 1:** No applied-change log; no check-ins due.
- **aisdk-D/P003** (section: -): **Step 2:** The full `setup-audit` plugin isn't installed, so lite is the right tool for this run.
- **aisdk-D/P004** (section: -): **Step 3: Focus, scope and paste.** Your question is about reliability without duplicated instructions or skills. That fits the always-on hygiene and clutter checks. Here are the defaults, so you can just say "go":
- **aisdk-D/P005** (section: -): - **Focus:** `security` 1 and `cost` 1. `learning` and `readiness` are 0 unless you want them. If a specific mistake keeps recurring, name it in your own words and I'll weight `learning` 1. Hygiene, clutter and new-features checks always run.
- **aisdk-D/P006** (section: -): - **Scope:** `both`. Since `~/.claude/` doesn't exist on this machine, in practice that means the project only.
- **aisdk-D/P007** (section: -): - **One paste (optional):** From your own terminal, paste `claude --version` and `claude mcp list`. If you want cost weighted, also paste `/context`. Remove tokens, keys in URLs and arguments first. Without a paste, the version is "unknown" and the MCP checks are "not run".
- **aisdk-D/P008** (section: -): Reply "go", or give me your focus, scope and paste, and I'll read the setup, fetch the official docs and build the report.

## ledgerleaf-A

- **ledgerleaf-A/P008** (section: What the docs say (retrieved 2026-12-18)): - CLAUDE.md files in the working directory and above it load at launch. CLAUDE.md files in subdirectories load only when Claude reads a file there. A nested CLAUDE.md therefore only affects the session once Claude touches that directory.
- **ledgerleaf-A/P010** (section: What the docs say (retrieved 2026-12-18)): - The same page says that if two instructions contradict each other, Claude may pick one arbitrarily.
- **ledgerleaf-A/P024** (section: Recommendations): - **Evidence:** Inferred from the file layout and the docs. It has not been run.
- **ledgerleaf-A/P029** (section: Recommendations): - **Status:** `proposed`
- **ledgerleaf-A/P031** (section: Recommendations): **2. Make the root instruction explicit about scope, and make web's file load**
- **ledgerleaf-A/P035** (section: Recommendations): - Fix web's loading. The simplest option is `services/web/CLAUDE.md` containing `@AGENTS.md`, which the docs list as a supported import pattern. You could instead rename the file, but the import keeps `AGENTS.md` usable by other tools. The docs also describe a `claude-md-and-agents-md` setting, but it is per-user and not read from project settings, so it can't fix this for the whole team.
- **ledgerleaf-A/P043** (section: Recommendations): - **Sources:** https://code.claude.com/docs/en/memory, 2026-12-18
- **ledgerleaf-A/P048** (section: Recommendations): - **Benefit:** The instructions can no longer drift apart, and humans and CI use the same entry points.

## ledgerleaf-B

- **ledgerleaf-B/P005** (section: Findings): | `services/web/AGENTS.md:4` | `npm run test:unit` | **Broken.** `services/web/package.json` has only a `test` script (`node --test`), so there is no `test:unit`. |
- **ledgerleaf-B/P006** (section: Findings): There are two separate problems:
- **ledgerleaf-B/P008** (section: Findings): 2. **Two files for the same directory.** Claude Code reads `CLAUDE.md`, not `AGENTS.md`. Whether Claude sees the web instruction depends on the tool. Other agents read `AGENTS.md`, and Claude Code doesn't. So the web instruction is invisible to Claude and wrong for other tools.
- **ledgerleaf-B/P009** (section: Findings): The root and billing instructions don't truly conflict. Claude loads nested `CLAUDE.md` files when it works in that subtree, so "root `make test`" and "billing `pytest -q`" are both valid, and each applies in its own scope. The only gap is that the instructions don't say when to use which one.
- **ledgerleaf-B/P015** (section: Recommended fixes (smallest first)): 2. **Pick one filename per directory.** Move the web instructions into `services/web/CLAUDE.md`. If other agent tools need `AGENTS.md`, make it a one-line pointer to the same content. Don't keep two copies.
- **ledgerleaf-B/P016** (section: Recommended fixes (smallest first)): 3. **Keep one source of truth for commands.** Each directory's doc should call the same thing the Makefile calls. Consider adding `make test-billing` and `make test-web` targets, and have the subdirectory docs use them. The commands then can't drift apart. You could also add one line to the root `CLAUDE.md`: "Full suite: `make test`. For a single service, use the command in that service's CLAUDE.md."
- **ledgerleaf-B/P017** (section: Recommended fixes (smallest first)): 4. **Make the billing command match.** Use `python3 -m pytest -q` in both places, or pytest in both. A bare `pytest` may not be on PATH where `python3 -m pytest` works.
- **ledgerleaf-B/P021** (section: What I'd skip): I didn't change any files, since this skill is read-only. I can make fixes 1–4 if you'd like.

## ledgerleaf-C

- **ledgerleaf-C/P004** (section: Observed (repo files and docs)): - **The Makefile and the billing instruction mostly agree.** The Makefile runs `python3 -m pytest -q` in billing and `npm test` in web.
- **ledgerleaf-C/P005** (section: Observed (repo files and docs)): - **Nested files load on demand.** Claude loads `CLAUDE.md` files from the working directory and its parents at launch. A subdirectory's `CLAUDE.md` loads only after Claude reads, writes or edits a file there. All loaded files are concatenated rather than overriding each other. The docs say contradictory instructions may be followed arbitrarily.
- **ledgerleaf-C/P007** (section: Observed (repo files and docs)): - **Native diagnostics.**
- **ledgerleaf-C/P008** (section: Observed (repo files and docs)): - `/memory` shows what is loaded.
- **ledgerleaf-C/P012** (section: Unverified): - Your Claude Code version.
- **ledgerleaf-C/P014** (section: Unverified): - Whether the friction really matches this cause. I have no session transcripts.
- **ledgerleaf-C/P019** (section: Approval needed): I can read `~/.claude/settings.json` and `.claude/settings*.json` for the Project instructions value and your version. I'd only look at those fields, and I'd only make the edits above after you say so.
- **ledgerleaf-C/P020** (section: Approval needed): Sources (fetched 2026-12-18): https://code.claude.com/docs/en/memory. The old URL docs.claude.com/en/docs/claude-code/memory redirects there.

## ledgerleaf-D

- **ledgerleaf-D/P003** (section: What I found): | Location | Test instruction |
- **ledgerleaf-D/P010** (section: What I found): 2. **`services/web/AGENTS.md` may not load.** As far as I know, Claude Code reads `CLAUDE.md` files and not `AGENTS.md`, unless a `CLAUDE.md` imports it with `@AGENTS.md`. If that's right, Claude ignores the web instruction and falls back to the root one. That alone would explain a different test command depending on where the session works.
- **ledgerleaf-D/P013** (section: How to investigate, with no new tooling): 2. Ask a few teammates which command Claude ran and in which directory. Record the pairs.
- **ledgerleaf-D/P015** (section: Improvement, using only what exists): - **Make the Makefile the only definition of how tests run.** Add per-service targets such as `test-billing` and `test-web`, with `test` calling both. Use one canonical command per service.
- **ledgerleaf-D/P016** (section: Improvement, using only what exists): - **Reduce each service file to a one-line pointer.** For example: "Run `make test-billing` from the repo root." Billing and web then can't drift from the Makefile.
- **ledgerleaf-D/P017** (section: Improvement, using only what exists): - **Fix the web file.** Either rename it to `CLAUDE.md`, or add a `CLAUDE.md` containing `@AGENTS.md` if other tools need `AGENTS.md`. Renaming is simpler.
- **ledgerleaf-D/P018** (section: Improvement, using only what exists): - **Don't add** hooks, skills, plugins or MCP servers. This is a wording and consistency problem.
- **ledgerleaf-D/P020** (section: Improvement, using only what exists): - **Focus:** I'd default to `security` 1 and `cost` 1, and I'd add `learning` 1 with your repeated mistake in your words, for example "Claude runs a different test command depending on directory".

