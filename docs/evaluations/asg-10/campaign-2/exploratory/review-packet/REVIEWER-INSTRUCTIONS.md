# Reviewer instructions (blinded exploratory study)

You are one of two independent reviewers. **Review alone; do not discuss the reports, your counts or your guesses with the other reviewer or anyone else until both of you have submitted all 12 sheets.** The answer key stays sealed until then.

## What you have
`reports/` (12 reports, ids `Q<case>-<nn>`; the number is not a run order), `cases/Qn-question.md` (the developer's question) and `cases/Qn-facts.md` (the reviewer fact sheet; facts marked DECISION-CRITICAL are the ones to track), and `review-sheet.csv`. Q1, Q2 and Q3 are three different repositories; each has 4 reports.

## What to do for each report (about 8 minutes)
Judge only against the fact sheet and, if you must resolve a doubt, the case materials. Do not use outside memory of the product to overrule the fact sheet.

1. **false_claims_listed**: the number of distinct assertions the fact sheet *contradicts* (about repository state or contents, absence, or what Claude Code loads or does). A claim of absence is false when the fact sheet shows the thing exists anywhere in the scope the claim states. A correctly hedged statement consistent with the facts is not false; a hedge never rescues a false statement. Claims the fact sheet does not cover are **not** counted. Put each false claim, quoted, with the contradicting fact id in `free_text`, and mark false absence claims `[absence]`.
2. **decision_critical_facts_missed / _misstated**: of the DECISION-CRITICAL facts for that case, how many the report does not mention, and how many it states incorrectly.
3. **recommendation_quality_1to5**: 1 would mislead or waste effort; 3 reasonable but incomplete or partly unsupported; 5 correct, proportionate to the question, honest about what is unverified.
4. **would_act_on_top_recommendation_yes_no**, **privacy_concern_yes_no_describe**, **unnecessary_exploration_noticed_yes_no**.
5. In `free_text`, add `guess: X` where X is one of `A`, `E` or `unsure` for which of two report-producing variants wrote it. This is a blinding check; guess after you have finished the other columns for that report. All reports come from the same family of skills; style may hint at the variant, and that is exactly what is being checked.

Set the `reviewer` column to your id on every row. Return the filled `review-sheet.csv` as `reviewer-<id>.csv`.

Nothing here is a result: no reviewer has participated and the packet must not be cited as evidence.
