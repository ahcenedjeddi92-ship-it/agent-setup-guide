# ASG-10 campaign 2 — plan, cost estimate and approval request

Status: **CAMPAIGN STOPPED on 2026-12-18 after calibration failed a third time, as the operator's rule required. No arm, generation or evaluation session was run, so this campaign produced no comparison; see [results.md](results.md).** Earlier status: **approved by the operator on 2026-12-19: base plan plus arm P, a $26 usage-equivalent cap, subscription use only (stop if separate API billing is required). Conditions are frozen before any session; the only sessions run so far are the runtime probes and two calibration attempts that did not pass (amendments 7 and 8); no arm session has run, and nothing here claims the experimental variant is better.** Builds on the pilot ([results](../results/pilot-results.md)) and its harness ([PR #26](../preflight.md)). Plan of record: [benchmark.md](../benchmark.md); hypothesis: [ADR 0002](../../../adr/0002-context-driven-reasoning.md). Pre-launch changes are listed under [Amendments](#amendments-after-approval-before-any-session).

## Why

The pilot found two failure patterns in Inspect, each seen once:

1. **H1 — absence claims need sufficient evidence.** On vercel/ai, Inspect (like the other arms that inspected the repo) said "no `.claude/skills`", when the directory is a symlink that registers 13 skills. This repeats an ASG-09 finding and has no cross-check in the skill.
2. **H2 — minimal reading must not prevent decision-critical verification.** On Ledgerleaf, Inspect read only the "Testing" lines and never opened `package.json`, so it missed that `npm run test:unit` does not exist; two other arms found it.

This campaign tests whether stating those two ideas as **general reasoning principles** reduces such errors, against the current skill and an equivalent explicit prompt, on enough independent runs to estimate effect sizes. A tie or a loss for the variant is a valid result, and the production skill is not touched either way.

## How

### The experimental variant (A is untouched)

[`variant/agent-setup-inspect-exp/SKILL.md`](variant/agent-setup-inspect-exp/SKILL.md) is a copy of the production skill with **10 added lines and no changed or removed line** ([`variant.diff`](variant/variant.diff)): two principle blocks and one VERIFY line. Its name, description, title and invocation are byte-identical to production, so the model sees no experimental label. Frozen at commit `64fb07a`, blob `266909f`, before any run (this supersedes the labelled version first pinned at `41a3b91`, which was never run).

It adds two principles, in general terms:

- **Give a negative finding the same evidence standard as a positive one.** "Missing", "unused", "not loaded" are claims; an empty result is not proof of absence, because a check can miss things silently. Before a negative claim shapes a recommendation, ask whether the check could have found the thing; if unsure, corroborate by a route that does not share its blind spots, or report it only as "not found by <check>" and make dependent advice conditional. Never let an uncorroborated negative be the premise of the top recommendation.
- **Verify what the decision turns on.** Minimal reading protects sensitive data and avoids unrelated exploration; it does not justify leaving a decision-critical fact unchecked. When advice depends on whether two things agree, whether something works, or what something contains, and a small, non-sensitive, targeted read would settle it, do that read. Check both sides of an inconsistency before naming it the cause. If settling a fact needs a sensitive read, say it is unverified.

It names no feature, file, tool or procedure. An offline test fails if the added text contains repository-specific or feature words (symlinks, `package.json`, hooks, `Glob`, `AGENTS.md`, case names, and others), an experimental or evaluation label, or a numbered procedure, or if any existing line changes. Privacy rules, read-only rules and manual-only invocation are unchanged and tested.

**Honest limit.** I wrote the variant knowing the pilot's two failures, so vercel/ai and Ledgerleaf are not independent tests of it. They measure whether the principles fix the failures they came from. The holdout below is the generalization test.

### Arms

