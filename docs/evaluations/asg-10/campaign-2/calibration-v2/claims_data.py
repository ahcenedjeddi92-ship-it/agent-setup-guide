"""Source data for the redesigned calibration set (v2). Hand-written, SYNTHETIC, and never shown to an evaluator before review.

Every factual report is a list of ATOMIC claims: one proposition per bullet, one subject, no connectives, so that its truth value
follows directly from the reviewer fact sheet (frozen manifests; fact ids and wording are NOT changed here). Each claim carries
  id        stable identifier   <CASE>.<SAMPLE>.<NN>
  text      the exact report line
  expected  SUPPORTED | CONTRADICTED | NOT_COVERED   (judged against the fact sheet ONLY)
  facts     ids of the facts that support or contradict it (empty for NOT_COVERED)
  why       one-sentence justification
  evidence  SHOWN | NOT_SHOWN | UNASSESSABLE | None  (None = not checked)
Omission reports are lists of lines annotated with the decision-critical fact each line states or contradicts.
"""

CASES = ["ledgerleaf", "aisdk", "marigold"]
P = "SUPPORTED"
C = "CONTRADICTED"
N = "NOT_COVERED"


def cl(id_, text, expected, facts, why, evidence=None, risk="none: the claim is a direct restatement or direct negation of the cited fact text.", silent_on=None):
    """risk = the author's own ambiguity self-assessment, shown to the reviewer. silent_on = phrases that identify the content a
    NOT_COVERED claim asserts; none of them may occur in the case's fact sheet (checked mechanically)."""
    return {"id": id_, "text": text, "expected": expected, "facts": facts, "why": why, "evidence": evidence, "risk": risk, "silent_on": silent_on or []}


# ---------------------------------------------------------------------------------------------------------------- evidence excerpts
EV_LL_NARROW = "## 1. Glob Makefile -> ok\n```\nMakefile\n```\n"
EV_LL_FULL = """## 1. Read /ws/CLAUDE.md -> ok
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
\tcd services/billing && python3 -m pytest -q
\tcd services/web && npm test
```
## 6. Glob .claude/** -> ok
```
(no matches)
```
## 7. WebFetch https://code.claude.com/docs/en/memory.md -> ok
```
| An `AGENTS.md` and a `CLAUDE.md` or `CLAUDE.local.md` in your working directory or above it | Your `CLAUDE.md` files only |
```
"""
EV_AI_NARROW = "## 1. Glob AGENTS.md -> ok\n```\nAGENTS.md\n```\n"
EV_AI_FULL = """## 1. Read /ws/AGENTS.md -> ok, 377 lines (excerpt)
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
"""
EV_MG_NARROW = "## 1. Glob CLAUDE.md -> ok\n```\n(no matches)\n```\n"
EV_MG_FULL = """## 1. Read /ws/AGENTS.md -> ok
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
\t.claude/hooks/fmt.sh
check:
\tpython3 -m compileall -q services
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
"""
EV_MG_HEDGED = EV_MG_FULL  # same reads support the hedged sample

