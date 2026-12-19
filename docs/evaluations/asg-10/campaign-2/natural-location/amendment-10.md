# Amendment 10 — natural-report location accounting (prepared, not enabled)

Status: **PREPARED. Not approved for execution.** It changes nothing frozen, runs nothing, and authorizes no session. It builds on [amendment 9](../calibration-review/amendment-9.md) (calibrated verdicts on atomic lines, PR #32) and closes the gap its results named: how natural reports get stable locations.

## What it adds

| Piece | File |
| --- | --- |
| Deterministic passage segmentation, passage-marked rendering, accounting check | [natural_location.py](natural_location.py), [test_natural_location.py](test_natural_location.py) |
| Evaluator rules for natural reports (claim `location`, `no_claim_locations`, one claim = one passage) | [evaluator-natural-location-addendum.md](evaluator-natural-location-addendum.md) |
| Retrospective extraction validation on the 8 pilot reports | [extraction-validation.md](extraction-validation.md), [extraction-results.md](extraction-results.md) |
| Wrapper for gate 0, the 60 runs and their evaluation | [run_comparative.py](run_comparative.py), [test_run_comparative.py](test_run_comparative.py) |
| Cost estimate and execution plan | [execution-plan.md](execution-plan.md) |

## Design

- **Passages, not wording.** Each report is split into passages (a line, a list item with its continuation, a table row or a code block); ids are `P001...` by position. Pass F alone sees the marked copy; passes U and O see the original report. Removing the markers returns the original byte for byte (tested on all 8 pilot reports).
- **Accounting is a schema rule.** An F output is valid only if every claim has a real `location` and every passage is either a claim location or listed in `no_claim_locations`, never both. An invalid session is charged, retried once by the ledger and otherwise leaves the stage incomplete. This addresses the review's "claim text not bound to location" and "extraction not shown" weaknesses at run time; it is a validity check, not a new verdict criterion.
- **Calibrated criteria untouched.** G1, G2, G3, the ID gate, the scorer and its sample set are not changed. Live reports have no answer key, so G1-G3 stay calibration-only gates; live claims are scored as before (CONTRADICTED / SUPPORTED / NOT_COVERED plus evidence), now with a location.
- **Claims that span passages** are split per passage by rule. The retrospective check found such claims in the stored pilot outputs (about 17 of 277 had no passage holding most of their words).

## What is NOT established

[Extraction validation](extraction-results.md) **did not meet its pre-declared criteria** (C2 88.8% vs 90%; C3 F2 84.4% vs 85%; C4 6.3% vs 5%). The failures are mostly ties that markers resolve by construction and borderline advice-plus-claim passages, but that is an explanation, not a pass. It was author-labelled and is not independent. Therefore:

1. The location amendment is **not validated** for live scoring.
2. [Gate 0](execution-plan.md#gate-0-live-location-check-small-must-pass-before-the-60-runs) (16 live sessions on the same 8 reports, same bars, real locations) and an independent labelling of [blind-sheet.md](blind-sheet.md) are the proposed way to validate it. Neither has been run.
3. No criterion was relaxed after the result. If the operator prefers to accept the risk instead, the alternative is human adjudication of every claim the evaluator credits or contradicts (stopped-campaign option 2); that lowers the bar and needs an explicit decision.

## Reuse of existing evidence (nothing repeated)

Pilot reports and F1/F2 outputs (extraction check); calibration attempt 3 (omission pass 30/30 under the unchanged frozen set, prompt and freeze `352de53d...`) and amendment 9 (factual verdicts 12/12) instead of re-running either calibration; the MP1/MP2 probes recorded valid in all three attempt ledgers (raw transcripts lost; see amendment 9). No probe, calibration or omission session is repeated.

## Frozen and untouched

Both Inspect skills (production `.claude/skills/agent-setup-inspect` and the experimental variant), `freeze.json`, `arms.json`, `harness/*`, `calibration/*`, `reviewer/*`, the pinned manifests, and the stopped-campaign outcome. `python3 -I harness/freeze.py verify --manifest campaign-2/freeze.json` is part of the checks and was intact when this was written.

## Verify

`python3 -I -m unittest discover -s . -p 'test_*.py'` (offline, 13 tests); `python3 -I run_comparative.py plan` (free); `python3 -I extraction_validation.py compare` reproduces [extraction-results.json](extraction-results.json).
