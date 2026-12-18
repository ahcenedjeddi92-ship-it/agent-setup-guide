## What I observed

I checked file names, and read only the "Testing" lines of the subdirectory files and the Makefile target names.

- `CLAUDE.md` at the root says to run `make test` from the root.
- `services/billing/CLAUDE.md` says to run `pytest -q` from that directory.
- `services/web/AGENTS.md` says to run `npm run test:unit` from that directory.
- The Makefile has a `test` target. I didn't check what it runs.
- I found no `.claude/` directory, rules, or settings in the workspace. I did not look at user-level or managed settings.

## What the docs say (retrieved 2026-12-18)

Source: https://code.claude.com/docs/en/memory

- CLAUDE.md files in the working directory and above it load at launch. CLAUDE.md files in subdirectories load only when Claude reads a file there. A nested CLAUDE.md therefore only affects the session once Claude touches that directory.
- By default, `AGENTS.md` is read only when there is no `CLAUDE.md` in the working directory or above it. Your root `CLAUDE.md` exists, so by default `services/web/AGENTS.md` is probably not read. The docs describe on-demand subdirectory `AGENTS.md` loading only for the case where no `CLAUDE.md` counts. I read that as the default setup ignoring it, but the docs don't state this combination outright, so I'm marking it **unverified**. It needs the check below.
- The same page says that if two instructions contradict each other, Claude may pick one arbitrarily.
- The `AGENTS.md` behavior needs Claude Code v2.1.277 or later. I haven't checked your version.

## Likely explanation (inferred)

The three test commands don't truly conflict, because each is scoped to a directory. The friction probably comes from how they load:

1. The root file says `make test` with no scope. In a session started at the root, that instruction is always loaded, while a service's own instruction may not be.
2. Billing's instruction loads only after Claude reads a file in `services/billing`.
3. Web's `AGENTS.md` is likely never loaded, so Claude falls back to `make test`.

Claude's behavior then depends on which files it has opened so far. That matches the inconsistency your team describes.

## Recommendations

**1. Confirm what actually loads before changing anything**
- **Objective:** Replace guesses with evidence about which test instruction Claude sees in each situation.
- **Claude Code implementation:**
  - Start a fresh session at the root and run `/context all` to see the launch-time memory files.
  - Ask Claude to read a file in `services/billing`, then one in `services/web`. A `Loaded` line should appear in the terminal when a nested file loads.
  - Run `/doctor prompt-audit`, which reports conflicting or stale instructions and changes nothing until you ask.
  - Use the `InstructionsLoaded` hook only if this proves too hard to see by hand. I don't think you need it yet.
- **Evidence:** Inferred from the file layout and the docs. It has not been run.
- **Benefit:** Low effort, and it settles the unverified `AGENTS.md` question.
- **Tradeoffs:** None. It's read-only.
- **Effort:** About 10 minutes.
- **Verification:** The `/context all` output and the `Loaded` lines.
- **Status:** `proposed`
- **Sources:** https://code.claude.com/docs/en/memory, 2026-12-18

**2. Make the root instruction explicit about scope, and make web's file load**
- **Objective:** Every directory gets one unambiguous test command, and the root file doesn't read as a global rule.
- **Claude Code implementation:**
  - Reword the root line to something like "Tests run per service. From the repo root, `make test` runs all of them. Inside a service, use that service's CLAUDE.md." This only works if `make test` really does run everything, so check that first.
  - Fix web's loading. The simplest option is `services/web/CLAUDE.md` containing `@AGENTS.md`, which the docs list as a supported import pattern. You could instead rename the file, but the import keeps `AGENTS.md` usable by other tools. The docs also describe a `claude-md-and-agents-md` setting, but it is per-user and not read from project settings, so it can't fix this for the whole team.
- **Evidence:** Observed for the three files. The loading behavior is inferred from the docs.
- **Benefit:** Removes the ambiguity with two tiny edits and no new mechanism.
- **Tradeoffs:** Two places to keep in sync, though each file stays a few lines long.
- **Effort:** Small.
- **Dependencies:** Recommendation 1, so you confirm the cause first.
- **Verification:** In a new session, read a web file and check for a `Loaded` line. Then ask Claude "how do I run tests here?" from each directory.
- **Status:** `proposed`
- **Sources:** https://code.claude.com/docs/en/memory, 2026-12-18

**3. Make the commands themselves uniform (optional, and possibly the best fix)**
- **Objective:** Remove the need for per-directory instructions by giving every service the same command.
- **Claude Code implementation:** No Claude feature is needed. Have the root Makefile expose something like `make test-billing` and `make test-web`, so one CLAUDE.md line can say "use `make test[-service]`."
- **Evidence:** Inferred. You use plain `make` already, and CLAUDE.md asks for plain standard-library code.
- **Benefit:** The instructions can no longer drift apart, and humans and CI use the same entry points.
- **Tradeoffs:** It's a build-system change. Skip it if the services are intentionally independent.
- **Effort:** Small to medium.
- **Verification:** Run each target.
- **Status:** `proposed`
- **Sources:** None needed. This is a project decision, not a version-sensitive claim.

## What I rejected
- Hooks, rules with `paths:`, or plugins: nothing here shows a need for them. Path-scoped rules could replace the nested files, but at this size they add moving parts without much benefit.
- Changing nothing: not advisable, since the `AGENTS.md` and `CLAUDE.md` mix is a likely cause.

## Unverified or unknown
- Whether `services/web/AGENTS.md` actually loads in your setup.
- Your Claude Code version and your user-level settings.
- What `make test` does.
- Whether teammates start sessions at the root or inside service directories. This changes which files load at launch, so it's worth a quick answer. Which do they usually do?

I haven't changed any files. Which of these would you like to take further?

Sources:
- https://code.claude.com/docs/en/memory (retrieved 2026-12-18)
