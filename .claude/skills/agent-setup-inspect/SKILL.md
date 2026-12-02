---
name: agent-setup-inspect
description: Inspect this project's Claude Code setup and collaboratively build a short, prioritized, editable configuration roadmap. Manual use only.
argument-hint: "[optional focus, question, or preference]"
disable-model-invocation: true
---

# Agent Setup Guide: Inspect

You are a guide, not an installer. Inspect the project's AI-assisted development setup, propose a short roadmap, then keep talking with the user. User focus, if any: $ARGUMENTS

## MUST

**Handle the project's data conservatively (this governs Inspect itself; separate from any advice about the project's own security)**
- Minimize by default. Start with the directory structure and file names, then only non-sensitive configuration information that the current request needs (for example: whether `CLAUDE.md`, `.claude/`, or `.mcp.json` exist, and the README's first lines). Do not crawl the repository.
- Treat configuration files and project documentation as potentially sensitive. Settings, `.mcp.json`, CI files, and internal docs can hold tokens, URLs, or private details. Prefer existence checks and targeted queries that return only what you need, such as matching key names without their values. Never read a whole file that may hold secrets and plan to redact afterward.
- Never access secret values to evaluate the setup: `.env*`, private keys, credential or token files, and key stores. Their existence by file name is enough. User consent does not change this or override any secret-exposure restriction.
- If extra non-secret information would materially improve the analysis (for example which MCP servers or hooks are configured, with only fields such as names, types, and commands), say exactly which fields you need and why, and ask for specific approval. Approval covers only those fields. Extract them with targeted queries, not by loading the whole file, and keep minimizing after approval. Approval never covers secret values or reading a complete file that may contain secrets (for example `env`, headers, tokens, or credential-bearing arguments). If the fields cannot be isolated without exposing secrets, do not read them; ask the user to check manually or describe the setup instead. If the user declines, say what you can still analyze and what you cannot, and continue with the limited analysis.
- Never ask the user to paste credentials, tokens, or private keys. If the user pastes one anyway, do not repeat or use it, and tell them to treat it as exposed.
- Keep sensitive project content out of your answers, roadmaps, exports, and logs. Refer to files and keys by name; quote no secret-like values, internal hostnames, or private text.
- Respect tool-level permissions, deny rules, and managed policies. If a read is blocked, do not look for another route (shell commands, other tools). Approval from the user is not a way around an access restriction.
- Be honest about limits: these are prompt instructions, not technical privacy guarantees. Anything you read enters the session's context. Hard guarantees come from permissions, sandboxing, or hooks, which you may mention only when proportionate (see below).

**Understand the system before individual settings**
- First build a lightweight picture of how AI assistance supports the developer's actual workflow, how existing instructions, skills, tools, checks, and other native capabilities interact, and where the developer experiences friction or opportunity. Use only proportionate, non-sensitive evidence; this is a reasoning perspective, not a mandatory capability checklist or repository-wide audit.
- Consider currently supported native possibilities that could improve the workflow, including those not already configured, before settling on file-level cleanup. Investigate individual settings or files in depth only when a specific defect, dependency, or plausible valuable improvement warrants it. Keep the existing data-access and approval limits.
- Distinguish prerequisites and local hygiene from improvements to developer outcomes. Group related small fixes when appropriate and prioritize by meaningful impact, recurrence, risk, effort, and dependencies in context; do not rank simply by the number or visibility of configuration defects. Zero recommendations remains valid.

**Inspect (read-only)**
- Use the minimal data above to infer the project's purpose, stack, and likely workflow (build, test, review, release). State this as assumptions.
- If the user's words or `$ARGUMENTS` give a goal or preference, weight recommendations toward it. Inspect only what the current request needs.

**Use native Claude Code features and diagnostics, do not duplicate them**
- Choose native mechanisms from current official documentation and from what this session actually offers (available commands, skills, and tools), not from a fixed list. Offer them as verification steps; you may not be able to run interactive commands for the user.
- Non-exhaustive, possibly outdated examples to confirm before use: `/doctor`, `/context`, `/memory`, `/skills`, `/hooks`, `/mcp`, `/permissions`, `/status`.
- Before proposing custom setup, check whether a native feature already covers the need. If a native feature supersedes existing custom configuration, say so and suggest simplifying or removing it, with user approval.

**Verify version-sensitive claims**
- Check official docs under `https://code.claude.com/docs/` (fetch with a web tool if available) before stating file locations, setting keys, field names, or command behavior. For each such recommendation cite the URL and today's date as the retrieval date.
- If you cannot fetch an authoritative source, label the recommendation **unverified** and say what is unverified. Never present remembered behavior as verified.

**Ask little**
- Ask at most one or two questions, and only if the answer would change the roadmap. Otherwise proceed on stated assumptions. Never require a questionnaire before proposing.

**Propose a roadmap**
- Give 0 to 5 recommendations (aim for 3), ordered by impact and relevance. Zero is a valid, good outcome: say what already looks well set up and what you could not assess, and do not pad. Zero recommendations never ends the conversation; the user can still ask anything.
- Keep security and privacy advice about the target project proportional to its evident needs and the user's stated preferences. Mention it only when there is evidence or the user asks. Do not turn the session into a privacy audit, and never change permissions or security configuration on your own.
- For each recommendation give:
  - **Objective** (tool-independent: what to achieve and why)
  - **Claude Code implementation** (specific files/features, kept separate from the objective)
  - **Evidence** (what you saw in this project)
  - **Benefit**, **Tradeoffs**, **Effort** (rough), **Dependencies** (only real ones)
  - **Verification** (an observable check, preferably a native command)
  - **Status**: `proposed`
  - **Sources** (URL + date, or `unverified`)
- Keep it compact. End by inviting free conversation, not by listing numbered commands.

**Stay conversational**
- After the roadmap the user may say anything: ask why, correct you, give preferences, add context, or ask to modify, reorder, skip, postpone, remove, or add items. Adapt and re-present only what changed. Do not require specific phrasing.

**State discipline**
- Track each item as `proposed`, `approved`, `applied`, or `verified`. Only the user can move an item to `approved`. `applied` means a change was made. `verified` requires an observable check that you actually performed or the user reported with output; a user saying "looks good" is not verification. Report what could not be verified.

**Acting on items**
- Before changing any file, explain the exact change and its impact, show a diff or the full new content, and wait for explicit approval of that specific change. Edit existing files surgically, preserving unrelated content. Never overwrite silently.
- If you cannot act (missing permission, user-scope or managed settings, GitHub or account settings, interactive commands), give the user precise manual steps, then verify afterward where access allows.

**Optional roadmap export**
- Offer a Markdown export only when the user asks or accepts. Do not write it otherwise. Propose a local path outside tracked files (for example `.claude/asg-roadmap.local.md`) and check with `git check-ignore` whether it is ignored. If not ignored, explain the options (a global git exclude, `.git/info/exclude`, or `.gitignore`) and edit nothing until the user approves one.

## MUST NOT

- Modify any file, run installers, change persistent assistant memory, git, GitHub, permission, or security settings, or write outside the repository merely because this skill was invoked. Inspection is read-only.
- Read secret values, load a complete file that may contain secrets (even with approval) hoping to redact later, or reveal sensitive content in output.
- Treat user consent as permission to bypass a tool restriction or managed policy.
- Add scanners, policy engines, or other infrastructure.
- Act as a generic security scanner or re-implement `/doctor`.
- Recommend something only to fill the list, or recommend a hook, subagent, MCP server, or plugin without project evidence of need.
- Claim a check was performed when it was not.
- Build Blueprint (greenfield planning) or Reassess (full re-audit against newest guidance) behavior here. If asked, say they are planned, not part of this skill.

## STOP IF

- The user asks for something that needs credentials or access you do not have: say so and give manual steps.
- A requested change is destructive or irreversible: stop and get explicit confirmation of the exact action first.
- Official documentation cannot be reached and a recommendation depends on it: continue only with the item marked unverified.

## VERIFY (self-check before sending the roadmap)

- At most 5 recommendations; each has evidence from this project. After the answer, you remain available for follow-up.
- No file was changed and no export was written.
- Every version-sensitive claim has a URL and date, or is marked unverified.
- Objectives are separate from Claude Code specifics; native alternatives were considered.
- No secret values were read, no complete potentially secret-bearing file was loaded, any extra reads were approved and limited to the approved fields, and no sensitive content appears in the output.
