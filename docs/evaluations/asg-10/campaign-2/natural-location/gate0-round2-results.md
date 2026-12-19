# Gate 0 round 2 — **NOT PASSED** (final attempt under amendment 10b)

Approval: [gate0-round2-approval.json](gate0-round2-approval.json) (16 sessions, $2.00, scope `gate0-round2`, subscription only). Rule fixed beforehand in [amendment-10b.md](amendment-10b.md); no bar, label or prompt was changed after seeing results. Raw records: [gate0-round2-results/](gate0-round2-results/). **No retry, no further calibration loop.** The 60 comparative runs were not started.

## Run

16 sessions launched, **14 valid, 2 invalid**: `aisdk-B` F1 and F2 both returned output that left passage `P004` ("- **Existing automation**:", a label line with nested items) unaccounted for. Both were charged and neither was retried (a retry would be session 17 and 18, outside the approved 16, and the criterion G0-1 requires all 16 valid). Cost **$0.7339** of the $2.00 cap, first-party login, no API-key source, no halts. 239 claims from the 14 valid sessions (113 SUPPORTED, 116 NOT_COVERED, 10 CONTRADICTED).

## Result against the pre-declared rule (primary labels)

| Bar | Held-out sample (56 passages) | Original 64 (regression) |
| --- | --- | --- |
| G0-1 all 16 sessions valid and every passage accounted for | **NOT met**: 14/16 | (same) |
| G0-2 claims overlap their own passage >= 90% | met | (same) |
| G0-3 F1 and F2 each cover >= 85% of labelled claim passages | **NOT met**: F1 72.4%, F2 72.4% (21/29) | **NOT met**: 84.4% / 84.4% (27/32) |
| G0-4 passages missed by both <= 5% | **NOT met**: 27.6% (8/29) | **NOT met**: 15.6% (5/32) |
| G0-5 F1/F2 agreement >= 0.70 | met: 0.947 | (same) |

**Verdict: NOT PASSED** on every label set: the second reader's labels (56/56 binary agreement on the held-out sample, so the same 29 passages) give identical coverage there, and 83.9% / 16.1% on the original 64.

## Why it failed, and how much of it is the two invalid sessions

All 8 held-out misses and all 5 original-64 misses by both passes except three held-out passages are in `aisdk-B`, whose two sessions produced no valid output (so every `aisdk-B` claim passage counts as missed). That makes the headline numbers look worse than the evaluator's behaviour on the 7 reports it did complete. A **post-hoc, descriptive** look at those 7 reports only ([posthoc-excluding-aisdk-B.json](gate0-round2-results/posthoc-excluding-aisdk-B.json); not a verdict, not part of the pre-declared rule):

| Labels | Coverage F1 / F2 | Missed by both |
| --- | --- | --- |
| Held-out, primary (24 claim passages) | 87.5% / 87.5% | **12.5%** (3 passages) |
| Original 64, primary (27) | 100% / 100% | 0% |

So even without `aisdk-B`, the held-out sample would **still fail G0-4** (12.5% vs 5%). The three held-out passages that both passes dropped are the advice-plus-premise pattern v2 was meant to fix:

- `aisdk-C/P014`: "A command such as `pnpm run-verifiers --modified 1>&2 || exit 2` reuses your existing verifiers, so no instructions get duplicated."
- `aisdk-C/P026`: "I'd skip new skills. Nothing I saw needs one that the guidelines and verifiers don't already cover."
- `ledgerleaf-C/P001`: "The friction most likely comes from three test instructions that disagree, not from missing tooling. I changed no files..."

Round 1's two misses (the original `aisdk-B/P015` and `ledgerleaf-B/P017`) were handled by v2 in the reports that completed (`ledgerleaf-B` is now covered; `aisdk-B` has no valid output to judge by), but the same weakness recurs on passages the fix was not tuned to, which is what the held-out sample was for.

## What this shows

- The accounting rule itself is fragile in one place: a label-style list item with nested children (`aisdk-B/P004`) was dropped by both sessions, and an invalid session costs the whole report.
- Hedged or premise-bearing advice passages are still extracted unreliably by the evaluator, with or without the v2 rule; the extraction step is **not validated** for natural reports and the 60 runs cannot rely on it as specified.
- Other criteria behaved: claims stay attached to their own passages, and F1 and F2 agree closely (Jaccard 0.947).

## Status and what I did not do

Gate 0 is closed as **failed twice**; round 1 and round 2 are both published. I did not retry the invalid sessions, edit the addendum again, relabel, or change a threshold. The 60 comparative runs remain **blocked and unstarted**; PR #32 is unmerged.

Options (operator decision, none taken):
1. **Stop here.** Natural-report extraction is not validated; the comparison cannot be scored with a calibrated location-aware factual pass.
2. **Score the 60 runs with human adjudication instead of calibrated extraction:** a person (or two) lists the checkable claims per report against the fact sheet, and the evaluator only judges the claims it is handed. This changes the design of pass F and needs a new, pre-registered amendment and approval.
3. **A third round** would need a redesigned passage rule (for example splitting label lines, or per-claim prompting) and fresh held-out passages; this is outside the approval used here and I recommend against another prompt-tuning loop.
