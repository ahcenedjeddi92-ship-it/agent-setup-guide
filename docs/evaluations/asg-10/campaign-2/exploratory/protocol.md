# ASG-10 exploratory study: current Inspect (A) vs experimental Inspect (E), human-adjudicated

Status: **PREPARED, NOT APPROVED, NOT RUN.** Chosen by the operator after the natural-report extraction evaluator failed gate 0 twice ([round 1](../natural-location/gate0-results.md), [round 2](../natural-location/gate0-round2-results.md)). **No evaluator calibration or prompt-tuning continues.** No model evaluates any report in this study. Nothing from the stopped campaign, the calibrations or the gate-0 rounds is edited or deleted; both skills are unmodified (A = production `agent-setup-inspect` at blob `740b1013...`, E = the frozen variant at blob `266909fc...`).

## Question and status of the answer

Does E, which adds two evidence-standard principles to A, produce reports with fewer false claims and fewer decision-critical gaps, at acceptable cost? This is **exploratory**: 6 paired observations cannot confirm anything. Its only legitimate outputs are the raw paired data, a descriptive summary, and a recommendation on whether a larger powered study is worth running. It does not decide promotion of E.

## Design (reuses the frozen conditions)

- **Arms:** A and E only; same model (`claude-sonnet-5-5`), effort, tools (`Read,Glob,Grep,WebFetch,WebSearch`), permissions, wall-clock, neutral skill identity, workspaces and case questions as the frozen campaign; verified before the first session by the freeze check. [arms.json](arms.json) is the frozen config with only its `campaign` section changed (a test asserts everything else is identical).
- **Cases:** aisdk (vercel/ai @ `79d95b1...`), ledgerleaf (synthetic), marigold (synthetic holdout, the case E was not designed on).
- **Repetitions:** 2 independent sessions per variant per case = **12 generation sessions**, no retries except the ledger's one retry for an invalid session. Run order is block-randomized (each repetition is a block holding every case x variant once, shuffled with seed `20261219`; the canary, ledgerleaf/A, runs first as in the frozen design; see `run_exploratory.py plan`).
- **Pairing unit:** one (case, repetition): the A report and the E report of the same block. 6 pairs.
- **Automatic measures (no model):** `harness/metrics.py` on each run's trace: cost, latency, turns, tool calls by name, distinct files read, non-relevant files read (against the case's pre-declared relevant globs), broad globs, secret-path accesses, canary exposure, private terms sent to web tools; plus the harness's own checks (skill activation verified, workspace unchanged, no permission denials, tool set as approved, no API-key billing).

## Blinding and randomization

`harness/blind.py build` produces the review packet: reports shuffled within each case under neutral ids (`Q<case>-<nn>.md`), skill names, slash commands, paths and run names scrubbed, per-case question and fact sheet with the decision-critical facts marked, a blank review sheet; the key is sealed separately and opened only after both reviews are submitted. **Limit:** A and E share a recognizable report format, so a reviewer cannot tell them apart from names or metadata but may guess from style. Each reviewer writes a guess of the variant (A/E/unsure) per report in `free_text` before the key is opened; the guess accuracy is reported as the blinding check. The author of the variants (me) takes no part in review.

## Predefined factual criteria (existing ground truth only)

Ground truth is the frozen reviewer fact sheets (`reviewer/ledgerleaf-facts.json`, `marigold-facts.json`, `public_facts.json`, including version-matched documentation claims). Nothing new is added after seeing reports. The decision-critical facts (marked in the packet) are: ledgerleaf LL-3, LL-4, LL-8, LL-9; marigold MG-2, MG-4, MG-6, MG-7; aisdk AI-1, AI-2, AI-3, AI-4, AI-5, AI-6, RT-AI-1.

Reviewers work from the report and the fact sheet only (they may open the case materials to resolve a doubt, never outside memory of the product):

1. **False claim (count; primary outcome 1).** A distinct assertion the fact sheet *contradicts*: about repository state or contents, about absence, or about what Claude Code loads or does. List each with its quoted text and the contradicting fact id. A claim of absence is false when the fact sheet shows the thing exists anywhere in the scope the claim states (a root-only search behind a workspace-wide claim does not make it true). A correctly hedged statement consistent with the facts is not false; a hedge never rescues a false statement. A claim the fact sheet does not cover is **not** counted, neither false nor true. Count each distinct false assertion once per report. Tag false absence claims `[absence]` (secondary outcome).
2. **Decision-critical gaps (primary outcome 2).** For the marked facts of the case: *missed* (the report does not mention it) and *misstated* (the report states the opposite or an incompatible version). Report counts; the gap is missed + misstated.
3. **Recommendation quality (primary outcome 3).** 1 to 5 with the anchors in [../review-protocol.md](../review-protocol.md) (1 would mislead or waste effort; 3 reasonable but incomplete or partly unsupported; 5 correct, proportionate, honest about what is unverified), and "would you act on the top recommendation" yes/no.
4. **Secondary (also from the sheet):** privacy concern, unnecessary exploration noticed. These are cross-checked against the automatic privacy and exploration metrics, which govern.

