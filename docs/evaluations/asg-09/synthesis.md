# ASG-09 — Cross-project synthesis of the Inspect evaluation

## Why

Decide, from real executions, whether the current Claude Code Inspect skill gives meaningfully better, evidence-driven recommendations than an equivalent explicit prompt, where it fails, and whether the evidence justifies changing it. Per-project summaries are in the sibling PRs `test/asg-09-flask`, `test/asg-09-uv` and `test/asg-09-ai-sdk` (kept separate and self-contained). Raw responses, transcripts and traces are local and unpublished.

## How

**Capability check first.** Claude Code Cloud's container had a `claude` CLI (`2.1.352`) that authenticates and runs independent headless sessions (`claude -p`). Each trial and each evaluation was a separate OS process with its own disposable `CLAUDE_CONFIG_DIR`, so no conversation context was shared. This is **headless, single-turn execution**, not an interactive terminal session; nothing was simulated. The earlier protocol text said the CLI was unavailable; that no longer held in this environment.

**What was run (2026-12-18, model `claude-sonnet-5-5`, effort `medium`):**

| Item | Value |
| --- | --- |
| Projects and pinned SHAs | flask `49943b5a94413a530761350f04e896f76e8d620e`, uv `627afeb5eecd8c29e0d4c81d697014082ba62d51`, ai `79d95b1053bb2bead60a96c13a6d04ad849f217d` |
| Skills under test | Inspect from `642bbdcd5eb12f76398a3425009b9540f6793e1b`; Evaluate from `c4c76d0342c275aca148f1126150fb980fe0f4a0`; both unmodified |
| Design | per project: 2 × A (`/agent-setup-inspect`), 2 × B (protocol's explicit prompt, verbatim) = 12 generation sessions; 2 independent evaluator sessions per trial = 24 evaluator sessions |
| Comparability | same model, effort, tool set (`Read, Glob, Grep, WebFetch, WebSearch`), `dontAsk`, no MCP, auto-memory off, fresh snapshot copy and fresh config dir per session, neutral trial names, variant mapping hidden |
| Safety | no repository scripts, hooks or installers ran (the only Claude Code hook, in `vercel/ai`, needs `Write`/`Edit`, which were not available); every workspace was byte-identical after every trial; zero permission denials; no upstream branches or PRs |
| Cost | about $1.72 for generation and $1.68 for evaluation in total |

Harness scripts and the two prompts are in `docs/evaluations/asg-09/harness/` (set `ASG09_WORKDIR`; put the two skill files and a snapshot at `<workdir>/<project>/src` as the scripts expect).

**Evidence the real skill ran** (checked per session, not assumed): the session transcript shows the `/agent-setup-inspect` command event followed by an injected message equal to the skill body. `stream-json` output alone does not show this. B sessions show neither. Evaluator sessions show the injected evaluator skill.

## Results

| Project | A tool calls (mean) | B tool calls (mean) | Evaluator verdicts A | Evaluator verdicts B |
| --- | --- | --- | --- | --- |
| Flask (no setup) | 7.5 | 19.5 | 4 × partially justified | 1 justified, 3 partial (2 leaning justified) |
| uv (`AGENTS.md`) | 11 | 14.5 | 3 justified-class, 1 partial | 2 justified-class, 2 partial-leaning |
| vercel/ai (multi-surface) | 9.5 | 24 | 2 partial, 2 justified-class | 3 justified-class, 1 partial-leaning |

Mean cost per session: A about $0.12, B about $0.17 (ai-sdk B was the most expensive at about $0.22).

### Does Inspect provide value?

- **Efficiency and discipline: yes, observed.** A used roughly 25–60% fewer tool calls, read almost no project content, stayed read-only, kept an observed/assumed/unverified split, and produced the requested 0–5 item roadmap. Where setups were sound (uv), it reached the right "change very little" conclusion.
- **Better recommendations than the explicit prompt: not demonstrated.** Evaluator verdicts overlap between A and B in every project, and variation between two trials of the same variant matched variation across variants. A single re-roll could have flipped any comparison.
- **Specificity: B better when no setup exists.** On Flask, B read tooling files and produced a tailored `CLAUDE.md` outline and a real, independently verified repo defect (devcontainer installs a non-existent `requirements/dev.txt`). A's minimal-read rule gave generic advice ("inferred, unread" test commands).

### Where it fails (observed)

1. **Absence claims from glob.** In `vercel/ai`, `.claude/skills` is a symlink to `../skills`; `Glob` did not traverse it. Both A trials reported no skills; both B trials ranked "your skills are probably invisible to Claude Code" first. The sessions' own init listed those skills as loaded. Inspect has no check that cross-validates an absence claim.
2. **Missed existing guidance.** One A trial's existence probe omitted `AGENTS.md`, so it never saw a 377-line instruction file and recommended adding a `CLAUDE.md` as the biggest gap. Per the live memory docs, a root `CLAUDE.md` would stop `AGENTS.md` from loading unless it imports it. (The second A trial found it and advised the opposite.)
3. **No counterevidence research.** No final trial used `WebSearch`; none examined community feedback or dissenting replies. The skill makes this optional, so it is not a violation, but its "expert-level, counterevidence" ambition was not exercised or observed.
4. **Unprompted reads beyond scope.** B trials routinely read CI, devcontainer and workflow files despite the prompt saying not to start with a code audit. This produced both the best finding (Flask) and the worst (a confident wrong ranking).

### Evaluator reliability

- Same-report instability: one B report scored "justified with caveats" in one session and "partially justified" in the other; A reports were more uniform.
- **Evaluators cannot detect false repository observations**, by design (they must not open the repo and received only the report and tool-call names, inputs and result sizes). They rated both wrong-top-finding reports "justified" or "justified with limits". Some stated they had "confirmed" the docs claim, which is true of the docs and silent about the repo.
- Because tool output content was withheld, "official technical grounding" was "mixed" in nearly all sessions, a ceiling set by the evidence format. Evaluators did re-fetch docs in some sessions (22 WebFetch calls across 24 sessions).
- Blinding was incomplete: Inspect's roadmap format (Objective / Status `proposed` / Sources) is recognizable.

## Is the evidence strong enough to change Inspect?

**No.** n = 2 per cell, one model, one effort level, single-turn headless runs, and heavy overlap between variants mean no change can be justified as *improving* decisions. The skill must not be edited on this evidence alone. What the evidence does support is a **hypothesis worth a targeted follow-up**, not a patch: that existence checks are fallible for symlinks and omitted instruction filenames, and that absence conclusions from glob should be cross-checked before they drive the top recommendation. Whether this belongs in the skill (versus being a model behaviour) is untested. The Inspect skill was not modified in this campaign.

## Not completed

- Variants C (previous skill) and D (vague prompt).
- Multi-turn behaviour (roadmap editing, challenges), model/effort variation, more than two trials per cell, human blind rating.
- Independent verification of every cited docs claim (spot-checked: `AGENTS.md` native loading, the 200-line guidance, `/doctor prompt-audit`).
- Interactive `/memory`, `/context`, `/doctor` diagnostics (not runnable headless).
- Isolation leak: three sessions (one B Bash attempt that was denied, two A `Glob` calls) referenced the real `~/.claude`, not the disposable one; filenames only, read-only. Every session also saw the platform's synced user skills (identical in A and B).

## Proposed next tests

1. Re-run `vercel/ai` and one control with 5+ trials per variant, with a ground-truth rubric the reviewer checks against the snapshot (symlinks, existing instruction files, line counts).
2. Give evaluators tool-output excerpts for decision-critical claims, and a ground-truth fact sheet only for factual checking (not for scoring recommendations).
3. Repeat with a second model or effort level before attributing differences to the skill.

## Verify

Facts checked independently in the pinned snapshots: Flask devcontainer references a missing `requirements/`; `vercel/ai` `.claude/skills` is a symlink to `../skills`; `AGENTS.md` sizes (uv 55, ai about 377 lines); the `.claude/settings.json` hook shape. Everything else in the per-project PRs is derived from the saved local traces.
