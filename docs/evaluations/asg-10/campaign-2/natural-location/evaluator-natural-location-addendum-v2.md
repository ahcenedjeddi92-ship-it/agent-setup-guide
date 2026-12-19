# Candidate factual evaluator location addendum — natural reports (v2)

Status: v2, proposed with [amendment-10b.md](amendment-10b.md); not enabled. v1 is [evaluator-natural-location-addendum.md](evaluator-natural-location-addendum.md), unchanged, used in gate 0 round 1 (not passed). Use **in addition to** the frozen [factual evaluator prompt](../../reviewer/evaluator-factual.md), and only for pass F. Truth and evidence standards are unchanged. This is the natural-report counterpart of the calibrated [atomic addendum](../calibration-review/evaluator-location-addendum.md).

## MUST

- `report.md` is divided into passages. The first line of each passage starts with a marker such as `[P012]`. Headings, blank lines and table separator rows carry no marker. A passage is one line, one list item with its indented continuation lines, one table row, or one fenced code block.
- Add a `location` field to every claim: the marker (without brackets) of the passage that **states** the claim. One claim has exactly one location. Several claims may share a location. If a sentence combines statements from several passages, give one claim per passage, each at the passage where that statement is made. Claim text may be paraphrased; it is not the location key.
- Add one top-level field, `no_claim_locations`: the markers of every passage that contains **no** claim to extract (advice, opinions, rankings, questions, process remarks, structure). A marker never appears both as a claim location and in `no_claim_locations`, and every marker in the report appears in one of the two places.
- **A passage that mixes advice, opinion or a hedge with a statement of fact still yields a claim for the factual part.** Hedged statements ("may not", "probably", "I believe"), the factual premise a recommendation rests on (what already exists, what a tool does, what is or is not installed), and counts, versions or file contents mentioned in passing are all claims. List a passage in `no_claim_locations` only when it contains no assertion about repository state, absence, or what Claude Code loads or does. Extract the factual part even when the sentence's purpose is advice; never extract the advice itself.
- Judge each claim against `facts.md` and `evidence.md` exactly as the frozen prompt says. The same fact may support one claim and contradict another; evaluate each claim on its own wording. Do not conflate a file's existence with its being loaded or applicable.
- Keep the original schema, `contradicted_count` and the list of high-confidence or top-ranked contradictions.

## MUST NOT

- Infer any answer from a marker, its number or its position, or renumber or add markers.
- Put a claim at a passage that does not state it, or merge claims from different passages into one.
- Treat a missing evidence file as evidence of absence.

## STOP IF

- `report.md` has no markers: output `{"error":"no passage markers"}` and stop.

## VERIFY

Every marker is accounted for exactly once (a claim location or `no_claim_locations`). No marker is unknown. Every claim has a location. Truth and evidence are separate verdicts.

Pass U (utility) and pass O (omissions) are **not** given markers: they read the original report, as frozen.
