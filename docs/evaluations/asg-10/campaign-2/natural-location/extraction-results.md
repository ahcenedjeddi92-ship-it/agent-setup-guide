# Extraction validation — results: **NOT VALIDATED** (pre-declared criteria failed)

Method, sample and criteria: [extraction-validation.md](extraction-validation.md) (committed before this comparison, commit `ae7fd09`). Raw output: [extraction-results.json](extraction-results.json). Offline; no model session was run; criteria were **not** changed after seeing the numbers.

| ID | Criterion | Result | Met |
| --- | --- | --- | --- |
| C1 | segmentation round-trips, deterministic, 8/8 reports | 8/8 (241 passages) | yes |
| C2 | >= 90% of stored F claims map uniquely to one passage | 246 of 277 = **88.8%** | **no** |
| C3 | F1 and F2 each cover >= 85% of blind-labelled claim passages | F1 28/32 = 87.5%, F2 27/32 = **84.4%** | **no** (F2, by one passage) |
| C4 | claim passages missed by both F1 and F2 <= 5% | 2/32 = **6.3%** | **no** |
| C5 | F1/F2 agreement on claim-bearing passages >= 0.70 | 0.76 | yes |

## What the misses are

- **Missed by both (2):** `aisdk-B/P015` ("Only one skill is worth adding. The rest of what a skill could cover is already in `AGENTS.md`.") and `aisdk-C/P017` (a recommendation that also states the file is 377 lines and a version floor). Both are advice-plus-claim passages; my label of >= 1 is defensible but borderline, and a second labeller might say 0. Other single misses are similar mixed passages (`aisdk-B/P012`, `aisdk-C/P013`, `ledgerleaf-B/P017`), plus one plain claim passage missed by F2 only (`aisdk-A/P037`, "the verifiers exist (observed)").
- **Claims on passages I labelled 0 (4):** e.g. `aisdk-D/P007` (both passes extracted a claim from the paste instructions). Over-extraction by location is rarer than omission here.
- **Unmappable claims (31):** 14 are exact ties (margin 0): the same words occur in several passages ("There are no skills in the repo" fits two passages equally), so a location-blind evaluator's claim cannot be attached to one passage. About 17 have binding < 0.5: the claim synthesizes across passages or restates a heading ("There is no `.mcp.json`" with binding 0.0). That is a real property of natural reports: **one claim does not always have one location**, which the addendum handles by requiring per-passage claims, untested here.
- If ties are given the benefit of the doubt (count a claim as mapped when its binding is >= 0.5, as a location-aware evaluator choosing among tied passages would), 93.9% map. That is informational, not the criterion.

## Verdict

The retrospective proxy does **not** meet the pre-declared bar, narrowly on C2 and C3 and more clearly on C4. It does not show that extraction is broken either: the failures are dominated by ties that location markers resolve by construction and by borderline advice-plus-claim passages. What it does not establish is that a live evaluator, given markers, accounts for every passage faithfully. That needs a live check ("gate 0" in [execution-plan.md](execution-plan.md)) and an independent labeller for [blind-sheet.md](blind-sheet.md), both **pending**. Author-labelled and not independent (disclosed in advance).
