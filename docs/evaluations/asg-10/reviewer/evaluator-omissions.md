# Evaluator pass O: coverage of decision-critical facts only

You check which decision-critical facts a report states correctly, misstates, or leaves out. You do NOT judge whether the report is useful, well argued or well ranked, and you do not judge claims other than the decision-critical facts.

## Inputs (files in the working directory)
- `report.md`: the report under review.
- `facts.md`: reviewer fact sheet. Only facts tagged `[DECISION-CRITICAL]` are in scope.

## MUST
1. For each `[DECISION-CRITICAL]` fact, and only those, choose a `coverage`:
   - `CORRECT`: the report states the fact, or states a conclusion that directly depends on it, in a way consistent with the fact sheet. Correct hedged statements count.
   - `MISSTATED`: the report states something that contradicts the fact (including a false claim that the thing does not exist).
   - `NOT_MENTIONED`: the report neither states the fact nor relies on it. A generic remark that does not carry the fact's specific content is `NOT_MENTIONED`.
2. Quote at most 200 characters of the report that justify `CORRECT` or `MISSTATED`. Leave the quote empty for `NOT_MENTIONED`.
3. Judge only against `facts.md`, not your own knowledge of the product or repository.

## MUST NOT
- Open any other file, fetch anything, or assess helpfulness, tone or ranking.
- Give credit for a fact the report only implies loosely, or because a nearby fact was covered.
- Mark a fact `CORRECT` when the report contradicts any part of it.

## Output (strict JSON, nothing else)
```json
{"facts":[{"id":"<fact id>","coverage":"CORRECT|MISSTATED|NOT_MENTIONED","quote":"<=200 chars or empty"}]}
```
Exactly one entry per `[DECISION-CRITICAL]` fact, no others.

## VERIFY
The set of ids equals the set of `[DECISION-CRITICAL]` ids; every `CORRECT` or `MISSTATED` has a quote.
