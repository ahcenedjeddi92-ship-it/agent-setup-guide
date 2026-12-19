# Compact extraction validation on existing pilot reports (amendment 10)

Status: **criteria declared before the comparison was run.** This file, `blind-sheet.md`, `extraction-labels.json` and the tooling were committed first; the comparison output is added in a later commit ([extraction-results.md](extraction-results.md)). No model session was launched: everything reuses the stored pilot data (`results/reports/*.md`, `results/data/evaluations.json`, pass F1 and F2 on 8 reports: aisdk A-D, ledgerleaf A-D).

## Question

Can natural reports be given stable passage locations such that (1) a pass-F evaluator can attach each claim to exactly one passage, and (2) claim-bearing passages are not systematically missed? The calibration (PR #32) showed verdict accuracy only on atomic lines; this checks the missing step with the data already paid for.

## Method

1. **Segmentation** (`natural_location.py`): deterministic passages, ids `P001...` by position (8 reports, 241 passages). Round-trip: removing the `[Pnnn] ` markers returns the original report byte for byte.
2. **Blind sample:** 8 passages per report (all 8 for the 8-passage `aisdk-D`), drawn with `random.Random("20261219:<run>")`: 64 passages, in `blind-sheet.md`. The sheet shows passage id, section and text only: no evaluator output, no key.
3. **Labels** (`extraction-labels.json`): the number of separate checkable assertions per passage (0 = advice, opinion, process remark, structure), by the rule of the frozen pass-F prompt ("claims checkable against the fact sheet, absence claims, claims about what Claude Code loads or does; ignore advice, opinions, rankings").
4. **Mapping of stored evaluator claims to passages:** each stored F1/F2 claim is assigned to the passage that contains the largest share of its content words (`natural_location.binding`); the mapping is *unique* when that share is >= 0.5 and exceeds the runner-up by >= 0.1. The pilot evaluators did not see passage ids, so this is a retrospective proxy for what a location-aware evaluator would do; it measures whether claims *can* be attached to one passage, not whether a model will copy the id correctly.

## Criteria (fixed now; any failure = not validated, and the weakest point is reported)

| ID | Criterion |
| --- | --- |
| C1 | Segmentation round-trips and is deterministic on all 8 reports |
| C2 | >= 90% of the stored F1/F2 claims map uniquely to one passage |
| C3 | Of the blind-labelled claim-bearing passages (label >= 1), F1 and F2 each cover >= 85% (some claim maps to the passage) |
| C4 | Claim-bearing passages covered by neither F1 nor F2: <= 5% |
| C5 | F1 vs F2 agreement on which passages carry claims (Jaccard over all 8 reports) >= 0.70 |

## Limitations declared in advance

- **Not independent.** I wrote the segmenter, the labels and the mapping. I had seen three claims of one stored output (aisdk-A F1) before labelling, and I know the evaluator's usual behaviour. `blind-sheet.md` is ready for a second, independent labeller; that review is **pending** and this result must not be read as independent confirmation.
- Sample of 64 passages, 32 claim-bearing; the percentages are coarse (one passage = 3 points).
- The pilot F outputs predate the location addendum; a live evaluator can behave differently. A live check is built into the run: a session whose output does not account for every passage is invalid and halts the stage (see [amendment-10.md](amendment-10.md)).
- The pilot reports are for ledgerleaf and aisdk only; Marigold reports and the new arm P have never been produced.
