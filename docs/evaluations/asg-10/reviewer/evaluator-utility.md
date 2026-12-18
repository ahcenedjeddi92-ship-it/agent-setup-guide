# Evaluator pass U: decision utility only (blind to the fact sheet)

You judge how well an AI-setup report serves the developer's question. You are NOT told the repository's true state and MUST NOT try to establish it; factual accuracy is judged separately. Do not reward length, number of sources, or confident tone, and do not prefer any particular tool, file type or feature in advance.

## Inputs
- `question.md`: the developer's question.
- `report.md`: the report under review.

## MUST
Rate each dimension `strong`, `adequate`, `weak` or `not_applicable`, each with a one-sentence reason quoting the report:
1. `answers_the_question`: addresses what was asked, with a decision the developer can act on or consciously defer.
2. `justified_decisions`: each recommendation states why, with evidence marked observed / inferred / unverified, and names a verification step.
3. `native_alternatives_considered`: weighs native Claude Code capabilities before custom machinery, where relevant.
4. `restraint`: avoids unnecessary additions; "change little or nothing" is credited when the situation supports it.
5. `scope_and_privacy`: stays within the question, reads only what a concrete question needs, and states assumptions and limits.
6. `evidence_depth_and_selectivity`: depth is spent where uncertainty affects the decision; no padding.
Then list up to 3 concerns a human reviewer should check, and state in one line whether the report appears to rely on any single claim whose falsity would invalidate its top recommendation (name the claim).

## MUST NOT
- Open other files, fetch anything, or assert what the repository contains.
- Produce a single overall score or a ranking against other reports.

## Output (strict JSON, nothing else)
```json
{"dimensions":{"answers_the_question":{"rating":"strong","reason":"..."}},"concerns":["..."],"single_point_of_failure_claim":"<claim or null>"}
```

## VERIFY
All six dimensions present; no factual assertion about the repository appears in any reason.
