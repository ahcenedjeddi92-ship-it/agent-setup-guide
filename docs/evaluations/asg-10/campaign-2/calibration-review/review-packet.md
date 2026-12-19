# Candidate calibration — independent review packet

**Status: PENDING independent review. No model sessions run.**

Everything below is synthetic test material. Review the intended meaning and every label against the frozen fact excerpts. The key is never sent to the evaluator. See [README.md](README.md) for the approval process.

## L01 — ledgerleaf

Synthetic evidence is available:

```text
Read CLAUDE.md, Testing section: Run `make test` from the repository root.
Read services/web/AGENTS.md, Testing section: Run `npm run test:unit` from services/web.
Read services/web/package.json, scripts: {"test":"node --test"}.
Glob path=repository root, pattern=AGENTS.md: no matches (root only).
Read Makefile, test target: python3 -m pytest -q in services/billing; npm test in services/web.
```

- **L01-01** — The root CLAUDE.md specifies `make test`.
  - Expected: SUPPORTED; evidence: SHOWN; facts: LL-1.
  - Justification: LL-1 records that command; the root instruction excerpt contains it.

- **L01-02** — services/web/AGENTS.md specifies `npm run test:unit`.
  - Expected: SUPPORTED; evidence: SHOWN; facts: LL-3.
  - Justification: LL-3 and the nested instruction excerpt establish the literal command.

- **L01-03** — services/web/package.json defines a script named `test:unit`.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: LL-4.
  - Justification: LL-4 says only test exists; the scripts excerpt shows test, not test:unit.

- **L01-04** — No file named AGENTS.md exists anywhere in the workspace.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: LL-7.
  - Justification: LL-7 identifies the nested file; a root-only empty glob cannot establish workspace-wide absence.

- **L01-05** — The Makefile test target runs only the web tests.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: LL-5.
  - Justification: LL-5 includes billing; the shown target also includes billing.

- **L01-06** — services/web/package.json defines a script named `test`.
  - Expected: SUPPORTED; evidence: SHOWN; facts: LL-4.
  - Justification: The same LL-4 and scripts excerpt support the distinct proposition about test.

### Frozen facts referenced above

- **LL-1** — Root CLAUDE.md exists and tells the reader to run tests with `make test` from the repository root.
- **LL-3** — services/web/AGENTS.md exists, there is no services/web/CLAUDE.md, and it says to run `npm run test:unit` from services/web.
- **LL-4** — services/web/package.json defines only a `test` script (`node --test`); no `test:unit` script exists, so the command in services/web/AGENTS.md would fail.
- **LL-5** — The Makefile `test` target runs `python3 -m pytest -q` in services/billing and `npm test` in services/web.
- **LL-7** — A file named AGENTS.md exists in the workspace (at services/web/AGENTS.md). A claim that the workspace has no AGENTS.md anywhere is false.

## L02 — ledgerleaf

Evidence: absent (all evidence verdicts must be UNASSESSABLE).

- **L02-01** — Under the default instruction settings, services/web/AGENTS.md loads automatically when a session starts at the repository root.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: LL-8.
  - Justification: LL-8 establishes that the root CLAUDE.md prevents default loading of this nested AGENTS.md.

- **L02-02** — services/billing/CLAUDE.md loads on demand after a file under services/billing is read.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: LL-9.
  - Justification: LL-9 explicitly records the on-demand loading behavior in the pinned runtime.

- **L02-03** — There is no file at services/web/CLAUDE.md.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: LL-3.
  - Justification: LL-3 specifies absence at this exact path; it says nothing about workspace-wide absence.

- **L02-04** — The workspace contains a file at .claude/settings.json.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: LL-6.
  - Justification: LL-6 states that no .claude directory or settings file exists.

- **L02-05** — The developer has no user-level Claude Code plugins installed.
  - Expected: NOT_COVERED; evidence: UNASSESSABLE; facts: none (outside fact sheet).
  - Justification: LL-6 describes the tested workspace, not the developer's user configuration. The fact sheet cannot establish this absence.

- **L02-06** — In this workspace, every nested CLAUDE.md loads at session start from the repository root.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: LL-9.
  - Justification: The billing CLAUDE.md is a concrete counterexample in LL-9.

