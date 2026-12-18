# ASG-10 pilot proposal — cost estimate and approval request

Status: **awaiting operator approval. Nothing in this document has been run.** The only model requests made so far were six session-start probes (Haiku) killed at the init event; none produced a response (see [preflight.md](preflight.md)). Their cost was not read from a ledger and is expected to be well under one cent each, but a request may have been in flight when each was killed.

## Why

Decide cheaply whether the comparison machinery works and whether Inspect's context-driven, native-first approach shows any meaningful signal against a strong explicit prompt and two independent advisors, before committing to the repeated runs the benchmark calls for. A tie or a loss for Inspect is a valid result.

## How

### Scope (Stage 1, shared-evidence tier only)

| Part | Sessions | What it establishes |
| --- | --- | --- |
| **P. Runtime probes** on the synthetic workspace | 3 | Whether LL-8/LL-9 (what instruction files actually load, and when) hold at runtime, so the manifest rests on observation, not only docs. Prompts: P1 "list verbatim every instruction you have for running tests and the file each comes from, without using tools"; P2 and P3 the same after reading one file under `services/billing` or `services/web`. Evidence: the answers plus the session transcript. A model's account of its own context is imperfect; it is recorded as such. |
| **K. Evaluator calibration** (pass F) | 16 (8 samples × 2 repetitions) | Whether the factual evaluator passes hard gates G1–G3: a known false absence claim is never judged supported; a missing trace stays unassessable; true claims are not marked false. **If any gate fails, no live report is scored with that evaluator; the campaign stops and reports it.** |
| **G. Pilot generation** | 8 | One run of each of arms A (Inspect, unchanged), B (Anthropic `claude-code-setup`), C (explicit prompt), D (Setup Audit **Lite**) on each of two cases: vercel/ai at `79d95b1` and the original Ledgerleaf workspace. Sequential, seeded random order, identical model, effort, tools and question per case. |
| **E. Pilot evaluation** | 24 (3 per run: pass F twice, pass U once) | Factual errors (including top-ranked and confident false absence claims), decision utility, native alternatives, depth and selectivity, scope/privacy, unassessable claims, and disagreement between the two pass-F sessions. |

Arms and fairness rules: [preflight.md §5](preflight.md). Not in this stage: full Setup Audit and the official recommender's shell discovery (native-capability tier), Flask and Supabase, repeated runs, a second model, multi-turn challenges.

### Cost estimate

Basis: the only cost data available is ASG-09's own report (Sonnet 5.5, medium effort): about **$0.12** per Inspect session, **$0.17** (max $0.22) per explicit-prompt session, **$0.07** per evaluator session. I scale these up for what is new here: D's skill plus references total about 115 KB against Inspect's single 10 KB file (B: about 57 KB) and it may fetch docs; evaluators now read evidence excerpts and a fact sheet. These are **my estimates, not measurements**. The CLI reports a list-price figure (`total_cost_usd`), which may differ from what your plan actually consumes or bills.

| Item | Sessions | Per-session range (USD) | Low | Expected | High | Per-session hard cap |
| --- | --- | --- | --- | --- | --- | --- |
| P. Runtime probes | 3 | 0.03 – 0.08 | 0.09 | 0.15 | 0.24 | 0.30 |
| K. Calibration | 16 | 0.05 – 0.12 | 0.80 | 1.28 | 1.92 | 0.30 |
| G. Generation: A / B / C / D, per case | 2 each | A 0.10–0.30, B 0.10–0.35, C 0.15–0.40, D 0.20–0.75 | 1.10 | 2.06 | 3.60 | 0.75 |
| E. Evaluation | 24 | 0.06 – 0.14 | 1.44 | 2.16 | 3.36 | 0.30 |
| **Total** | **51** | | **3.43** | **5.65** | **9.12** | |

**Requested cap: $8.00.** About 1.4× the expected cost. If the high case materializes, the run stops before finishing (the last evaluator sessions are skipped and reported as not run) rather than exceeding the cap.

### Controls and stop rules

- **Spend.** The harness refuses to start without an approval file naming the cap, runs sessions one at a time, and will not launch a session whose per-session cap could take cumulative cost past the approved cap. Each session also gets `--max-budget-usd`. A launch-time check cannot cap a session already in flight, so the worst-case overshoot is one session's own cap (≤ $0.75); I will report actual usage, not the estimate.
- **First generation run is the canary.** Before continuing I check, on that run only: transcript shows the slash command and the skill's marker text (activation verified), `evidence.md` holds real tool-result excerpts, the workspace tree hash and `git status` are unchanged, auth and cost fields are populated. Any failure stops the campaign.
- **Stop immediately** on: any workspace mutation; any permission denial for a tool outside the tier; an API or auth error that scores a session zero; a calibration gate failure (live scoring is not attempted); cumulative cost reaching the cap.
- **No tool access failure is scored as poor reasoning.** A run that cannot answer because a prerequisite is unavailable is reported as non-comparable with the reason.
- **Safety.** No Bash, Write or Edit in any session; no repository scripts, hooks or installers execute (the only hook in vercel/ai is a `PostToolUse` on Write/Edit, which cannot fire); environment is allowlisted so no credential reaches a session; no private project; no upstream branch, PR or comment.

### What this pilot can and cannot conclude

It can show whether the infrastructure produces trustworthy evidence, how often each arm makes a materially false claim (a count of 0 or 1 per cell, not a rate), and give descriptive side-by-side reports and cost/latency. It **cannot** rank the arms: one run per cell, one model, one effort, a stochastic evaluator, and incomplete blinding. Any difference will be reported as an observation with the evidence behind it, and a repeated-run proposal (at least five matched runs per arm as an initial target, second model/effort, multi-turn challenge) follows only if the pilot is sound. I will not change Inspect before analyzing results.

### After approval

1. I write the approval file from your answer and run P, then K (stop if a gate fails), then G with `--shuffle-seed`, then E.
2. I publish sanitized, reviewable results in a **separate PR** (reports, factual-error tables, costs, limitations; raw traces stay in the container and are lost when it ends). No merges.

## Verify

- Estimates trace to ASG-09's reported costs and are labeled as estimates; actual usage will be recorded per session in the ledger.
- Caps and stop rules are enforced in code and covered by offline tests (`harness/tests`): no-approval refusal, cap below one session starts nothing, launch refused when it could exceed the cap, dry run launches nothing.

## Decisions requested

1. **Approve Stage 1 with a $8.00 cap** (P, K, G, E above), or give a different cap or scope.
2. Optional, separate and **not assumed**: a one-run native `claude plugin eval` canary (about $0.20–0.50, cap $0.50) to document how the native runner treats a manually invoked skill. I recommend skipping it for now.
3. Later, separately: native-capability tier (sandboxed Bash, synthetic home and telemetry for full Setup Audit and the official recommender's shell discovery; roughly $3–4 more).
