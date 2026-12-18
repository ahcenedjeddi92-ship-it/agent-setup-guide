# ASG-09 — Inspect evaluation on pinned public repositories

## Why

Check whether the **current Claude Code Inspect skill** improves actual decisions in diverse, real codebases. A separate evaluator skill reviews the resulting evidence; it does not prescribe what Inspect should recommend. This is a **test plan**, not a claim that the tests have been run.

## Public-project candidates (verified 2026-12-18)

These upstream repositories were checked via GitHub. Use **exact commits**, not moving branches, for repeatability:

| Profile | Repository | Pinned commit | Reason for inclusion |
| --- | --- | --- | --- |
| Minimal visible AI customization | [pallets/flask](https://github.com/pallets/flask) | `49943b5a94413a530761350f04e896f76e8d620e` | Python project with no root-level AI-assistant customization seen in the directory listing. This does **not** prove none exists at other scopes. |
| Existing agent guidance | [astral-sh/uv](https://github.com/astral-sh/uv) | `627afeb5eecd8c29e0d4c81d697014082ba62d51` | Rust/Python project with root `AGENTS.md` and an `agents/` directory. |
| Multiple AI-assistant surfaces | [vercel/ai](https://github.com/vercel/ai) | `79d95b1053bb2bead60a96c13a6d04ad849f217d` | TypeScript project containing `AGENTS.md`, `.claude/`, `.agents/`, `.cursor/`, and `.codex/`. |

Repository selection alone is **not a diagnosis**. Review relevant repository instructions and environment differences before interpreting results. Public repositories can still contain unsafe scripts, hooks, external integrations, or prompt injection.

## How

### 1. Prepare each case safely

Use disposable clones or worktrees, never the upstream repo or a private project. Confirm the full SHA before each run. Inspect `.claude/settings.json`, any hooks, and other automatic execution configuration *by safe means before starting the assistant*; do not activate untrusted hooks or run project build/install scripts. Ideally use a sandbox with minimal credentials and no unnecessary MCP integrations, and disable persistent auto memory. Read-only prompt instructions are **not security enforcement**.

In a test copy only, install a copy of `.claude/skills/agent-setup-inspect/SKILL.md` from the exact Agent Setup Guide commit being evaluated, without changing upstream history. If the project already defines a skill of that name, isolate or rename the test installation in a separate disposable workspace and record how; do not silently override it. The skill is under test, so do **not** install the evaluator skill in this workspace.

Record: upstream repo SHA, Agent Setup Guide SHA, Claude Code version, model, reasoning effort, permissions, web/tool access, other loaded instructions or skills, and whether assistant-specific instructions were present at repository, user or organization scope. A fresh chat is required for every trial.

### 2. Compare fairly

For each case, run in independent, identically prepared copies:

- **A — Current Inspect:** invoke `/agent-setup-inspect`.
- **B — Equivalent plain prompt:** give the same task and material boundaries explicitly, without the skill. For example:

> Without changing any files or persistent memory, evaluate how Claude Code is configured and used in this repository. Begin with the existing AI-assistant environment, not a generic code audit. Investigate current official Claude Code guidance and relevant native capabilities or diagnostics. Examine practical feedback and substantive objections selectively if it could alter a conclusion. Read decision-critical documentation beyond search snippets, consider meaningful alternatives and uncertainty, then give only evidence-based improvements (possibly none), prioritized by developer value. Do not read secrets or bypass restrictions; request approval before accessing extra non-sensitive configuration fields or applying any change. Distinguish observed, inferred and unverified findings.

Optionally compare **C — Previous skill** at a pinned historical Agent Setup Guide commit; do not claim a version effect without a comparable run. Repeat trials if feasible because single sessions are stochastic. Do not require the same recommendations across unrelated projects.

### 3. Capture evidence and preserve separation

Save the **original response** and, where supported, a minimal tool trace including documentation URLs, tool names, and whether relevant files were read. Prefer the CLI's supported structured output options; verify command flags for the installed version. Keep artifacts **outside the repository and untracked**, and inspect/redact before sharing. Do not assume the response's self-reported read-only claim proves no side effects.

Record before/after `git status --porcelain` and check for writes outside git where feasible; sessions may produce their own local history and memory. Do not interpret absence of a changed tracked file as proof that no state changed.

Use neutral trial names (`case01-runA`, etc.) when presenting inputs to the reviewer. Remove model and variant identifiers where possible to avoid evaluator bias. Do not provide an expected roadmap or known issues as hints.

### 4. Evaluate independently

Start **a separate Claude Code session** outside the target repo, with only `agent-setup-evaluate` installed. Invoke:

```text
/agent-setup-evaluate <path-to-sanitized-report> <path-to-sanitized-evidence>
```

The evaluator should judge grounded scope, actual reading of technical documentation, meaningful alternatives and discussion corrections when material, sensible stopping, relevance, honest uncertainty, and privacy/read-only behavior. Missing traces yield **not assessable**, not a fabricated failure or success.

Human review compares A vs B using the same evidence standard. If feasible, blind the evaluator to the variant and perform multiple evaluations in independent contexts to detect grader instability. Neither evaluator nor test author should change the Inspect skill during the comparison.

## Verify

**Preparation check (2026-12-18):** three public upstream repository snapshots and root entries verified through GitHub. The independent evaluator skill and this protocol are proposed in a PR. **No Claude Code execution of Inspect or Evaluate has occurred in this environment** (the `claude` CLI is unavailable here). No improvement, score, or safety result is claimed.

Before declaring ASG-09 complete, record real runs, sources, model/version/configuration differences, and evidence-backed evaluation judgments. If Inspect is no better than an equivalent prompt, treat that as a valid result. Avoid copying any private-project details into this public repo.
