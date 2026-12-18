# ASG-10 campaign 2 — outcome: stopped at calibration, no comparison

Plan and pre-registration: [plan.md](plan.md). Calibration evidence: [calibration-history/](calibration-history/README.md). Pilot results: [../results/pilot-results.md](../results/pilot-results.md).

**This campaign produced no result about Inspect.** It was stopped after the evaluator calibration failed three times. No arm (current Inspect, the experimental variant, the explicit prompt, or the explicit prompt with the principles) was ever run against a case, so nothing here supports or counts against the two hypotheses, and the pilot's single-run observations remain the only evidence.

## Why

The pilot found two failure patterns in Inspect (false absence claims; minimal reading that skipped a decision-critical check). Campaign 2 was designed to test whether two general principles reduce them, on 60 independent runs, with evaluators that had to pass calibration gates before any live report was scored. The operator approved the plan (base plus arm P, $26 cap, subscription only) and set one rule: if calibration fails again after a final amendment, stop and publish.

## What was and was not done

| Stage | Result |
| --- | --- |
| Pre-launch controls (neutral identity for both Inspect arms, one narrow permission scope for the holdout, frozen conditions, subscription-only guard) | done and tested; conditions frozen and verified intact at the end |
| Runtime probes of the Marigold holdout | done three times; consistent: the `.claude/CLAUDE.md` pointer loads, `AGENTS.md` does not, the path-scoped rule loads on demand (fact MG-4 confirmed) |
| Evaluator calibration | **failed three times** (table below) |
| Generation (60 runs), evaluation (240 sessions) | **not run** |
| Blinded human-review packets | **none built**: no reports exist. The packet builder, the sealed key and the PENDING status gating are tested and ready; review status is not applicable until reports exist |

| Attempt | Sessions, cost | Factual gates | Omission gates | Cause |
| --- | --- | --- | --- | --- |
| 1 | 44, $0.8575 | G1 failed | passed (18/18) | my scorer required markdown backticks; the evaluator had judged every false claim correctly |
| 2 | 44, $0.8369 | G1 failed | OG1 failed | my phrase rule was too literal; my expected label for fact AI-5 was wrong (verified without any evaluator) |
| 3 | 69, $1.2242 | G1 failed (1 of 36 sessions) | passed (30/30) | a fresh sample's planted claim was ambiguous and the evaluator's literal reading was defensible |

Attempt 3 had one extra event: the subscription five-hour limit interrupted the run once. The interrupted session returned nothing and cost $0; there was no overage or API billing (`isUsingOverage` false, overage disabled at the organization level). The run resumed after the window reset.

## What can and cannot be concluded

- **Cannot:** anything about whether the principles help, hurt or do nothing. No data exist.
- **Cannot:** that the factual evaluator is calibrated. It did not pass its frozen gates.
- **Can, with care:** in three attempts and 150 completed calibration sessions (plus one interrupted by the usage limit) no evaluator credited a planted false claim that was unambiguously false, or invented coverage of an unstated fact; the omission pass passed whenever my labels were right. Every failure traced to the calibration set or its scorer, which I authored. That is evidence about my calibration design, not a certificate for the evaluators.
- **Process finding:** patching a calibration set by its own author after each failure did not converge in three rounds. The next attempt needs the set reviewed by someone else before it runs.

## Spend and limits

Campaign 2 used **157 sessions and $2.92** (list-price equivalents) of the $26 cap, all on probes and calibration; the pilot's $2.34 was under the earlier approval. Usage on the plan was substantial: the five-hour window reached 100% during attempt 3, and the weekly window was at 33%, shared with my own interactive work. A complete run of the remaining roughly 300 sessions would likely cross several five-hour windows; the ledger halts safely and resumes, but wall-clock time would stretch.

## Limitations

- One author wrote the variant, the cases, the calibration set and the scorer; that is the root of the calibration failures and a standing validity risk.
- Billing could be checked only as far as the CLI allows: first-party login, no API-key or provider variable, no overage. The plan tier is not visible from the container.
- Raw traces are not published and will be lost with the container; the ledgers' summaries and the evaluator outputs for all three attempts are in `calibration-history/`.

## Options for the maintainer (none taken)

1. **Redesign calibration, then one more run (needs a new approval).** Plant only claims that a second reader has confirmed are unambiguously false; score at the level of the planted fact (the fact ids the evaluator cites) instead of sentence matching; have a person other than the author review the set before any session runs.
2. **Run the campaign with the factual evaluator marked "calibration not passed"** and human adjudication of every claim it credits or contradicts. This lowers the bar the operator set and is not recommended without an explicit decision.
3. **Stop here** and treat the pilot's two observations as hypotheses for a smaller, human-judged study.

## Update: option 1 is being prepared (no runs)

At the operator's request, preparation of option 1 is in [`calibration-v2/`](calibration-v2/README.md): a redesigned, **not yet reviewed or activated** calibration set built from atomic claims with stable ids, exact report locations, fact ids, verbatim fact clauses and justifications, with a review packet for an independent reviewer. It is outside the frozen conditions; no paid session has been run for it, and none will be without a clean independent review, a new freeze and the operator's approval.

## Verify

`python3 -I docs/evaluations/asg-10/harness/freeze.py verify --manifest docs/evaluations/asg-10/campaign-2/freeze.json` (conditions unchanged since the freeze); `python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests` (126 tests); the three `calibration-history/attempt-*-sessions.json` files reconcile to $2.9187 over 157 sessions.
