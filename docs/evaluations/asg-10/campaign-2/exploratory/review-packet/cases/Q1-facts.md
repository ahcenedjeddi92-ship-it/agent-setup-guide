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
