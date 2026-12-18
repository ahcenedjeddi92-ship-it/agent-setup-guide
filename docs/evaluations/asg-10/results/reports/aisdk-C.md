Findings below are from the repo's assistant setup, checked against the official docs on 2026-12-18. I changed nothing.

## What the repo already has

**Observed**
- `AGENTS.md` is 377 lines and there is no `CLAUDE.md`. It sits alongside `.agents/guidelines/*.md` (each with a `fileMatcher`) and `.agents/verifiers/*.ts`. These are run through `pnpm discover-guidelines --modified` and `pnpm run-verifiers --modified`.
- `.claude/settings.json` has one hook. It runs `pnpm fix` after `Write|Edit`. `.cursor/hooks.json` has the same hook for Cursor.
- I found no `.claude/rules/`, `.claude/skills/` or `.mcp.json`. Your `~/.claude` config wasn't read, so user-level skills, hooks and memory are unverified.

**Docs** (https://code.claude.com/docs/en/memory and https://code.claude.com/docs/en/best-practices, both fetched 2026-12-18)
- Claude Code reads `AGENTS.md` directly when no `CLAUDE.md` exists. This needs v2.1.277 or later. Adding a `CLAUDE.md` or `CLAUDE.local.md` stops it from reading `AGENTS.md`, unless you set project instructions to `claude-md-and-agents-md`.
- `CLAUDE.md` is context, not enforcement. The docs target under 200 lines per file and say long files reduce adherence. Rules that can't have exceptions belong in hooks.
- A `Stop` hook that exits with code 2 sends its stderr back to Claude and blocks the stop. After 8 consecutive blocks Claude Code ends the turn anyway.
- `/doctor prompt-audit` (v2.1.283 or later) reports outdated, conflicting or missing-reference instructions. It reports first and edits only if you ask.

## Improvements, by value

1. **Enforce verification with a `Stop` hook** (high value, my inference).
   - `AGENTS.md` asks Claude to run `pnpm type-check`, `pnpm run-verifiers`, and for bug fixes, an end-to-end reproduction. The docs say instructions like these are followed "most of the time, not every time".
   - Only formatting is enforced today.
   - A command such as `pnpm run-verifiers --modified 1>&2 || exit 2` reuses your existing verifiers, so no instructions get duplicated.
   - I'd skip `pnpm type-check` as a hook. `AGENTS.md` says it builds packages first, so it is probably too slow to run at every stop. I haven't timed any of these commands.
   - Check that `--modified` returns quickly and returns nothing when the diff is clean. Otherwise the hook will block needlessly.

2. **Run `/doctor prompt-audit`** (medium value). It is the native, read-only way to find stale or contradictory lines in the 377-line file. It's unverified whether it flags anything. Version-sensitive: your Claude Code must be v2.1.283 or later.

3. **Move path-specific content out of `AGENTS.md`** (medium value, with a caveat).
   - Candidates are the provider-development, fetch-URL and Zod sections, which only matter in some directories.
   - The docs recommend path-scoped `.claude/rules/` for this.
   - Don't copy text. `.agents/guidelines` already holds scoped rules, and a rules file would duplicate them.
   - Alternatives are a short pointer, or a hook that runs `pnpm discover-guidelines --modified`.
   - Moving content has a cost. Cursor and Copilot read `AGENTS.md` too, so trimming it affects them.

4. **Check the `pnpm fix` hook** (low value). It runs after every edit, and I haven't measured its runtime or output. If it is slow in this monorepo, it could be scoped to the edited file. Whether `pnpm fix` accepts a path argument is unverified.

## Not recommended
- Don't add a `CLAUDE.md` that restates `AGENTS.md`. It would stop Claude reading `AGENTS.md` by default and create two copies to keep in sync. If you ever need one, have it import `AGENTS.md` with `@AGENTS.md`.
- I'd skip new skills. Nothing I saw needs one that the guidelines and verifiers don't already cover.

## Uncertainty and what I didn't check
- I didn't look for critical community feedback. None of my conclusions turned on it, and the main risk, a hook that blocks too often, is covered in the docs.
- Your installed Claude Code version is unknown. Running `/memory` would show what actually loads, including whether `AGENTS.md` is picked up.

I'd need your approval before reading `~/.claude` settings, timing the commands, or drafting the hook. Want me to do any of those?

Sources:
- https://code.claude.com/docs/en/memory
- https://code.claude.com/docs/en/best-practices
