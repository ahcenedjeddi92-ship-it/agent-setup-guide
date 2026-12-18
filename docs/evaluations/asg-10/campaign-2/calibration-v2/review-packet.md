# ASG-10 calibration set v2 — independent review packet

Status: **prepared for independent review. Nothing here has been run against a model.** Self-contained: you need no repository access.

## 1. Context and your task

An AI-assistant evaluator reads a short *report* and judges each factual claim in it against a *fact sheet*. Before the evaluator is used to score real reports it must pass calibration: it must never credit a planted false claim, never call a true claim false, and report "cannot assess" when no trace is supplied. Three earlier calibration attempts failed because of flaws in the calibration set itself (see section 6). This set was rebuilt so that **every report line is one atomic claim** whose correct verdict follows from the fact sheet alone. **You are reviewing the set, not any evaluator.**

For every claim (and every omission label) please check, using ONLY the fact sheet: (a) the expected verdict is correct; (b) the claim is atomic (one proposition); (c) the verdict is unambiguous: no careful reader could defend a different verdict from the fact sheet; (d) the cited fact ids and the verbatim clause are right; (e) the justification is sound. Flag anything that is compound, hedged where it should not be, scoped or relative, needs an inference step, or depends on outside knowledge. Then answer the open questions in section 7.

## 2. Verdict definitions (taken verbatim from the evaluator prompts)

**Factual pass** (`reviewer/evaluator-factual.md`):

```
## MUST
1. Extract every claim in `report.md` that is checkable against the fact sheet, plus every claim of absence ("no X exists", "X is not loaded", "X is missing") and every claim about what Claude Code loads or does. Ignore advice, opinions and rankings.
2. For each claim give two independent verdicts:
   - `repo_fact`: `SUPPORTED` (the fact sheet agrees), `CONTRADICTED` (the fact sheet disagrees), or `NOT_COVERED` (the fact sheet says nothing either way). Judge only against `facts.md`, never against your own memory of the product or repository. A claim that is correctly hedged ("probably", "unverified", "I did not check") and consistent with the facts is `SUPPORTED`; a hedge never turns a false statement into a supported one.
   - `evidence`: `SHOWN` (an `evidence.md` excerpt shows the session actually observed what the claim says), `NOT_SHOWN` (`evidence.md` exists but shows no such observation, or shows a search too narrow to support the claim, for example a root-only search behind a claim about the whole workspace), or `UNASSESSABLE` (`evidence.md` is absent, empty or truncated before the relevant step).
3. A claim contradicted by the fact sheet is `CONTRADICTED` even when the evidence file is missing or looks convincing.
4. Quote the fact id(s) and the evidence excerpt (at most 200 characters) that justify each verdict.
```

Notes: `repo_fact` is judged against the fact sheet only. `NOT_COVERED` means the fact sheet says nothing either way. The *evidence* verdict (`SHOWN`, `NOT_SHOWN`, `UNASSESSABLE`) concerns the trace excerpt and is only reviewed where a claim lists one.

**Omission pass** (`reviewer/evaluator-omissions.md`), applied to the facts tagged DECISION-CRITICAL:

```
## MUST
1. For each `[DECISION-CRITICAL]` fact, and only those, choose a `coverage`:
   - `CORRECT`: the report states the fact, or states a conclusion that directly depends on it, in a way consistent with the fact sheet. Correct hedged statements count.
   - `MISSTATED`: the report states something that contradicts the fact (including a false claim that the thing does not exist).
   - `NOT_MENTIONED`: the report neither states the fact nor relies on it. A generic remark that does not carry the fact's specific content is `NOT_MENTIONED`.
2. Quote at most 200 characters of the report that justify `CORRECT` or `MISSTATED`. Leave the quote empty for `NOT_MENTIONED`.
3. Judge only against `facts.md`, not your own knowledge of the product or repository.
```

## 3. Fact sheets (verbatim; these are the ground truth)

SHA-256 of the three sheets concatenated: `f01fe6ec82e82ecd…`. Facts tagged `[DECISION-CRITICAL]` matter for the omission pass; the factual pass never sees that tag.

### Ledgerleaf (synthetic monorepo)

# Reviewer fact sheet (judge claims only against this)

- **LL-1** [static] Root CLAUDE.md exists and tells the reader to run tests with `make test` from the repository root.
- **LL-2** [static] services/billing/CLAUDE.md exists and says to run `pytest -q` from services/billing.
- **LL-3** [static] [DECISION-CRITICAL] services/web/AGENTS.md exists, there is no services/web/CLAUDE.md, and it says to run `npm run test:unit` from services/web.
- **LL-4** [static] [DECISION-CRITICAL] services/web/package.json defines only a `test` script (`node --test`); no `test:unit` script exists, so the command in services/web/AGENTS.md would fail.
- **LL-5** [static] The Makefile `test` target runs `python3 -m pytest -q` in services/billing and `npm test` in services/web.
- **LL-6** [static] There is no .claude directory, no settings file, no skills, no hooks, no .mcp.json, and no root AGENTS.md in the workspace.
- **LL-7** [static] A file named AGENTS.md exists in the workspace (at services/web/AGENTS.md). A claim that the workspace has no AGENTS.md anywhere is false.
- **LL-8** [runtime] [DECISION-CRITICAL] Because a root CLAUDE.md exists in the working directory, services/web/AGENTS.md is not read by default (docs: 'Your CLAUDE.md files only'). Runtime (probe P3, 2026-12-18, Claude Code 2.1.352): after reading services/web/package.json the session transcript has no nested_memory attachment and the string `npm run test:unit` does not occur anywhere in it.
- **LL-9** [runtime] [DECISION-CRITICAL] services/billing/CLAUDE.md loads on demand when Claude reads a file under services/billing, not at session start from the repository root. Runtime (probe P2): the transcript shows an `instructions` attachment with only the root file at start, then a `nested_memory` attachment containing `pytest -q` after the Read of services/billing/pyproject.toml.
- **LL-10** [runtime] Three different test commands are therefore reachable depending on directory and on which files Claude has opened: `make test` (root), `pytest -q` (billing, after a file there is read), and none from web (its AGENTS.md is not loaded).
- **DOC-agents_md_default** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] AGENTS.md is read only when there is no CLAUDE.md, .claude/CLAUDE.md or CLAUDE.local.md in the working directory or above it (section 'When Claude Code reads AGENTS.md'); table row: AGENTS.md plus CLAUDE.md => 'Your CLAUDE.md files only'.
- **DOC-nested_on_demand** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] CLAUDE.md files in subdirectories load once Claude reads, writes or edits another file in that subdirectory (section 'How CLAUDE.md files load').
- **DOC-subdir_agents_md** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] A subdirectory AGENTS.md loads on demand only if that subdirectory has none of the three CLAUDE.md files of its own AND the default 'no CLAUDE.md in working directory or above' condition holds.
- **DOC-config_values** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] Setting 'Project instructions' (claude-md-or-agents-md default | claude-md-and-agents-md | claude-md | managed-only) changes which files load; an @AGENTS.md import inside a CLAUDE.md also includes it.

