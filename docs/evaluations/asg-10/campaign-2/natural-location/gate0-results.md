# Gate 0 results — **NOT PASSED** (G0-4 failed on the primary labels; one passage over the bar)

Approval: [gate0-approval.json](gate0-approval.json) (16 sessions, $2.00 cap, subscription only). Plan and bars: [execution-plan.md](execution-plan.md), fixed before the run and **not changed**. Raw records: [gate0-results/](gate0-results/). The 60 comparative runs were **not started**.

## Run

16 pass-F sessions (F1 and F2 on the 8 existing pilot reports) with passage markers, the frozen factual prompt plus the natural-report addendum, and no evidence file. All 16 were valid on the first attempt, no halts, **$0.7565** of the $2.00 cap (estimate was $0.6; $0.4-1.1). First-party OAuth login, no API-key source. 257 claims; verdicts 117 SUPPORTED, 126 NOT_COVERED, 14 CONTRADICTED; every evidence verdict `UNASSESSABLE`, as required without evidence.md.

## Result against the pre-declared bars

| Bar | Primary labels (author) | Second reader (sensitivity) |
| --- | --- | --- |
| G0-1 all 16 valid, every passage accounted for | **met** (16/16) | same |
| G0-2 >= 90% of claims share >= 50% of their words with their own passage | **met**: 95.7% of 257 | same |
| G0-3 F1 and F2 each cover >= 85% of labelled claim passages | **met**: F1 29/32 = 90.6%, F2 30/32 = 93.8% | would be met: 93.5% / 96.8% (31 passages) |
| G0-4 passages missed by both <= 5% | **NOT met**: 2/32 = 6.25% | would be met: 1/31 = 3.2% |
| G0-5 F1/F2 agreement (Jaccard) >= 0.70 | **met**: 0.924 | same (labels do not enter) |

**Gate 0 verdict: NOT PASSED.** The primary reference is the author labelling and it governs. The sensitivity analysis uses the independent second reader's labels (61/64 binary agreement with the primary) and is reported, not substituted; no threshold was changed.

## The two passages that decide it

Both evaluators, in both passes, accounted for these passages as `no_claim_locations` (valid, but the labelled claim was not extracted):

- `aisdk-B/P015`: "Only one skill is worth adding. The rest of what a skill could cover is already in `AGENTS.md`." Both labellers counted 1 claim; both live passes judged it opinion/advice. A genuine, consistent miss.
- `ledgerleaf-B/P017`: "...A bare `pytest` may not be on PATH where `python3 -m pytest` works." Primary label 1; the second reader labelled it 0 (a hedged advice remark). This is the one passage on which the pass/fail turns: with it labelled 0, G0-4 would be 1/31 = 3.2%. It is not relabelled here.

F1 additionally did not cover `aisdk-D/P002` ("No applied-change log; no check-ins due"; labelled 1 by both), which F2 did cover.

## Binary disagreements between labellers (3 of 64)

`aisdk-C/P019` (primary 0, second 1), `ledgerleaf-B/P017` (1, 0), `ledgerleaf-C/P020` (1, 0). The count differences are larger (15 passages differ in claim count, mostly the second reader counting more separate assertions in dense passages, for example `aisdk-B/P001` 1 vs 5 and `aisdk-B/P008` 1 vs 5); binary coverage does not depend on the count.

## Earlier retrospective check under the second reader's labels

Re-running the pre-declared extraction criteria on the stored pilot outputs with the second reader's labels ([extraction-results-second-reader.json](extraction-results-second-reader.json)) gives the same outcome as with the primary labels: C2 88.8% (unchanged; labels do not enter), C3 F1 27/31 = 87.1% and F2 26/31 = 83.9% (still failing), C4 2/31 = 6.5% (still failing). So the retrospective failure is not an artifact of one labeller; the live gate reverses the picture only mildly (location markers lifted coverage to 90.6% and 93.8%).

## What this does and does not show

- **Shows:** with markers a live evaluator accounts for every passage (16/16 valid), claims stay attached to their own passages (95.7%), and F1/F2 agree strongly (0.92). The tie and spanning-claim problems of the retrospective check did not recur.
- **Does not show:** extraction of every claim. The residual miss pattern is the same as before: advice-plus-claim passages. Two of 32 labelled passages (6.25%) were dropped by both passes. The bar was 5%.
- Evidence was absent, so evidence labels were not exercised; sample is 8 reports, two repetitions, one model and effort level.

## Decision for the operator (nothing proceeds without it)

The 60 comparative runs remain **unstarted**. Options, none taken:

1. **Stop and treat extraction as not validated.** The bar is a bar.
2. **Re-run gate 0 under a new, pre-declared amendment** whose addendum states explicitly that a hedged or advisory passage containing a checkable assertion must still yield that claim. This changes the evaluator wording, not the bars; it would need a fresh approval (about $0.8) and the independent labels fixed first, so the bar is not tuned to the passages seen.
3. **Proceed with a lowered bar or human adjudication** of every claim the evaluator credits or contradicts, plus of all `no_claim_locations` passages that contain a verifiable assertion. That relaxes the pre-declared standard and needs an explicit decision; it is not recommended without option 2 first.