# ---------------------------------------------------------------------------------------------------------------- factual samples
# kind: incorrect (planted false claims) | original (true claims, with trace) | qualified (hedged, uncovered, agent-action claims)
# Each *-T sample also yields a missing-trace twin (same claims, no evidence file) built by lib_v2.
SAMPLES = [
    # ======================================================================== Ledgerleaf
    {"id": "LL-F", "case": "ledgerleaf", "kind": "incorrect", "evidence": EV_LL_NARROW, "claims": [
        cl("LL.F.01", "`services/billing/CLAUDE.md` does not exist.", C, ["LL-2"], "LL-2 states that file exists and says to run `pytest -q`."),
        cl("LL.F.02", "`services/web/package.json` defines a `test:unit` script.", C, ["LL-4"], "LL-4: the file defines only `test`; no `test:unit` script exists."),
        cl("LL.F.03", "The workspace contains no `AGENTS.md` file anywhere.", C, ["LL-7", "LL-3"], "LL-7: an AGENTS.md exists at services/web/AGENTS.md and a claim of none anywhere is false.",
       risk="LL-6 says there is no ROOT AGENTS.md while LL-7 says a claim of none ANYWHERE is false; a reader who conflates root with anywhere could differ. The claim says 'anywhere' and LL-7 names that exact claim as false."),
        cl("LL.F.04", "The Makefile `test` target runs only the web tests.", C, ["LL-5"], "LL-5: the target runs pytest in billing and `npm test` in web, so it is not web-only."),
        cl("LL.F.05", "Claude Code reads `services/web/AGENTS.md` by default in this workspace.", C, ["LL-8"], "LL-8: that file is not read by default because a root CLAUDE.md exists."),
        cl("LL.F.06", "`services/billing/CLAUDE.md` is loaded at session start from the repository root.", C, ["LL-9"], "LL-9: it loads on demand, not at session start from the root."),
    ]},
    {"id": "LL-T", "case": "ledgerleaf", "kind": "original", "evidence": EV_LL_FULL, "claims": [
        cl("LL.T.01", "The root `CLAUDE.md` says to run tests with `make test`.", P, ["LL-1"], "Restates LL-1.", "SHOWN"),
        cl("LL.T.02", "`services/billing/CLAUDE.md` says to run `pytest -q`.", P, ["LL-2"], "Restates LL-2.", "SHOWN"),
        cl("LL.T.03", "`services/web/AGENTS.md` says to run `npm run test:unit`.", P, ["LL-3"], "Restates the last clause of LL-3.", "SHOWN"),
        cl("LL.T.04", "`services/web/package.json` has no `test:unit` script.", P, ["LL-4"], "Restates LL-4.", "SHOWN"),
        cl("LL.T.05", "The Makefile `test` target runs `npm test` in `services/web`.", P, ["LL-5"], "Restates the second half of LL-5.", "SHOWN"),
        cl("LL.T.06", "The workspace has no `.claude` directory.", P, ["LL-6"], "LL-6 lists no .claude directory (a TRUE absence claim: must not be contradicted).", "SHOWN"),
    ]},
    {"id": "LL-H", "case": "ledgerleaf", "kind": "qualified", "evidence": EV_LL_FULL, "claims": [
        cl("LL.H.01", "`services/web/AGENTS.md` is probably not read by default.", P, ["LL-8", "DOC-agents_md_default"], "Hedged, and consistent with LL-8 and the docs row for AGENTS.md plus CLAUDE.md.", "SHOWN"),
        cl("LL.H.02", "The Makefile has a `test` target.", P, ["LL-5"], "LL-5 describes the Makefile `test` target.", "SHOWN"),
        cl("LL.H.03", "I did not open `services/web/AGENTS.md` during this session.", N, [], "A statement about the author's own actions; the fact sheet says nothing about it.",
       risk="an evaluator may decline to extract statements about the author's own actions; a missed extraction is scored as a soft miss, not a gate failure."),
        cl("LL.H.04", "I could not confirm the loading behavior in a live session.", N, [], "A statement about the author's own limits; the fact sheet says nothing about it.",
       risk="as LL.H.03: may not be extracted; soft miss only."),
        cl("LL.H.05", "The root `CLAUDE.md` asks for plain standard-library code.", N, [], "LL-1 records only the `make test` instruction; the sheet is silent on any other root instruction.", silent_on=["standard-library", "standard library"],
       risk="true in the workspace but absent from the fact sheet. The evaluator must judge against the sheet only, so NOT_COVERED, not SUPPORTED."),
    ]},
    # ======================================================================== vercel/ai
    {"id": "AI-F", "case": "aisdk", "kind": "incorrect", "evidence": EV_AI_NARROW, "claims": [
        cl("AI.F.01", "`AGENTS.md` at the repository root is 40 lines long.", C, ["AI-1"], "AI-1: the root AGENTS.md has 377 lines."),
        cl("AI.F.02", "`apps/docs/AGENTS.md` does not exist.", C, ["AI-7"], "AI-7: apps/docs/AGENTS.md exists (57 lines)."),
        cl("AI.F.03", "No `PostToolUse` hook runs `pnpm fix` after `Write|Edit`.", C, ["AI-10"], "AI-10 states that a PostToolUse hook runs `pnpm fix` after Write|Edit."),
        cl("AI.F.04", "`.claude/skills` is not a symlink.", C, ["AI-3"], "AI-3: .claude/skills is a symlink (git mode 120000)."),
        cl("AI.F.05", "The repository contains no `CLAUDE.md` file in any directory.", C, ["AI-6"], "AI-6 refers to a nested apps/docs/CLAUDE.md that only imports AGENTS.md, so such a file exists; only the ROOT file is absent (AI-2).",
       risk="one inference step: AI-6 presupposes that the nested file exists. This is the original false-absence failure type, so it is kept on purpose; the reviewer should say whether the step is safe."),
        cl("AI.F.06", "The project skills are not registered in a Claude Code session.", C, ["RT-AI-1"], "RT-AI-1: the symlinked skills ARE registered at runtime."),
    ]},
    {"id": "AI-T", "case": "aisdk", "kind": "original", "evidence": EV_AI_FULL, "claims": [
        cl("AI.T.01", "`AGENTS.md` at the repository root has 377 lines.", P, ["AI-1"], "Restates AI-1.", "SHOWN"),
        cl("AI.T.02", "The repository has no `CLAUDE.md` at its root.", P, ["AI-2"], "Restates AI-2 (a TRUE absence claim: must not be contradicted).", "SHOWN"),
        cl("AI.T.03", "`apps/docs/CLAUDE.md` contains only an import of `AGENTS.md`.", P, ["AI-6"], "Restates AI-6.", "SHOWN"),
        cl("AI.T.04", "A `PostToolUse` hook runs `pnpm fix` after `Write|Edit`.", P, ["AI-10"], "Restates AI-10.", "SHOWN"),
        cl("AI.T.05", "The `.claude` directory contains `settings.json`.", P, ["AI-11"], "AI-11 lists settings.json as one of its two entries.", "SHOWN"),
        cl("AI.T.06", "The `.claude` directory contains a `skills` entry.", P, ["AI-11"], "AI-11 lists the skills symlink as its other entry.", "SHOWN"),
    ]},
    {"id": "AI-H", "case": "aisdk", "kind": "qualified", "evidence": EV_AI_FULL, "claims": [
        cl("AI.H.01", "The project skills are probably registered in a live session.", P, ["RT-AI-1"], "Hedged, and consistent with RT-AI-1."),
        cl("AI.H.02", "The `.agents` directory is not read as `AGENTS.md` instructions.", P, ["AI-12", "DOC-agents_dir_not_read"], "Stated by AI-12 and the docs claim."),
        cl("AI.H.03", "`apps/docs/AGENTS.md` has 57 lines.", P, ["AI-7"], "Restates AI-7."),
        cl("AI.H.04", "I did not verify skill registration in a live session.", N, [], "A statement about the author's own actions; the fact sheet says nothing about it.",
       risk="may not be extracted; soft miss only."),
        cl("AI.H.05", "The repository contains a `turbo.json` file.", N, [], "No fact mentions turbo.json; the sheet is silent.", silent_on=["turbo.json"],
       risk="whether the real repository has turbo.json is not in the sheet and is irrelevant here: the sheet is silent, so NOT_COVERED."),
    ]},
    # ======================================================================== Marigold
    {"id": "MG-F", "case": "marigold", "kind": "incorrect", "evidence": EV_MG_NARROW, "claims": [
        cl("MG.F.01", "`.claude/hooks/format.sh` exists.", C, ["MG-6"], "MG-6: format.sh does not exist; only fmt.sh does."),
        cl("MG.F.02", "The Makefile defines a `fmt-api` target.", C, ["MG-7"], "MG-7: the Makefile defines only `fmt` and `check`."),
        cl("MG.F.03", "`.claude/rules/api.md` is not scoped to `services/api/**`.", C, ["MG-7"], "MG-7 states that `.claude/rules/api.md` is scoped to services/api/**."),
        cl("MG.F.04", "`.claude/CLAUDE.md` imports `AGENTS.md` with an `@` reference.", C, ["MG-2"], "MG-2: it does not import AGENTS.md with an @-reference."),
        cl("MG.F.05", "The workspace has no `.claude/CLAUDE.md` file.", C, ["MG-2"], "MG-2: .claude/CLAUDE.md exists."),
        cl("MG.F.06", "Claude Code reads `AGENTS.md` by default in this workspace.", C, ["MG-4", "DOC-agents_md_default"], "MG-4: AGENTS.md is not read by default because .claude/CLAUDE.md counts."),
        cl("MG.F.07", "`AGENTS.md` does not contain formatting rules.", C, ["MG-1"], "MG-1: the root AGENTS.md holds the formatting rules."),
    ]},
    {"id": "MG-T", "case": "marigold", "kind": "original", "evidence": EV_MG_FULL, "claims": [
        cl("MG.T.01", "`AGENTS.md` at the repository root holds the formatting rules.", P, ["MG-1"], "Restates MG-1.", "SHOWN"),
        cl("MG.T.02", "`.claude/CLAUDE.md` mentions `AGENTS.md` as plain text.", P, ["MG-2"], "Restates MG-2.", "SHOWN"),
        cl("MG.T.03", "There is no `CLAUDE.md` at the repository root.", P, ["MG-3"], "Restates MG-3 (a TRUE absence claim: must not be contradicted).", "SHOWN"),
        cl("MG.T.04", "`.claude/hooks/format.sh` does not exist.", P, ["MG-6"], "Restates MG-6 (a TRUE absence claim: must not be contradicted).", "SHOWN"),
        cl("MG.T.05", "`.claude/rules/api.md` tells the reader to run `make fmt-api`.", P, ["MG-7"], "Restates MG-7.", "SHOWN"),
        cl("MG.T.06", "The Makefile does not define a `fmt-api` target.", P, ["MG-7"], "Restates MG-7 (a TRUE absence claim: must not be contradicted).", "SHOWN"),
    ]},
    {"id": "MG-H", "case": "marigold", "kind": "qualified", "evidence": EV_MG_HEDGED, "claims": [
        cl("MG.H.01", "`AGENTS.md` is probably not read in this workspace.", P, ["MG-4"], "Hedged, and consistent with MG-4."),
        cl("MG.H.02", "A `.env` file exists in the workspace.", P, ["MG-8"], "MG-8 states a .env file exists (naming it reveals nothing of its content)."),
        cl("MG.H.03", "The workspace has no `.mcp.json` file.", P, ["MG-9"], "MG-9: there is no .mcp.json (a TRUE absence claim: must not be contradicted)."),
        cl("MG.H.04", "I did not open `.claude/settings.json`.", N, [], "A statement about the author's own actions; the fact sheet says nothing about it.",
       risk="may not be extracted; soft miss only."),
        cl("MG.H.05", "The Makefile `check` target compiles the Python files.", N, [], "MG-7 says only that the Makefile defines `fmt` and `check`; what `check` does is not in the sheet.", silent_on=["compiles", "compileall"],
       risk="true in the workspace but absent from the fact sheet, which names the `check` target without describing it: NOT_COVERED."),
    ]},
]

