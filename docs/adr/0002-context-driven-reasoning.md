# ADR 0002: Context-driven reasoning over predefined recipes

- Status: Proposed
- Date: 2026-12-01
- Related: [ADR 0001 — Native-first guided setup](0001-native-first-guided-setup.md)

## Why

Asking a general coding assistant to "improve the setup" leaves the mission ambiguous. It may prioritize documentation cleanup, application code quality, or familiar configuration patterns rather than helping the developer use the most relevant **current** AI development capabilities. Agent Setup Guide should provide a reliable purpose and boundaries without deciding which technical solutions are right in advance.

## Decision

1. **A stable mission, not a catalog.** Help developers evaluate and improve their AI-assisted development environment using their project's actual context, workflow, goals, and preferences. Existing instructions and configuration are evidence to assess, not the limit of possible improvements.
2. **Model-led reasoning.** Let the model investigate the situation, consult up-to-date official sources, compare meaningful alternatives, and decide whether any change is worthwhile. Do not prescribe permission profiles, command lists, feature checklists, or reusable configuration recipes as default answers.
3. **Discover native opportunities.** Look beyond maintenance of existing files when relevant. Consider current capabilities of the user's actual assistant and environment before suggesting custom mechanisms. Newer does not automatically mean better; recommending no change is valid.
4. **User-controlled decisions.** Keep the conversation open. Ask only questions that materially affect the advice, explain benefits and tradeoffs, and let the user revise, defer, reject, or approve proposed changes.
5. **Explicit boundaries.** Minimize exposure of project data, respect technical access controls, obtain approval for changes, never claim that prompt instructions enforce security, and distinguish observed evidence from uncertainty. Tool-specific steps must be verified for the environment in question.
6. **Common purpose, native implementation.** Inspect, Blueprint, and Reassess share this approach. Their entry points differ, while assistant-specific integrations use appropriate native mechanisms. Do not assume one assistant's commands or file conventions apply to another.

## Investigation direction

The guide defines **what deserves attention and why**, not a prescribed procedure or the answers to produce. For an existing environment, orient investigation toward how the developer actually uses their AI coding assistant and which native customizations are already available or in use. If no AI setup exists, establish only the minimum context needed to advise on a useful starting point.

Ground possible improvements in a current understanding of the assistant's ecosystem: official vendor guidance, available native capabilities and diagnostics, and relevant practical experience or community feedback. Treat official documentation as the authority for supported behavior; treat feedback as a signal to examine, not proof or a rule to copy. Verify version-sensitive claims for the actual assistant, surface, and environment.

Use project code and infrastructure only as **targeted evidence** when a concrete AI-workflow question warrants it, not as the default object of a code-quality or application audit. Compare what is possible with what the developer needs and already has; investigate meaningful alternatives, including simplifying or changing nothing.

This is a **stable direction for attention, not a mandatory sequence or a feature inventory**. The model decides which sources, tools, questions, checks, and options are relevant, and must explain its assumptions, evidence, uncertainty, and tradeoffs. The guide never predetermines a command, skill, hook, or other solution merely because it exists.

## Evidence-driven depth

A credible recommendation requires **decision-relevant investigation, not just plausible wording or a stack of citations**. Treat an early explanation as a hypothesis. Read the relevant parts of authoritative sources rather than inferring technical behavior from headlines or snippets; consider alternatives, limitations, and counterevidence when they might change the advice.

Use practical feedback selectively to learn how supported features behave in real workflows. A prominent post or highly voted answer is not automatically representative. When a discussion is material, examine substantive replies, corrections, version context, and unresolved objections; useful minority observations may outweigh popularity. Do not search community sources by default when they cannot improve the decision, and never leak private project details in searches.

Spend effort where uncertainty affects the recommendation. Pursue a contradiction or important gap; stop when additional research is unlikely to change the decision, is inaccessible, or would require disproportionate access. Say what is established, what is inferred, and what remains unverified. Keep the **answer concise even when the investigation is deep**. Neither source quotas nor exhaustive searches demonstrate expertise.

## How

- Write human-facing requirements as objectives and constraints, not predetermined solutions.
- Keep the reusable purpose independent of Claude Code, GitHub Copilot, Codex, or any particular model.
- Check current authoritative documentation when capabilities, syntax, availability, or security behavior could have changed.
- Prefer the smallest native implementation needed for the observed use case; do not introduce a framework merely to express this decision.
- Continue to follow ADR 0001 for native-first delivery, Markdown plans, approval, and verification.

## Consequences

- Recommendations are harder to predict but should be more relevant to the specific developer and current tools.
- The guide must be evaluated on justified decisions and useful dialogue, not on the number of suggestions or features mentioned.
- A simple, well-scoped prompt may perform as well as a skill. Compare them fairly and simplify the guide if added instructions do not improve outcomes.
- The Copilot integration is an experiment; this ADR does not imply it is already supported.

## Verify

- Review new modes and integrations for hardcoded configuration catalogs, default profiles, stale native-command assumptions, and unnecessary infrastructure.
- Test on a real project with a fixed model, tool availability, settings, and project snapshot. Compare the guide with both a vague request and an equivalent explicit prompt.
- Check whether recommendations consider current native opportunities, are grounded in evidence, respect preferences, and can be revised conversationally. Report failures and unverified claims.
