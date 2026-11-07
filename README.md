# Agent Setup Guide

An on-demand guide for configuring, maintaining, and improving AI-assisted development environments.

## Status

**Documentation only.** No mode below is implemented yet. This repository currently contains the product scope, one architecture decision, a roadmap, and contribution rules. There is no runtime code, skill, CLI, installer, or CI.

## Why

Setting up an AI coding assistant involves many choices (instructions files, permissions, hooks, tooling). Good choices depend on the project and on current official guidance, which changes. This project aims to help users make those choices deliberately, using each assistant's native features, and to verify the result.

## Audience

Developers who use, or plan to use, an AI coding assistant on their projects.

## Assistants

- **Claude Code**: first target (planned, not yet implemented).
- **Codex, GitHub Copilot**: possible future integrations. Nothing is planned in detail.

## Modes (planned)

| Mode | Purpose |
| --- | --- |
| Inspect | Review an existing project's AI development setup and suggest relevant improvements. |
| Blueprint | Propose a modular setup roadmap from a project description and user preferences. |
| Reassess | Compare an existing setup and roadmap with the latest verified official guidance and the current project state. |

Every recommendation should state its purpose, expected benefit, effort, dependencies, and verification method. Users can select, modify, reorder, postpone, or reject recommendations.

## Principles

- Configuration decisions are independent of any one assistant; assistant-specific details live in separate implementations.
- Prefer native assistant features over custom infrastructure.
- Conversational and on-demand.
- Verify version-sensitive advice against official sources.
- Never silently overwrite existing configuration.
- Personal roadmaps stay local and untracked by default; Markdown is the primary roadmap format.

## Documents

- [Architecture decision 0001: native-first guided setup](docs/adr/0001-native-first-guided-setup.md)
- [Roadmap](docs/roadmap.md)
- [Contributing](CONTRIBUTING.md)

## Verify

Each claim in this README about functionality is marked "planned" unless an implementation exists in the repository. At this time none does.
