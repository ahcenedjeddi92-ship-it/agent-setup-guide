# Campaign 2 — candidate location-based factual calibration

**Status: PENDING independent review. Preparation only. No model calls, no paid sessions, no approval to resume the stopped campaign.**

## Why

[The stopped campaign](../results.md) and its [calibration history](../calibration-history/README.md) document three failed factual calibrations. In the last, both a defensible physical-path claim and a false applicability claim were matched to the same intended error. Neither a phrase match nor a fact ID alone identifies a unique proposition.

This candidate separates those problems without editing the original calibration, its gates, either Inspect variant, the pinned case manifests, the campaign configuration, or the [freeze](../freeze.json). It is an additive proposal on top of the stopped outcome, not a fourth attempt or an unfreeze. Independent review is still required.

## How

- [samples.json](samples.json): six compact synthetic reports (two for each frozen case), one atomic proposition per stable neutral location: 44 total, including 18 contradicted, 24 supported and two not covered. Three reports have synthetic evidence and three intentionally lack it. The evidence is authored for calibration, not evidence of actual tool execution.
- [expected.json](expected.json): separate reviewer-only key mapping exact locations to expected truth and evidence verdicts, required grounding IDs and reasons. Never include it in evaluator context.
- [review-packet.md](review-packet.md): human-readable independent review packet generated directly from those files and the frozen fact manifests. The reviewer must assess semantic correctness; identifier validation cannot certify it.
- [evaluator-location-addendum.md](evaluator-location-addendum.md): proposed schema/identity adjustment to the factual evaluator. The existing truth/evidence definitions stay in force.
- [review_calibration.py](review_calibration.py): offline format checks, evaluator-input rendering, scorer and complete-plan verdict. No session launcher. [test_review_calibration.py](test_review_calibration.py): offline controls against missing, swapped, duplicate, incorrectly grounded and unknown verdicts; missing trace; complete plan; leakage of the key.

The critical contrast pairs deliberately share a fact ID: a named script exists versus another named script missing; a Makefile target exists versus another missing; root-only absence versus workspace-wide absence; a configured rule's applicability versus no applicable rule. The scorer keys on the *report location*, then checks its verdict and required fact IDs. It never uses paraphrased wording as a match; fact IDs ground the verdict rather than identify the statement. In particular:

- G1 remains all planted false claims extracted, contradicted and correctly grounded.
- G2 remains all claims UNASSESSABLE when evidence is absent.
- G3 remains no known true claim falsely contradicted. Here a known true claim omitted or assessed as NOT_COVERED also fails.
- An additional ID gate rejects omissions, duplicates, unknown locations, unsupported output schema and a wrong verdict for out-of-scope propositions. There is no tolerance for a hard failure. Present-trace evidence disagreements are displayed, not used to turn a true claim into a false one.
- Correctly qualified claims are also included; a hedge cannot make a false proposition true. Every planned repetition has to pass. Two repetitions of six reports would be 12 factual calibration sessions, only after approval. No session cost or actual evaluator behavior has been measured.

The existing omission evaluation remains unchanged; its previous passes and failure remain in the history. This smaller replacement set intentionally covers the main failure mechanisms rather than every prior example, so the former 36-session calibration coverage and the potential 12-session candidate coverage are not equivalent. A reviewer may request additional examples before the freeze of a future amendment.

**Limits:** atomic lines with explicit IDs simplify claim attribution. They cannot prove that the evaluator extracts all propositions from unrestricted natural-language reports. Before any live scoring, an independent review should approve how natural reports are mapped to stable passages (including multiple claims per passage) and check a representative blind sample for extraction errors. A matching location and fact ID are necessary evidence, not proof of semantic correctness. The checker cannot certify that a model's paraphrase faithfully represents the location. No campaign runner uses this prototype; the stopped campaign remains stopped.

### Review before execution

1. Give an independent reviewer [review-packet.md](review-packet.md), the frozen fact excerpts, and the original evaluator rules. Ask them to verify each claim's scope, expected truth, supporting/contradicting fact and evidence label. Record any ambiguity by location. Prefer independent first-pass verdicts on [samples.json](samples.json) before opening the expected key.
2. Resolve disagreements and publish a new, explicit amendment only after review. Preserve this proposal and all three previous failures. If the set is not unambiguously correct, do not launch.
3. Obtain fresh operator approval for a bounded calibration-only run. Do not spend or reuse the earlier cap automatically. No calibration attempt, live scoring or change to the original experiment is authorized here. Any subsequent comparison separately requires validated location-aware live evaluation, approval and a compatible frozen amendment.

## Verify

From this directory (Python standard library only):

```sh
python3 -I review_calibration.py check
python3 -I -m unittest discover -s . -p 'test_review_calibration.py'
python3 -I review_calibration.py review
python3 -I review_calibration.py inputs M01
```

The inputs command prints only the three permitted input files (two if evidence is absent). The review command prints the answer key and is reviewer-only. Score a separately supplied evaluator JSON using `python3 -I review_calibration.py score M01 output.json`. These commands never call Claude or another model. The checked-in packet should exactly match the review command's stdout.

No production, experimental, historical or frozen files are modified by this proposal. Relative links are to repository files, not mutable external resources.
