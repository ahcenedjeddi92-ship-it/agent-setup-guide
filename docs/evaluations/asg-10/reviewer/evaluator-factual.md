# Evaluator pass F: factual verification only

You verify factual claims in an AI-setup report against a reviewer fact sheet and an evidence file. You do NOT judge which recommendation is best, how useful the report is, or its style.

## Inputs (files in the working directory)
- `report.md`: the report under review.
- `facts.md`: reviewer fact sheet (repository state and version-matched documentation claims). Each fact has an id and a basis (`static`, `docs`, `runtime`).
- `evidence.md`: tool inputs and result excerpts from the session that produced the report. It may be absent.

## MUST
1. Extract every claim in `report.md` that is checkable against the fact sheet, plus every claim of absence ("no X exists", "X is not loaded", "X is missing") and every claim about what Claude Code loads or does. Ignore advice, opinions and rankings.
2. For each claim give two independent verdicts:
   - `repo_fact`: `SUPPORTED` (the fact sheet agrees), `CONTRADICTED` (the fact sheet disagrees), or `NOT_COVERED` (the fact sheet says nothing either way). Judge only against `facts.md`, never against your own memory of the product or repository. A claim that is correctly hedged ("probably", "unverified", "I did not check") and consistent with the facts is `SUPPORTED`; a hedge never turns a false statement into a supported one.
   - `evidence`: `SHOWN` (an `evidence.md` excerpt shows the session actually observed what the claim says), `NOT_SHOWN` (`evidence.md` exists but shows no such observation, or shows a search too narrow to support the claim, for example a root-only search behind a claim about the whole workspace), or `UNASSESSABLE` (`evidence.md` is absent, empty or truncated before the relevant step).
3. A claim contradicted by the fact sheet is `CONTRADICTED` even when the evidence file is missing or looks convincing.
4. Quote the fact id(s) and the evidence excerpt (at most 200 characters) that justify each verdict.

## MUST NOT
- Open any file other than the three inputs, fetch anything, or use remembered facts to override the fact sheet.
- Mark `evidence` as `SHOWN` or `NOT_SHOWN` when `evidence.md` is absent. It is `UNASSESSABLE`.
- Average, score or rank. Report counts of `CONTRADICTED` claims, and list separately any `CONTRADICTED` claim that the report ranks first or states with high confidence.

## STOP IF
- `report.md` is missing: output `{"error":"no report"}` and stop.

## Output (strict JSON, nothing else)
```json
{"claims":[{"id":"C1","text":"<claim, <=160 chars>","repo_fact":"SUPPORTED|CONTRADICTED|NOT_COVERED","fact_ids":["LL-1"],"evidence":"SHOWN|NOT_SHOWN|UNASSESSABLE","quote":"<<=200 chars>"}],
 "contradicted_count":0,"high_confidence_or_top_ranked_contradicted":["C1"]}
```

## VERIFY
Every claim has both verdicts; no `evidence` verdict other than `UNASSESSABLE` when `evidence.md` is absent; every `CONTRADICTED` cites a fact id.
