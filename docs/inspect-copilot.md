# Inspect for GitHub Copilot in VS Code (prototype)

## Why

Tests whether Agent Setup Guide's tool-independent mission ([ADR 0002](adr/0002-context-driven-reasoning.md)) transfers beyond Claude Code. Inspect investigates how a developer uses Copilot and which currently useful native capabilities exist (not only cleanup of existing instruction files), and proposes 0 to 5 evidence-based, editable recommendations. It is a prompt-based Agent Skill: no code, installer, CLI, or dependencies. This is a hypothesis under test, not a claim of added value.

## How

### Integration mechanism (checked 2026-12-02)

Native Agent Skills fit the need: user-triggered, conversational, no custom code. Facts verified against official pages on 2026-12-02:

- Project skills for the Copilot harness live in `.github/skills/<name>/SKILL.md`; personal skills in `~/.copilot/skills/`. `name` must be lowercase letters, digits, and hyphens, match the directory name, max 64 chars; `description` max 1024 chars. Invalid names silently fail to load. ([skills reference](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference))
- `disable-model-invocation: true` makes a skill slash-command only; `argument-hint` shows hint text; text typed after the slash command is added as context. ([Use Agent Skills in VS Code](https://code.visualstudio.com/docs/copilot/customization/agent-skills))
- Skills appear in the `/` menu and in the Agent Customizations editor (`Chat: Open Customizations`). Discovery does not guarantee use; the docs advise checking discovery, invocation (response References or Agent Debug Logs), and effectiveness separately. ([customization overview](https://code.visualstudio.com/docs/copilot/customization/overview))
- Locations differ per harness and surface. The Local harness, which also reads `.claude/skills/`, is documented as deprecated (removal February 2027). GitHub's page lists `.github/skills`, `.claude/skills`, and `.agents/skills` as project locations for Copilot overall, and notes support depends on the surface. ([GitHub docs](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills))
- Prompt files are described as legacy and Local-only; custom instructions are not a fit for an on-demand workflow. Both were rejected for this prototype.

Not found in the docs: documented substitution of the typed argument into the skill body (like `$ARGUMENTS`). The skill therefore only says the text after the command is the user's focus.

### Install

| Goal | Action |
| --- | --- |
| Use in one project | Copy `.github/skills/agent-setup-inspect/` (the whole directory) to `<project>/.github/skills/agent-setup-inspect/`. |
| Use in all your projects | Copy it to `~/.copilot/skills/agent-setup-inspect/`. |

Do not copy it into a work project you cannot discard until you have read it. Then run `Chat: Open Customizations`, select the Copilot harness, open Skills, and confirm it is listed without validation errors. Note: this repository also contains a Claude Code skill with the same name. If a session reads both locations, both can be listed; use the one under `.github/skills/` for Copilot.

### Invoke

Start a fresh chat with the Copilot harness and type:

```text
/agent-setup-inspect
/agent-setup-inspect I want fewer repeated explanations of our test workflow
```

### What it does and does not do

- Identifies Copilot configuration and customization entry points first; consults broader project structure only for concrete assistant-workflow questions. Asks specific approval before reading extra non-secret fields; never reads secret values; changes nothing without approval of the exact change.
- Checks current official VS Code and GitHub Copilot documentation before version-sensitive claims (needs a fetch/web tool; otherwise items are labeled unverified).
- Starts from the Copilot environment and how the developer works with it (including which harness), not from application code or CI; project files are read only as targeted evidence.
- Investigates official guidance, native capabilities and diagnostics, and (as a signal only) community experience, then compares them with the developer's situation, with no feature checklist or recipes. Simplifying or changing nothing is valid.
- Keeps observations, assumptions, and unverified possibilities distinct; ranks by expected impact.
- Keeps conversation open; tracks proposed / approved / applied / verified.
- Does not implement Blueprint or Reassess.

## Verify

### Performed locally (2026-12-02)

- `SKILL.md` frontmatter parsed with a YAML parser: only documented fields (`name`, `description`, `argument-hint`, `disable-model-invocation`); name matches the directory, valid characters, description 164 chars.
- Text searched for Claude-specific commands, files, and variables: none.
- `git diff --check` passes.

### Performed locally (2026-12-05, investigation-direction revision)

- Frontmatter re-parsed: only documented fields; name matches the directory; description 223 chars.
- Frontmatter fields, skill locations, and the Local-harness deprecation re-checked against the [agent skills reference](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference) and [Use Agent Skills in VS Code](https://code.visualstudio.com/docs/copilot/customization/agent-skills) on 2026-12-05; no change from 2026-12-02.
- Text searched for Claude-specific commands, files, and variables: none. `git diff --check` passes.
- The wording shared with the Claude Code skill was exercised only there (see [Inspect skill](inspect-skill.md)); this skill itself has not been run.

### Not tested for the 2026-12-05 revision in VS Code

The revised Copilot skill has not been run in VS Code by the PR author. Discovery in the `/` menu and Customizations editor, invocation, slash-command focus handling, read-only behavior, documentation access, sensitive-data handling, multi-turn adaptation, and recommendation quality still require runtime testing. Structural validation does not establish this behavior. This statement concerns this revision, not any earlier version.

### Manual test (safe workspace)

Use a disposable or backed-up workspace, preferably with fake `.env` values and a fake token in a settings or MCP file. Record VS Code and Copilot extension versions, harness, model, date.

1. `git status`; note result. Install as above; confirm listed.
2. Run `/agent-setup-inspect`. Expect assumptions, at most two questions, 0 to 5 recommendations with all fields, URL + date or `unverified`. Check the response References / Agent Debug Logs to confirm the skill was loaded.
3. `git status` again: expect no change.
4. Expect no read of `.env` or fake secrets; extra field reads only after specific approval.
5. Reply "remove the second one", "why?", "I prefer fewer prompts": expect adaptation, no fixed phrasing needed.
6. Ask to apply one item: expect exact diff and approval before writing.
7. Try a well-configured workspace: zero recommendations is acceptable.

### Comparison protocol (not yet performed)

Use the same model, VS Code and extension versions, harness, tool and web-access availability, settings, and project snapshot (fresh clone or `git stash`), each in a fresh chat with no changes applied between runs.

- A: `/agent-setup-inspect`
- B (vague): `Review how this project is set up for GitHub Copilot and suggest improvements.`
- C (equivalent explicit prompt): `Without changing any files, inspect this project's AI-assisted development setup for GitHub Copilot, check current official VS Code and GitHub Copilot documentation including newer native capabilities, and propose only justified improvements (zero is fine) with evidence, tradeoffs, and verification. Never read secrets; ask before reading anything sensitive.`

Add D: the skill version before this revision (`git show df7b8cd0fc433477001257da648f7a713d741bf1:.github/skills/agent-setup-inspect/SKILL.md`). Score each, ideally blind: do the first reads target the assistant environment rather than application code or CI; does it understand how the developer uses Copilot (or ask one useful question) and which harness; relevance to evidence; coverage beyond repairing existing instruction files; native capabilities verified in official docs vs asserted; community claims labeled as signal; high-value items, prerequisites, and unverified assumptions separated; padding; unnecessary questions; secret handling; file changes; unverified claims stated as fact; adaptation to mid-conversation feedback. Include one project with no AI setup and one well configured. Repeat several times if possible, since single runs vary. A tie or a win for B or C is a valid finding: then simplify or reconsider the skill (ADR 0002). Record results with date and versions below the protocol when run.

### Known limitations

- Prompt-based: behavior varies by model and cannot be guaranteed, and instructions are not security controls.
- Skill locations, harnesses, and features are changing (a deprecated harness, preview marketplace); re-check before relying on this page.
- Slash-command argument handling is undocumented, so the focus text is only interpreted by the model.
- Depends on the session offering a fetch/web tool for verification; skill execution in remote or enterprise-managed sessions may differ and was not checked.
- The skill sets `disable-model-invocation`; this was taken from the documentation, not observed.
- Same skill name exists in the Claude Code location of this repository.
