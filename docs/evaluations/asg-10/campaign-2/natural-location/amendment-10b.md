# Amendment 10b — gate 0 round 2 (prepared; paid run NOT started)

Status: **prepared, awaiting a fresh approval.** Round 1 ([gate0-results.md](gate0-results.md)) did not pass: G0-4 was 6.25% against a 5% bar. The operator chose option 2: re-run under a revised addendum with the bars unchanged. Round 1 stays published; nothing is overwritten.

## What changes (and what does not)

- **Changes:** one bullet in the evaluator addendum ([v2](evaluator-natural-location-addendum-v2.md); v1 is unchanged): a passage that mixes advice, opinion or a hedge with a factual statement still yields a claim for the factual part, and `no_claim_locations` is for passages with no checkable assertion at all. The wording is generic; it does not quote the two passages that were missed in round 1 (a test checks this).
- **Does not change:** the bars G0-1 to G0-5, the frozen factual prompt, the calibrated scorer and gates, the labels already given, the frozen files, both Inspect skills, the pass/fail rule.

## Avoiding tuning to the passages already seen

The 64 passages of round 1 were used to find the weakness, so they cannot validate the fix alone. Round 2 is scored on a **held-out sample of 56 passages** drawn with a new seed (`20261219-heldout`) from passages not in the 64 (8 per report; `aisdk-D` has none left): [blind-sheet-heldout.md](blind-sheet-heldout.md).

- Primary labels: author, [extraction-labels-heldout.json](extraction-labels-heldout.json), committed **before** any round-2 session (29 of 56 claim-bearing).
- Second reader: requested from the operator (the same independent labeller, before seeing mine). Sensitivity only; not yet supplied.

## Pre-declared pass rule (fixed before the run)

Round 2 passes only if **all** hold, with primary labels:
1. G0-1 to G0-5, exactly as in round 1, on the **held-out** sample (G0-1, G0-2 and G0-5 do not depend on labels).
2. **Regression:** G0-3 and G0-4 also hold on the original 64 passages (so the fix may not trade coverage there).

A failure is final for this amendment: report it; no further re-tuning under this approval. Second-reader results are reported next to it and never replace it.

## Run

Same 16 sessions as round 1 (F1 and F2 on the 8 pilot reports, markers, no evidence file), new keys `gate0r2-*` in a new ledger, scope `gate0-round2`, cap **$2.00** (the runner refuses more); expected about $0.8 (round 1: $0.7565). Command: `python3 -I run_comparative.py gate0 --round 2 --work W --approval-file gate0-round2-approval.json`. Free dry facts: 15 offline tests pass, frozen conditions intact. The 60 comparative runs stay blocked whatever happens here until the operator decides.
