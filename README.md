# Agent Setup Guide

An on-demand guide for configuring, maintaining, and improving AI-assisted development environments.

## Status

**Prototype.** **Inspect** exists as two prompt-based skills: one for Claude Code (passed a one-shot smoke test, not tested on another project or in multi-turn use; see [manual test](docs/inspect-skill.md#verify)) and one for GitHub Copilot in VS Code (**untested**: only its structure was validated locally; see [Copilot Inspect](docs/inspect-copilot.md#verify)). Blueprint and Reassess are not implemented. There is no runtime code, CLI, installer, or CI.

## Why

Setting up an AI coding assistant involves many choices (instructions files, permissions, hooks, tooling). Good choices depend on the project and on current official guidance, which changes. This project aims to help users make those choices deliberately, using each assistant's native features, and to verify the result.

## Audience

Developers who use, or plan to use, an AI coding assistant on their projects.

## Assistants

- **Claude Code**: first target. Inspect prototype implemented, minimally tested.
- **GitHub Copilot in VS Code**: Inspect prototype written, not yet run in VS Code.
- **Codex**: possible future integration. Nothing is planned in detail.

## Modes

| Mode | Purpose | Status |
| --- | --- | --- |
| Inspect | Review an existing project's AI development setup and suggest relevant improvements. | Prototype for Claude Code and (untested) GitHub Copilot in VS Code: `/agent-setup-inspect` |
| Blueprint | Propose a modular setup roadmap from a project description and user preferences. | Planned |
| Reassess | Compare an existing setup and roadmap with the latest verified official guidance and the current project state. | Planned |

Every recommendation should state its purpose, expected benefit, effort, dependencies, and verification method. Users can select, modify, reorder, postpone, or reject recommendations.

## Try Inspect

In Claude Code, from a project where the skill is available, type `/agent-setup-inspect`. It starts from project structure and file names, asks before extracting extra non-secret configuration fields (targeted, never whole sensitive files or secret values), proposes up to five recommendations, and continues as a conversation. It changes nothing without your approval. These are prompt instructions, not technical privacy guarantees. To use it in another project, copy `.claude/skills/agent-setup-inspect/` into that project or into `~/.claude/skills/`. Details, manual test, and limitations: [Inspect skill](docs/inspect-skill.md).

For GitHub Copilot in VS Code, copy `.github/skills/agent-setup-inspect/` into your project's `.github/skills/` and type `/agent-setup-inspect` in a fresh chat. It is untested in VS Code; see [Inspect for GitHub Copilot](docs/inspect-copilot.md).

## Principles

- Configuration decisions are independent of any one assistant; assistant-specific details live in separate implementations.
- Prefer native assistant features over custom infrastructure.
- Conversational and on-demand.
- Verify version-sensitive advice against official sources.
- Never silently overwrite existing configuration.
- Personal roadmaps stay local and untracked by default; Markdown is the primary roadmap format.

## Documents

- [Architecture decision 0001: native-first guided setup](docs/adr/0001-native-first-guided-setup.md)
- [Architecture decision 0002: context-driven reasoning](docs/adr/0002-context-driven-reasoning.md)
- [Inspect skill (Claude Code)](docs/inspect-skill.md)
- [Inspect for GitHub Copilot in VS Code](docs/inspect-copilot.md)
- [Roadmap](docs/roadmap.md)
- [Contributing](CONTRIBUTING.md)

## Verify

Each claim in this README about functionality is marked "planned" unless an implementation exists in the repository. The implementations are `.claude/skills/agent-setup-inspect/SKILL.md` (one-shot smoke test only) and `.github/skills/agent-setup-inspect/SKILL.md` (structure validated only; never run in VS Code).