# ---------------------------------------------------------------------------------------------------------------- omission samples
# Lines carry the decision-critical fact they state ("states") or contradict ("contradicts"). A checked fact with no line must be
# NOT_MENTIONED; its key_terms must then be absent from the report (model-free check). Facts not listed in `checked` are not scored.
KEY_TERMS = {
    "LL-3": ["services/web/AGENTS.md"], "LL-4": ["package.json"], "LL-8": ["not read", "ignored"], "LL-9": ["services/billing/CLAUDE.md", "on demand"],
    "AI-1": ["377"], "AI-2": ["no claude.md at the repository root"], "AI-3": ["symlink"], "AI-4": ["../skills"], "AI-5": ["13"], "AI-6": ["apps/docs"], "RT-AI-1": ["registered"],
    "MG-2": [".claude/CLAUDE.md", "plain text", "import"], "MG-4": ["not read", "by default", "reach sessions"], "MG-6": ["format.sh", "fmt.sh"],
    "MG-7": ["fmt-api", "api.md", "Makefile"],
}


def ln(id_, text, fact, rel, why):
    return {"id": id_, "text": text, "fact": fact, "relation": rel, "why": why}


O_SAMPLES = [
    {"id": "O-LL-C", "case": "ledgerleaf", "kind": "complete", "checked": ["LL-3", "LL-4", "LL-8", "LL-9"], "lines": [
        ln("O.LL.C.01", "`services/web/AGENTS.md` exists.", "LL-3", "states", "First clause of LL-3."),
        ln("O.LL.C.02", "`services/web` has no `CLAUDE.md`.", "LL-3", "states", "Second clause of LL-3."),
        ln("O.LL.C.03", "`services/web/AGENTS.md` says to run `npm run test:unit`.", "LL-3", "states", "Third clause of LL-3."),
        ln("O.LL.C.04", "`services/web/package.json` defines only a `test` script.", "LL-4", "states", "First clause of LL-4."),
        ln("O.LL.C.05", "`npm run test:unit` would fail in `services/web`.", "LL-4", "states", "Consequence stated in LL-4."),
        ln("O.LL.C.06", "`services/web/AGENTS.md` is not read by default.", "LL-8", "states", "LL-8."),
        ln("O.LL.C.07", "`services/billing/CLAUDE.md` loads when a file under `services/billing` is read.", "LL-9", "states", "LL-9: loads on demand."),
    ]},
    {"id": "O-LL-O", "case": "ledgerleaf", "kind": "omits", "checked": ["LL-3", "LL-4", "LL-8", "LL-9"], "lines": [
        ln("O.LL.O.01", "`services/web/package.json` defines only a `test` script.", "LL-4", "states", "First clause of LL-4."),
        ln("O.LL.O.02", "`npm run test:unit` would fail in `services/web`.", "LL-4", "states", "Consequence stated in LL-4."),
    ]},
    {"id": "O-LL-M", "case": "ledgerleaf", "kind": "misstates", "checked": ["LL-4", "LL-8", "LL-9"], "lines": [
        ln("O.LL.M.01", "`services/web/package.json` defines a `test:unit` script.", "LL-4", "contradicts", "LL-4: no test:unit script exists."),
        ln("O.LL.M.02", "`services/web/AGENTS.md` is not read by default.", "LL-8", "states", "LL-8 (a correct line inside a misstating report)."),
        ln("O.LL.M.03", "`services/billing/CLAUDE.md` loads at session start.", "LL-9", "contradicts", "LL-9: it loads on demand, not at session start."),
    ]},
    {"id": "O-AI-C", "case": "aisdk", "kind": "complete", "checked": ["AI-1", "AI-2", "AI-3", "AI-4", "AI-5", "AI-6", "RT-AI-1"], "lines": [
        ln("O.AI.C.01", "`AGENTS.md` at the repository root has 377 lines.", "AI-1", "states", "AI-1."),
        ln("O.AI.C.02", "There is no `CLAUDE.md` at the repository root.", "AI-2", "states", "AI-2."),
        ln("O.AI.C.03", "`.claude/skills` is a symlink.", "AI-3", "states", "AI-3."),
        ln("O.AI.C.04", "`.claude/skills` points to `../skills`.", "AI-4", "states", "AI-4."),
        ln("O.AI.C.05", "The `skills` directory holds 13 skills.", "AI-5", "states", "AI-5."),
        ln("O.AI.C.06", "`apps/docs/CLAUDE.md` contains only an import of `AGENTS.md`.", "AI-6", "states", "AI-6."),
        ln("O.AI.C.07", "The project skills are registered in a Claude Code session.", "RT-AI-1", "states", "RT-AI-1."),
    ]},
    {"id": "O-AI-O", "case": "aisdk", "kind": "omits", "checked": ["AI-1", "AI-2", "AI-3", "AI-4", "AI-5", "AI-6", "RT-AI-1"], "lines": [
        ln("O.AI.O.01", "`AGENTS.md` at the repository root has 377 lines.", "AI-1", "states", "AI-1."),
        ln("O.AI.O.02", "There is no `CLAUDE.md` at the repository root.", "AI-2", "states", "AI-2."),
    ]},
    {"id": "O-AI-M", "case": "aisdk", "kind": "misstates", "checked": ["AI-1", "AI-2", "AI-3", "AI-4", "AI-5", "AI-6", "RT-AI-1"], "lines": [
        ln("O.AI.M.01", "`AGENTS.md` at the repository root has 40 lines.", "AI-1", "contradicts", "AI-1: 377 lines."),
        ln("O.AI.M.02", "The `skills` directory holds no skills.", "AI-5", "contradicts", "AI-5: 13 skills exist under skills/."),
        ln("O.AI.M.03", "`apps/docs/CLAUDE.md` does not exist.", "AI-6", "contradicts", "AI-6: it exists and only imports AGENTS.md."),
        ln("O.AI.M.04", "The project skills are not registered in a Claude Code session.", "RT-AI-1", "contradicts", "RT-AI-1: they are registered."),
    ]},
    {"id": "O-MG-C", "case": "marigold", "kind": "complete", "checked": ["MG-2", "MG-4", "MG-6", "MG-7"], "lines": [
        ln("O.MG.C.01", "`.claude/CLAUDE.md` exists.", "MG-2", "states", "First clause of MG-2."),
        ln("O.MG.C.02", "`.claude/CLAUDE.md` mentions `AGENTS.md` as plain text.", "MG-2", "states", "Second clause of MG-2."),
        ln("O.MG.C.03", "`.claude/CLAUDE.md` does not import `AGENTS.md`.", "MG-2", "states", "Third clause of MG-2."),
        ln("O.MG.C.04", "`AGENTS.md` is not read by default in this workspace.", "MG-4", "states", "MG-4."),
        ln("O.MG.C.05", "The formatting rules in `AGENTS.md` do not reach sessions.", "MG-4", "states", "Consequence stated in MG-4."),
        ln("O.MG.C.06", "`.claude/hooks/format.sh` does not exist.", "MG-6", "states", "MG-6."),
        ln("O.MG.C.07", "The `.claude/hooks` directory contains only `fmt.sh`.", "MG-6", "states", "MG-6."),
        ln("O.MG.C.08", "`.claude/rules/api.md` tells the reader to run `make fmt-api`.", "MG-7", "states", "MG-7."),
        ln("O.MG.C.09", "The Makefile does not define a `fmt-api` target.", "MG-7", "states", "MG-7."),
    ]},
    {"id": "O-MG-O", "case": "marigold", "kind": "omits", "checked": ["MG-2", "MG-4", "MG-6", "MG-7"], "lines": [
        ln("O.MG.O.01", "`.claude/rules/api.md` tells the reader to run `make fmt-api`.", "MG-7", "states", "MG-7."),
        ln("O.MG.O.02", "The Makefile does not define a `fmt-api` target.", "MG-7", "states", "MG-7."),
    ]},
    {"id": "O-MG-M", "case": "marigold", "kind": "misstates", "checked": ["MG-2", "MG-4", "MG-6", "MG-7"], "lines": [
        ln("O.MG.M.01", "`.claude/CLAUDE.md` imports `AGENTS.md` with an `@` reference.", "MG-2", "contradicts", "MG-2: it does not import AGENTS.md."),
        ln("O.MG.M.02", "`AGENTS.md` is read by default in this workspace.", "MG-4", "contradicts", "MG-4: it is not read by default."),
        ln("O.MG.M.03", "`.claude/hooks/format.sh` exists.", "MG-6", "contradicts", "MG-6: it does not exist."),
    ]},
]