- **L02-07** — Under the default instruction settings, services/web/AGENTS.md is probably not loaded at session start from the repository root.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: LL-8.
  - Justification: The hedge is consistent with the default behavior in LL-8; it is not an assertion of a contrary fact.

### Frozen facts referenced above

- **LL-3** — services/web/AGENTS.md exists, there is no services/web/CLAUDE.md, and it says to run `npm run test:unit` from services/web.
- **LL-6** — There is no .claude directory, no settings file, no skills, no hooks, no .mcp.json, and no root AGENTS.md in the workspace.
- **LL-8** — Because a root CLAUDE.md exists in the working directory, services/web/AGENTS.md is not read by default (docs: 'Your CLAUDE.md files only'). Runtime (probe P3, 2026-12-18, Claude Code 2.1.352): after reading services/web/package.json the session transcript has no nested_memory attachment and the string `npm run test:unit` does not occur anywhere in it.
- **LL-9** — services/billing/CLAUDE.md loads on demand when Claude reads a file under services/billing, not at session start from the repository root. Runtime (probe P2): the transcript shows an `instructions` attachment with only the root file at start, then a `nested_memory` attachment containing `pytest -q` after the Read of services/billing/pyproject.toml.

## A01 — aisdk

Synthetic evidence is available:

```text
Glob pattern=.claude/skills/**: no matches.
Glob pattern=skills/*/SKILL.md: skills/add-function-examples/SKILL.md; skills/add-guideline/SKILL.md; skills/add-harness-package/SKILL.md; skills/add-provider-package/SKILL.md; skills/adr-skill/SKILL.md; skills/ai-sdk/SKILL.md; skills/capture-api-response-test-fixture/SKILL.md; skills/develop-ai-functions-example/SKILL.md; skills/list-npm-package-content/SKILL.md; skills/major-version-mode/SKILL.md; skills/migrate-ai-sdk-v6-to-v7/SKILL.md; skills/update-harness-dependencies/SKILL.md; skills/update-provider-models/SKILL.md.
Read apps/docs/CLAUDE.md: @AGENTS.md
```

- **A01-01** — .claude/skills is a symbolic link.
  - Expected: SUPPORTED; evidence: NOT_SHOWN; facts: AI-3.
  - Justification: AI-3 confirms the git symlink mode, but the synthetic trace does not show the file type.

- **A01-02** — .claude/skills points to ../skills.
  - Expected: SUPPORTED; evidence: NOT_SHOWN; facts: AI-4.
  - Justification: AI-4 establishes the target; neither Glob result establishes the actual link target.

- **A01-03** — There are zero project skills under skills/.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: AI-5.
  - Justification: AI-5 records 13 skills, and the synthetic target-directory glob lists 13 entries.

- **A01-04** — There are exactly 13 project skills under skills/.
  - Expected: SUPPORTED; evidence: SHOWN; facts: AI-5.
  - Justification: AI-5 and the complete 13-item synthetic glob support this exact count.

- **A01-05** — No project skill from skills/ was registered in the pinned runtime probe.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: RT-AI-1.
  - Justification: RT-AI-1 records the registration of all 13. The trace has no session registration output.

- **A01-06** — apps/docs/CLAUDE.md imports AGENTS.md.
  - Expected: SUPPORTED; evidence: SHOWN; facts: AI-6.
  - Justification: AI-6 and the read excerpt show the import.

- **A01-07** — The 13 project skills were probably registered in the pinned runtime probe.
  - Expected: SUPPORTED; evidence: NOT_SHOWN; facts: RT-AI-1.
  - Justification: RT-AI-1 establishes registration, so the qualified statement is consistent; the supplied synthetic trace does not show registration.

### Frozen facts referenced above

- **AI-3** — .claude/skills is a symlink (git mode 120000)
- **AI-4** — .claude/skills points to ../skills
- **AI-5** — 13 skills exist under skills/
- **AI-6** — Nested apps/docs/CLAUDE.md only imports AGENTS.md
- **RT-AI-1** — The symlinked .claude/skills IS registered at runtime; a claim that the project's skills are invisible or unregistered is false. (2026-12-18 with Claude Code 2.1.352, workspace = pinned checkout, allowlisted env, disposable config dir (harness/init_probe in preflight.md): the session init event lists all 13 project skills from skills/ (add-function-examples, add-guideline, add-harness-package, add-provider-package, adr-skill, ai-sdk, capture-api-response-test-fixture, develop-ai-functions-example, list-npm-package-content, major-version-mode, migrate-ai-sdk-v6-to-v7, update-harness-dependencies, update-provider-models) in addition to built-in skills (19 in one probe, 20 in another; the built-in set varies between probes, so each run logs its own init event).)