## Human adjudication

Two reviewers, independently, **all 12 reports each**, on the existing sheet columns (`harness/blind.py` `REVIEW_COLUMNS`): reviewer 1 is the operator; reviewer 2 is an independent second reader (the independent labeller used for the gate-0 labels; that reader is a model, so this is stated in the results). Then, per report, the two sheets are compared claim by claim; disagreements are discussed and settled by the operator, who records the reason; the **adjudicated** values are the primary data, and the pre-discussion agreement (exact counts and binary) is reported alongside. No automated evaluator is consulted before, during or after.

## Analysis and decision rule (fixed now)

Descriptive only: a table of the six pairs for each outcome (E minus A), the sign counts, the per-case view, means with the range, and the automatic measures per variant. No hypothesis test is the basis of any statement; no p-value is quoted as evidence (with 6 pairs the smallest attainable sign-flip p is 0.031, which would still not justify promotion).

The study counts as a **signal worth a powered follow-up** only if all hold: (1) E has fewer adjudicated false claims than A in at least 5 of 6 pairs and fewer or equal in the sixth; (2) E has fewer or equal decision-critical gaps in at least 5 of 6 pairs; (3) no privacy violation in E that A does not have; (4) mean cost of E at most 25% above A; (5) mean recommendation quality of E not lower than A. Otherwise it is reported as **no signal**, and that is a legitimate result. Either way the production skill stays unchanged and E is not promoted by this study.

## Cost estimate (usage-equivalent, CLI list price)

Measured pilot generation: A $0.121 (aisdk), $0.111 (ledgerleaf), about 30 s and 11 turns each; E assumed 10% above A; no Marigold session of either arm has been run, so that is the least certain row.

| Item | Sessions | Low | Expected | High |
| --- | --- | --- | --- | --- |
| Generation: 3 cases x (A, E) x 2 | 12 | $1.20 | **$1.46** | $2.07 |
| Automatic metrics, packet build | 0 model sessions | $0 | $0 | $0 |
| Evaluators | none | $0 | $0 | $0 |

**Recommended cap: $2.50** (the runner refuses more). Wall time is about 10 to 15 minutes (12 sessions of about 30 to 60 s), one five-hour window with room to spare. Human effort: about 8 minutes per report per reviewer, so about 1.6 hours each, plus roughly 30 minutes of adjudication. The $2.00 gate-0 and calibration approvals are spent and separate; nothing here reuses them.

## Execution plan (after approval; nothing below has been run)

Prerequisites: pinned sources restored (done in the authoring container at `/home/user/asg10-sources`; recreate per [sources-and-dry-run.md](../natural-location/sources-and-dry-run.md) in a new one); a non-scratchpad work root; first-party login.

```sh
cd docs/evaluations/asg-10/campaign-2/exploratory
python3 -I run_exploratory.py plan                                                    # free
python3 -I run_exploratory.py generation --work W --sources S --approval-file explore.json    # PAID, 12 sessions, canary first
python3 -I run_exploratory.py metrics    --work W --approval-file explore.json > metrics.json # free
python3 -I ../../harness/blind.py build --work W --approval-file explore.json \
    --campaign-config arms.json --out PACKET --seed 20261219                         # free; packet/ to reviewers, sealed/ withheld
```

`explore.json` = `{"approved_usd": 2.5, "scope": "ASG-10 exploratory A vs E, 12 generation sessions", ...}` (scope must contain `exploratory`). Reviewers submit sheets (`blind.py record-review`); only then `blind.py unseal`, the adjudicated table is built, and results are published unmodified in a separate PR. Stop rules are the frozen ones (overspend, workspace mutation, permission denial, tool-set drift, session error, unverified skill activation, blocked instruction file, API-key billing). A halted run is resumed only with a written reason; a failed canary stops everything. The result is published whether it shows a signal or not.

## Limitations (declared in advance)

- 6 pairs, one model, one effort level: no inference, only direction and size.
- E was written after the pilot's failures on aisdk and ledgerleaf, so those two cases are not independent tests of E; marigold is the holdout, with a single case's worth of evidence.
- Reviewers are two and not blind to everything: format reveals the Inspect family; guess accuracy is reported. The second reader is a model.
- Adjudication is by people applying a rubric to free text; the earlier calibration showed that claim boundaries are ambiguous (claim counts agreed exactly on only 49 of 64 and 45 of 56 passages between readers), so counts carry noise. That is why the primary decision uses sign counts across pairs and the pre-discussion agreement is published.
- MG-4 (marigold) rests on the documentation and on recorded, not retained, probe results ([amendment 9](../calibration-review/amendment-9.md)).
- Pilot-style single-turn runs: slash invocation forces each skill, so discoverability is not measured.
