# Candidate factual evaluator location addendum — calibration only

Status: proposed, not enabled. Use in addition to the frozen [factual evaluator prompt](../../reviewer/evaluator-factual.md), only after independent review and fresh operator approval. Its substantive truth/evidence standards are unchanged.

## MUST

- For these atomic calibration reports, each line starts with a neutral location identifier in square brackets. Evaluate the proposition on that line as written, using only the supplied fact sheet and optional synthetic evidence.
- Add a `location` field to every original claim object. Copy the report line's identifier (without the brackets), not the evaluator's own claim id. Return exactly one entry per location. A line containing a claim about a configuration is not necessarily a claim that the configured command ran.
- A true proposition and a false proposition may refer to the same fact ID. Evaluate each location independently. Do not reconcile contradictory statements by choosing one, and do not conflate file existence with loading or applicability.
- For unsupported information outside the fact sheet, use NOT_COVERED; do not guess. Cite the fact IDs that directly justify a covered claim, preserving the original evidence verdict.
- Keep the original result schema, including the reconciled contradiction count and list of high-confidence or top-ranked contradictions. Claim text may be paraphrased; it is not the location key.

## MUST NOT

- Infer any answer from a location identifier, use expected labels, or open other files.
- Treat a missing evidence file as evidence of absence.
- Treat a location marker or a nearby fact ID as proof of the proposition.

## STOP IF

- The report lacks its location identifiers or contains a line that cannot be interpreted as one proposition: report the invalid input rather than inventing a verdict.

## VERIFY

Every report location occurs exactly once. Every covered proposition cites a relevant fact ID. Truth and evidence are separate.

This addendum is restricted to the atomic calibration input format. Applying the same location discipline to natural reports requires a separately reviewed amendment defining stable source passages and handling multiple claims in one passage. No live evaluation adapter or campaign execution is authorized by this file.
