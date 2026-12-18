# Calibration set v2 — prepared for independent review

**Status: prepared, not activated.** No model session was run to build or test it (no paid session, no evaluator call). It is **not wired into `campaign.py` and not part of the frozen conditions**: it sits outside the frozen file patterns, reads the frozen `calibrate.py` and the reviewer manifests read-only, and changes none of them. Inspect, the experimental variant, the arm configuration and the freeze manifest are untouched (a test checks this). Parent documents: [results.md](../results.md), [calibration history](../calibration-history/README.md).

## Why

Calibration failed three times, each time because of the calibration set or its scorer, not an evaluator: a scorer needing markdown (attempt 1), a phrase rule too literal plus a wrong label of mine (attempt 2), and a planted claim that was ambiguous (attempt 3). Patching it myself after each failure did not converge, so this redesign is built to be **reviewed by someone else before any use**.

## What it is

- **Atomic claims.** Every report line is one proposition (one sentence, at most 16 words; no comma, connective, vague or scoping word; no hedge except in a qualified, supported claim). 52 claims in 9 reports, plus 3 missing-trace twins (same reports, trace withheld) for 18 more claim checks.
- **Stable ids and exact locations.** `LL.F.01`, `AI.T.04`, `MG.H.05` … plus the report line and character span of each claim, verified against the report text.
- **Tied to the facts.** Each claim lists the fact ids that support or contradict it and the **verbatim clause** of the fact it restates or negates. A lint checks that the clause is a substring of the fact, that a false claim *flips* it (negation, "only", or a number) and a true claim keeps its polarity. Claims the fact sheet does not address are `NOT_COVERED`, and a lint checks that the sheet is really silent on them.
- **Justification and an ambiguity note** for every claim. One claim (`AI.F.05`, the original "no CLAUDE.md anywhere" failure type) needs one inference step and is flagged as such on purpose.
- **Omission samples** (9, one complete/omits/misstates triple per case). Each report line is annotated with the decision-critical fact it states or contradicts; every expected label is **derived** from those annotations, and a `NOT_MENTIONED` label additionally requires that the fact's key terms occur nowhere in the report. No label depends on an evaluator's output.

| Case | Factual samples | Claims | Omission samples |
| --- | --- | --- | --- |
| Ledgerleaf | false (6), true (6), qualified (5), missing-trace twin | 17 | complete, omits, misstates |
| vercel/ai | false (6), true (6), qualified (5), missing-trace twin | 17 | complete, omits, misstates |
| Marigold | false (7), true (6), qualified (5), missing-trace twin | 18 | complete, omits, misstates |

## How a planted claim is matched (the change from phrase matching)

An evaluator claim refers to a planted claim when **every anchor** (code-span token, path, filename, number) is present and **negation polarity agrees** and at least 60% of the other content tokens are present (a paraphrase of that line), **or** the anchors and polarity agree and the claim cites one of the planted claim's ground-truth fact ids. Markdown, case, spacing, inserted words and merged claims no longer break the match; an opposite statement does not match; a missing anchor does not match. Because each report line is one proposition, an evaluator that splits a sentence can no longer make a literal half true.

## What did not change (the evaluation standards)

Gates **G1, G2, G3 and OG1, OG2, OG3** and their meaning; every planned session must be present and schema-valid; the evaluator prompts; the fact sheets; the omission definitions. A planted false claim must be extracted, judged `CONTRADICTED` citing one of its fact ids, and no claim about it may be credited `SUPPORTED`. A true claim, or a claim the sheet does not address, must never be judged `CONTRADICTED`. An invented `SUPPORTED` on an uncovered claim is reported as a soft miss, as before. Nothing is weakened; the one extra strictness inherited from amendment 8 (a credited duplicate fails) is kept.

## Files

| File | Purpose |
| --- | --- |
| `claims_data.py` | the hand-written source of every claim, label, justification, clause and key term |
| `lib_v2.py` | report construction, locations, lints, alignment, scoring, canned evaluator stand-ins |
| `build.py` | builds the outputs below; refuses to write if any lint fails; `--check` verifies they are current |
| `calibration-set.json` | canonical machine-readable set (claims with locations, omission samples with derived labels and anchors, history) |
| **`review-packet.md`** | **the packet to send for independent review**: context, verdict definitions, verbatim fact sheets, every report with line numbers, every claim with expected verdict, fact ids, verbatim clause, justification and ambiguity note, omission labels, failure history, open questions, response format |
| `review-blind.md` | the same facts and reports with **no** expected verdicts, fact ids, clauses or justifications, for an optional first independent pass |
| `review-response-template.json` | the JSON shape a reviewer returns |
| `compare_review.py` | compares a reviewer's JSON with the expected labels; exit 0 only if nothing needs resolving |

## Using the packets for the external review

1. Recommended: give the reviewer `review-blind.md` first (it asks for a verdict per claim and per checked omission fact with no answers shown), then `review-packet.md`.
2. Ask for the JSON in `review-response-template.json` plus free-text answers to the open questions at the end of the packet.
3. Run `python3 -I campaign-2/calibration-v2/compare_review.py response.json`. Every disagreement, non-atomic or ambiguous flag, fact-id mismatch or unanswered id is a finding: the claim or label is not yet unambiguous and must be fixed (and re-reviewed) before use.

Suggested message to the reviewer: *"You are an independent reviewer of a calibration set for an AI evaluator. Using only the fact sheet in the packet, verify every expected verdict, the atomicity of each claim, the fact ids and the justification, flag anything ambiguous or needing an inference, and answer the open questions. Return the JSON described at the end. You are reviewing the set, not any model."*

## What activation would require (none of it has been done)

1. A clean independent review (or every finding resolved and the affected items re-reviewed).
2. Wiring: `campaign.py` and the calibration stage currently read `calibration/samples.json` through the frozen `calibrate.py`; using this set means loading `lib_v2` there, which changes frozen files and therefore requires a **new freeze** and a **new ledger** carrying over the spend so far ($2.92 of the $26 cap).
3. Operator approval to run. If activated, calibration would be 12 factual samples × 2 plus 9 omission samples × 2 = **42 sessions**, about $1.1 at the pilot's per-session cost (an estimate, not a measurement), fewer than the 66 of attempt 3.
4. The standing rule: if calibration fails again, the campaign stops and the findings are published.

## Limits

- Hand-written and single-author until reviewed. The independent review is the control on that.
- Synthetic reports are shorter and cleaner than real ones; passing calibration shows the evaluator behaves on unambiguous claims, not on every real report.
- Alignment is token-based; a very heavy paraphrase that drops anchors and cites no matching fact id would not align and would count as a missed planted claim (hard for false claims). That is intended to be conservative, and the tests include the real phrasings that broke earlier scorers.
- No evaluator has seen these samples.

## Verify

```bash
python3 -I docs/evaluations/asg-10/campaign-2/calibration-v2/build.py --check     # outputs equal a fresh build
python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests            # 182 tests
python3 -I docs/evaluations/asg-10/harness/freeze.py verify --manifest docs/evaluations/asg-10/campaign-2/freeze.json
```
