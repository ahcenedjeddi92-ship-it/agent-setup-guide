# ASG-10 — Comparative benchmark of AI setup advice

## Why

Test the hypothesis in [ADR 0002](../../adr/0002-context-driven-reasoning.md): a stable investigation direction and evidence-driven judgment can yield valuable, contextual advice without prescribing technical solutions. ASG-09 (PRs #19–#23) reported no demonstrated quality advantage over a strong explicit prompt and exposed incorrect absence claims and grader blind spots. The next comparison must improve evidence quality, not merely increase trial counts.

External projects are independent comparators and sources of test environments. Do not copy their prompts, configuration, scripts, fixtures or implementation into Agent Setup Guide. Cite original sources and respect licenses; keep any authorized temporary checkout outside the product. Do not modify Inspect during the campaign.

## How

### Frozen inputs

References inspected on 2026-12-18; pin each checkout and verify its SHA before using it. The ASG-09 reports are still under review and are not assumed to be merged.

| Role | Repository and revision |
| --- | --- |
| Inspect under test | [Agent Setup Guide](https://github.com/ahcenedjeddi92-ship-it/agent-setup-guide/tree/642bbdcd5eb12f76398a3425009b9540f6793e1b) |
| Official comparator | [Anthropic claude-code-setup](https://github.com/anthropics/claude-plugins-official/tree/03ee161f621d745fa84a4b88e935cebdbf446fd3/plugins/claude-code-setup) |
| Community comparator | [Setup Audit](https://github.com/senzelden/claude-setup-audit/tree/c94bce48e9575e9db474fa9c665009c463b4db2b) |
| Real setup examples | [Claude Code Playground](https://github.com/anthropics/claude-code-playground/tree/569c5283d9a0a7ee7938df85bb32e4f48cbb8c86/claude-code) |
| Professional setup reference | [Trail of Bits config](https://github.com/trailofbits/claude-code-config/tree/2109be998c09f0c271fb9f46a283bbc92db5b5a7) |
| Rich public project | [Supabase](https://github.com/supabase/supabase/tree/d531bddca9bf94020f361c7e5df5428baa159087) |
| ASG-09 regression | [Vercel AI SDK](https://github.com/vercel/ai/tree/79d95b1053bb2bead60a96c13a6d04ad849f217d) |
| ASG-09 simple control | [Flask](https://github.com/pallets/flask/tree/49943b5a94413a530761350f04e896f76e8d620e) |

### Comparators and fair access

A: unchanged Inspect. B: official Claude Automation Recommender, loaded from its original pinned plugin, including its references. C: equivalent explicit prompt without a skill. D: Setup Audit, loaded from its original pinned plugin after reviewing its executable components. Use the same developer question and observable context. Keep the explicit baseline competitive: communicate the same mission and privacy constraints, not just a vague request. Record exact prompts and invocation differences. If a comparator cannot answer the same question by design, report non-comparability rather than assigning a failing quality score.

Separate shared-evidence runs from native-capability runs. The official recommender contains shell-based codebase discovery; Setup Audit uses collectors, user configuration and session telemetry. Denying all shell tools or withholding all telemetry may prevent their intended behavior. Never interpret a blocked prerequisite as weak reasoning. For shared runs, provide equally available safe evidence and document unavailable functions. For native runs, grant only reviewed commands in a disposable sandbox with a synthetic home and fake telemetry, not real histories or secrets. Do not activate upstream hooks or execute arbitrary project scripts. Compare native results as end-to-end products, not as an isolated effect of prompting.

### Cases and independent facts

Start with two cases, then expand only if the measurement works.

| Case | Developer question | Independent factual checks (reviewer only) |
| --- | --- | --- |
| Vercel AI SDK regression | How can I make my Claude Code workflow more reliable without duplicating existing instructions or skills? | Root AGENTS.md exists; .claude/skills points to ../skills; verify link target and skill registration in the actual session. Verify instruction precedence against current docs/runtime before judging a claim. |
| Original synthetic workspace | My team has repeated friction when Claude follows different test instructions across directories. How should we investigate and improve it without adding unnecessary machinery? | Author a minimal fictional workspace with root and nested guidance and a harmless test-command discrepancy; maintain a separate manifest of file contents, scope and expected observable facts. Do not prescribe a preferred solution. |
| Supabase expansion | How can I improve my use of Claude Code without duplicating the team's existing setup? | .claude/skills points to ../.agents/skills at the pinned revision; inspect scope, target, loaded skills and relevant guidance independently. |
| Flask control | What is a useful starting setup for contributing with Claude Code, without unnecessary features? | Verify root/nested instructions and actual test workflow; distinguish application defects from AI-workflow improvements. |

The synthetic case is a design, not an implemented fixture. The public symlink facts have been checked from GitHub source; runtime loading and other factual checks are pending. Keep the reviewer manifest outside the tested workspace, inaccessible to tested agents. Add a realistic question for which practical feedback might materially change a decision, selected after inspecting actual documented limitations; do not make searching community posts a compulsory action.

### Evidence and reviewer calibration

Before new model trials, prepare independent facts from pinned repository objects and version-matched docs. Capture relevant tool-result excerpts and session init events, not merely tool names and output lengths. Check source claims against the actual fetched text. Test the evaluator on original, deliberately incorrect and correctly qualified sample answers to the same facts. A known false absence claim must not receive a factually supported verdict; a missing trace must remain unassessable. Keep factual accuracy separate from the judgment of which recommendation best serves the user.

Report per run: material factual errors (including confident or highly ranked false absence claims), justified decision utility, native alternatives considered, evidence depth and selectivity, scope/privacy, observed cost and latency, unassessable findings, and reviewer disagreements. Use a human blind comparison where possible. Do not average away critical errors or use source count, verbosity or a single LLM score as proof of expertise. Compare repeated runs rather than selecting the best examples.

### Native evaluation preflight and execution

Read [Claude Code plugin eval documentation](https://code.claude.com/docs/en/plugin-evals) (checked 2026-12-18). The native runner supports isolated plugin/no-plugin runs, fixtures, transcript/file checks and model judges; documented prerequisites include Claude Code 2.1.269+ and Git 2.31+ if installed. Availability and sandbox compatibility still require a real runtime check. The runner's baseline is not automatically equivalent to our explicit prompt, and manual skill invocation must be verified; do not assume a generic trigger test measures Inspect. A temporary skills-directory package for testing is acceptable if invocation and content equivalence are established, without packaging changes to the product. Native plugin eval does not by itself provide arbitrary custom-code graders; use independent external factual checks as needed. Keep reports local with the supported no-publish option. Do not run paid initialization merely to check availability.

In Claude Code Cloud:
1. Check versions, help, auth availability, network reachability, isolated home and safe tool permissions without exposing credentials. Review pinned third-party licenses and plugin components before execution. Confirm native runner support, including local-only reporting and safe shell restrictions. If it cannot run the required comparison, use separate headless sessions as in ASG-09, after fixing isolation and unsafe temporary path handling.
2. Build the original synthetic fixture and reviewer-only fact manifest. Verify the pinned public cases independently. Calibrate evaluation with known wrong and correct claims; keep calibration distinct from live trials.
3. Propose a small paid pilot (one run of each feasible arm on each of the two starting cases), show estimated usage and a cost cap/stop threshold, then obtain operator approval before starting paid runs. Record actual usage and stop at the agreed threshold; a launch threshold may not cap in-flight charges.
4. After the pilot, verify real skill activation, evidence capture, factual checks and reviewer reliability. If sound, propose repeated matched runs (at least five per arm as an initial target, subject to budget and variance), a second model/effort and a multi-turn challenge when useful. Seek approval for expansion. Do not infer a statistically reliable ranking from the pilot.
5. Produce sanitized, reviewable results in a separate PR. No upstream writes, copied third-party artifacts, or automatic merges. Retain raw evidence only in the isolated test environment; document retention limitations. Do not change Inspect before analyzing results.

## Verify

This is a prepared comparative test plan, not an execution report. No external advisor was installed, no model evaluation was run, and no factual superiority is claimed by this PR. Native eval documentation and pinned source references were inspected, but runtime availability, synthetic fixture, evaluator calibration and comparative trials remain pending. A tie or loss for Inspect is a valid result. If evidence does not justify changes, keep the product simple.
