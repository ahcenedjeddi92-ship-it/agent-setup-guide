# Amendment 9 — location-based factual calibration (calibration only)

Status: **approved for one calibration-only run** (operator, in-session; see [approval.json](approval.json)). It does not unfreeze, resume or alter the stopped campaign ([results.md](../results.md)), and it authorizes **no** generation, evaluation or comparison session.

## Basis

PR #31 proposed the set and the scorer; an independent review (verdict: approved, with non-blocking weaknesses listed below) checked all 44 labels, the scorer and the offline tests. This amendment only integrates them for one paid run.

## What is run

- 6 atomic synthetic reports ([samples.json](samples.json)), 44 report locations (18 contradicted, 24 supported, 2 not covered), 2 repetitions each: **12 sessions**, `claude-sonnet-5-5`, effort `medium`, tool `Read` only, no workspace — the same session shape as the frozen calibration stage (`Campaign.aux_session`).
- Evaluator prompt: the **frozen** `reviewer/evaluator-factual.md`, unchanged, followed by the MUST / MUST NOT / STOP IF / VERIFY sections of [evaluator-location-addendum.md](evaluator-location-addendum.md) (its "proposed, not enabled" status line is not shown to the evaluator).
- Evaluator files: `report.md` (location-prefixed lines), `facts.md` from the **frozen** `calibrate.facts_markdown` (the sheet live evaluation will use; a test asserts it contains every reviewed fact with identical wording), and `evidence.md` for the three samples that have synthetic evidence. The answer key is never supplied.
- Scorer: `review_calibration.score` + `campaign_verdict` (location + verdict + required fact IDs). Schema check: frozen `calibrate.validate_f` plus a `location` on every claim.

## What is unchanged

- Hard gates **G1, G2, G3** and the strict completeness gate **ID**; any single failure fails the run; no averaging, no subset pass (all 12 sessions must be present, valid and passing).
- Both Inspect variants, the pinned cases, the frozen manifests, `campaign-2/arms.json`, `freeze.json`, `harness/*`, `calibration/*` and `reviewer/*`: not edited. The frozen conditions are verified before the first session (`Campaign.__init__`) and by a test.
- The factual and omission evaluators of the stopped campaign, their history and all three failed attempts. **The omission calibration is not re-run** (not requested; it passed 30/30 in attempt 3).

## Money and billing

- New persistent ledger (fail-closed cost handling, reservation before launch, persistent halt, one retry per key), **cap $2.00** usage-equivalent, per-session cap $0.30 (frozen). The runner refuses an approval file above $2.00.
- Billing preflight as in the frozen runner: first-party login, no API-key / provider variable, and any session billed through an API-key source halts the run. The CLI does not expose the plan tier, so "Claude Pro" can be verified only as far as a first-party subscription-style login.
- Estimated cost from earlier calibration sessions: about $0.03 each, so roughly $0.3–0.5 for 12.

## MG-4 reconciliation (no probe repeated)

`marigold-facts.json` (frozen, not edited) still says of MG-4: "Runtime confirmation is pending (planned probe MP1)". The plan (step 1) said the fact would stay as frozen and the report would cite the probes as confirmation. The probes then ran: MP1 and MP2 settled valid in all three attempt ledgers ([attempt-1](../calibration-history/attempt-1-sessions.json), [-2](../calibration-history/attempt-2-sessions.json), [-3](../calibration-history/attempt-3-sessions.json)), and [results.md](../results.md) records them as consistent: the `.claude/CLAUDE.md` pointer loads, `AGENTS.md` does not (MG-4 confirmed), the path-scoped rule loads on demand. Reconciliation:

1. The sheet shown to the evaluator is **not** changed, so the evaluator still sees the documentation-based wording. M02-04 and M02-08 are labelled on that wording and are correct on it.
2. Their labels agree with the recorded runtime outcome, so they do not depend on the documentation alone.
3. **Limitation:** the raw probe transcripts were not retained (results.md: lost with the container). The recorded confirmation is the author's summary, not re-checkable evidence. No probe was repeated, as instructed; if a reader needs transcript-level proof, MP1 would have to be re-run under a new approval.

## Known weaknesses carried from review (reported, not fixed)

Fixing the scorer would change criteria after the fact, so these are only reported with the results: extra fact IDs are accepted (subset check); the claim text is not bound to its location; present-trace `SHOWN`/`NOT_SHOWN` disagreements are diagnostic, not a gate (21 of 44 claims); atomic lines do not prove extraction from natural reports.

## Stop rule

The run stops after these 12 sessions. Pass or fail, the results are published unmodified ([results/](results/), [results.md](results.md)). A failure is not retried or patched under this approval.

## Verify

`python3 -I -m unittest discover -s . -p 'test_*.py'` (offline, includes 12 runner tests), `python3 -I run_location_calibration.py plan`, and the frozen check `python3 -I ../../harness/freeze.py verify --manifest ../freeze.json`.
