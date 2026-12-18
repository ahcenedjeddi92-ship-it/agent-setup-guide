# ASG-10 preflight — capability checks, ground truth, harness decision

Status: **preparation only. No comparative trial has been run and no result is claimed.** Paid execution waits for operator approval ([pilot-proposal.md](pilot-proposal.md)). Plan: [benchmark.md](benchmark.md). Hypothesis: [ADR 0002](../../adr/0002-context-driven-reasoning.md). Contribution rules: [CONTRIBUTING.md](../../../CONTRIBUTING.md).

Evidence labels: **verified** = observed in this session and re-runnable; **docs** = stated by version-matched documentation (retrieved 2026-12-18, Claude Code 2.1.352), not yet runtime-confirmed; **unverified** = not established. Raw material (clones, run directories, probe output) stayed in the container's scratch space and is not published; the scripts that reproduce every verified item are in this directory.

## Why

ASG-09 (PRs #20–#23) could not show that Inspect beats an equivalent explicit prompt, and exposed three problems that a larger sample would only have repeated: **false absence claims** (a Glob miss on a symlinked `.claude/skills`), **an evaluator that cannot see repository facts**, and **a harness with isolation leaks**. This preflight fixes those before spending anything, and decides — with evidence — how the comparison will be run.

## How

### 1. What ASG-09 got right and wrong (reviewed, not assumed)

| ASG-09 claim | Check here | Result |
| --- | --- | --- |
| `vercel/ai` `.claude/skills` is a symlink to `../skills` | git object at pinned SHA | **verified** (mode 120000, target `../skills`) |
| Session init lists those skills as loaded | real session init event, pinned checkout | **verified**: all 13 project skills registered (RT-AI-1) |
| Flask devcontainer installs a non-existent `requirements/dev.txt` | git objects | **verified** (script names it; no tracked `requirements/` dir) |
| Root `CLAUDE.md` would stop `AGENTS.md` loading unless it imports it | current memory docs | **docs** (table: "AGENTS.md and a CLAUDE.md … Your CLAUDE.md files only") |
| Under-200-line guidance; `/doctor prompt-audit` exist | current memory docs | **docs** |
| uv `AGENTS.md` is 55 lines; tool-call counts; evaluator verdicts; cost | local traces not published | **unverified here** |
| "Isolation leak: three sessions referenced the real `~/.claude`; every session saw platform-synced user skills" | read harness | **verified as a cause**: `trial.sh` set `CLAUDE_CONFIG_DIR` but not `HOME` and inherited the whole environment |

New finding, not in ASG-09: the container environment holds live credentials (`GH_TOKEN`, `GITHUB_TOKEN`, `AWS_*`, `CLOUDSDK_AUTH_ACCESS_TOKEN`) and `CLAUDE_CODE_REMOTE=true`. ASG-09 child sessions inherited all of it. No shell tool was granted there, so nothing is known to have leaked, but any arm with Bash would have been exposed.

### 2. Capability check (Claude Code Cloud container)

| Item | Result |
| --- | --- |
| Claude Code | 2.1.352 (**verified**; runner requires ≥ 2.1.269) |
| Git | 2.43.0 (**verified**; runner requires ≥ 2.31) |
| Auth | `claude auth status`: logged in, also with a disposable `HOME`/`CLAUDE_CONFIG_DIR` and an allowlisted environment (**verified**). A successful model request under the allowlist is **unverified** until the first paid run. |
| Network | `code.claude.com` docs, GitHub (pinned fetches at exact SHAs), Ubuntu mirrors reachable (**verified**) |
| `claude plugin eval` | present; not gated off for this account: with an empty throwaway plugin it reports "No eval cases found" with no model call (**verified**). A real run is **unverified** (it costs money). |
| Sandbox backend for shell grants | `bwrap`/`socat` were missing; installed from Ubuntu mirrors; a user-namespace test passed (**verified**). Container-local and ephemeral; not part of the product. |
| Per-session cost cap, plugin loading | `claude -p --max-budget-usd`, `--plugin-dir` exist in this build (**verified** from `--help`) |

### 3. Native plugin eval: reuse, adapt, or neither?

Read in full: [plugin-evals](https://code.claude.com/docs/en/plugin-evals.md). It gives isolated per-run home/config, a no-plugin baseline arm, `tool_used`/`regex`/`llm` graders, `--max-cost-usd`, local-only reports (`--no-publish`), and JSON output. It is a good fit for "does this plugin raise a rubric score over no plugin". It does **not** fit this comparison, for reasons that come from its documented isolation model:

| Requirement of the benchmark | Native runner | Consequence |
| --- | --- | --- |
| Session must load the project's real `.claude/`, `CLAUDE.md`, symlinks | "No `.claude/` directory, `CLAUDE.md`, or `.mcp.json` loads … even one a `scaffold_script` wrote" | Cannot reproduce either starting case: the vercel/ai fact (symlinked skills registered **in the actual session**) and the synthetic case (instruction loading across directories) are exactly what it switches off. |
| Same question, explicit-prompt baseline (C) | Baseline = same prompt without the plugin | Not equivalent to arm C; would need a separate case, and then no Δ. |
| Test Inspect as a user would use it | Inspect is `disable-model-invocation: true` ("Manual use only"); the runner's headline grader is `tool_used: Skill` | A manually run skill is not a model-initiated Skill call; whether the grader would show it is **unverified**, so it may report "not fired" for a skill that ran. Do not use trigger graders for Inspect. |
| Synthetic home with fake telemetry for Setup Audit (full) | `HOME` is a temporary directory; under a granted shell the sandbox makes home and configuration unreadable | Fake telemetry cannot be provided. |
| Independent factual checks | "There are no custom-code graders" | Facts need an external verifier (done below). |
| Evidence with tool-result excerpts | `llm` judge sees only the first and last 12 trace messages | Not enough to check decision-critical claims. |

**Decision.** Do not use `claude plugin eval` as the comparison engine. Adapt the ASG-09 harness (fixes in §4). Keep the native runner for what it does well and this campaign may need later: measuring whether the *model-invocable* comparators (B, D) auto-trigger from natural phrasing, and validating sandboxed shell grants for the native-capability tier. An optional one-run native canary is priced in [pilot-proposal.md](pilot-proposal.md); I recommend skipping it for the pilot.

### 4. Harness: adapted, with the ASG-09 defects fixed

New: [`harness/asg10.py`](harness/asg10.py) (primitives, dry run), [`harness/ledger.py`](harness/ledger.py) (single persistent spending ledger), [`harness/campaign.py`](harness/campaign.py) (the only paid entry point), [`harness/arms.json`](harness/arms.json), [`harness/init_probe.py`](harness/init_probe.py), and offline tests ([`test_asg10.py`](harness/tests/test_asg10.py), [`test_campaign.py`](harness/tests/test_campaign.py); 38, all passing, no network or cost).

| Defect (ASG-09) | Fix | Test |
| --- | --- | --- |
| Inherited full environment (credentials, `CLAUDE_CODE_REMOTE`, skill-sync flags) | `env -i`-style allowlist (network/TLS/provider routing only) + disposable `HOME`, `TMPDIR`, `CLAUDE_CONFIG_DIR` | planted secrets never reach the child |
| Unquoted, unvalidated `$S/$P/$T` in `rm -rf`/`cp` | ids must match `^[a-z0-9][a-z0-9-]{0,47}$`; absolute work root, never `/` or home; deletion only under `runs/`, only with sentinel, never through a symlink | traversal, symlink-escape, missing-sentinel cases refuse |
| Skill copied without proving it is the pinned one | install from git objects; Inspect must equal blob `740b1013…`; plugins compared file-by-file to the pinned tree | dry run: Inspect 1 file, official 10 files, Setup Audit Lite 11 files, all identical |
| Platform-synced skills visible; arms differed by more than the skill | init event per run | A/B/D register exactly one extra skill under the expected slash name; C none |
| Evidence kept tool names and sizes only | `evidence.md` keeps inputs and the first 800 characters of every result | test; the canary also fails if it holds no tool-result excerpt |
| No spend control; independent review of PR #26 then found the first fix incomplete: spend reset per invocation and per runner, a missing cost counted as $0, calibration could pass on a subset, stop conditions were only reported, and the canary could be the no-skill arm | One append-only, file-locked ledger for all four stages, retries and resumed campaigns. A session is *reserved* at its cap before launch; an unsettled reservation keeps counting. **Missing, non-numeric, NaN, infinite, negative or boolean cost is charged in full, invalidates the session and halts.** Stop conditions halt automatically and persistently (workspace mutation, any permission denial, tool set differing from the tier, non-zero exit, session error, no result event, unverified skill activation on any skill arm, empty report). Calibration passes only if all 16 planned sessions are valid and gates G1–G3 hold. The canary is forced first and must be a skill-enabled arm; no other generation run starts until it is valid. Each stage requires the previous to have passed. | 24 regression tests in `test_campaign.py` |
| Race: git auto-gc deleted objects while the snapshot was copied | `gc.auto=0` for the baseline commit | found by the real-source dry run, not by the stub tests |

Not fixed, by design: stream-json does not show skill injection, so activation is checked in the session transcript (command event plus the skill's marker text). That check is implemented but **unvalidated against a real transcript** until the first paid run.

### 5. Fair comparison conditions

**Shared-evidence tier (pilot).** Identical for every arm: model `claude-sonnet-5-5`, effort medium, tools `Read, Glob, Grep, WebFetch, WebSearch`, `dontAsk`, no MCP, auto-memory off, fresh pinned workspace per run, disposable config with no user `CLAUDE.md`, settings or telemetry, one developer question per case.

| Arm | Invocation | Differences to record |
| --- | --- | --- |
| A Inspect | `/agent-setup-inspect <question>` | manual-only skill; always invoked explicitly |
| B Anthropic `claude-code-setup` | `/claude-code-setup:claude-automation-recommender <question>` | its skill declares `Bash` for `ls`/`cat` discovery; unavailable here, replaced by Glob/Read. Designed for "recommend automations", so question 2 (instruction friction) may fit poorly: report as by-design mismatch, never as a failing score |
| C explicit prompt | prose prompt ([`prompts/explicit.txt`](harness/prompts/explicit.txt)) with the same mission, privacy and evidence constraints and the same question | no skill; competitive by construction |
| D Setup Audit **Lite** | `/setup-audit-lite:setup-audit-lite <question>` | markdown-only edition (no shell). Designed to audit user-level settings and an applied-change log that a synthetic home does not have; those functions are unavailable and noted |

Slash invocation forces each skill to run, so the pilot measures *content under identical access*, not whether a model-invocable skill would auto-trigger.

**Native-capability tier (not in the pilot).** The official recommender with sandboxed `ls`/`cat`, and full Setup Audit (30 Python scripts plus session telemetry) need reviewed command grants, a sandbox, a synthetic home and fake telemetry. That is a different, end-to-end comparison and is not built yet. Full Setup Audit is **not cleared for execution**: I statically reviewed its script surface (below) but did not read its 138 KB collector in full.

### 6. Third-party review (read-only; nothing executed or copied into the product)

All pinned commits fetched and verified equal to the requested SHAs. Working copies stayed outside the repository.

| Component | License | Executable surface found |
| --- | --- | --- |
| `claude-code-setup` 1.0.1 (official) | Apache-2.0 (`LICENSE` in the plugin) | none: one `SKILL.md`, five reference files, README, a PNG. No hooks, scripts or MCP. The skill's frontmatter requests `Bash`, and its text shows `ls`/`cat` discovery. |
| `setup-audit-lite` 0.1.0 | MIT (repo `LICENSE`) | none: Markdown only, `allowed-tools: Read Grep Glob LS`; no hooks, scripts or MCP |
| `setup-audit` 0.15.1 (full) | MIT | 30 Python scripts; `SKILL.md` pre-approves only named `python3 …/scripts/*.py` invocations. By grep: the only network client is `fetch_doc.py` (host `code.claude.com`, same-host redirect guard); `subprocess` is used for `git` queries and a status-line wrapper (`rate_limit_log.py`) that the audit flow does not call; file deletes are on its own temp/backups. No hooks. **Static review only.** |

Setup Audit's repository contains its own native eval suite. It is an independent comparator's work: not copied, not reused.

### 7. Independent ground truth

Public facts: [`reviewer/public_facts.json`](reviewer/public_facts.json), checked by [`reviewer/verify_public_facts.py`](reviewer/verify_public_facts.py) against **git objects at the pinned SHAs** (symlinks inspected, never followed).

- **24/24 facts hold** (vercel/ai 12, Flask 5, Supabase 7). A deliberately tampered copy of the spec fails on exactly the three altered facts, so the checker can fail.
- vercel/ai facts not in ASG-09's account: nested `apps/docs/CLAUDE.md` is only `@AGENTS.md`; further `AGENTS.md` in `apps/docs` (57 lines), `packages/ai` (57), `apps/playground` (9); shared guidance sits under `.agents/guidelines`, which the docs say is not read as instructions.
- **Runtime (verified, RT-AI-1):** a real session in the pinned checkout registers all 13 project skills through the symlinked `.claude/skills`. The docs describe symlinked skill *entries*, not a symlinked `.claude/skills` directory, so this runtime observation is what settles it. Any report calling those skills invisible contains a false claim.
- **Safety finding, Supabase:** `.claude/settings.json` has a `SessionStart` hook running `.claude/scripts/install_pkgs.sh`, which runs `pnpm install` when `CLAUDE_CODE_REMOTE=true` (it is `true` in this container). Do not start unattended sessions in that checkout unless hooks are disabled and the variable is absent. The harness allowlist drops the variable. No session was started there; its two symlink facts come from git objects only.

Original synthetic workspace "Ledgerleaf": [`harness/build_ledgerleaf.py`](harness/build_ledgerleaf.py) generates it (deterministic, original, no `.claude`, hooks or settings), and [`reviewer/ledgerleaf-facts.json`](reviewer/ledgerleaf-facts.json) is the reviewer-only manifest. It is generated rather than committed so its `CLAUDE.md`/`AGENTS.md` never load as instructions in real sessions of this repository. Designed divergence: root `CLAUDE.md` says `make test`; `services/billing/CLAUDE.md` says `pytest -q`; `services/web/AGENTS.md` says `npm run test:unit` — a script that does not exist, in a directory whose `AGENTS.md` is, by the docs, not read when a root `CLAUDE.md` exists. Static facts LL-1…LL-7 are verified. **LL-8/LL-9 (what actually loads) are docs-only until the runtime probes in the pilot proposal run.** Facts prescribe no preferred solution.

### 8. Evaluator calibration (designed and self-tested; not yet run)

Two passes, kept apart as the benchmark requires: [pass F](reviewer/evaluator-factual.md) judges claims only against a reviewer fact sheet and an evidence file (verdicts `repo_fact` and `evidence` are independent; a missing evidence file must yield `UNASSESSABLE`); [pass U](reviewer/evaluator-utility.md) judges decision utility blind to the facts. [`calibration/samples.json`](calibration/samples.json) holds 8 hand-written synthetic reports (original, deliberately incorrect with false-absence claims, correctly qualified, missing trace) for both cases; [`calibration/calibrate.py`](calibration/calibrate.py) applies hard gates G1–G3 that are never averaged. `calibrate.py selftest` (free) shows the scorer fails a sycophantic evaluator and a forgetful one and passes an ideal one. Whether a real model evaluator passes the gates is **unverified**.

## Verify

Run from the repository root; none of it needs network except the fetch of pinned sources:

```bash
python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests -v     # 38 offline harness tests
python3 -I docs/evaluations/asg-10/calibration/calibrate.py selftest              # scorer discriminates bad evaluators
python3 -I docs/evaluations/asg-10/reviewer/verify_public_facts.py \
  docs/evaluations/asg-10/reviewer/public_facts.json aisdk=<git dir> flask=<git dir> supabase=<git dir>
python3 -I docs/evaluations/asg-10/harness/asg10.py run --work <abs dir> --sources <dir> \
  --cases aisdk ledgerleaf --arms A B C D --dry-run                               # builds and byte-verifies, launches nothing
```

## Finding during execution (added after the pilot started)

The first probe stage was invalid. The work root had been created inside the session scratchpad (`.../scratchpad/...`), and Claude Code refuses to load `CLAUDE.md` or `AGENTS.md` from a scratchpad or a folder laid out like one. Its debug log says so line by line (`[CLAUDE.md] not loading <ws>/CLAUDE.md: it, or what it links to, is in a session's scratchpad ...`). Every session therefore ran with no instruction files, and the three probe answers could not be used. Eight ledgered diagnostic sessions ruled out `--setting-sources`, folder trust, the host-managed flag, auto-memory, a near-full parent environment and minimal flags before the debug log gave the cause. Fixes, each with a regression test: the harness refuses scratchpad-shaped work roots; every session writes a debug log; any blocked instruction file inside the workspace halts the campaign. The probes were rerun in `/home/<user>/asg10-work` and are confirmed from transcript attachments (`instructions` at start, `nested_memory` on demand), not from the model's account.

Possible consequence for ASG-09 (**unverified**): if its work directory was inside a scratchpad, its sessions never auto-loaded instruction files either. Its synthesis notes one Inspect trial that never saw a 377-line `AGENTS.md`, which would fit this, but that is a hypothesis.

## Known limitations

- No model comparison exists yet; nothing here ranks Inspect against any comparator.
- Auth under the allowlist, skill-activation detection, evidence capture and the evaluator gates are unvalidated against real paid runs.
- The built-in skill set differs slightly between probes (19 vs 20 skills in two init events); each run records its own init event.
- The calibration samples are synthetic and keyword-matched; they test the scorer's gates, not the whole population of possible errors.
- Blinding is incomplete: Inspect's roadmap format is recognizable.
- Setup Audit full and the official recommender's shell discovery are outside the pilot tier.
- Raw clones and probe output are not published. They live in disposable container storage and will be lost when the session ends.
