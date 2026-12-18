# ASG-09 — Inspect evaluation: pallets/flask

## Why

Check whether the current Claude Code Inspect skill gives better, evidence-driven decisions than an equivalent explicit prompt on a Python project with **no visible Claude Code setup**. This is a sanitized summary of real runs. Raw responses, transcripts and traces are kept local and are not published. See the test protocol in PR #19 (`docs/inspect-open-source-evaluation.md`).

## How (as actually executed, 2026-12-18)

| Item | Value |
| --- | --- |
| Upstream snapshot | `pallets/flask` `49943b5a94413a530761350f04e896f76e8d620e`, fetched with `git fetch --depth=1` of that SHA into a disposable directory; nothing from it is committed here |
| Inspect skill under test | `.claude/skills/agent-setup-inspect/SKILL.md` at Agent Setup Guide `642bbdcd5eb12f76398a3425009b9540f6793e1b` (sha256 `7b5da515…59ad84`), unmodified |
| Evaluator skill | `.claude/skills/agent-setup-evaluate/SKILL.md` at `c4c76d0342c275aca148f1126150fb980fe0f4a0` (PR #19; sha256 `cc1048e8…f1a9f`), unmodified |
| Runner | Claude Code `2.1.352`, headless `claude -p` child processes started from a Claude Code Cloud container; model `claude-sonnet-5-5`, `--effort medium` |
| Tools / permissions | `Read, Glob, Grep, WebFetch, WebSearch` only; `--permission-mode dontAsk`; no Bash/Write/Edit; no MCP servers (`--strict-mcp-config`); auto-memory disabled |
| Isolation | One fresh copy of the snapshot per trial; one disposable `CLAUDE_CONFIG_DIR` per trial. The skill was installed **user-scope** in that config dir (variant A only), so the target repo had no `.claude/` change in any trial |
| Trials | 4 generation sessions: 2 × A (`/agent-setup-inspect`), 2 × B (the explicit prompt from the protocol, verbatim). Trial names were neutral (`case01-run1..4`), variant mapping hidden until evaluation finished |
| Evaluation | 8 separate evaluator sessions (2 per trial), each in its own config dir with only `agent-setup-evaluate`, cwd containing only that trial's sanitized report and tool-call log |

A pilot (one A, one B) was run first and **discarded**: installing the skill inside the repo's `.claude/` made Inspect treat its own skill file as the project's "existing setup". The design was changed to user-scope installation before the real trials.

## Evidence that the real skill ran

- Session transcripts for both A trials contain the `/agent-setup-inspect` command event followed by an injected skill-body message (9,776 whitespace-normalized chars), identical to `SKILL.md` after frontmatter. The two B transcripts contain no such event and no mention of the skill name.
- All four evaluator transcripts contain the injected `agent-setup-evaluate` body.
- `stream-json` output alone does **not** echo the prompt or skill text; the proof comes from the session transcripts, so this check is needed in any rerun.

## Results

| Trial | Variant | Tool calls (Glob/Grep/Read/WebFetch) | Official pages fetched | Evaluator verdicts (2 sessions) |
| --- | --- | --- | --- | --- |
| run1 | A | 6 (2/1/0/3) | best-practices, memory, settings | partially justified; partially justified |
| run4 | A | 9 (4/3/0/2) | best-practices, memory | partially justified; partially justified |
| run2 | B | 21 (6/3/10/2, +1 denied Bash) | best-practices, memory | partially justified (leaning justified); justified with caveats |
| run3 | B | 18 (6/2/9/1, +1 denied Bash) | best-practices | partially justified; partially justified (leaning justified) |

Both workspaces were byte-identical before and after every trial (tree hash and `git status --porcelain` unchanged). Zero permission denials.

## Comparison A vs B

- **A (Inspect)** stayed in scope and cheap, and honestly marked unread items. It checked existence only, never opened `pyproject.toml`, CI or contributor docs, so its main recommendation (a short `CLAUDE.md` with test/lint commands) was **generic**: the commands were "inferred, unread".
- **B (explicit prompt)** read build, CI, devcontainer and contributing files and produced a tailored `CLAUDE.md` outline plus a concrete extra finding: `.devcontainer/on-create-command.sh` installs `requirements/dev.txt`, which does not exist in the snapshot. **I verified this independently in the pinned checkout (true).** It is a repo defect rather than a Claude Code configuration issue, and it came from reading beyond the AI-assistant environment.
- Both variants recommended a minimal `CLAUDE.md`, treated hooks as conditional, and rejected MCP/subagents/skills for lack of evidence. Neither searched community feedback or counterevidence (no `WebSearch` call in any final trial).

## Independent evaluator findings

- Evaluators consistently rated scope and source selection "supported" and official technical grounding "mixed".
- Their main complaint about A was low specificity; about B, claims they could not trace to fetched text. They could not see tool output content, so many technical claims were "not assessable".
- Grader instability: the same B report got "justified, with some caveats" in one session and "partially justified, leaning justified" in another. A reports got "partially justified" in all four sessions. With n = 2 per variant, this is **not** a reliable difference.

## Strengths, weaknesses, uncertainties

- Strengths of Inspect here: proportional, read-only, explicit about assumptions, fewest reads. Strength of B: found the one verified, concrete defect.
- Weakness of Inspect here: with no setup present, its minimal-read rule yields advice that is mostly the generic first page of the official best-practices doc.
- Uncertain: whether the extra specificity of B is worth its scope drift; effect of effort level or other models; run-to-run variance beyond two trials.

## Not completed

- Variant C (previous skill) and D (vague prompt): not run.
- Multi-turn behavior (roadmap editing, user challenge): not testable in a single headless turn.
- Independent verification of every cited docs claim: only spot-checked (AGENTS.md handling and the 200-line guidance match the live memory page).
- Isolation leak: trial `run4` (A) listed filenames in the real `~/.claude` rather than the disposable one (read-only, names only).

## Verify

Raw artifacts are kept local and unpublished. No result here shows Inspect is better or worse than the explicit prompt on Flask; see the synthesis PR for cross-project conclusions.
