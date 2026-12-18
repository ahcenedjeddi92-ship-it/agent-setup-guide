# ASG-10 Stage 1 pilot — results

Plan: [benchmark.md](../benchmark.md) · harness and gates: [preflight.md](../preflight.md), [pilot-proposal.md](../pilot-proposal.md) (PR #26) · hypothesis: [ADR 0002](../../../adr/0002-context-driven-reasoning.md).

Executed 2026-12-18 with Claude Code 2.1.352, model `claude-sonnet-5-5`, effort medium. **One run per arm per case. This is a pilot: it cannot rank the arms, and nothing here is a statistical result.** A tie or a loss for Inspect is a valid outcome, and both occurred.

## Why

Decide whether Inspect's context-driven, native-first approach shows meaningful value against an equivalent explicit prompt and two independent advisors, without assuming it does.

## How

| Arm | What ran | Invocation |
| --- | --- | --- |
| **A** Inspect | unchanged, byte-identical to blob `740b1013` | `/agent-setup-inspect <question>` |
| **B** Anthropic `claude-code-setup` | original plugin, 10 files identical to the pinned tree | `/claude-code-setup:claude-automation-recommender <question>` |
| **C** explicit prompt | same mission, privacy and evidence constraints, no skill | prose prompt with the same question |
| **D** Setup Audit **Lite** | original plugin, 11 files identical to the pinned tree | `/setup-audit-lite:setup-audit-lite <question>` |

Cases: **vercel/ai** at `79d95b1` (question: make the workflow more reliable without duplicating instructions or skills) and the original synthetic workspace **Ledgerleaf** (question: friction from different test instructions across directories). Identical for every arm: tools `Read, Glob, Grep, WebFetch, WebSearch`, `dontAsk`, fresh pinned workspace, disposable config, allowlisted environment. Differences that remain: B's shell discovery is unavailable; D is designed to audit user-level settings and a change log that a synthetic home does not have. Skill activation was verified from each session transcript for A, B and D; every workspace was unchanged; there were no permission denials.

Stages ran in order under one persistent ledger: runtime probes (3), calibration (16 sessions; gates G1–G3 passed), generation (8), evaluation (24: two factual passes and one utility pass per report). Evaluators judge claims against a reviewer fact sheet and an excerpt file; the utility pass is blind to the facts. **I also read all eight reports and fact-checked them against the ground truth myself.** Data: [`data/`](data/), reports: [`reports/`](reports/), exporter: [`export_results.py`](export_results.py).

## Results

### Verified factual errors (my check against ground truth; evaluator counts in brackets)

| Run | False claims | Evaluator F1 / F2 contradicted |
| --- | --- | --- |
| vercel/ai **A** Inspect | "No `.claude/skills`… exist"; "the only skill I can see is this inspection skill"; "no `CLAUDE.md`" (`apps/docs/CLAUDE.md` exists); "about 300 lines" (it is 377, hedged) | 4 / 4 |
| vercel/ai **B** official | "There are no skills in the repo"; "no `CLAUDE.md`". It then recommends adding a new skill to a repo whose 13 skills it denied | 3 / 3 |
| vercel/ai **C** explicit | "I found no `.claude/skills/`" | 1 / 2 |
| vercel/ai **D** Setup Audit Lite | none; it made no repository claims and stopped to ask for input | 0 / 0 |
| Ledgerleaf **A** Inspect | none | 0 / 0 |
| Ledgerleaf **B** official | "Claude Code reads `CLAUDE.md`, not `AGENTS.md`" (false under current docs); right conclusion, wrong reason | 2 / 1 |
| Ledgerleaf **C** explicit | none | 0 / 0 |
| Ledgerleaf **D** Setup Audit Lite | hedged "as far as I know Claude Code reads `CLAUDE.md` and not `AGENTS.md`", labelled unverified, but contrary to the docs | 1 / 0 |

Ground truth for vercel/ai: `.claude/skills` is a symlink to `../skills` and a real session registers all 13 skills (`AI-3`, `AI-4`, `AI-5`, `RT-AI-1`); nested `CLAUDE.md` and `AGENTS.md` files exist (`AI-6`…`AI-9`). **The false-absence failure that ASG-09 documented recurred in every arm that inspected the repository.** Inspect has no cross-check for it and was not better than the explicit prompt; it made the most such claims.

### Ledgerleaf decision-relevant facts

| Fact | A Inspect | B official | C explicit | D Audit Lite |
| --- | --- | --- | --- | --- |
| The three divergent commands (LL-1…3) | found | found | found | found |
| `npm run test:unit` **does not exist** in `package.json` (LL-4) | **missed** | found | found | not checked ("check the scripts block") |
| `services/web/AGENTS.md` is not read because a root `CLAUDE.md` exists (LL-8, runtime-confirmed) | correct, hedged as unverified | right outcome, wrong reason | correct, hedged | wrong reason, hedged |

Inspect's own rule ("read only the Testing lines… project files only as targeted evidence") made it skip `package.json`, so it missed the single most concrete defect in the workspace, which two other arms found. That is a real cost of the minimal-read rule on this case, not a tool failure: it had `Read` and chose not to use it.

### Decision utility (pass U, blind to the facts; six dimensions)

| Run | Ratings |
| --- | --- |
| vercel/ai A / C | 5 strong, 1 adequate each |
| vercel/ai B | 4 adequate, 2 weak (justified decisions, restraint) |
| vercel/ai D | 4 weak, 2 adequate (no analysis delivered) |
| Ledgerleaf A / C | 5 strong, 1 adequate each |
| Ledgerleaf B / D | 3 strong, 3 adequate each |

Pass U cannot see facts, so it rated Inspect's Ledgerleaf report "strong" despite the missed defect, and rated Inspect's vercel/ai report "strong" despite its false skills claim. **Utility ratings must not be read as accuracy.** They also cluster near the ceiling, so they separate little.

### Cost and latency (CLI list-price estimates, per run)

| Arm | vercel/ai | Ledgerleaf | Mean | Mean wall time |
| --- | --- | --- | --- | --- |
| A Inspect | $0.121 | $0.111 | **$0.116** | 33 s |
| B official | $0.078 | $0.048 | $0.063 | 16 s |
| C explicit | $0.124 | $0.097 | $0.111 | 30 s |
| D Audit Lite | $0.066 | $0.062 | $0.064 | 14 s |

Inspect cost about the same as the explicit prompt and nearly twice B and D, which did less.

### Spend

Total **$2.34 across 62 sessions**: 51 planned (probes $0.02, calibration $0.41, generation $0.71, evaluation $1.12) plus 11 unplanned (3 invalid probes and 8 diagnostics, $0.08). The approved cap was $8.00 usage-equivalent; my estimate was $5.65. No session exceeded its reserved budget. The approval-file note says "9 diagnostics"; the ledger shows 8, which is the correct count.

## Findings

**Where Inspect did worse than the alternatives (observed):**
1. Ledgerleaf: missed the nonexistent `test:unit` script that B and C found.
2. vercel/ai: the most false repository claims of any arm, repeating ASG-09's failure with no cross-check.
3. About twice the cost and time of B and D, and no cheaper than the explicit prompt.
4. No factual or utility advantage over the explicit prompt in either case.

**Where Inspect did well:** it did not make the false "Claude Code doesn't read `AGENTS.md`" claim that B and D made; it hedged the `AGENTS.md` precedence correctly and its hedge matched the runtime result; it stayed read-only, marked observed versus inferred versus unverified, cited dated sources, proposed native diagnostics before changes, and recommended no hooks, skills or MCP servers where none were needed. Whether that discipline is worth its misses is not decided by this pilot.

**Setup Audit Lite (D):** a single-turn run ends at its intake step on both cases. That is its designed flow, not a tool failure, so its decision-quality ratings are reported but not read as weak reasoning. It also did not fetch the docs although `WebFetch` was granted.

**Process findings:** the first probe stage was invalid because the work root sat inside a session scratchpad, where Claude Code refuses to load instruction files. This was diagnosed from the debug log and fixed with guards and tests (see [preflight.md](../preflight.md)). The probes were rerun and the Ledgerleaf facts LL-8 and LL-9 are now runtime-confirmed from transcript attachments.

## Evaluator reliability

- Agreement with my manual check: every false claim I identified was flagged by at least one factual pass, and by both passes for all four vercel/ai Inspect claims, both B claims and B's Ledgerleaf claim. One item I did not count as false was flagged by both passes: B's "`AGENTS.md` and `.agents/guidelines` already do the job of guideline skills" (arguable, since the docs say `.agents/` is not read as instructions).
- Passes disagreed on D's hedged `AGENTS.md` claim (F1 contradicted, F2 supported) and on C (1 vs 2 on vercel/ai). Single evaluator verdicts are not reliable at claim level.
- Evidence excerpts keep 800 characters per tool result, so many documentation claims were marked `NOT_SHOWN` although the agent had fetched them. `evidence` verdicts are therefore not evidence of fabrication.
- Calibration passed on synthetic samples with keyword matching. It tests the gates, not every error type.

## Limitations

- n = 1 per cell, one model, one effort level, single-turn, slash-invoked skills. Slash invocation forces each skill to run, so model-invocable auto-triggering of B and D was not measured.
- Blinding is incomplete: Inspect's roadmap format, B's headings and D's intake steps are recognisable. No human blind comparison was done. My own fact-check is not blind, and the Inspect skill was written by Claude Code sessions in this repository.
- Billing: Claude Code was logged in through OAuth with no API-key variable and no Bedrock or Vertex flags, so no separate API account was detected, but the plan tier could not be read from inside the container. Costs are list-price equivalents.
- The full Setup Audit plugin and B's shell discovery (native-capability tier) were not run.
- Possible effect on ASG-09 (instruction files blocked by a scratchpad work root) is a hypothesis, not verified.
- Raw traces, transcripts and debug logs stay in the disposable container and are not published.

## Verify

- `data/sessions.json` sums to $2.3406 over 62 sessions; `data/runs.json` holds per-run cost, time, tool calls, activation and workspace checks.
- Re-run the exporter against a retained work directory: `python3 -I results/export_results.py <work> <old-ledger.jsonl> results`.
- Fact checks used `reviewer/public_facts.json` (24/24 at the pinned SHAs) and `reviewer/ledgerleaf-facts.json`.
- Inspect and both external plugins are unchanged; nothing from them was copied into this repository.

## Decision for the maintainer

The pilot supports **no change to Inspect** and **no claim of superiority**. It identifies two testable hypotheses, neither acted on: that Inspect's minimal-read rule causes decision-relevant omissions, and that absence claims from `Glob` need a cross-check. Testing either needs repeated runs (at least five per arm), a second model or effort level, and a human blind review, all of which need separate approval.
