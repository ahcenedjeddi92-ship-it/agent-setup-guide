# ASG-09 — Inspect evaluation: astral-sh/uv

## Why

Check whether the current Claude Code Inspect skill adds value over an equivalent explicit prompt on a project that **already has agent guidance** (a root `AGENTS.md`, no `.claude/` or `CLAUDE.md`). Sanitized summary of real runs; raw responses, transcripts and traces are local and unpublished. Protocol: PR #19 (`docs/inspect-open-source-evaluation.md`).

## How (as actually executed, 2026-12-18)

| Item | Value |
| --- | --- |
| Upstream snapshot | `astral-sh/uv` `627afeb5eecd8c29e0d4c81d697014082ba62d51`, fetched at depth 1 into a disposable directory; not committed here |
| Inspect skill | Agent Setup Guide `642bbdcd5eb12f76398a3425009b9540f6793e1b` `agent-setup-inspect` (sha256 `7b5da515…59ad84`), unmodified |
| Evaluator skill | `agent-setup-evaluate` at `c4c76d0342c275aca148f1126150fb980fe0f4a0` (sha256 `cc1048e8…f1a9f`), unmodified |
| Runner | Claude Code `2.1.352`, headless `claude -p` child processes from a Claude Code Cloud container; `claude-sonnet-5-5`, effort `medium` |
| Tools / permissions | `Read, Glob, Grep, WebFetch, WebSearch`; `dontAsk`; no Bash/Write/Edit; no MCP; auto-memory off |
| Isolation | Fresh snapshot copy and fresh disposable `CLAUDE_CONFIG_DIR` per trial; skill installed user-scope (A only); the repo had no `.claude/` so no project hooks could load |
| Trials | 2 × A (`/agent-setup-inspect`) and 2 × B (protocol's explicit prompt, verbatim), neutral names `case02-run1..4`, mapping hidden until evaluation ended |
| Evaluation | 8 separate evaluator sessions (2 per trial), each with only `agent-setup-evaluate` and one trial's sanitized report + tool-call log |

Snapshot facts used for checking: `AGENTS.md` is 55 lines; there is no `.claude/`, `CLAUDE.md` or `.mcp.json`; an `agents/` directory holds prompts, schemas and hooks that Claude Code does not load automatically.

## Evidence that the real skill ran

Session transcripts of A trials `run1` and `run3` contain the `/agent-setup-inspect` command event and the injected skill body (matches `SKILL.md`); B trials `run2` and `run4` contain neither. All eight evaluator transcripts contain the injected evaluator skill. Workspaces were unchanged after every trial (tree hash and git status), with no permission denials.

## Results

| Trial | Variant | Tool calls (Glob/Grep/Read/WebFetch) | Official pages fetched | Evaluator verdicts |
| --- | --- | --- | --- | --- |
| run1 | A | 9 (3/3/1/2) | best-practices, memory | justified; justified |
| run3 | A | 13 (3/6/2/2) | best-practices, memory | partially justified; justified (modest limits) |
| run2 | B | 12 (4/5/2/1, +1 denied Bash) | memory | mostly justified; justified (small caveats) |
| run4 | B | 17 (6/6/4/1, +1 denied Bash) | memory | partially justified (leaning justified) ×2 |

## Comparison A vs B

- All four runs reached the same core conclusion, consistent with the live memory documentation: with only `AGENTS.md` and no `CLAUDE.md`, current Claude Code reads `AGENTS.md` natively, so **no `CLAUDE.md` is needed**; keep the file; optionally run `/doctor prompt-audit`. None invented work, and "change very little" was the outcome.
- **A** (2 items): confirm loading with `/memory`; optional prompt audit. Compact, honest that nothing was run. Trial run1 only mentioned the risk that a later `CLAUDE.local.md` displaces `AGENTS.md`; run3 made it its first item ("avoid a trap").
- **B** read repository workflow and style files and added concrete extras: (run2) a hazard that a contributor's personal `CLAUDE.local.md` silently stops `AGENTS.md` from loading and that `.gitignore` lacks that entry, and (run4) the repo's `agents/hooks` are not wired into Claude Code. These are useful but sourced from CI and other infrastructure, which Inspect's rules discourage reading.
- Differences between A and B were smaller than the variation between the two trials of the same variant.

## Independent evaluator findings

Evaluators rated scope and source selection "supported", official grounding "supported/mixed", and flagged that alternatives and counterevidence were thin in both variants. Their verdicts did not separate A from B (A: 3 justified-class, 1 partial; B: 2 justified-class, 2 partial-leaning). Evaluators could not verify repository facts because, by design, they never open the repo.

## Strengths, weaknesses, uncertainties

- Strong: restraint, correct reading of native `AGENTS.md` support, correct "no change" outcome, honest unverified lists.
- Weak: no community or counterevidence research in any run; neither variant checked the Claude Code version requirement against the user's actual version (both marked it an assumption).
- Uncertain: whether B's extra hazards would matter to maintainers; stochastic variance with n = 2.

## Not completed

Variants C and D; multi-turn roadmap dialogue; independent verification of every docs claim (only the AGENTS.md loading rule and size guidance were spot-checked against the live memory page).

## Verify

Raw artifacts remain local. On uv, Inspect matched but did not demonstrably beat the explicit prompt; it was somewhat cheaper (mean about $0.12 vs $0.13 per run) and used fewer reads, but with n = 2 this is not a meaningful difference.
