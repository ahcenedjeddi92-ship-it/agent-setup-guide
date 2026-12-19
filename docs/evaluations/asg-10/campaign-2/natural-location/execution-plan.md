# Final execution plan — 60 comparative runs (PREPARED, NOT LAUNCHED)

> **Status update 2:** gate 0 round 2 (amendment 10b) also **did not pass**; see [gate0-round2-results.md](gate0-round2-results.md). The 60 runs stay blocked.
>
> **Status update:** gate 0 was run under its approval and **did not pass** (G0-4: 6.25% of labelled claim passages missed by both passes vs a 5% bar; passes under the independent labels). See [gate0-results.md](gate0-results.md). The 60 runs are **blocked** until the operator decides among the options there. The text below is the plan as prepared.

Nothing in this plan has been executed or approved. It needs a fresh operator approval, scoped as below. Design of record: [plan.md](../plan.md) (hypotheses, arms, metrics, analysis and decision rule are unchanged); conditions frozen in [freeze.json](../freeze.json). The 60 runs are 3 cases (aisdk, ledgerleaf, marigold) x 4 arms (A current Inspect, E experimental variant, C explicit prompt, P explicit prompt plus principles) x 5 repetitions, then F1, F2, U and O on each: 240 evaluation sessions.

## Evidence already in hand (not repeated)

| Need | Evidence | Gap |
| --- | --- | --- |
| Factual evaluator verdict accuracy | amendment 9: 12/12 sessions, all hard gates, 88/88 verdicts ([PR #32](../calibration-review/results.md)) | atomic lines only |
| Omission evaluator | attempt 3: 30/30, OG1-OG3 true, frozen set/prompt/freeze | scorer and set unchanged; not re-run |
| Marigold MG-4 | probes valid in 3 ledgers; results.md records confirmation | raw transcripts lost |
| Natural-report extraction | [extraction-results.md](extraction-results.md) | **criteria not met; not validated** |

## Gate 0: live location check (small, must pass before the 60 runs)

- **What:** 16 pass-F sessions (F1, F2 on the 8 pilot reports) with passage markers and the natural addendum, no evidence file. `python3 -I run_comparative.py gate0 ...` scores them against the pre-declared bars: G0-1 all 16 valid with every passage accounted; G0-2 >= 90% of claims overlap their own passage; G0-3 F1 and F2 each cover >= 85% of blind-labelled claim passages; G0-4 <= 5% missed by both; G0-5 F1/F2 Jaccard >= 0.70.
- **Cost:** about $0.6 expected ($0.4-1.1); separate approval, scope `gate0`, cap **$2.00** (the runner refuses larger).
- **Also before the 60 runs:** an independent labeller fills [blind-sheet.md](blind-sheet.md) (about 20 minutes) and the 64 labels are re-compared; disagreement on borderline passages is reported, not hidden.
- **If gate 0 fails:** stop; publish; the operator chooses between redesigning the passage rule, adjudicating by human, or stopping. Do not edit the bars.

## Prerequisites for the 60 runs

1. Operator approval file (new ledger), e.g. `{"approved_usd": 24.0, "scope": "ASG-10 comparative runs: 60 generation + 240 evaluation sessions", "amendment_10_accepted": true, "basis": "usage-equivalent; Claude Pro subscription only; stop if separate API billing is required"}`. The runner refuses without scope `comparative` and `amendment_10_accepted: true`.
2. Pinned source checkouts under `--sources` named `aisdk`, `self`, `official`, `setupaudit` at the SHAs in `campaign-2/arms.json` ([harness/README.md](../../harness/README.md)); Marigold and Ledgerleaf are built by `harness/build_*.py`. Review clones for auto-executing configuration first. **Not present in the authoring container**, so nothing here could be dry-run end to end.
3. A work root that is not a scratchpad (for example `/home/<user>/asg10-work-comparative`), on a machine whose `claude auth status` is the first-party Pro login; billing preflight runs before every paid command.
4. `freeze.py verify` intact and all offline tests green (126 harness, 34 calibration-review, 13 here).

## Commands (after approval)

```sh
cd docs/evaluations/asg-10/campaign-2/natural-location
python3 -I run_comparative.py plan                                            # free
python3 -I run_comparative.py gate0      --work W0 --sources S --approval-file gate0.json
python3 -I run_comparative.py generation --work W  --sources S --approval-file comparative.json   # canary first, then 59
python3 -I run_comparative.py evaluation --work W  --sources S --approval-file comparative.json   # F1,F2 (marked), U, O
python3 -I ../../harness/campaign.py status --work W --approval-file comparative.json
```

Both long stages resume from the ledger after any halt or usage-limit stop (`campaign.py clear-halt --reason` only with a written reason). Afterwards, in order: export sanitized sessions, `harness/metrics.py` and `harness/analyze.py` exactly as pre-registered (E vs A primary, Holm over H1 and H2, sign-flip permutation, bootstrap), build blinded packets with `harness/blind.py` (human review stays PENDING until reviewers participate), publish in a separate PR. No merge.

## Cost estimate (usage-equivalent, CLI list price)

Measured per-session costs: generation A $0.116, C $0.111 (pilot); F with evidence $0.060, U $0.020 (pilot); O **$0.013** (attempt 3; the plan had assumed $0.026); F on the atomic set $0.022 (amendment 9). E assumed +10% over A, P equal to C, and F +15% for the location fields. No Marigold or arm P or E generation has ever been run, so those rows are the least certain.

| Stage | Sessions | Low | Expected | High |
| --- | --- | --- | --- | --- |
| Gate 0 | 16 | $0.4 | $0.6 | $1.1 |
| Generation | 60 | $5.7 | $7.0 | $9.8 |
| Evaluation (F1, F2, U, O) | 240 | $8.3 | $10.3 | $15.0 |
| **Total** | **316** | **$14.4** | **$17.9** | **$25.9** |

From the stopped campaign's $26 cap, $2.92 was spent, leaving $23.08 (amendment 9's $0.27 was under its own $2 cap). **Recommended cap for the 60 runs: $24**, which covers expected spend with about 30% headroom. The high case would exceed it, in which case the ledger stops the stage incomplete rather than overspending and the missing runs are reported as not run. `run_comparative.py plan` prints the 60-run part (without gate 0) from the same constants.

## Usage-window risk (the real constraint)

Subscription use is limited by five-hour and weekly windows, not dollars. Attempt 3 (66 cheap sessions, $1.22) hit the five-hour limit once, and the weekly window stood at 33% after $2.92 of campaign spend together with interactive use. Roughly $18 is about six times that, so **a single week may not hold the whole run**. Expect several five-hour windows and possibly more than one week; the ledger halts safely and resumes. Run generation in blocks that fit a window and check usage before starting the evaluation stage. The CLI cannot expose the plan tier or remaining allowance, so this is a risk to check by hand, not something the runner can enforce.

## Stop conditions (frozen, unchanged)

Overspend, workspace mutation, permission denial, tool-set drift, session error, unverified skill activation, blocked instruction file, or API-key billing halts automatically; the canary must pass before any other generation run; an invalid evaluator session (including an F output that does not account for every passage) is retried once and otherwise leaves the stage incomplete; no result is read as a pass on a subset.

## Decisions needed from the operator

1. Run gate 0 ($0.6 expected, cap $2)? Recommended: yes.
2. Provide an independent labeller for [blind-sheet.md](blind-sheet.md), or accept that extraction validation stays author-only.
3. Approve the 60-run cap (recommended $24) and the pace across usage windows, in a scoped approval file.
4. Confirm the pinned source checkouts are available where the runs will happen.