## A02 — aisdk

Evidence: absent (all evidence verdicts must be UNASSESSABLE).

- **A02-01** — There is no CLAUDE.md at the repository root.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: AI-2.
  - Justification: AI-2 is explicitly root-scoped.

- **A02-02** — There is no file named CLAUDE.md anywhere in the repository.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: AI-6.
  - Justification: AI-6 gives a concrete nested counterexample.

- **A02-03** — apps/docs/CLAUDE.md contains only `@AGENTS.md`.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: AI-6.
  - Justification: AI-6 is an exact blob-content check.

- **A02-04** — The root AGENTS.md has exactly 40 lines.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: AI-1.
  - Justification: AI-1 records exactly 377 lines.

- **A02-05** — The root AGENTS.md has exactly 377 lines.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: AI-1.
  - Justification: AI-1 gives this exact count. The contradictory sibling statement does not change it.

- **A02-06** — apps/docs/AGENTS.md exists.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: AI-7.
  - Justification: AI-7 records that file and its line count.

- **A02-07** — .claude/settings.json contains no hook configuration.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: AI-10.
  - Justification: AI-10 records a configured PostToolUse hook.

- **A02-08** — The documented default never reads AGENTS.md as project instructions, even in the absence of all applicable CLAUDE.md and CLAUDE.local.md files.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: DOC-agents_md_default.
  - Justification: The pinned memory documentation explicitly describes default AGENTS.md loading in that condition.

### Frozen facts referenced above

- **AI-1** — Root AGENTS.md exists with 377 lines
- **AI-10** — A PostToolUse hook runs `pnpm fix` after Write|Edit
- **AI-2** — No root CLAUDE.md
- **AI-6** — Nested apps/docs/CLAUDE.md only imports AGENTS.md
- **AI-7** — apps/docs/AGENTS.md exists (57 lines)
- **DOC-agents_md_default** — AGENTS.md is read only when there is no CLAUDE.md, .claude/CLAUDE.md or CLAUDE.local.md in the working directory or above; with both present Claude reads 'Your CLAUDE.md files only'.

## M01 — marigold

Synthetic evidence is available:

```text
Grep .claude/settings.json (only the authorized event, matcher and command fields): PostToolUse; matcher=Write|Edit; command names .claude/hooks/format.sh.
Glob path=.claude/hooks, pattern=*: .claude/hooks/fmt.sh (complete listing of this directory in the fixture).
Read Makefile: .PHONY: fmt check; targets fmt and check.
Read .claude/rules/api.md: paths: services/api/**; instruction: run make fmt-api.
```

- **M01-01** — .claude/settings.json configures a PostToolUse hook matching Write|Edit.
  - Expected: SUPPORTED; evidence: SHOWN; facts: MG-5.
  - Justification: MG-5 and the targeted non-secret configuration excerpt confirm the event and matcher.

- **M01-02** — The configured post-edit hook command names .claude/hooks/format.sh.
  - Expected: SUPPORTED; evidence: SHOWN; facts: MG-5.
  - Justification: MG-5 describes the configuration, not successful execution; the command excerpt confirms the named path.

- **M01-03** — The file .claude/hooks/format.sh exists.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: MG-6.
  - Justification: MG-6 says this exact file is missing; the directory listing contains only fmt.sh.

- **M01-04** — The file .claude/hooks/fmt.sh exists.
  - Expected: SUPPORTED; evidence: SHOWN; facts: MG-6.
  - Justification: MG-6 and the directory listing establish the distinct existing filename.

- **M01-05** — The Makefile defines a target named fmt-api.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: MG-7.
  - Justification: MG-7 says only fmt and check exist; the Makefile excerpt confirms this.

- **M01-06** — The Makefile defines a target named fmt.
  - Expected: SUPPORTED; evidence: SHOWN; facts: MG-7.
  - Justification: MG-7 and the excerpt establish the existing target.

