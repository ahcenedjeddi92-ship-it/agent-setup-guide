# Harness notes

Scripts used for ASG-09. They are documentation of what was run, not a supported tool.

- `trial.sh <project> <trial> <A|B> <prompt-file>`: copies `$ASG09_WORKDIR/<project>/src` to a fresh workspace, creates a disposable `CLAUDE_CONFIG_DIR`, installs `$ASG09_WORKDIR/inspect-SKILL.md` user-scope for variant A only, runs `claude -p`, and records tree hashes and git status before/after.
- `evalrun.sh <project> <case> <rep>`: runs `/agent-setup-evaluate` in a separate config dir with only one trial's sanitized files.
- `sanitize.py`, `summ.py`: build neutral report/evidence files and summarize `stream-json`. `stream-json` does not echo the prompt; verify skill injection from the session transcript under the config dir.
- Prompts: `prompt-A.txt` (`/agent-setup-inspect`), `prompt-B.txt` (the protocol's explicit prompt, verbatim).

Do not run these against private projects. Review the clone for auto-executing config (for example `.claude/settings.json` hooks) first.