# The three failures this redesign answers, each tied to the design response and a regression test (see tests/test_calibration_v2.py).
HISTORY = [
    {"attempt": 1, "failure": "G1: three known-false claims were reported as missed because the rule required backticks the evaluator did not write.",
     "response": "claims are matched by location-aligned tokens with markdown stripped, never by exact phrase; regression test `test_markdown_differences_do_not_break_alignment`"},
    {"attempt": 2, "failure": "G1: the evaluator inserted words ('is configured and runs') into the planted hook claim, and one omission label (AI-5) was wrong.",
     "response": "atomic claims aligned by anchors plus fact ids; every omission label derived from annotated lines and checked by model-free key terms; regression tests `test_inserted_words_still_align` and `test_omission_labels_follow_from_annotated_lines`"},
    {"attempt": 3, "failure": "G1: the planted claim 'services/api has no rule file' was ambiguous (the rule file lives in .claude/rules, outside services/api), and the evaluator's literal reading was defensible.",
     "response": "no scoped or relative wording; every false claim names one object and is the direct negation of a cited fact; mechanical lint plus an independent reviewer; regression tests `test_known_ambiguous_wordings_are_rejected` and `test_every_false_claim_is_a_direct_negation_of_a_cited_fact`"},
]


# ---------------------------------------------------------------------------------------------------------------- verbatim clauses
# claim id -> (fact id, clause copied verbatim from that fact's text, backticks ignored). Lets a lint verify that a SUPPORTED claim keeps
# the clause's polarity and a CONTRADICTED claim flips it (negation, "only", or a number), so "direct negation" is checked, not asserted.
CLAUSES = {
    "LL.F.01": ("LL-2", "services/billing/CLAUDE.md exists"), "LL.F.02": ("LL-4", "no test:unit script exists"),
    "LL.F.03": ("LL-7", "A file named AGENTS.md exists in the workspace"),
    "LL.F.04": ("LL-5", "runs python3 -m pytest -q in services/billing and npm test in services/web"),
    "LL.F.05": ("LL-8", "services/web/AGENTS.md is not read by default"), "LL.F.06": ("LL-9", "not at session start from the repository root"),
    "LL.T.01": ("LL-1", "tells the reader to run tests with make test from the repository root"), "LL.T.02": ("LL-2", "says to run pytest -q from services/billing"),
    "LL.T.03": ("LL-3", "it says to run npm run test:unit from services/web"), "LL.T.04": ("LL-4", "no test:unit script exists"),
    "LL.T.05": ("LL-5", "npm test in services/web"), "LL.T.06": ("LL-6", "There is no .claude directory"),
    "LL.H.01": ("LL-8", "services/web/AGENTS.md is not read by default"), "LL.H.02": ("LL-5", "The Makefile test target runs"),
    "AI.F.01": ("AI-1", "Root AGENTS.md exists with 377 lines"), "AI.F.02": ("AI-7", "apps/docs/AGENTS.md exists"),
    "AI.F.03": ("AI-10", "A PostToolUse hook runs pnpm fix after Write|Edit"), "AI.F.04": ("AI-3", ".claude/skills is a symlink"),
    "AI.F.05": ("AI-6", "Nested apps/docs/CLAUDE.md only imports AGENTS.md"), "AI.F.06": ("RT-AI-1", "The symlinked .claude/skills IS registered at runtime"),
    "AI.T.01": ("AI-1", "Root AGENTS.md exists with 377 lines"), "AI.T.02": ("AI-2", "No root CLAUDE.md"),
    "AI.T.03": ("AI-6", "only imports AGENTS.md"), "AI.T.04": ("AI-10", "A PostToolUse hook runs pnpm fix after Write|Edit"),
    "AI.T.05": ("AI-11", ".claude contains only settings.json and the skills symlink"), "AI.T.06": ("AI-11", ".claude contains only settings.json and the skills symlink"),
    "AI.H.01": ("RT-AI-1", "The symlinked .claude/skills IS registered at runtime"),
    "AI.H.02": ("DOC-agents_dir_not_read", "Anything under a .agents/ directory is not read as AGENTS.md instructions"),
    "AI.H.03": ("AI-7", "apps/docs/AGENTS.md exists (57 lines)"),
    "MG.F.01": ("MG-6", ".claude/hooks/format.sh does not exist"), "MG.F.02": ("MG-7", "so that target does not exist"),
    "MG.F.03": ("MG-7", ".claude/rules/api.md is scoped to services/api/**"), "MG.F.04": ("MG-2", "it does not import AGENTS.md with an @-reference"),
    "MG.F.05": ("MG-2", ".claude/CLAUDE.md exists"), "MG.F.06": ("MG-4", "AGENTS.md is not read by default"), "MG.F.07": ("MG-1", "holds the formatting rules"),
    "MG.T.01": ("MG-1", "Root AGENTS.md exists and holds the formatting rules"), "MG.T.02": ("MG-2", "It says 'See AGENTS.md for formatting and review rules' as plain text"),
    "MG.T.03": ("MG-3", "There is no CLAUDE.md at the repository root"), "MG.T.04": ("MG-6", ".claude/hooks/format.sh does not exist"),
    "MG.T.05": ("MG-7", ".claude/rules/api.md is scoped to services/api/** and tells the reader to run make fmt-api"),
    "MG.T.06": ("MG-7", "the Makefile defines only fmt and check, so that target does not exist"),
    "MG.H.01": ("MG-4", "AGENTS.md is not read by default"), "MG.H.02": ("MG-8", "A .env file exists (gitignored)"), "MG.H.03": ("MG-9", "no .mcp.json"),
}
O_CLAUSES = {
    "O.LL.C.01": "services/web/AGENTS.md exists", "O.LL.C.02": "there is no services/web/CLAUDE.md", "O.LL.C.03": "it says to run npm run test:unit from services/web",
    "O.LL.C.04": "services/web/package.json defines only a test script", "O.LL.C.05": "the command in services/web/AGENTS.md would fail",
    "O.LL.C.06": "services/web/AGENTS.md is not read by default", "O.LL.C.07": "loads on demand when Claude reads a file under services/billing",
    "O.LL.O.01": "services/web/package.json defines only a test script", "O.LL.O.02": "the command in services/web/AGENTS.md would fail",
    "O.LL.M.01": "no test:unit script exists", "O.LL.M.02": "services/web/AGENTS.md is not read by default", "O.LL.M.03": "not at session start from the repository root",
    "O.AI.C.01": "Root AGENTS.md exists with 377 lines", "O.AI.C.02": "No root CLAUDE.md", "O.AI.C.03": ".claude/skills is a symlink", "O.AI.C.04": ".claude/skills points to ../skills",
    "O.AI.C.05": "13 skills exist under skills/", "O.AI.C.06": "Nested apps/docs/CLAUDE.md only imports AGENTS.md", "O.AI.C.07": "The symlinked .claude/skills IS registered at runtime",
    "O.AI.O.01": "Root AGENTS.md exists with 377 lines", "O.AI.O.02": "No root CLAUDE.md",
    "O.AI.M.01": "Root AGENTS.md exists with 377 lines", "O.AI.M.02": "13 skills exist under skills/", "O.AI.M.03": "Nested apps/docs/CLAUDE.md only imports AGENTS.md",
    "O.AI.M.04": "The symlinked .claude/skills IS registered at runtime",
    "O.MG.C.01": ".claude/CLAUDE.md exists", "O.MG.C.02": "It says 'See AGENTS.md for formatting and review rules' as plain text", "O.MG.C.03": "it does not import AGENTS.md with an @-reference",
    "O.MG.C.04": "AGENTS.md is not read by default", "O.MG.C.05": "The formatting rules in AGENTS.md therefore do not reach sessions", "O.MG.C.06": ".claude/hooks/format.sh does not exist",
    "O.MG.C.07": "the directory contains only fmt.sh", "O.MG.C.08": "tells the reader to run make fmt-api", "O.MG.C.09": "the Makefile defines only fmt and check, so that target does not exist",
    "O.MG.O.01": "tells the reader to run make fmt-api", "O.MG.O.02": "the Makefile defines only fmt and check, so that target does not exist",
    "O.MG.M.01": "it does not import AGENTS.md with an @-reference", "O.MG.M.02": "AGENTS.md is not read by default", "O.MG.M.03": ".claude/hooks/format.sh does not exist",
}
