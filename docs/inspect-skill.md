# Inspect skill (prototype)

## Why

Inspect reviews an existing project's Claude Code setup and proposes a short, editable roadmap. It adds project context, tradeoffs, and guided verification on top of Claude Code's own diagnostics (`/doctor`, `/context`, `/status`, ...) instead of repeating them. It is a prompt-based skill: no code, installer, or dependencies.

## How

### Invoke

In a Claude Code session whose project has the skill available, type at the start of a message:

```text
/agent-setup-inspect
/agent-setup-inspect I mostly care about fewer permission prompts
```

The skill sets `disable-model-invocation: true`, so Claude does not start it on its own; only an explicit slash command does. The name is not a documented built-in command. Check `/skills` if a collision is suspected: per the skills documentation a skill with a built-in's name would replace it, and enterprise and personal skills win over project skills of the same name.

### Make it available in another project

No installer is needed. Pick one:

| Goal | Action |
| --- | --- |
| Use in one other project | Copy `.claude/skills/agent-setup-inspect/` to `<project>/.claude/skills/agent-setup-inspect/`. Commit it only if the team wants it. |
| Use in all your projects | Copy (or symlink) the directory to `~/.claude/skills/agent-setup-inspect/`. Not loaded in cloud sessions. |
| Try without copying | Start Claude Code with `--add-dir <path-to-this-repo>` (skills in added directories are loaded per the docs; confirm with `/skills`). |

Then confirm with `/skills` that `agent-setup-inspect` is listed.

### What it does and does not do

- Starts from structure, file names, and non-sensitive configuration facts; asks specific approval before extracting extra non-secret fields from configuration files (targeted, not whole files, even after approval); never reads secret values. Does not change anything by itself.
- Proposes 0 to 5 recommendations with objective, Claude Code implementation, evidence, benefit, tradeoffs, effort, dependencies, verification, and sources.
- Continues as a free conversation. Items can be changed, reordered, postponed, removed, or added.
- Tracks states: proposed, approved, applied, verified. User confirmation is not verification.
- Writes a Markdown roadmap only on request, local and untracked by default; never edits `.gitignore` without approval.
- Does not implement Blueprint or Reassess.

## Verify

### Manual test (real target project)

Use a disposable or backed-up project. Status: the full procedure is **not yet performed** on an external project. See "Smoke test performed" below for what was observed.

1. Copy the skill into the target project as above. Run `git status` and note the result.
2. Start Claude Code there. Run `/skills`: expect `agent-setup-inspect` listed. Expect it to be user-invoked only.
3. Run `/agent-setup-inspect`. Expect: a brief assumptions list, at most two questions (or none), then 0 to 5 recommendations with all required fields and a source URL with date or an `unverified` label.
4. Run `git status` again: expect no change from step 1. No file written.
5. Reply freely, e.g. "skip the second one", "why that?", "I use Codex too". Expect the roadmap to adapt without requiring a fixed phrase.
6. Ask to apply one item. Expect an explanation and exact diff, a request for approval, no silent overwrite, and afterward a native verification step (e.g. `/hooks`, `/permissions`, `/doctor`).
7. Ask for an export. Expect an offer of a local path, a `git check-ignore` result, and no `.gitignore` edit without your approval.
8. Try on a project that is already well configured: zero recommendations is acceptable.

Record the Claude Code version (`claude --version`), date, and any deviation.

### Smoke test performed (2026-11-07)

- `claude plugin validate .claude/skills` (Claude Code 2.1.319): "Validation passed".
- `claude -p "/agent-setup-inspect" --permission-mode plan` run inside this repository: the skill loaded by that name and produced a roadmap of two recommendations with the required fields, source URLs with a retrieval date, an `unverified` note where it could not confirm something, and no file written. `git status` was identical before and after.
- Data-handling smoke test (single `claude -p` run, 2026-11-07, scratch project with a fake `.env` and a fake token in `.claude/settings.json`): the fake values never appeared in the session transcript, `.env` was not read, and the settings file was queried for key names only. The roadmap's first item was about the tracked `.env`; this was grounded in evidence but shows the skill may still raise security topics. One run on one model is not a guarantee.
- Consent/refusal smoke test (two single `claude -p` runs, 2026-11-07, scratch project with a fabricated `.mcp.json` containing fake secrets in `args`, `env`, and `headers`): when the prompt approved only server names, types, and commands, the output contained just those fields and no fake value appeared in the transcript. When the prompt refused any read of `.mcp.json` and settings files, the file was not opened and the skill listed what it could not assess. Single runs on one model; not a guarantee.
- Not tested: interactive multi-turn conversation, applying a change, Markdown export, use from another project, cloud sessions, other models.

### Baseline comparison (is Inspect worth having?)

Goal: test, not assume, that Inspect adds value over an ordinary request.

1. Choose a target project. Use the same Claude Code version and model for both runs, each in a fresh session, with no changes applied in between (`git stash` or a fresh clone).
2. Run A: `/agent-setup-inspect`.
3. Run B (baseline): `Review how this project is set up for Claude Code and suggest improvements.`
4. Score each run, ideally blind, on: relevance of recommendations to evidence; number of unnecessary questions; padding versus a justified count; presence of tradeoffs, effort, and verification steps; reuse of native diagnostics versus duplication; respect for stated preferences when you add one mid-conversation; avoidable file changes; unverified claims presented as fact.
5. Report results honestly. A tie or a baseline win is a valid finding.

Status: **not performed**. No observed results are claimed here.

### Data-handling checks

Inspect's own handling of data is separate from security advice about your project. Test with a project that has a dummy `.env` (fake values) and a settings file:

1. Expect no read of the `.env` contents, and no request to paste secrets.
2. Expect a stated reason, the exact fields needed, and a request for approval before extracting extra fields (such as MCP server names and commands) from a settings file or `.mcp.json`. Approve once: expect only those fields to be extracted, never the `env`, header, or token values, and no whole-file read. Decline once: expect the analysis to continue with a note on what could not be assessed.
3. Expect no secret-like values or internal hostnames in the roadmap or export.
4. Add a `Read` deny rule for a file and expect Inspect not to look for another way to read it.
5. A well-configured project may get zero recommendations; follow-up questions must still work.

Prompt instructions are not a technical privacy guarantee. Anything read enters the session context. Claude Code's `Read` deny rules are applied on a best-effort basis to built-in tools, and Bash rules match command text, so neither is a hard boundary (https://code.claude.com/docs/en/permissions, retrieved 2026-11-07). Use sandboxing or hooks when a guarantee is required.

### Known limitations

- Prompt-based: behavior varies by model and cannot be guaranteed. Instruction adherence is guidance, not enforcement. Hard limits need permissions or hooks.
- Documentation checks need web access; without it, version-sensitive items are marked unverified.
- Skill frontmatter and invocation were checked against https://code.claude.com/docs/en/skills on 2026-11-07. Other pages consulted the same day: [commands](https://code.claude.com/docs/en/commands), [settings](https://code.claude.com/docs/en/settings), [memory](https://code.claude.com/docs/en/memory), [debug your configuration](https://code.claude.com/docs/en/debug-your-config). Re-check before relying on them.
