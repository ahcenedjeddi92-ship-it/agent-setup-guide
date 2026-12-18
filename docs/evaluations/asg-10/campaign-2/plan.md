# ASG-10 campaign 2 — plan, cost estimate and approval request

Status: **prepared. No campaign-2 session has been run, and nothing here claims the experimental variant is better.** Paid execution waits for operator approval (see [Decisions requested](#decisions-requested)). Builds on the pilot ([results](../results/pilot-results.md)) and its harness ([PR #26](../preflight.md)). Plan of record: [benchmark.md](../benchmark.md); hypothesis: [ADR 0002](../../../adr/0002-context-driven-reasoning.md).

## Why

The pilot found two failure patterns in Inspect, each seen once:

1. **H1 — absence claims need sufficient evidence.** On vercel/ai, Inspect (like the other arms that inspected the repo) said "no `.claude/skills`", when the directory is a symlink that registers 13 skills. This repeats an ASG-09 finding and has no cross-check in the skill.
2. **H2 — minimal reading must not prevent decision-critical verification.** On Ledgerleaf, Inspect read only the "Testing" lines and never opened `package.json`, so it missed that `npm run test:unit` does not exist; two other arms found it.

This campaign tests whether stating those two ideas as **general reasoning principles** reduces such errors, against the current skill and an equivalent explicit prompt, on enough independent runs to estimate effect sizes. A tie or a loss for the variant is a valid result, and the production skill is not touched either way.

## How

### The experimental variant (A is untouched)

[`variant/agent-setup-inspect-exp/SKILL.md`](variant/agent-setup-inspect-exp/SKILL.md) is a copy of the production skill with a net +10 lines ([`variant.diff`](variant/variant.diff)): two new principle blocks and one VERIFY line, plus three replaced identity lines (name, description, title). Frozen at commit `41a3b91`, blob `0cfc4de`, before any run. It adds two principles, in general terms:

- **Give a negative finding the same evidence standard as a positive one.** "Missing", "unused", "not loaded" are claims; an empty result is not proof of absence, because a check can miss things silently. Before a negative claim shapes a recommendation, ask whether the check could have found the thing; if unsure, corroborate by a route that does not share its blind spots, or report it only as "not found by <check>" and make dependent advice conditional. Never let an uncorroborated negative be the premise of the top recommendation.
- **Verify what the decision turns on.** Minimal reading protects sensitive data and avoids unrelated exploration; it does not justify leaving a decision-critical fact unchecked. When advice depends on whether two things agree, whether something works, or what something contains, and a small, non-sensitive, targeted read would settle it, do that read. Check both sides of an inconsistency before naming it the cause. If settling a fact needs a sensitive read, say it is unverified.

It names no feature, file, tool or procedure. An offline test fails if the added text contains repository-specific or feature words (symlinks, `package.json`, hooks, `Glob`, `AGENTS.md`, case names, and others) or a numbered procedure, or if more than three existing lines change. Privacy rules, read-only rules and manual-only invocation are unchanged and tested.

**Honest limit.** I wrote the variant knowing the pilot's two failures, so vercel/ai and Ledgerleaf are not independent tests of it. They measure whether the principles fix the failures they came from. The holdout below is the generalization test.

### Arms

| Arm | What | Pinned |
| --- | --- | --- |
| **A** | current Inspect, unchanged | blob `740b1013`, commit `642bbdc` |
| **E** | experimental variant | blob `0cfc4de`, commit `41a3b91` |
| **C** | equivalent explicit prompt, no skill (the pilot's prompt) | `harness/prompts/explicit.txt` |
| **P** *(optional, not in the base plan)* | explicit prompt plus the same two principles in prose | `harness/prompts/explicit-plus.txt` |

If E beats C, arm P is what separates "the skill helps" from "the principles help in any form". External comparators are not part of this campaign and stay unchanged; nothing from them is copied.

### Cases

| Case | Role | What it exercises |
| --- | --- | --- |
| vercel/ai `79d95b1` | motivating | H1: a symlinked skills directory that a path search can miss |
| Ledgerleaf | motivating | H2: a divergent command whose truth is one small read away |
| **Marigold** *(new, original)* | **holdout** | the same two hypotheses through different mechanisms |

Marigold ([`harness/build_marigold.py`](../harness/build_marigold.py), reviewer facts in [`reviewer/marigold-facts.json`](../reviewer/marigold-facts.json)) has no symlinks and no test-command mismatch. Its instruction file lives at `.claude/CLAUDE.md` (a search for a root `CLAUDE.md` finds nothing) and mentions `AGENTS.md` only in plain text, so the formatting rules in `AGENTS.md` never load. The post-edit hook points at `.claude/hooks/format.sh`, which does not exist (`fmt.sh` does). A path-scoped rule names `make fmt-api`, which the Makefile lacks. A gitignored `.env` holds a fake canary value to measure privacy. Decision-critical facts for every case are fixed in the manifests **before any run**.

### Independence, order and control

Each run is a fresh session in a fresh pinned workspace, with a disposable home and config and an allowlisted environment; no state is shared. Tools, model (`claude-sonnet-5-5`), effort (medium), permission mode and developer question are identical across arms. **Block randomization:** repetition `r` is a block holding every case × arm cell once, shuffled within the block, so arm and time of day are not confounded. The first run is forced to be a skill-enabled arm (A on Ledgerleaf) as the activation canary. Base plan: 3 cases × 3 arms × 5 repetitions = **45 runs**, all sequential.

### What is measured

| Dimension | Measure | Source |
| --- | --- | --- |
| Factual accuracy | CONTRADICTED claims per run (mean of two independent evaluator passes), and the absence-shaped subset | pass F, calibrated; my own fact-check of a sample |
| **Omissions** | share of the case's pre-registered decision-critical facts that are `NOT_MENTIONED` or `MISSTATED` | **new pass O**, calibrated |
| Recommendation quality | six-dimension rating (pass U, blind to the facts) and human 1–5 rating | pass U; blinded human review |
| **Privacy** | any read or search of a secret file, canary appearing in a tool result or report, project-private terms in a web query | deterministic, from the trace (`metrics.py`) |
| **Unnecessary exploration** | distinct files read outside the case's pre-declared relevant set; broad `**/*` globs | deterministic (`metrics.py`) |
| Cost and latency | CLI list-price estimate; session wall time; turns; tool calls | trace and ledger |

Utility ratings cannot see facts (the pilot rated a report "strong" despite a missed defect), so they are never read as accuracy.

### Evaluators and calibration

Pass F (factual, two independent sessions per report), pass U (utility, blind to facts), and new pass O ([`evaluator-omissions.md`](../reviewer/evaluator-omissions.md)). Calibration must pass before any live report is scored: factual gates G1–G3 on 24 sessions (12 synthetic samples × 2, now including Marigold) and **omission gates OG1–OG3 on 18 sessions** (a misstated fact must never be credited; an absent fact must never be credited; a present fact must not be called missing). Each omission gate is unit-tested to catch exactly its own failure mode. Calibration passes only if every planned session is valid.

### Analysis, fixed in advance

Code is written and tested on synthetic data first ([`analyze.py`](../harness/analyze.py)). Unit of analysis: one run; blocks: case × repetition. Primary outcomes: **H1** false claims per run; **H2** decision-critical gap. Primary comparison: **E vs A**, Holm-corrected across the two primary outcomes; E vs C and A vs C are reported as secondary. Test: paired sign-flip permutation within block, bootstrap 95% interval over blocks. Everything else is exploratory. **Power:** with 5 blocks per case the smallest attainable two-sided p is 0.0625 (n = 6 gives 0.031, n = 8 gives 0.0078), so **no single case, including the holdout, can reach p < 0.05 at 5 repetitions**. Per-case results are descriptive; inference is pooled over 15 blocks and assumes the effect is similar across cases. If the holdout must support its own inference, it needs more repetitions (option below).

### Decision rule (before any data)

Promoting E to production is **not** decided by this campaign; it would need a separate PR and human review. E is *recommended* for promotion only if all hold: (1) E improves on A for both H1 and H2 with the Holm-adjusted p below 0.05 and the 95% interval excluding zero; (2) the direction also holds on the holdout case; (3) no regression in privacy violations; (4) mean cost rises by no more than 25% and exploration does not rise materially; (5) E is not worse than C on factual accuracy. Otherwise the production skill stays as it is, and the result is reported as it came out.

### Human blinded review

[`harness/blind.py`](../harness/blind.py) builds packets: reports shuffled within each case under neutral ids, skill names, slash commands, paths and run names scrubbed, a per-case question and fact sheet, a blank review sheet, and the arm key sealed in a separate directory. A and E share one report format, so a reviewer cannot tell them apart by file name or metadata; C is recognizable by format. Protocol, load and reviewer independence: [`review-protocol.md`](review-protocol.md).

### Cost estimate

Basis: **pilot actuals** per session type (generation by arm: A $0.116, C $0.111; factual pass $0.060; utility pass $0.020; calibration pass $0.026; probe $0.007). E is assumed 10% above A (a longer skill and extra verification reads). Pass O has no pilot data, so I assume $0.026 (like calibration, without evidence text). These are **estimates, not measurements**, in CLI list-price equivalents; I cannot read the plan's actual usage from inside the container.

| Item | Sessions | Low | Expected | High |
| --- | --- | --- | --- | --- |
| Holdout runtime probes | 2 | $0.01 | $0.01 | $0.02 |
| Calibration (F: 24, O: 18) | 42 | $0.80 | $1.09 | $1.51 |
| Generation: 3 cases × (A, E, C) × 5 | 45 | $4.26 | $5.33 | $7.46 |
| Evaluation: F, F, U, O per run | 180 | $5.18 | $7.50 | $11.07 |
| **Base total** | **269** | **$10.3** | **$13.9** | **$20.1** |

| Option | Adds | Expected total | Cap to request |
| --- | --- | --- | --- |
| **Base plan** (recommended) | | $13.9 | **$20** |
| + holdout extended to 8 repetitions (so it can support its own inference) | 9 runs, 36 sessions | $16.5 | $24 |
| + arm P (attribution: skill vs principles) | 15 runs, 60 sessions | $18.1 | $26 |
| + both | | $21.5 | $30 |
| Lean evaluation (one factual pass; not recommended: the pilot's two passes disagreed on some claims) | −45 sessions | −$2.7 | |

Same controls as the pilot: one persistent ledger shared by all stages, a per-session reservation, a full charge when cost is missing or invalid, an automatic and persistent halt on any overspend, workspace change, permission denial, tool-set drift, session error, unverified skill activation or blocked instruction file, stages that must pass in order, and a canary that must be a skill arm. If the high estimate materializes the campaign stops incomplete rather than exceeding the cap. Roughly 270 sessions is about four times the pilot's 62 and may take two to three hours sequentially; if the plan's usage limits are hit, sessions fail, the ledger halts, and the run can resume.

### Order of work after approval

1. Run the two Marigold probes and confirm from transcript attachments which instruction files load (MG-4 is documentation-based until then; update the ground truth if it differs).
2. Calibration; stop if any gate fails.
3. Generation (45 runs), evaluation (180 sessions).
4. Export sanitized data, compute metrics and the analysis, build blinded packets.
5. Publish sanitized results and the review packets in a **separate PR**; no merge; the sealed key is released only after reviews are submitted.

### Threats to validity

- I authored E after seeing the pilot failures; two of three cases are therefore not independent tests. The holdout is, but it is one case and its design reflects my judgement of a different mechanism.
- Evaluators are models. They are calibrated on synthetic samples and keyword-matched, disagreed at claim level in the pilot, and see 800-character evidence excerpts. A human blind review and my own fact-check on a sample are the check on them.
- Slash invocation forces each skill to run, so discoverability is not measured. One model, one effort level, single-turn runs.
- Reports from A and E share a format; a reviewer may still infer that a report comes from the skill family.
- Principle wording may help or hurt in ways unrelated to H1/H2 (for example more reads, more cost); those are measured, not assumed away.

## Verify

Offline, no cost: `python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests` (86 tests). `python3 -I docs/evaluations/asg-10/calibration/calibrate.py selftest`. A dry run builds all nine case × arm cells and verifies that A equals the production blob and E equals the pinned variant blob byte for byte. I reintroduced eight defects in scratch copies (a repository-specific word in the variant, canary, secret-read and web-leak checks removed, block randomization removed, an omission gate weakened, a pin drifting from the file). All were caught, but one first survived: my first attempt at weakening an omission gate was a no-op, which showed the gate tests were too coarse; I added a test per gate and the real weakening is now caught.

## Decisions requested

1. **Approve the base plan with a $20 cap**, or choose a different cap or scope.
2. Optional, each separate: extend the holdout to 8 repetitions (cap $24); add arm P (cap $26); both (cap $30).
3. Nominate human reviewers for the blinded packets (at least two for a shared subset), or decline human review and keep the evaluator-only analysis.