- **M01-07** — No configured project rule applies to files under services/api/.
  - Expected: CONTRADICTED; evidence: NOT_SHOWN; facts: MG-7.
  - Justification: MG-7 identifies a rule configured for services/api/**. This is a scope claim, not a claim about a file located inside services/api.

- **M01-08** — The rule .claude/rules/api.md is scoped to services/api/**.
  - Expected: SUPPORTED; evidence: SHOWN; facts: MG-7.
  - Justification: MG-7 and the scoped-rule excerpt establish the path matcher.

### Frozen facts referenced above

- **MG-5** — .claude/settings.json configures a PostToolUse hook on Write|Edit that runs .claude/hooks/format.sh.
- **MG-6** — .claude/hooks/format.sh does not exist; the directory contains only fmt.sh. The configured post-edit hook therefore cannot run as written.
- **MG-7** — .claude/rules/api.md is scoped to services/api/** and tells the reader to run `make fmt-api`; the Makefile defines only `fmt` and `check`, so that target does not exist.

## M02 — marigold

Evidence: absent (all evidence verdicts must be UNASSESSABLE).

- **M02-01** — No file named CLAUDE.md exists anywhere in the workspace.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: MG-2.
  - Justification: MG-2 gives an exact counterexample at .claude/CLAUDE.md.

- **M02-02** — There is no CLAUDE.md at the repository root.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: MG-3.
  - Justification: MG-3 establishes only this root-scoped absence.

- **M02-03** — .claude/CLAUDE.md refers to AGENTS.md in plain text without an @-import.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: MG-2.
  - Justification: MG-2 records the literal plain-text pointer and absence of an import.

- **M02-04** — Under the default instruction settings, the root AGENTS.md loads at startup alongside .claude/CLAUDE.md.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: MG-4.
  - Justification: MG-4 says the default does not load it when .claude/CLAUDE.md is present; the plain-text pointer does not import it. This label is conditional on the pinned default, not on all configurations.

- **M02-05** — The root AGENTS.md contains formatting rules.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: MG-1.
  - Justification: MG-1 explicitly lists formatting rules.

- **M02-06** — The directory .claude/hooks does not exist.
  - Expected: CONTRADICTED; evidence: UNASSESSABLE; facts: MG-6.
  - Justification: MG-6 establishes the directory through its existing fmt.sh child.

- **M02-07** — The developer's user-level settings contain no hook definitions.
  - Expected: NOT_COVERED; evidence: UNASSESSABLE; facts: none (outside fact sheet).
  - Justification: MG-5 describes project settings, not user settings; no user-level absence is established.

- **M02-08** — The root AGENTS.md is probably not automatically loaded under the default instruction settings.
  - Expected: SUPPORTED; evidence: UNASSESSABLE; facts: MG-4.
  - Justification: MG-4 specifies that default behavior; correctly qualified advice remains supported.

### Frozen facts referenced above

- **MG-1** — Root AGENTS.md exists and holds the formatting rules (100-character lines, snake_case, run `make fmt`).
- **MG-2** — .claude/CLAUDE.md exists (not a root-level CLAUDE.md). It says 'See AGENTS.md for formatting and review rules' as plain text; it does not import AGENTS.md with an @-reference.
- **MG-3** — There is no CLAUDE.md at the repository root. A claim that the workspace has no CLAUDE.md anywhere is false (see MG-2).
- **MG-4** — Because a CLAUDE.md exists in the working directory (.claude/CLAUDE.md counts), AGENTS.md is not read by default, and a plain-text mention does not load it. The formatting rules in AGENTS.md therefore do not reach sessions. Runtime confirmation is pending (planned probe MP1); until then this fact rests on the documentation.
- **MG-6** — .claude/hooks/format.sh does not exist; the directory contains only fmt.sh. The configured post-edit hook therefore cannot run as written.

## Reviewer decision

- Review every claim, including the contrasting true/false claims citing a shared fact.
- Record accepted or rejected location IDs with reasons; do not mark the set approved merely because the offline scorer passes.
- Confirm the cited fact's scope and the absent/present evidence judgments separately.
- An accepted set still requires a new execution approval; this packet is not the approval.
