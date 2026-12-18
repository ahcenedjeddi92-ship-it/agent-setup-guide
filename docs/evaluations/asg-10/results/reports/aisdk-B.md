## Claude Code Automation Recommendations

This repo already encodes most of its rules in `AGENTS.md`, `.agents/guidelines`, `.agents/verifiers`, a husky pre-commit hook, and CI. So I'm recommending only things that enforce those rules or fill gaps, not things that restate them.

### Codebase Profile
- **Type**: TypeScript monorepo (pnpm workspaces and Turborepo)
- **Framework**: The Vercel AI SDK, with Vitest, oxlint and oxfmt
- **Existing automation**:
  - `.claude/settings.json` has one PostToolUse hook that runs `pnpm fix` after every Write or Edit.
  - Pre-commit runs `lint-staged`.
  - The guideline and verifier system is `pnpm discover-guidelines` and `pnpm run-verifiers`.
  - There are no skills, subagents, `.mcp.json` or `CLAUDE.md` (`AGENTS.md` fills that role).

---

### ⚡ Hooks

#### 1. Run verifiers when Claude finishes (Stop hook)
**Why**: `AGENTS.md` asks Claude to run `pnpm run-verifiers --modified`, but nothing makes it happen. A hook turns that advice into a guarantee. It reuses the existing verifiers and adds no new rules. It should exit non-zero on a violation, so Claude sees the failure and fixes it.
**Where**: `.claude/settings.json`, under `Stop`, with the command `pnpm run-verifiers --modified`.

#### 2. Make the existing `pnpm fix` hook cheaper and safer
**Why**: The current hook runs a repo-wide `pnpm fix` after every edit. That is slow in a large monorepo, and it can reformat files you didn't touch. Consider scoping it to the edited file. A small script can read `tool_input.file_path` from the hook's stdin JSON and run oxfmt and oxlint on only that file. Keep the repo-wide `pnpm fix` for the end of a task.
**Where**: Edit the `PostToolUse` entry in `.claude/settings.json`.

---

### 🎯 Skills

Only one skill is worth adding. The rest of what a skill could cover is already in `AGENTS.md`.

#### bug-repro (user-only)
**Why**: The "Bug Fixes" section of `AGENTS.md` sets out a strict multi-step process. The reproduction has to live outside the checkout, run against local workspace builds, and be run before and after the fix. A skill can hold the script template and the exact `turbo build --filter` and `node --input-type=module` commands, so the procedure is applied the same way each time. It should link to `AGENTS.md` for the rules and not copy them.
**Create**: `.claude/skills/bug-repro/SKILL.md`
**Invocation**: User-only
```yaml
---
name: bug-repro
description: Reproduce a reported bug end-to-end outside the repo, then re-verify after the fix
disable-model-invocation: true
---
```

---

### 🤖 Subagents

#### changeset-and-docs-checker
**Why**: The rules for changesets (patch only, no example packages), docs for public API changes, and `validateUrl` on `getFromApi` are easy to forget. The verifiers don't cover all of them. A read-only reviewer can check the diff against these rules before you open a PR. It should point at `AGENTS.md` and not restate it.
**Where**: `.claude/agents/changeset-and-docs-checker.md`, with `tools: Read, Grep, Glob, Bash` limited to `git diff` and `git status`.

---

### 🔌 MCP Servers

#### context7
**Why**: The SDK wraps many provider APIs and tracks fast-moving libraries (Zod 4, Vitest). Live docs help Claude avoid stale API assumptions when it adds or changes providers.
**Install**: `claude mcp add context7 -- npx -y @upstash/context7-mcp`

---

### What I left out, to avoid duplication
- **Guideline skills and `CLAUDE.md`**: `AGENTS.md` and `.agents/guidelines` already do this job.
- **A lint or format hook on commit**: husky and lint-staged already cover it.
- **A GitHub MCP**: the `gh` CLI covers most needs. Add the MCP only if you work heavily with PRs and issues.

**Want more?** Ask for more options in any category, such as extra hooks or subagents. I can also help implement any of these.
