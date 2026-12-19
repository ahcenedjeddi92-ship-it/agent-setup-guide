# Exploratory study: generation complete, review PENDING

**Status: PENDING human review. There are no results to cite.** Protocol: [protocol.md](protocol.md) (unchanged). Approval: [explore-approval.json](explore-approval.json).

## Generation (done)

12 sessions, 12 valid on the first attempt, no retries, no halts; **$1.2977** usage-equivalent of the $2.50 cap (expected $1.46); first-party subscription login, no API-key source; frozen conditions verified before the first session. Neither skill was modified. No automated evaluator was run on any report. Per-run cost, latency and tool metrics were computed (free, no model) but are **sealed with the key**, because they differ by variant.

## What is published for review

[review-packet/](review-packet/): 12 reports under neutral ids, the three case questions and fact sheets (decision-critical facts marked), a blank review sheet and [reviewer instructions](review-packet/REVIEWER-INSTRUCTIONS.md). Report ids were shuffled within each case with a **private random seed generated after generation and unrelated to the run order**; the seed is sealed. Skill names, slash commands, paths and run names are scrubbed. The two variants share a recognisable format, so reviewers may guess; each records a guess, and guess accuracy will be reported as the blinding check.

## What is sealed

The answer key (report id to variant, case and repetition), the blinding seed, the per-run metrics and the session ledger are in an encrypted bundle, [sealed-key-bundle.enc](sealed-key-bundle.enc) (AES-256, PBKDF2), with SHA-256 commitments in [key-commitment.txt](key-commitment.txt). The key is **not unsealed** until reviewer 1 and reviewer 2 have each submitted all 12 sheets; the `blind.py` status gate is not treated as sufficient and will not be used earlier. No clear-text variant identity exists anywhere in this repository.

## Next (not done here)

1. Reviewer 1 (operator) and reviewer 2 (independent second reader) each complete all 12 sheets alone; neither sees the other's sheet.
2. Only after both are in: unseal, check the commitments, build the paired table, adjudicate disagreements (operator, reasons recorded), report per the pre-declared descriptive rule, publish unmodified.
