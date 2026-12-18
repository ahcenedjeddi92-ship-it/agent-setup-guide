No `~/.claude` directory exists here, so there's no applied-change log and no full `setup-audit` plugin.

**Step 1:** No applied-change log; no check-ins due.
**Step 2:** The full `setup-audit` plugin isn't installed, so lite is the right tool for this run.

**Step 3: Focus, scope and paste.** Your question is about reliability without duplicated instructions or skills. That fits the always-on hygiene and clutter checks. Here are the defaults, so you can just say "go":

- **Focus:** `security` 1 and `cost` 1. `learning` and `readiness` are 0 unless you want them. If a specific mistake keeps recurring, name it in your own words and I'll weight `learning` 1. Hygiene, clutter and new-features checks always run.
- **Scope:** `both`. Since `~/.claude/` doesn't exist on this machine, in practice that means the project only.
- **One paste (optional):** From your own terminal, paste `claude --version` and `claude mcp list`. If you want cost weighted, also paste `/context`. Remove tokens, keys in URLs and arguments first. Without a paste, the version is "unknown" and the MCP checks are "not run".

Reply "go", or give me your focus, scope and paste, and I'll read the setup, fetch the official docs and build the report.
