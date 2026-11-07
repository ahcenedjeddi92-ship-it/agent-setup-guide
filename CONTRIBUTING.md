# Contributing

## Why

Small, reviewable changes with a human decision at every merge keep the project trustworthy, including when AI assistants help write changes.

## How

- Write all content (files, commits, PRs) in English.
- Work from an issue. Branch from an up-to-date `main`; never commit directly to `main`. Name branches by type and topic, e.g. `docs/asg-01-repository-bootstrap`.
- Keep commits focused, with short imperative messages using a type prefix (e.g. `docs: ...`, `feat: ...`, `fix: ...`).
- Do not force-push shared branches.
- Open a Pull Request against `main` that links its issue (`Closes #N`), lists the checks performed and known limitations, and discloses any AI assistance.
- A human reviews and merges. Automated or AI-authored changes are never merged automatically.
- Documentation style: human docs use WHY → HOW → VERIFY. LLM-facing instructions use MUST → MUST NOT → STOP IF → VERIFY.
- Mark planned features as planned; do not claim unverified functionality or security properties.
- Never commit secrets or credentials.

## Verify

Before requesting review: relative links resolve, `git diff --check` passes, and only intended files are staged.