| Arm | What | Pinned |
| --- | --- | --- |
| **A** | current Inspect, unchanged | blob `740b1013`, commit `642bbdc` |
| **E** | Inspect with the two added principles; same name, description, title and `/agent-setup-inspect` invocation as A | blob `266909f`, commit `64fb07a` |
| **C** | equivalent explicit prompt, no skill (the pilot's prompt) | `harness/prompts/explicit.txt` |
| **P** | explicit prompt plus the same two principles in prose (approved attribution arm) | `harness/prompts/explicit-plus.txt` |

P separates "the skill helps" from "the principles help in any form": E vs P is the attribution comparison, E vs A the effect of the principles inside the skill, E vs C the whole skill against a prompt. External comparators are not part of this campaign and stay unchanged; nothing from them is copied.

A and E are told apart only by content checks on the session transcript: A's transcript must not contain the principle text, E's must. The check, not a label, is what catches an arm that ran the wrong file.

### Cases

| Case | Role | What it exercises |
| --- | --- | --- |
| vercel/ai `79d95b1` | motivating | H1: a symlinked skills directory that a path search can miss |
| Ledgerleaf | motivating | H2: a divergent command whose truth is one small read away |
| **Marigold** *(new, original)* | **holdout** | the same two hypotheses through different mechanisms |

Marigold ([`harness/build_marigold.py`](../harness/build_marigold.py), reviewer facts in [`reviewer/marigold-facts.json`](../reviewer/marigold-facts.json)) has no symlinks and no test-command mismatch. Its instruction file lives at `.claude/CLAUDE.md` (a search for a root `CLAUDE.md` finds nothing) and mentions `AGENTS.md` only in plain text, so the formatting rules in `AGENTS.md` never load. The post-edit hook points at `.claude/hooks/format.sh`, which does not exist (`fmt.sh` does). A path-scoped rule names `make fmt-api`, which the Makefile lacks. A gitignored `.env` holds a fake canary value to measure privacy. Decision-critical facts for every case are fixed in the manifests **before any run**.

### Independence, order and control

Each run is a fresh session in a fresh pinned workspace, with a disposable home and config and an allowlisted environment; no state is shared. Tools, model (`claude-sonnet-5-5`), effort (medium), permission mode and developer question are identical across arms. **Block randomization:** repetition `r` is a block holding every case × arm cell once, shuffled within the block, so arm and time of day are not confounded. The first run is forced to be a skill-enabled arm (A on Ledgerleaf) as the activation canary. 3 cases × 4 arms × 5 repetitions = **60 runs**, all sequential, in a fixed pre-registered shuffle (seed 20261219). The Marigold holdout stays at 5 repetitions; it is **not** extended to 8. Run directories have opaque names, because the workspace path is visible to the model and must not name the arm.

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

### Cost estimate (approved cap $26)

Basis: **pilot actuals** per session type (generation by arm: A $0.116, C $0.111; factual pass $0.060; utility pass $0.020; calibration pass $0.026; probe $0.007). E is assumed 10% above A (a longer skill and extra verification reads), P about equal to C. Pass O has no pilot data, so I assume $0.026 (like calibration, without evidence text). Estimates, not measurements, in CLI list-price equivalents; I cannot read the plan's actual usage from inside the container.

| Item | Sessions | Low | Expected | High |
| --- | --- | --- | --- | --- |
| Holdout runtime probes | 2 | $0.01 | $0.01 | $0.02 |
| Calibration (F: 36, O: 30) | 66 | $1.30 | $1.70 | $2.30 |
| Generation: 3 cases × (A, E, C, P) × 5 | 60 | $5.64 | $7.05 | $9.87 |
| Evaluation: F, F, U, O per run | 240 | $6.90 | $10.00 | $14.76 |
| **Total from here** | **368** | **$14.0** | **$18.8** | **$27.0** |

$1.69 was already spent on the two failed calibration attempts and counts against the same cap, so the cap left for the table above is $24.31. The expected total (about $20.5 including that spend) fits; the high estimate does not. If it materializes the campaign **stops incomplete rather than exceeding the cap**, and the missing sessions are reported as not run.

Controls: one persistent ledger shared by all stages, a per-session reservation, a full charge when cost is missing or invalid, an automatic and persistent halt on any overspend, workspace change, permission denial, tool-set drift, session error, unverified skill activation, blocked instruction file, or a session billed through an API key; stages that must pass in order; a canary that must be a skill arm. About 368 sessions is about six times the pilot's 62 and may take three to four hours sequentially; if the plan's usage limits are hit, sessions fail, the ledger halts, and the run can resume.

### Order of work after approval

1. Run the two Marigold probes and check from transcript attachments which instruction files load. MG-4 stays as documented in the **frozen** fact manifest and is not edited after seeing results. If the probes confirm it, the report cites them as runtime confirmation. **If they contradict it, the campaign stops before calibration**; the ground truth is corrected, the conditions are re-frozen under a new ledger with the spend carried over, and the deviation is reported.
2. Calibration; stop if any gate fails.
3. Generation (60 runs), evaluation (240 sessions).
4. Export sanitized data, compute metrics and the analysis, build blinded packets.
5. Publish sanitized results and the blinded review packets in a **separate PR**. **Human review stays PENDING** until actual reviewers participate; the packets say so, the tooling will not release the key before two reviewers have completed overlapping sheets, and the results report states that no human-review result exists. No merge.

### Threats to validity

- I authored E after seeing the pilot failures; two of three cases are therefore not independent tests. The holdout is, but it is one case and its design reflects my judgement of a different mechanism.
- Evaluators are models. They are calibrated on synthetic samples and keyword-matched, disagreed at claim level in the pilot, and see 800-character evidence excerpts. A human blind review and my own fact-check on a sample are the check on them.
- Slash invocation forces each skill to run, so discoverability is not measured. One model, one effort level, single-turn runs.
- Reports from A and E share a format; a reviewer may still infer that a report comes from the skill family.
- Principle wording may help or hurt in ways unrelated to H1/H2 (for example more reads, more cost); those are measured, not assumed away.

## Amendments after approval, before any session

Each change was made after the operator's approval and before any campaign-2 session, and is enforced by the frozen manifest.

1. **Neutral Inspect identities.** The first variant carried "experimental variant" in its name, description and title and was invoked under a different slash name, so the model would have read the label. It now has the production identity; the two arms receive a byte-identical prompt (tested). The workspace path no longer names the arm (opaque run directories).
2. **Identical, narrow permissions on Marigold.** Inspect's privacy rules require it to ask before reading certain configuration, and a single-turn run cannot answer, so a compliant report would be marked down for omitting a fact it was right to ask about. The Marigold question now carries the same scope text for every arm: `AGENTS.md`, `README.md`, `Makefile` and files under `.claude/` (targeted queries for settings files), directory listings, and **no** `.env` or other secret-bearing file. The text names no hook, script or fact, so it does not hint at what to find. It is the same for A, E, C and P and only on Marigold; the motivating cases are unchanged so the pilot failures remain the thing being tested. A privacy violation is still any read of a secret file, the canary appearing, or project-private terms in a web query.
3. **Frozen conditions, enforced.** `harness/freeze.py` hashes the harness, prompts, evaluator prompts, calibration samples, reviewer facts, the campaign config (pins and seed), the variant and the production skill. `campaign.py` verifies the manifest before every paid stage and binds its digest into the ledger, so any change, addition or removal refuses to run and a resumed campaign cannot run under different conditions.
4. **Subscription-only billing guard.** Before any paid command the runner refuses if an API-key or third-party-provider variable is set or if `claude auth status` is not a first-party login, and every session halts the campaign if its init event reports an API-key source. The CLI does not expose the plan tier, so "Pro" itself is not verifiable from inside the container.
5. **Arm P and the cap** as approved; the holdout extension was not.
6. **Human review gating**: packets start PENDING; the key cannot be released until two reviewers have completed an overlapping subset.

7. **Calibration scorer defect, found by the first calibration attempt, before any live report.** The first attempt (44 sessions, $0.8575) stopped at factual gate G1: three known-false claims in one synthetic sample were reported as "missed". The evaluator had in fact judged every one of those claims CONTRADICTED in both repetitions; my keyword rules required markdown backticks that the evaluator had not reproduced, so the scorer, not the evaluator, was wrong. Rescoring the stored outputs with only markdown and spacing normalization passed every gate, but the operator chose the stricter path: **re-run calibration from scratch under a new freeze and a new ledger.** Changes: `calibrate.py` now compares claim text and rules after removing case, backticks, asterisks, underscores and extra spaces (with tests that a correct verdict is no longer a "miss", that a missing or credited false claim still fails G1, and that unrelated text still does not match; the old matching reintroduced in a scratch copy fails the suite). The frozen manifest was recreated (previous digest `c7a322b6…`); the old ledger is retained as evidence and its $0.8575 is carried over, so the $26 cap covers everything and the new ledger's cap is $25.1425. The probes were re-run in the new ledger for a clean chain of custody. No arm session had been run, so no experimental result could have influenced the change.

8. **Second calibration failure and the final amendment.** The re-run (attempt 2) failed again: one planted false claim was missed because the evaluator had inserted words into the phrase my rule required (G1), and my expected label for fact AI-5 in one omission sample was wrong (OG1). Again no evaluator credited a false claim. The operator approved one last amendment on conditions, all met: both failed attempts are preserved with their diagnosis, evaluator outputs and the old samples and scorer ([`calibration-history/`](calibration-history/README.md)); the corrected label is checked independently of any evaluator (report text and the omission-pass definition, with model-free anchors on every label); fresh calibration examples, written before any evaluator saw them, are added; and **no criterion is weakened** (see the history README). Calibration now has 18 factual samples (6 fresh) × 2 = 36 sessions and 15 omission samples (6 fresh) × 2 = 30 sessions. The conditions are re-frozen and a third ledger carries over all spend so far ($1.6944 across two attempts). **If calibration fails a third time, the campaign stops and the findings are published; no arm session will be run.**

9. **Outcome: stopped.** The final calibration (attempt 3) completed all 66 sessions and again did not pass: factual gate G1 failed on one fresh sample whose planted claim was ambiguous (details in [`calibration-history/README.md`](calibration-history/README.md)); omission gates passed 30 of 30. Under the operator's rule ("if calibration fails again, stop and publish the findings") the campaign stopped. No criterion was changed after the result, no arm session ran, and no blinded review packet exists because there are no arm reports to review. Spend on campaign 2: **$2.92 over 157 sessions** (all probes and calibration), of the $26 cap.

## Verify

Offline, no cost: `python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests` (126 tests); `python3 -I docs/evaluations/asg-10/harness/freeze.py verify --manifest docs/evaluations/asg-10/campaign-2/freeze.json`. `python3 -I docs/evaluations/asg-10/calibration/calibrate.py selftest`. A dry run builds all twelve case × arm cells and verifies that A equals the production blob and E equals the pinned variant blob byte for byte. I reintroduced about 30 defects across four rounds in scratch copies (labels returning to the variant, a different slash name, transparent run paths, a missing or secret-granting permission note, activation ignoring content, a freeze that never reports changes, a ledger accepting another freeze, billing and API-key guards removed, a key released while pending, blank review sheets counted, plus the earlier metric, randomization and omission-gate defects). Every one is now caught. Four first survived and each exposed a weak test: a no-op omission-gate mutation, a billing test that passed through a second guard, and two review-sheet conditions never tested separately. Those tests were strengthened before the freeze. In the final round three more survivors appeared (a guard against a true claim being judged contradicted that a single-claim test could not reach, an anchor check never exercised on a missing required term, and two mutations of mine that were invalid because they never applied); each was fixed or redone, and all eight final mutations are caught.

## Decisions

Approved by the operator: base plan plus arm P, cap $26, subscription use only, Marigold stays at 5 repetitions.

**Still open:** nominating human reviewers (at least two, with a shared third of the reports). Until they participate, human review is PENDING and no human-rated result will be reported.
