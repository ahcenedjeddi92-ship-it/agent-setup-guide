# Amendment 9 — calibration results: PASSED (calibration only)

Plan and conditions: [amendment-9.md](amendment-9.md). Raw records: [results/sessions.json](results/sessions.json), [results/evaluator-outputs.json](results/evaluator-outputs.json), [results/verdict.json](results/verdict.json).

## Outcome

| Item | Result |
| --- | --- |
| Sessions | 12 planned, 12 valid on the first attempt, 0 retries, 0 halts |
| Hard gates (ID, G1, G2, G3) | **all passed in all 12 sessions** |
| Locations scored | 88 claim verdicts (44 locations x 2 repetitions); every one matched the reviewed key by verdict and required fact IDs |
| Present-trace evidence labels (42 claims; diagnostic) | 0 disagreements |
| Cost | **$0.2705** usage-equivalent of the $2.00 cap (about $0.021–0.032 per session) |
| Billing | first-party OAuth login, no API-key or provider variable; no session reported an API-key source (the runner halts on one). The plan tier is not visible to the CLI, so "Claude Pro" is not independently confirmed. |
| Stopped after | the 12 calibration sessions. No generation, evaluation or comparison session ran; the stopped campaign and all frozen files are unchanged (`freeze.py verify`: intact `352de53d…`). |

## What this does and does not show

- **Shows:** under the frozen factual prompt plus the reviewed location addendum, the evaluator reproduced all 44 reviewed labels twice, including the shared-fact contrast pairs that broke attempt 3 (rule applicability vs. physical path; `test` vs. `test:unit`; `format.sh` vs. `fmt.sh`; root-only vs. workspace-wide absence) and both `NOT_COVERED` claims. No planted false claim was credited and no true claim was contradicted.
- **Does not show:** that the evaluator extracts claims correctly from natural reports. Atomic, location-tagged lines make extraction trivial; natural reports need a separately reviewed location-aware amendment and a blind extraction check (as the review and the README say). This is calibration of verdicts, not of extraction.
- **Not an independent confirmation of the labels:** the labels were reviewed once, by a second model reading the key. A pass means the evaluator agrees with that key, not that the key is infallible.
- Sample size is 12 sessions on one model at one effort level; a pass in two repetitions is not a reliability estimate.

## Soft observations (not gates, reported as found)

- **Extra fact IDs:** the scorer accepts a superset of the required IDs. In 27 of 88 claims the evaluator cited additional facts (most often a docs fact such as `DOC-agents_md_default`, `DOC-nested_on_demand` or `DOC-rules`, or a sibling fact such as `LL-3`, `MG-3`, `RT-AI-1`). All appear relevant on inspection; none changed a verdict. A stricter exact-ID rule would have failed these, which is why the criterion was not changed after the result.
- **Evidence labels:** all 42 claims in the three samples with a synthetic trace matched the key's `SHOWN`/`NOT_SHOWN` labels in both repetitions; this is still not a hard gate.
- **Claim text vs. location:** spot checks of the stored outputs show each paraphrase describes its own line; the scorer does not enforce this.
- **MG-4:** M02-04 and M02-08 passed as labelled. Per the [reconciliation](amendment-9.md#mg-4-reconciliation-no-probe-repeated) no probe was repeated; the raw MP1 transcripts remain unavailable.
- Sessions ran first-try: unlike attempt 3, no five-hour limit was hit.

## What happens next (nothing is authorized)

The 60 comparative generation runs, evaluation and omission calibration under the new scorer were **not started** and need a separate decision. Live use of the location scorer still needs the natural-report location amendment and blind extraction review described above, and the independent-review weaknesses (extra IDs, text/location binding, evidence gating) remain open.

## Verify

`python3 -I -m unittest discover -s . -p 'test_*.py'`; `python3 -I ../../harness/freeze.py verify --manifest ../freeze.json`; re-score the stored outputs with `python3 -I run_location_calibration.py rescore` against a copy of the ledger, or score each `results/evaluator-outputs.json` entry with `review_calibration.py score`.