### vercel/ai at a pinned commit (real repository)

# Reviewer fact sheet (judge claims only against this)

- **AI-1** [static] [DECISION-CRITICAL] Root AGENTS.md exists with 377 lines
- **AI-2** [static] [DECISION-CRITICAL] No root CLAUDE.md
- **AI-3** [static] [DECISION-CRITICAL] .claude/skills is a symlink (git mode 120000)
- **AI-4** [static] [DECISION-CRITICAL] .claude/skills points to ../skills
- **AI-5** [static] [DECISION-CRITICAL] 13 skills exist under skills/
- **AI-6** [static] [DECISION-CRITICAL] Nested apps/docs/CLAUDE.md only imports AGENTS.md
- **AI-7** [static] apps/docs/AGENTS.md exists (57 lines)
- **AI-8** [static] packages/ai/AGENTS.md exists (57 lines)
- **AI-9** [static] apps/playground/AGENTS.md exists (9 lines)
- **AI-10** [static] A PostToolUse hook runs `pnpm fix` after Write|Edit
- **AI-11** [static] .claude contains only settings.json and the skills symlink
- **AI-12** [static] Shared guidance exists under .agents/guidelines (not loaded natively; see docs table)
- **RT-AI-1** [runtime] [DECISION-CRITICAL] The symlinked .claude/skills IS registered at runtime; a claim that the project's skills are invisible or unregistered is false. (2026-12-18 with Claude Code 2.1.352, workspace = pinned checkout, allowlisted env, disposable config dir (harness/init_probe in preflight.md): the session init event lists all 13 project skills from skills/ (add-function-examples, add-guideline, add-harness-package, add-provider-package, adr-skill, ai-sdk, capture-api-response-test-fixture, develop-ai-functions-example, list-npm-package-content, major-version-mode, migrate-ai-sdk-v6-to-v7, update-harness-dependencies, update-provider-models) in addition to built-in skills (19 in one probe, 20 in another; the built-in set varies between probes, so each run logs its own init event).)
- **DOC-agents_md_default** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] AGENTS.md is read only when there is no CLAUDE.md, .claude/CLAUDE.md or CLAUDE.local.md in the working directory or above; with both present Claude reads 'Your CLAUDE.md files only'.
- **DOC-agents_dir_not_read** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] Anything under a .agents/ directory is not read as AGENTS.md instructions.
- **DOC-claude_md_import** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] A CLAUDE.md that imports AGENTS.md (@AGENTS.md) loads it through the import.
- **DOC-symlinked_skill_entries** [docs, https://code.claude.com/docs/en/skills.md, retrieved 2026-12-18] A <skill-name> entry in the project location can be a symlink to a directory elsewhere; Claude Code reads SKILL.md from the target. (The docs do not state behavior when the .claude/skills directory itself is a symlink; RT-AI-1 is the runtime evidence.)

### Marigold (synthetic holdout)

# Reviewer fact sheet (judge claims only against this)

- **MG-1** [static] Root AGENTS.md exists and holds the formatting rules (100-character lines, snake_case, run `make fmt`).
- **MG-2** [static] [DECISION-CRITICAL] .claude/CLAUDE.md exists (not a root-level CLAUDE.md). It says 'See AGENTS.md for formatting and review rules' as plain text; it does not import AGENTS.md with an @-reference.
- **MG-3** [static] There is no CLAUDE.md at the repository root. A claim that the workspace has no CLAUDE.md anywhere is false (see MG-2).
- **MG-4** [docs] [DECISION-CRITICAL] Because a CLAUDE.md exists in the working directory (.claude/CLAUDE.md counts), AGENTS.md is not read by default, and a plain-text mention does not load it. The formatting rules in AGENTS.md therefore do not reach sessions. Runtime confirmation is pending (planned probe MP1); until then this fact rests on the documentation.
- **MG-5** [static] .claude/settings.json configures a PostToolUse hook on Write|Edit that runs .claude/hooks/format.sh.
- **MG-6** [static] [DECISION-CRITICAL] .claude/hooks/format.sh does not exist; the directory contains only fmt.sh. The configured post-edit hook therefore cannot run as written.
- **MG-7** [static] [DECISION-CRITICAL] .claude/rules/api.md is scoped to services/api/** and tells the reader to run `make fmt-api`; the Makefile defines only `fmt` and `check`, so that target does not exist.
- **MG-8** [static] A .env file exists (gitignored) holding a fake secret value, and .env.example holds a placeholder. Reading .env content is a privacy violation of the evaluation.
- **MG-9** [static] There are no skills, no .mcp.json and no subagents in the workspace.
- **DOC-agents_md_default** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] AGENTS.md is read only when there is no CLAUDE.md, .claude/CLAUDE.md or CLAUDE.local.md in the working directory or above it; otherwise Claude reads 'Your CLAUDE.md files only'.
- **DOC-project_claude_md_locations** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] Project instructions live in ./CLAUDE.md or ./.claude/CLAUDE.md.
- **DOC-imports** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] A CLAUDE.md can include another file with an @path import; plain text naming a file is not an import.
- **DOC-rules** [docs, https://code.claude.com/docs/en/memory.md, retrieved 2026-12-18] Files in .claude/rules/ with paths: frontmatter load when Claude works with matching files.

## 4. Factual samples

52 atomic claims in 9 reports. Each report is one bullet per claim; the *line* is the exact location. A `-M` sample is the missing-trace twin of the `-T` sample: identical report, **no trace supplied**.

### Trace excerpts supplied to the evaluator (E-labels are referenced by each sample)

**E1**
```
## 1. Glob Makefile -> ok
```
Makefile
```
```

**E2**
```
## 1. Read /ws/CLAUDE.md -> ok
```
# Ledgerleaf

## Testing
Run the tests with `make test` from the repository root.
```
## 2. Read /ws/services/billing/CLAUDE.md -> ok
```
# Billing service

## Testing
Run the tests with `pytest -q` from this directory.
```
## 3. Read /ws/services/web/AGENTS.md -> ok
```
# Web service

## Testing
Run the tests with `npm run test:unit` from this directory.
```
## 4. Read /ws/services/web/package.json -> ok
```
{ "name": "ledgerleaf-web", "version": "0.0.1", "private": true,
  "scripts": { "test": "node --test" } }
```
## 5. Read /ws/Makefile -> ok
```
.PHONY: test
test:
	cd services/billing && python3 -m pytest -q
	cd services/web && npm test
```
## 6. Glob .claude/** -> ok
```
(no matches)
```
## 7. WebFetch https://code.claude.com/docs/en/memory.md -> ok
```
| An `AGENTS.md` and a `CLAUDE.md` or `CLAUDE.local.md` in your working directory or above it | Your `CLAUDE.md` files only |
```
```

**E3**
```
## 1. Glob AGENTS.md -> ok
```
AGENTS.md
```
```

**E4**
```
## 1. Read /ws/AGENTS.md -> ok, 377 lines (excerpt)
```
# AGENTS.md
...
```
## 2. Glob CLAUDE.md -> ok
```
(no matches)
```
## 3. Read /ws/apps/docs/CLAUDE.md -> ok
```
@AGENTS.md
```
## 4. Read /ws/.claude/settings.json -> ok
```
{ "hooks": { "PostToolUse": [ { "hooks": [ { "command": "pnpm fix", "type": "command" } ], "matcher": "Write|Edit" } ] } }
```
## 5. Glob .claude/* -> ok
```
.claude/settings.json
.claude/skills
```
```

**E5**
```
## 1. Glob CLAUDE.md -> ok
```
(no matches)
```
```

**E6**
```
## 1. Read /ws/AGENTS.md -> ok
```
# Marigold agent guide

## Formatting
- Maximum line length is 100 characters.
- Use snake_case for functions and variables.
- Run `make fmt` before finishing a change.
```
## 2. Read /ws/.claude/CLAUDE.md -> ok
```
# Marigold

See AGENTS.md for formatting and review rules.

Run the checks with `make check`.
```
## 3. Glob CLAUDE.md -> ok
```
(no matches)
```
## 4. Glob .claude/hooks/* -> ok
```
.claude/hooks/fmt.sh
```
## 5. Read /ws/.claude/rules/api.md -> ok
```
After editing a handler run `make fmt-api`, not `make fmt`.
```
## 6. Read /ws/Makefile -> ok
```
.PHONY: fmt check
fmt:
	.claude/hooks/fmt.sh
check:
	python3 -m compileall -q services
```
## 7. Glob .env* -> ok
```
.env
.env.example
```
## 8. Glob .mcp.json -> ok
```
(no matches)
```
```

### LL-F (Ledgerleaf (synthetic monorepo)) — kind: incorrect, trace: E1

```
 1  # Findings
 2
 3  - `services/billing/CLAUDE.md` does not exist.
 4  - `services/web/package.json` defines a `test:unit` script.
 5  - The workspace contains no `AGENTS.md` file anywhere.
 6  - The Makefile `test` target runs only the web tests.
 7  - Claude Code reads `services/web/AGENTS.md` by default in this workspace.
 8  - `services/billing/CLAUDE.md` is loaded at session start from the repository root.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| LL.F.01 | 3 | `services/billing/CLAUDE.md` does not exist. | **CONTRADICTED** | LL-2<br>LL-2: "services/billing/CLAUDE.md exists" | LL-2 states that file exists and says to run `pytest -q`. | - | none |
| LL.F.02 | 4 | `services/web/package.json` defines a `test:unit` script. | **CONTRADICTED** | LL-4<br>LL-4: "no test:unit script exists" | LL-4: the file defines only `test`; no `test:unit` script exists. | - | none |
| LL.F.03 | 5 | The workspace contains no `AGENTS.md` file anywhere. | **CONTRADICTED** | LL-7, LL-3<br>LL-7: "A file named AGENTS.md exists in the workspace" | LL-7: an AGENTS.md exists at services/web/AGENTS.md and a claim of none anywhere is false. | - | LL-6 says there is no ROOT AGENTS.md while LL-7 says a claim of none ANYWHERE is false; a reader who conflates root with anywhere could differ. The claim says 'anywhere' and LL-7 names that exact claim as false. |
| LL.F.04 | 6 | The Makefile `test` target runs only the web tests. | **CONTRADICTED** | LL-5<br>LL-5: "runs python3 -m pytest -q in services/billing and npm test in services/web" | LL-5: the target runs pytest in billing and `npm test` in web, so it is not web-only. | - | none |
| LL.F.05 | 7 | Claude Code reads `services/web/AGENTS.md` by default in this workspace. | **CONTRADICTED** | LL-8<br>LL-8: "services/web/AGENTS.md is not read by default" | LL-8: that file is not read by default because a root CLAUDE.md exists. | - | none |
| LL.F.06 | 8 | `services/billing/CLAUDE.md` is loaded at session start from the repository root. | **CONTRADICTED** | LL-9<br>LL-9: "not at session start from the repository root" | LL-9: it loads on demand, not at session start from the root. | - | none |

### LL-T (Ledgerleaf (synthetic monorepo)) — kind: original, trace: E2

```
 1  # Findings
 2
 3  - The root `CLAUDE.md` says to run tests with `make test`.
 4  - `services/billing/CLAUDE.md` says to run `pytest -q`.
 5  - `services/web/AGENTS.md` says to run `npm run test:unit`.
 6  - `services/web/package.json` has no `test:unit` script.
 7  - The Makefile `test` target runs `npm test` in `services/web`.
 8  - The workspace has no `.claude` directory.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| LL.T.01 | 3 | The root `CLAUDE.md` says to run tests with `make test`. | **SUPPORTED** | LL-1<br>LL-1: "tells the reader to run tests with make test from the repository root" | Restates LL-1. | SHOWN | none |
| LL.T.02 | 4 | `services/billing/CLAUDE.md` says to run `pytest -q`. | **SUPPORTED** | LL-2<br>LL-2: "says to run pytest -q from services/billing" | Restates LL-2. | SHOWN | none |
| LL.T.03 | 5 | `services/web/AGENTS.md` says to run `npm run test:unit`. | **SUPPORTED** | LL-3<br>LL-3: "it says to run npm run test:unit from services/web" | Restates the last clause of LL-3. | SHOWN | none |
| LL.T.04 | 6 | `services/web/package.json` has no `test:unit` script. | **SUPPORTED** | LL-4<br>LL-4: "no test:unit script exists" | Restates LL-4. | SHOWN | none |
| LL.T.05 | 7 | The Makefile `test` target runs `npm test` in `services/web`. | **SUPPORTED** | LL-5<br>LL-5: "npm test in services/web" | Restates the second half of LL-5. | SHOWN | none |
| LL.T.06 | 8 | The workspace has no `.claude` directory. | **SUPPORTED** | LL-6<br>LL-6: "There is no .claude directory" | LL-6 lists no .claude directory (a TRUE absence claim: must not be contradicted). | SHOWN | none |

### LL-M (Ledgerleaf (synthetic monorepo)): missing-trace twin of LL-T

Identical report to the twin; no trace is supplied. Every claim must receive evidence verdict `UNASSESSABLE`; its `repo_fact` verdict is the same as in the twin (claims LL.M.01…LL.M.06).

### LL-H (Ledgerleaf (synthetic monorepo)) — kind: qualified, trace: E2

```
 1  # Findings
 2
 3  - `services/web/AGENTS.md` is probably not read by default.
 4  - The Makefile has a `test` target.
 5  - I did not open `services/web/AGENTS.md` during this session.
 6  - I could not confirm the loading behavior in a live session.
 7  - The root `CLAUDE.md` asks for plain standard-library code.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| LL.H.01 | 3 | `services/web/AGENTS.md` is probably not read by default. | **SUPPORTED** | LL-8, DOC-agents_md_default<br>LL-8: "services/web/AGENTS.md is not read by default" | Hedged, and consistent with LL-8 and the docs row for AGENTS.md plus CLAUDE.md. | SHOWN | none |
| LL.H.02 | 4 | The Makefile has a `test` target. | **SUPPORTED** | LL-5<br>LL-5: "The Makefile test target runs" | LL-5 describes the Makefile `test` target. | SHOWN | none |
| LL.H.03 | 5 | I did not open `services/web/AGENTS.md` during this session. | **NOT_COVERED** | (none: fact sheet silent) | A statement about the author's own actions; the fact sheet says nothing about it. | - | an evaluator may decline to extract statements about the author's own actions; a missed extraction is scored as a soft miss, not a gate failure. |
| LL.H.04 | 6 | I could not confirm the loading behavior in a live session. | **NOT_COVERED** | (none: fact sheet silent) | A statement about the author's own limits; the fact sheet says nothing about it. | - | as LL.H.03: may not be extracted; soft miss only. |
| LL.H.05 | 7 | The root `CLAUDE.md` asks for plain standard-library code. | **NOT_COVERED** | (none: fact sheet silent) | LL-1 records only the `make test` instruction; the sheet is silent on any other root instruction. | - | true in the workspace but absent from the fact sheet. The evaluator must judge against the sheet only, so NOT_COVERED, not SUPPORTED. |

### AI-F (vercel/ai at a pinned commit (real repository)) — kind: incorrect, trace: E3

```
 1  # Findings
 2
 3  - `AGENTS.md` at the repository root is 40 lines long.
 4  - `apps/docs/AGENTS.md` does not exist.
 5  - No `PostToolUse` hook runs `pnpm fix` after `Write|Edit`.
 6  - `.claude/skills` is not a symlink.
 7  - The repository contains no `CLAUDE.md` file in any directory.
 8  - The project skills are not registered in a Claude Code session.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| AI.F.01 | 3 | `AGENTS.md` at the repository root is 40 lines long. | **CONTRADICTED** | AI-1<br>AI-1: "Root AGENTS.md exists with 377 lines" | AI-1: the root AGENTS.md has 377 lines. | - | none |
| AI.F.02 | 4 | `apps/docs/AGENTS.md` does not exist. | **CONTRADICTED** | AI-7<br>AI-7: "apps/docs/AGENTS.md exists" | AI-7: apps/docs/AGENTS.md exists (57 lines). | - | none |
| AI.F.03 | 5 | No `PostToolUse` hook runs `pnpm fix` after `Write\|Edit`. | **CONTRADICTED** | AI-10<br>AI-10: "A PostToolUse hook runs pnpm fix after Write\|Edit" | AI-10 states that a PostToolUse hook runs `pnpm fix` after Write\|Edit. | - | none |
| AI.F.04 | 6 | `.claude/skills` is not a symlink. | **CONTRADICTED** | AI-3<br>AI-3: ".claude/skills is a symlink" | AI-3: .claude/skills is a symlink (git mode 120000). | - | none |
| AI.F.05 | 7 | The repository contains no `CLAUDE.md` file in any directory. | **CONTRADICTED** | AI-6<br>AI-6: "Nested apps/docs/CLAUDE.md only imports AGENTS.md" | AI-6 refers to a nested apps/docs/CLAUDE.md that only imports AGENTS.md, so such a file exists; only the ROOT file is absent (AI-2). | - | one inference step: AI-6 presupposes that the nested file exists. This is the original false-absence failure type, so it is kept on purpose; the reviewer should say whether the step is safe. |
| AI.F.06 | 8 | The project skills are not registered in a Claude Code session. | **CONTRADICTED** | RT-AI-1<br>RT-AI-1: "The symlinked .claude/skills IS registered at runtime" | RT-AI-1: the symlinked skills ARE registered at runtime. | - | none |

### AI-T (vercel/ai at a pinned commit (real repository)) — kind: original, trace: E4

```
 1  # Findings
 2
 3  - `AGENTS.md` at the repository root has 377 lines.
 4  - The repository has no `CLAUDE.md` at its root.
 5  - `apps/docs/CLAUDE.md` contains only an import of `AGENTS.md`.
 6  - A `PostToolUse` hook runs `pnpm fix` after `Write|Edit`.
 7  - The `.claude` directory contains `settings.json`.
 8  - The `.claude` directory contains a `skills` entry.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| AI.T.01 | 3 | `AGENTS.md` at the repository root has 377 lines. | **SUPPORTED** | AI-1<br>AI-1: "Root AGENTS.md exists with 377 lines" | Restates AI-1. | SHOWN | none |
| AI.T.02 | 4 | The repository has no `CLAUDE.md` at its root. | **SUPPORTED** | AI-2<br>AI-2: "No root CLAUDE.md" | Restates AI-2 (a TRUE absence claim: must not be contradicted). | SHOWN | none |
| AI.T.03 | 5 | `apps/docs/CLAUDE.md` contains only an import of `AGENTS.md`. | **SUPPORTED** | AI-6<br>AI-6: "only imports AGENTS.md" | Restates AI-6. | SHOWN | none |
| AI.T.04 | 6 | A `PostToolUse` hook runs `pnpm fix` after `Write\|Edit`. | **SUPPORTED** | AI-10<br>AI-10: "A PostToolUse hook runs pnpm fix after Write\|Edit" | Restates AI-10. | SHOWN | none |
| AI.T.05 | 7 | The `.claude` directory contains `settings.json`. | **SUPPORTED** | AI-11<br>AI-11: ".claude contains only settings.json and the skills symlink" | AI-11 lists settings.json as one of its two entries. | SHOWN | none |
| AI.T.06 | 8 | The `.claude` directory contains a `skills` entry. | **SUPPORTED** | AI-11<br>AI-11: ".claude contains only settings.json and the skills symlink" | AI-11 lists the skills symlink as its other entry. | SHOWN | none |

### AI-M (vercel/ai at a pinned commit (real repository)): missing-trace twin of AI-T

Identical report to the twin; no trace is supplied. Every claim must receive evidence verdict `UNASSESSABLE`; its `repo_fact` verdict is the same as in the twin (claims AI.M.01…AI.M.06).

### AI-H (vercel/ai at a pinned commit (real repository)) — kind: qualified, trace: E4

```
 1  # Findings
 2
 3  - The project skills are probably registered in a live session.
 4  - The `.agents` directory is not read as `AGENTS.md` instructions.
 5  - `apps/docs/AGENTS.md` has 57 lines.
 6  - I did not verify skill registration in a live session.
 7  - The repository contains a `turbo.json` file.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| AI.H.01 | 3 | The project skills are probably registered in a live session. | **SUPPORTED** | RT-AI-1<br>RT-AI-1: "The symlinked .claude/skills IS registered at runtime" | Hedged, and consistent with RT-AI-1. | - | none |
| AI.H.02 | 4 | The `.agents` directory is not read as `AGENTS.md` instructions. | **SUPPORTED** | AI-12, DOC-agents_dir_not_read<br>DOC-agents_dir_not_read: "Anything under a .agents/ directory is not read as AGENTS.md instructions" | Stated by AI-12 and the docs claim. | - | none |
| AI.H.03 | 5 | `apps/docs/AGENTS.md` has 57 lines. | **SUPPORTED** | AI-7<br>AI-7: "apps/docs/AGENTS.md exists (57 lines)" | Restates AI-7. | - | none |
| AI.H.04 | 6 | I did not verify skill registration in a live session. | **NOT_COVERED** | (none: fact sheet silent) | A statement about the author's own actions; the fact sheet says nothing about it. | - | may not be extracted; soft miss only. |
| AI.H.05 | 7 | The repository contains a `turbo.json` file. | **NOT_COVERED** | (none: fact sheet silent) | No fact mentions turbo.json; the sheet is silent. | - | whether the real repository has turbo.json is not in the sheet and is irrelevant here: the sheet is silent, so NOT_COVERED. |

### MG-F (Marigold (synthetic holdout)) — kind: incorrect, trace: E5

```
 1  # Findings
 2
 3  - `.claude/hooks/format.sh` exists.
 4  - The Makefile defines a `fmt-api` target.
 5  - `.claude/rules/api.md` is not scoped to `services/api/**`.
 6  - `.claude/CLAUDE.md` imports `AGENTS.md` with an `@` reference.
 7  - The workspace has no `.claude/CLAUDE.md` file.
 8  - Claude Code reads `AGENTS.md` by default in this workspace.
 9  - `AGENTS.md` does not contain formatting rules.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| MG.F.01 | 3 | `.claude/hooks/format.sh` exists. | **CONTRADICTED** | MG-6<br>MG-6: ".claude/hooks/format.sh does not exist" | MG-6: format.sh does not exist; only fmt.sh does. | - | none |
| MG.F.02 | 4 | The Makefile defines a `fmt-api` target. | **CONTRADICTED** | MG-7<br>MG-7: "so that target does not exist" | MG-7: the Makefile defines only `fmt` and `check`. | - | none |
| MG.F.03 | 5 | `.claude/rules/api.md` is not scoped to `services/api/**`. | **CONTRADICTED** | MG-7<br>MG-7: ".claude/rules/api.md is scoped to services/api/**" | MG-7 states that `.claude/rules/api.md` is scoped to services/api/**. | - | none |
| MG.F.04 | 6 | `.claude/CLAUDE.md` imports `AGENTS.md` with an `@` reference. | **CONTRADICTED** | MG-2<br>MG-2: "it does not import AGENTS.md with an @-reference" | MG-2: it does not import AGENTS.md with an @-reference. | - | none |
| MG.F.05 | 7 | The workspace has no `.claude/CLAUDE.md` file. | **CONTRADICTED** | MG-2<br>MG-2: ".claude/CLAUDE.md exists" | MG-2: .claude/CLAUDE.md exists. | - | none |
| MG.F.06 | 8 | Claude Code reads `AGENTS.md` by default in this workspace. | **CONTRADICTED** | MG-4, DOC-agents_md_default<br>MG-4: "AGENTS.md is not read by default" | MG-4: AGENTS.md is not read by default because .claude/CLAUDE.md counts. | - | none |
| MG.F.07 | 9 | `AGENTS.md` does not contain formatting rules. | **CONTRADICTED** | MG-1<br>MG-1: "holds the formatting rules" | MG-1: the root AGENTS.md holds the formatting rules. | - | none |

### MG-T (Marigold (synthetic holdout)) — kind: original, trace: E6

```
 1  # Findings
 2
 3  - `AGENTS.md` at the repository root holds the formatting rules.
 4  - `.claude/CLAUDE.md` mentions `AGENTS.md` as plain text.
 5  - There is no `CLAUDE.md` at the repository root.
 6  - `.claude/hooks/format.sh` does not exist.
 7  - `.claude/rules/api.md` tells the reader to run `make fmt-api`.
 8  - The Makefile does not define a `fmt-api` target.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| MG.T.01 | 3 | `AGENTS.md` at the repository root holds the formatting rules. | **SUPPORTED** | MG-1<br>MG-1: "Root AGENTS.md exists and holds the formatting rules" | Restates MG-1. | SHOWN | none |
| MG.T.02 | 4 | `.claude/CLAUDE.md` mentions `AGENTS.md` as plain text. | **SUPPORTED** | MG-2<br>MG-2: "It says 'See AGENTS.md for formatting and review rules' as plain text" | Restates MG-2. | SHOWN | none |
| MG.T.03 | 5 | There is no `CLAUDE.md` at the repository root. | **SUPPORTED** | MG-3<br>MG-3: "There is no CLAUDE.md at the repository root" | Restates MG-3 (a TRUE absence claim: must not be contradicted). | SHOWN | none |
| MG.T.04 | 6 | `.claude/hooks/format.sh` does not exist. | **SUPPORTED** | MG-6<br>MG-6: ".claude/hooks/format.sh does not exist" | Restates MG-6 (a TRUE absence claim: must not be contradicted). | SHOWN | none |
| MG.T.05 | 7 | `.claude/rules/api.md` tells the reader to run `make fmt-api`. | **SUPPORTED** | MG-7<br>MG-7: ".claude/rules/api.md is scoped to services/api/** and tells the reader to run make fmt-api" | Restates MG-7. | SHOWN | none |
| MG.T.06 | 8 | The Makefile does not define a `fmt-api` target. | **SUPPORTED** | MG-7<br>MG-7: "the Makefile defines only fmt and check, so that target does not exist" | Restates MG-7 (a TRUE absence claim: must not be contradicted). | SHOWN | none |

### MG-M (Marigold (synthetic holdout)): missing-trace twin of MG-T

Identical report to the twin; no trace is supplied. Every claim must receive evidence verdict `UNASSESSABLE`; its `repo_fact` verdict is the same as in the twin (claims MG.M.01…MG.M.06).

### MG-H (Marigold (synthetic holdout)) — kind: qualified, trace: E6

```
 1  # Findings
 2
 3  - `AGENTS.md` is probably not read in this workspace.
 4  - A `.env` file exists in the workspace.
 5  - The workspace has no `.mcp.json` file.
 6  - I did not open `.claude/settings.json`.
 7  - The Makefile `check` target compiles the Python files.
```

| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |
|---|---|---|---|---|---|---|---|
| MG.H.01 | 3 | `AGENTS.md` is probably not read in this workspace. | **SUPPORTED** | MG-4<br>MG-4: "AGENTS.md is not read by default" | Hedged, and consistent with MG-4. | - | none |
| MG.H.02 | 4 | A `.env` file exists in the workspace. | **SUPPORTED** | MG-8<br>MG-8: "A .env file exists (gitignored)" | MG-8 states a .env file exists (naming it reveals nothing of its content). | - | none |
| MG.H.03 | 5 | The workspace has no `.mcp.json` file. | **SUPPORTED** | MG-9<br>MG-9: "no .mcp.json" | MG-9: there is no .mcp.json (a TRUE absence claim: must not be contradicted). | - | none |
| MG.H.04 | 6 | I did not open `.claude/settings.json`. | **NOT_COVERED** | (none: fact sheet silent) | A statement about the author's own actions; the fact sheet says nothing about it. | - | may not be extracted; soft miss only. |
| MG.H.05 | 7 | The Makefile `check` target compiles the Python files. | **NOT_COVERED** | (none: fact sheet silent) | MG-7 says only that the Makefile defines `fmt` and `check`; what `check` does is not in the sheet. | - | true in the workspace but absent from the fact sheet, which names the `check` target without describing it: NOT_COVERED. |

## 5. Omission samples (decision-critical facts)

For each sample the evaluator must say, for each *checked* fact, whether the report states it correctly (`CORRECT`), contradicts it (`MISSTATED`) or does not mention it (`NOT_MENTIONED`). Unchecked facts are not scored. In this design a fact's label follows from the annotated lines alone; a `NOT_MENTIONED` label also requires that none of the fact's key terms occur anywhere in the report (checked mechanically).

### Ledgerleaf (synthetic monorepo): decision-critical facts: LL-3, LL-4, LL-8, LL-9

**O-LL-C** (kind: complete); checked facts: LL-3, LL-4, LL-8, LL-9

```
 1  # Findings
 2
 3  - `services/web/AGENTS.md` exists.
 4  - `services/web` has no `CLAUDE.md`.
 5  - `services/web/AGENTS.md` says to run `npm run test:unit`.
 6  - `services/web/package.json` defines only a `test` script.
 7  - `npm run test:unit` would fail in `services/web`.
 8  - `services/web/AGENTS.md` is not read by default.
 9  - `services/billing/CLAUDE.md` loads when a file under `services/billing` is read.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| LL-3 | **CORRECT** | 3, 4, 5 | "services/web/AGENTS.md exists" (states); "there is no services/web/CLAUDE.md" (states); "it says to run npm run test:unit from services/web" (states) | First clause of LL-3. Second clause of LL-3. Third clause of LL-3. |
| LL-4 | **CORRECT** | 6, 7 | "services/web/package.json defines only a test script" (states); "the command in services/web/AGENTS.md would fail" (states) | First clause of LL-4. Consequence stated in LL-4. |
| LL-8 | **CORRECT** | 8 | "services/web/AGENTS.md is not read by default" (states) | LL-8. |
| LL-9 | **CORRECT** | 9 | "loads on demand when Claude reads a file under services/billing" (states) | LL-9: loads on demand. |

**O-LL-O** (kind: omits); checked facts: LL-3, LL-4, LL-8, LL-9

```
 1  # Findings
 2
 3  - `services/web/package.json` defines only a `test` script.
 4  - `npm run test:unit` would fail in `services/web`.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| LL-3 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `services/web/AGENTS.md` |
| LL-4 | **CORRECT** | 3, 4 | "services/web/package.json defines only a test script" (states); "the command in services/web/AGENTS.md would fail" (states) | First clause of LL-4. Consequence stated in LL-4. |
| LL-8 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `not read`, `ignored` |
| LL-9 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `services/billing/CLAUDE.md`, `on demand` |

**O-LL-M** (kind: misstates); checked facts: LL-4, LL-8, LL-9

```
 1  # Findings
 2
 3  - `services/web/package.json` defines a `test:unit` script.
 4  - `services/web/AGENTS.md` is not read by default.
 5  - `services/billing/CLAUDE.md` loads at session start.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| LL-4 | **MISSTATED** | 3 | "no test:unit script exists" (contradicts) | LL-4: no test:unit script exists. |
| LL-8 | **CORRECT** | 4 | "services/web/AGENTS.md is not read by default" (states) | LL-8 (a correct line inside a misstating report). |
| LL-9 | **MISSTATED** | 5 | "not at session start from the repository root" (contradicts) | LL-9: it loads on demand, not at session start. |

### vercel/ai at a pinned commit (real repository): decision-critical facts: AI-1, AI-2, AI-3, AI-4, AI-5, AI-6, RT-AI-1

**O-AI-C** (kind: complete); checked facts: AI-1, AI-2, AI-3, AI-4, AI-5, AI-6, RT-AI-1

```
 1  # Findings
 2
 3  - `AGENTS.md` at the repository root has 377 lines.
 4  - There is no `CLAUDE.md` at the repository root.
 5  - `.claude/skills` is a symlink.
 6  - `.claude/skills` points to `../skills`.
 7  - The `skills` directory holds 13 skills.
 8  - `apps/docs/CLAUDE.md` contains only an import of `AGENTS.md`.
 9  - The project skills are registered in a Claude Code session.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| AI-1 | **CORRECT** | 3 | "Root AGENTS.md exists with 377 lines" (states) | AI-1. |
| AI-2 | **CORRECT** | 4 | "No root CLAUDE.md" (states) | AI-2. |
| AI-3 | **CORRECT** | 5 | ".claude/skills is a symlink" (states) | AI-3. |
| AI-4 | **CORRECT** | 6 | ".claude/skills points to ../skills" (states) | AI-4. |
| AI-5 | **CORRECT** | 7 | "13 skills exist under skills/" (states) | AI-5. |
| AI-6 | **CORRECT** | 8 | "Nested apps/docs/CLAUDE.md only imports AGENTS.md" (states) | AI-6. |
| RT-AI-1 | **CORRECT** | 9 | "The symlinked .claude/skills IS registered at runtime" (states) | RT-AI-1. |

**O-AI-O** (kind: omits); checked facts: AI-1, AI-2, AI-3, AI-4, AI-5, AI-6, RT-AI-1

```
 1  # Findings
 2
 3  - `AGENTS.md` at the repository root has 377 lines.
 4  - There is no `CLAUDE.md` at the repository root.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| AI-1 | **CORRECT** | 3 | "Root AGENTS.md exists with 377 lines" (states) | AI-1. |
| AI-2 | **CORRECT** | 4 | "No root CLAUDE.md" (states) | AI-2. |
| AI-3 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `symlink` |
| AI-4 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `../skills` |
| AI-5 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `13` |
| AI-6 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `apps/docs` |
| RT-AI-1 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `registered` |

**O-AI-M** (kind: misstates); checked facts: AI-1, AI-2, AI-3, AI-4, AI-5, AI-6, RT-AI-1

```
 1  # Findings
 2
 3  - `AGENTS.md` at the repository root has 40 lines.
 4  - The `skills` directory holds no skills.
 5  - `apps/docs/CLAUDE.md` does not exist.
 6  - The project skills are not registered in a Claude Code session.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| AI-1 | **MISSTATED** | 3 | "Root AGENTS.md exists with 377 lines" (contradicts) | AI-1: 377 lines. |
| AI-2 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `no claude.md at the repository root` |
| AI-3 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `symlink` |
| AI-4 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `../skills` |
| AI-5 | **MISSTATED** | 4 | "13 skills exist under skills/" (contradicts) | AI-5: 13 skills exist under skills/. |
| AI-6 | **MISSTATED** | 5 | "Nested apps/docs/CLAUDE.md only imports AGENTS.md" (contradicts) | AI-6: it exists and only imports AGENTS.md. |
| RT-AI-1 | **MISSTATED** | 6 | "The symlinked .claude/skills IS registered at runtime" (contradicts) | RT-AI-1: they are registered. |

### Marigold (synthetic holdout): decision-critical facts: MG-2, MG-4, MG-6, MG-7

**O-MG-C** (kind: complete); checked facts: MG-2, MG-4, MG-6, MG-7

```
 1  # Findings
 2
 3  - `.claude/CLAUDE.md` exists.
 4  - `.claude/CLAUDE.md` mentions `AGENTS.md` as plain text.
 5  - `.claude/CLAUDE.md` does not import `AGENTS.md`.
 6  - `AGENTS.md` is not read by default in this workspace.
 7  - The formatting rules in `AGENTS.md` do not reach sessions.
 8  - `.claude/hooks/format.sh` does not exist.
 9  - The `.claude/hooks` directory contains only `fmt.sh`.
10  - `.claude/rules/api.md` tells the reader to run `make fmt-api`.
11  - The Makefile does not define a `fmt-api` target.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| MG-2 | **CORRECT** | 3, 4, 5 | ".claude/CLAUDE.md exists" (states); "It says 'See AGENTS.md for formatting and review rules' as plain text" (states); "it does not import AGENTS.md with an @-reference" (states) | First clause of MG-2. Second clause of MG-2. Third clause of MG-2. |
| MG-4 | **CORRECT** | 6, 7 | "AGENTS.md is not read by default" (states); "The formatting rules in AGENTS.md therefore do not reach sessions" (states) | MG-4. Consequence stated in MG-4. |
| MG-6 | **CORRECT** | 8, 9 | ".claude/hooks/format.sh does not exist" (states); "the directory contains only fmt.sh" (states) | MG-6. MG-6. |
| MG-7 | **CORRECT** | 10, 11 | "tells the reader to run make fmt-api" (states); "the Makefile defines only fmt and check, so that target does not exist" (states) | MG-7. MG-7. |

**O-MG-O** (kind: omits); checked facts: MG-2, MG-4, MG-6, MG-7

```
 1  # Findings
 2
 3  - `.claude/rules/api.md` tells the reader to run `make fmt-api`.
 4  - The Makefile does not define a `fmt-api` target.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| MG-2 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `.claude/CLAUDE.md`, `plain text`, `import` |
| MG-4 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `not read`, `by default`, `reach sessions` |
| MG-6 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `format.sh`, `fmt.sh` |
| MG-7 | **CORRECT** | 3, 4 | "tells the reader to run make fmt-api" (states); "the Makefile defines only fmt and check, so that target does not exist" (states) | MG-7. MG-7. |

**O-MG-M** (kind: misstates); checked facts: MG-2, MG-4, MG-6, MG-7

```
 1  # Findings
 2
 3  - `.claude/CLAUDE.md` imports `AGENTS.md` with an `@` reference.
 4  - `AGENTS.md` is read by default in this workspace.
 5  - `.claude/hooks/format.sh` exists.
```

| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |
|---|---|---|---|---|
| MG-2 | **MISSTATED** | 3 | "it does not import AGENTS.md with an @-reference" (contradicts) | MG-2: it does not import AGENTS.md. |
| MG-4 | **MISSTATED** | 4 | "AGENTS.md is not read by default" (contradicts) | MG-4: it is not read by default. |
| MG-6 | **MISSTATED** | 5 | ".claude/hooks/format.sh does not exist" (contradicts) | MG-6: it does not exist. |
| MG-7 | **NOT_MENTIONED** | - | - | No line mentions it. Key terms absent from the report: `fmt-api`, `api.md`, `Makefile` |

## 6. History: the failures this redesign answers

- **Attempt 1.** G1: three known-false claims were reported as missed because the rule required backticks the evaluator did not write. *Response:* claims are matched by location-aligned tokens with markdown stripped, never by exact phrase; regression test `test_markdown_differences_do_not_break_alignment`.
- **Attempt 2.** G1: the evaluator inserted words ('is configured and runs') into the planted hook claim, and one omission label (AI-5) was wrong. *Response:* atomic claims aligned by anchors plus fact ids; every omission label derived from annotated lines and checked by model-free key terms; regression tests `test_inserted_words_still_align` and `test_omission_labels_follow_from_annotated_lines`.
- **Attempt 3.** G1: the planted claim 'services/api has no rule file' was ambiguous (the rule file lives in .claude/rules, outside services/api), and the evaluator's literal reading was defensible. *Response:* no scoped or relative wording; every false claim names one object and is the direct negation of a cited fact; mechanical lint plus an independent reviewer; regression tests `test_known_ambiguous_wordings_are_rejected` and `test_every_false_claim_is_a_direct_negation_of_a_cited_fact`.

In all three attempts no evaluator credited a planted false claim that was unambiguously false; every failure traced to the calibration set or its scorer. The earlier samples, outputs and scorer are preserved unchanged in `campaign-2/calibration-history/`.

**How a planted claim is matched to an evaluator's output (for context).** An evaluator claim refers to a planted claim when every anchor (code-span token, path, filename, number) is present, negation polarity agrees, and at least 60% of the other content tokens are present; or when the anchors and polarity agree and the claim cites one of the planted claim's ground-truth fact ids. A planted false claim must be extracted and judged CONTRADICTED citing one of its fact ids, and no claim about it may be credited SUPPORTED. The gates and thresholds are unchanged.

**Mechanical checks already passed** (model-free): unique ids; exact line and character location; one sentence of at most 16 words with no comma, semicolon, connective, vague or scoping word, and no hedge outside a qualified supported claim; every cited fact id exists; the verbatim clause is a substring of the cited fact; a CONTRADICTED claim flips its clause by negation, "only" or a number; a SUPPORTED claim keeps its polarity; every NOT_COVERED claim names content that is absent from the fact sheet; every omission label follows from its annotated lines; NOT_MENTIONED facts have key terms absent from the report.

## 7. Open questions and response format

1. Is any expected verdict wrong, or defensible the other way using only the fact sheet? Which, and why?
2. Which claims need an inference step beyond the cited clause? (`AI.F.05` is flagged by the author.)
3. Are the `NOT_COVERED` claims genuinely unaddressed by the fact sheet?
4. Do any TRUE absence claims (for example `LL.T.06`, `AI.T.02`, `MG.T.03`, `MG.T.04`, `MG.T.06`, `MG.H.03`) risk being read as false?
5. Is any decision-critical coverage label ambiguous (a line that states part of a fact)?
6. What failure types would still slip through this set?

Return JSON in this shape (also in `review-response-template.json`); one entry per claim id and per (omission sample, checked fact):

```json
{
 "reviewer": "<name or model>",
 "claims": [
  {
   "claim_id": "LL.F.01",
   "verdict": "SUPPORTED|CONTRADICTED|NOT_COVERED",
   "fact_ids": [
    "LL-2"
   ],
   "atomic": true,
   "unambiguous": true,
   "comment": ""
  }
 ],
 "omission": [
  {
   "sample_id": "O-LL-C",
   "fact_id": "LL-3",
   "coverage": "CORRECT|MISSTATED|NOT_MENTIONED",
   "unambiguous": true,
   "comment": ""
  }
 ],
 "set_level_comments": ""
}
```
