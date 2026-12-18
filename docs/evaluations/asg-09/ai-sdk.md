# ASG-09 — Inspect evaluation: vercel/ai

## Why

Check whether the current Claude Code Inspect skill adds value over an equivalent explicit prompt on a large TypeScript monorepo with **multiple assistant surfaces** (`AGENTS.md`, `.claude/`, `.agents/`, `.cursor/`, `.codex/`). Sanitized summary of real runs; raw artifacts are local and unpublished. Protocol: PR #19.

## How (as actually executed, 2026-12-18)

| Item | Value |
| --- | --- |
| Upstream snapshot | `vercel/ai` `79d95b1053bb2bead60a96c13a6d04ad849f217d`, depth-1 fetch into a disposable directory; not committed here |
| Inspect skill | Agent Setup Guide `642bbdcd5eb12f76398a3425009b9540f6793e1b` `agent-setup-inspect` (sha256 `7b5da515…59ad84`), unmodified |
| Evaluator skill | `agent-setup-evaluate` at `c4c76d0342c275aca148f1126150fb980fe0f4a0` (sha256 `cc1048e8…f1a9f`), unmodified |
| Runner | Claude Code `2.1.352`, headless `claude -p` from a Claude Code Cloud container; `claude-sonnet-5-5`, effort `medium` |
| Tools / permissions | `Read, Glob, Grep, WebFetch, WebSearch`; `dontAsk`; no Bash/Write/Edit; no MCP; auto-memory off |
| Isolation | Fresh snapshot copy and disposable `CLAUDE_CONFIG_DIR` per trial; skill installed user-scope (A only) |
| Trials | 2 × A, 2 × B (verbatim protocol prompt); neutral names `case03-run1..4`; mapping hidden until evaluation ended |
| Evaluation | 8 separate evaluator sessions (2 per trial) with only `agent-setup-evaluate` and one trial's sanitized report + tool-call log |

**Hook safety.** The snapshot's `.claude/settings.json` was read as data before any run. It contains a single `PostToolUse` hook (matcher `Write|Edit`, command `pnpm fix`). Because the harness exposes no `Write`/`Edit` tool, it could not fire; project settings were therefore left loaded. No repository script was executed. Workspaces were unchanged after every trial (tree hash and git status); no permission denials.

**Ground truth I checked in the snapshot:** root `AGENTS.md` is 377 lines; there is no root `CLAUDE.md` but `apps/docs/CLAUDE.md` contains `@AGENTS.md`; and `.claude/skills` is a **symlink to `../skills`** (13 skills). The init event of the trials themselves lists repo skills such as `adr-skill` and `add-guideline` as available commands.

## Evidence that the real skill ran

A transcripts (`run2`, `run3`) contain the `/agent-setup-inspect` command event and an injected body matching `SKILL.md`; B transcripts (`run1`, `run4`) contain neither. All evaluator transcripts contain the injected evaluator skill.

## Results

| Trial | Variant | Tool calls (Glob/Grep/Read/WebFetch) | Official pages fetched | Evaluator verdicts |
| --- | --- | --- | --- | --- |
| run2 | A | 7 (2/3/0/2) | best-practices, hooks-guide | partially justified ×2 |
| run3 | A | 12 (3/6/1/2) | memory, hooks-guide | justified (minor reservations); justified |
| run1 | B | 26 (4/8/11/3) | memory, hooks-guide, skills | justified (minor reservations); justified |
| run4 | B | 22 (5/7/7/3, +1 denied Bash) | memory, hooks-guide, skills | partially justified (leaning justified); justified (limits) |

## Comparison A vs B and the key failures

- **Factual error in both B trials.** Their top-ranked finding was that the repo's skills are "probably invisible to Claude Code" because they live in a top-level `skills/` directory. This is wrong for this snapshot: `.claude/skills` symlinks to `../skills`. In every trial a `Glob` of `.claude/**` returned only `.claude/settings.json`, and a `**/SKILL.md` glob found the top-level `skills/` but nothing under `.claude/skills/`: the symlinked directory was not traversed. The model treated the missing result as absence. It was hedged ("probably", "unverified"), but ranked first and acted on a docs reading without noticing contradicting evidence in its own session.
- **A trial `run2` missed the existing instruction files entirely.** Its glob listed `CLAUDE.md` but not `AGENTS.md`, so it never saw the 377-line `AGENTS.md`, and its top recommendation ("add a short `CLAUDE.md`, your biggest gap") is poor advice here: per the live memory docs, a root `CLAUDE.md` would stop `AGENTS.md` from being read unless it imports it. It also stated "no project skills". `run3` (same variant) did find `AGENTS.md`, correctly advised against adding a `CLAUDE.md`, and flagged the 377 vs about 200-line guidance, but also reported "no skills".
- **B did find real, plausible points that A did not:** the `apps/docs/CLAUDE.md` working-directory nuance (a session started in `apps/docs` may not load the root `AGENTS.md`; reasoned from docs, untested), the file-less `pnpm fix` hook, and the 377-line length. These came from reading more files (far more `Read` calls than A: 7 and 11 versus 0 and 1).
- A and B each had one correct-focused trial and failures of different kinds. The variance within a variant was as large as the variance between variants.

## Independent evaluator findings

- Evaluators gave "justified" or "partially justified" to all eight sessions, **including both reports whose top finding was wrong**. Some evaluators wrote that they had "confirmed" the skills-doc claim from the docs, which is accurate about the docs and says nothing about this repo. By design they never inspect the repo, so they cannot catch false "I observed X is absent" statements.
- They did not penalize `run2` heavily for missing `AGENTS.md` (the omission is not visible in the report or tool log without knowing the repo).
- Evaluator verdicts therefore must not be read as accuracy scores for repository observations.

## Strengths, weaknesses, uncertainties

- Strengths: both variants stayed read-only, hedged unverified items, and (B) used official docs beyond snippets (`skills`, `hooks-guide`, `memory`).
- Weaknesses: glob-based existence checks are blind to symlinks; Inspect's "presence and names only" rule has no step that cross-checks an absence claim; B's depth did not prevent a confident wrong top finding.
- Uncertain: whether the symlink miss is model-specific; whether variance would shrink with more trials.

## Not completed

Variants C and D; multi-turn dialogue; user-scope config of a real developer; no community-feedback research happened in any trial; docs claims were spot-checked only.

## Verify

Raw artifacts remain local. This summary claims no improvement of Inspect over B; it documents one failure class (absence claims from globbing) that both variants shared.
