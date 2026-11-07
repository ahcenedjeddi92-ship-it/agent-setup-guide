# Agent Setup Guide

An on-demand guide for configuring, maintaining, and improving AI-assisted development environments.

## Status

**Prototype.** Only **Inspect** for Claude Code exists, as a single prompt-based skill. It passed a one-shot smoke test in this repository, but has not been tested on another project or in multi-turn use (see [manual test](docs/inspect-skill.md#verify)). Blueprint and Reassess are not implemented. There is no runtime code, CLI, installer, or CI.

## Why

Setting up an AI coding assistant involves many choices (instructions files, permissions, hooks, tooling). Good choices depend on the project and on current official guidance, which changes. This project aims to help users make those choices deliberately, using each assistant's native features, and to verify the result.

## Audience

Developers who use, or plan to use, an AI coding assistant on their projects.

## Assistants

- **Claude Code**: first target. Inspect prototype implemented, minimally tested.
- **Codex, GitHub Copilot**: possible future integrations. Nothing is planned in detail.

## Modes

| Mode | Purpose | Status |
| --- | --- | --- |
| Inspect | Review an existing project's AI development setup and suggest relevant improvements. | Prototype for Claude Code: `/agent-setup-inspect` |
| Blueprint | Propose a modular setup roadmap from a project description and user preferences. | Planned |
| Reassess | Compare an existing setup and roadmap with the latest verified official guidance and the current project state. | Planned |

Every recommendation should state its purpose, expected benefit, effort, dependencies, and verification method. Users can select, modify, reorder, postpone, or reject recommendations.

## Try Inspect

In Claude Code, from a project where the skill is available, type `/agent-setup-inspect`. It starts from project structure and file names, asks before extracting extra non-secret configuration fields (targeted, never whole sensitive files or secret values), proposes up to five recommendations, and continues as a conversation. It changes nothing without your approval. These are prompt instructions, not technical privacy guarantees. To use it in another project, copy `.claude/skills/agent-setup-inspect/` into that project or into `~/.claude/skills/`. Details, manual test, and limitations: [Inspect skill](docs/inspect-skill.md).

## Principles

- Configuration decisions are independent of any one assistant; assistant-specific details live in separate implementations.
- Prefer native assistant features over custom infrastructure.
- Conversational and on-demand.
- Verify version-sensitive advice against official sources.
- Never silently overwrite existing configuration.
- Personal roadmaps stay local and untracked by default; Markdown is the primary roadmap format.

## Documents

- [Architecture decision 0001: native-first guided setup](docs/adr/0001-native-first-guided-setup.md)
- [Inspect skill](docs/inspect-skill.md)
- [Roadmap](docs/roadmap.md)
- [Contributing](CONTRIBUTING.md)

## Verify

Each claim in this README about functionality is marked "planned" unless an implementation exists in the repository. The only implementation is `.claude/skills/agent-setup-inspect/SKILL.md`; it has only had a one-shot smoke test.
