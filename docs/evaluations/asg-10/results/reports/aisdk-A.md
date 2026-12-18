I haven't changed anything. Your setup already covers most of what you asked about, so I'm recommending three small changes. I did one thing differently from what you might expect: I checked the structure of your config but didn't read the hook commands, for the reason given under item 2.

## What I observed

- **`AGENTS.md` is your only instruction file.** There's no `CLAUDE.md`, `CLAUDE.local.md` or `.mcp.json`. The `AGENTS.md` is long, about 300 lines judging by what loaded into this session, and it has already loaded here.
- **`.agents/guidelines/` and `.agents/verifiers/`** hold domain guidelines with matching verifier scripts. `AGENTS.md` points to `pnpm discover-guidelines --modified` and `pnpm run-verifiers --modified`.
- **`.claude/settings.json`** has a single top-level key, `hooks`, with one entry that has a `matcher` and a command-type hook. I read key names only.
- **`.cursor/hooks.json`** has an `afterFileEdit` hook. I haven't confirmed whether Claude Code reads it.
- **No `.claude/skills`, `.claude/rules` or `.claude/agents`** exist in the repo. The only skill I can see is this inspection skill, which is loaded from outside the repo.

## What I'm assuming

- The Claude Code hook mirrors the Cursor `afterFileEdit` hook, probably running a formatter. I'm inferring this from the file names and haven't read either command.
- Reliability problems for you show up as skipped steps: no changeset, no type-check, or the bug-fix reproduction left out. I haven't seen evidence either way. If that's wrong, tell me.

## Recommendations

### 1. Keep `AGENTS.md` as the single source and don't add a duplicate `CLAUDE.md`
- **Objective:** one copy of the project instructions, shared by every tool.
- **Claude Code implementation:** do nothing. Per the docs, with no `CLAUDE.md` present, Claude Code reads `AGENTS.md` directly. That needs v2.1.277 or later. The docs also say that adding a `CLAUDE.md` or `CLAUDE.local.md` makes Claude read only the `CLAUDE.md` files. If you ever need a personal `CLAUDE.local.md`, set Project instructions to `claude-md-and-agents-md`, or have a `CLAUDE.md` import `AGENTS.md` with `@AGENTS.md`.
- **Evidence:** observed. `AGENTS.md` loaded in this session with no `CLAUDE.md` present.
- **Benefit:** no drift between two files.
- **Tradeoffs:** none.
- **Effort:** none.
- **Verification:** run `/memory` and check that `AGENTS.md` is listed. Run `claude --version` to confirm you're on v2.1.277 or later.
- **Status:** `proposed`
- **Sources:** https://code.claude.com/docs/en/memory (retrieved 2026-12-18).

### 2. Audit your instructions and hooks, then trim `AGENTS.md`
- **Objective:** keep the guidance Claude can't work out from the code. Move or remove anything that isn't needed on every task, and keep any rule that can't have exceptions enforced by a hook instead of prose.
- **Claude Code implementation:**
  - The docs recommend under 200 lines per instruction file, because longer files reduce adherence. They suggest moving part-of-the-codebase guidance into path-scoped `.claude/rules/` files with `paths:` frontmatter.
  - They also say architecture or file-layout descriptions should be cut when Claude can read them from the repo itself.
  - `/doctor prompt-audit` audits `CLAUDE.md`, `AGENTS.md`, rules, skills and subagents under `.claude/` and `~/.claude/`. Run it to find overlaps.
  - Your `.agents/guidelines/` already scopes domain rules and enforces them with verifiers. The "Key Directories" table, the Core APIs table and the Error Pattern snippet are the likeliest cuts. I'd keep the guidelines system rather than recreate it as rules.
- **Evidence:**
  - Observed: the long `AGENTS.md` and the guidelines and verifiers.
  - Inferred: that trimming helps you.
  - Unverified: which lines Claude actually ignores.
- **Benefit:** better adherence per line.
- **Tradeoffs:** `AGENTS.md` is shared with Cursor and Copilot, so trimming affects those tools too.
- **Effort:** low to medium.
- **Verification:** `/doctor prompt-audit` output before and after.
- **Status:** `proposed`
- **Sources:** https://code.claude.com/docs/en/best-practices and https://code.claude.com/docs/en/memory (retrieved 2026-12-18).
- **Question for you:** may I read just the `command` and `matcher` values in `.claude/settings.json` and `.cursor/hooks.json`? I need them to check whether the hooks duplicate each other or are still useful. I'd extract only those fields. If you'd rather not, you can describe the hooks yourself.

### 3. Enforce one or two must-always steps with hooks, but only where you've seen skips
- **Objective:** make the steps that currently depend on the model remembering them happen every time.
- **Claude Code implementation:** the best-practices page says to move "almost always followed" rules into hooks, deny rules or managed settings, and to delete hooks that only encode preferences. Candidates from your `AGENTS.md` are "run `pnpm type-check` after code changes", a changeset on production edits, and `pnpm run-verifiers --modified`. Your verifiers already give you a deterministic check. A hook that runs them, for example on `Stop`, could replace a prose reminder.
- **Evidence:** the verifiers exist (observed). A real pattern of skipped steps is not observed, so I'm not recommending this until you've seen one.
- **Benefit:** consistent checks.
- **Tradeoffs:** slower turns, and hook noise.
- **Effort:** low.
- **Verification:** trigger the hook deliberately and check it ran in the session. Use `/hooks` to confirm it's registered.
- **Status:** `proposed`
- **Sources:** https://code.claude.com/docs/en/best-practices (retrieved 2026-12-18). The `Stop` event and `/hooks` details are **unverified**. I haven't read the hooks reference page.

I didn't recommend a skill or subagent. Nothing I found shows a need for one, and the guidelines system already does that job.

Which of these do you want to go into? Tell me where Claude actually lets you down, and I'll adjust the order.
