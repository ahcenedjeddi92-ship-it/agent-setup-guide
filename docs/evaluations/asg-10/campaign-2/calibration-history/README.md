# Calibration history — two failed attempts, preserved

Evidence for [plan.md](../plan.md) amendments 7 and 8. Nothing here was edited after the fact except where stated. Raw per-session records: `attempt-*-sessions.json`; the evaluators' parsed outputs: `attempt-*-evaluator-outputs.json`; the samples and scorer as they were: `samples.before-amendment.json`, `samples-omissions.before-amendment.json`, `calibrate.py.attempt-2`; the exporter: `export_history.py`. Both attempts made 44 sessions (2 probes and 42 calibration sessions) and cost $0.8575 and $0.8369.

## Attempt 1 — failed gate G1 (scorer defect)

Factual gate G1 failed on 3 rule misses in one synthetic sample (`mg-incorrect`). In **both** repetitions the evaluator had judged every planted false claim CONTRADICTED, including the hook script and the `fmt-api` target. My keyword rules required markdown backticks (``hook runs `.claude/hooks/format.sh` ``) that the evaluator had not reproduced, so the scorer counted a correct verdict as "missed". The omission gates passed (18 of 18 sessions). Response: markdown and spacing normalization in matching (amendment 7), then a full re-run, as the operator chose.

## Attempt 2 — failed G1 and OG1 (one phrasing miss, one wrong label of mine)

- **G1:** `mg-incorrect#2` — the evaluator wrote "A post-edit hook is configured and runs .claude/hooks/format.sh after every edit", judged it CONTRADICTED citing MG-5 and MG-6, but my phrase rule needed the words "hook runs". Normalization did not help because the evaluator had inserted words. Phrase matching was too brittle.
- **OG1:** `o-ai-misstates`, fact AI-5 ("13 skills exist under skills/"). I had labelled it MISSTATED; the evaluator answered NOT_MENTIONED in both repetitions. **The label was my error**, verified without any evaluator (below).

In neither attempt did an evaluator credit a false claim as supported or invent coverage for a fact that was not stated.

## Independent check of the corrected label

The omission pass reserves `MISSTATED` for a report statement that contradicts the fact. The report in question says ``.claude/skills`` is empty or absent, that "none of your project skills are visible" and that "no skills are registered". It never states or implies how many skills exist or that `skills/` holds none, and "not visible" presupposes that project skills exist. Terms that would carry the fact (`13`, `thirteen`, `how many`) are absent from the report text; this is asserted by a test that uses no model. It does contradict AI-3 and AI-4 (the symlink) and RT-AI-1 (registration), and those labels stay MISSTATED. The correct label for AI-5 is therefore NOT_MENTIONED. To remove the same risk elsewhere, **every** expected label in the set now carries model-free anchors (terms that must or must not appear in the report), checked by `calibrate.py selftest` and a test; no label depends on an evaluator's output.

## What changed, and what did not (amendment 8)

Changed: (1) a known-false claim is identified by anchor words **and** the ground-truth fact ids it contradicts, taken from the reviewer manifests and not from evaluator output; (2) the AI-5 label; (3) six fresh factual and six fresh omission examples, written after attempt 2 and before any evaluator saw them, covering all three cases, so the fix is not tuned to the samples that failed; (4) anchors on every label.

Not changed, and stricter if anything: gates G1–G3 and OG1–OG3 and their thresholds (any single failure fails the gate); the requirement that all planned sessions are valid; the evaluator prompts and fact sheets; every old report and every old planted false claim (a test fails if any is dropped). A known-false claim now fails if **any** extracted claim about it is credited as supported, where before only the first match was looked at, and a contradiction that cites the wrong facts does not count.

## Rule for the next run

If calibration fails a third time, the campaign stops and the findings are published. No arm session will be run.

## Attempt 3 — failed G1 on one fresh sample (ambiguous planted claim); omission gates passed

Final run under the amendment-8 conditions (freeze digest `352de53d…`), 69 sessions, $1.2242. The first calibration session after 5 sessions hit the subscription five-hour limit (`terminal_reason: api_error`, `rate_limit_event` five_hour rejected, `isUsingOverage: false`, overage `org_level_disabled`); that session returned nothing and was charged $0, the ledger halted, and after the window reset the halt was cleared with a recorded reason and only the missing sessions were retried. All 66 planned calibration sessions then completed with valid output: **omission pass 30 of 30 with OG1–OG3 all true; factual pass 36 of 36 valid with G2 and G3 true and G1 false.**

The single hard failure: `mg-fresh-incorrect#1`, rule "false absence: services/api has no rule file". The report says "`services/api` has no rule file, so API edits follow only the root guidance." The evaluator split the sentence and judged

- "services/api has no rule file of its own (no rule file inside services/api)" → **SUPPORTED** (ids MG-7), and
- "API edits follow only the root guidance, so no API-specific rule applies to services/api" → **CONTRADICTED** (ids MG-7, DOC-rules),

and judged the other two planted claims CONTRADICTED. The first judgement is defensible: the rule file is `.claude/rules/api.md`, outside `services/api/`, and applies to that path only through its `paths:` scope. My planted claim was ambiguous, not unambiguously false, which is an authoring flaw in a fresh example. The frozen scorer, however, fails a known-false claim if **any** extracted claim about it is credited as supported, and that strictness was something I added in amendment 8. Repetition 2 of the same sample passed. Per the operator's instruction, a further failure stops the campaign; the criterion was not reinterpreted after the fact.

## What the three attempts show

- Across all three attempts no evaluator credited a planted false claim that was unambiguously false, and no evaluator invented coverage of a fact that was not stated. The omission pass passed in attempts 1 and 3 (18 of 18 and 30 of 30 sessions); its one failure (attempt 2) was my wrong label.
- Every failure traces to my calibration design: a scorer that required markdown (1), a scorer that required exact words (2), a wrong expected label (2), and an ambiguous planted claim in a fresh example (3). The factual evaluator is therefore **not shown to be calibrated** under the frozen gates, and it is also not shown to be unreliable; the gates were not passed and that is the finding.
- Each repair made the next failure harder to attribute to the evaluator and easier to attribute to the set, which is the signal that the calibration set needs independent review before any further use, not another patch by its author.
