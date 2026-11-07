# ADR 0001: Native-first guided setup

- Status: Accepted
- Date: 2026-11-07

## Why

Users need help choosing how to configure AI coding assistants. Custom infrastructure (installers, servers, databases, orchestration) would add maintenance cost, drift from official behavior, and duplicate what assistants already provide. The first deliverable should be small enough to validate usefulness before anything heavier is built.

## Decision

1. **Native-first.** Use each assistant's own mechanisms (for Claude Code: its documented extension points) rather than custom runtime code. No CLI, installer, server, database, or orchestration framework.
2. **Guided and conversational.** The user chooses what to apply. Recommendations can be accepted, modified, reordered, postponed, or rejected.
3. **Decisions separate from implementation.** A tool-independent description of *what* to configure and *why* is kept apart from assistant-specific *how*. A new assistant should only need a new implementation layer, not new decision logic.
4. **Markdown first.** Roadmaps are Markdown. Personal roadmaps are local and untracked by default. HTML visualization may be considered later.
5. **Verified guidance.** Version-sensitive recommendations are checked against official sources before being presented.
6. **No silent overwrites.** Existing configuration is never replaced without explicit user approval.

## How

- Shared concepts (modes, recommendation fields) are described once in tool-independent documents.
- Assistant-specific material is added per assistant, only when that integration is built.
- Human documents follow WHY → HOW → VERIFY. Future LLM-facing instructions follow MUST → MUST NOT → STOP IF → VERIFY.
- No directory structure is fixed beyond what exists today; structure is added when a concrete need appears.

## Consequences

- Low maintenance and fast iteration.
- Capabilities are limited to what assistants natively support.
- The tool-independent/tool-specific split is a convention, not yet proven; it will be reviewed when a second assistant is considered.

## Verify

- The repository contains no runtime code, dependencies, or CI.
- Adding a second assistant requires no change to this decision's tool-independent parts (checked when such an integration is proposed).
