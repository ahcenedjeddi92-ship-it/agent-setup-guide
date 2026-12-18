# ASG-10 harness (shared-evidence tier)

Replaces the ASG-09 shell scripts. Documentation of what is run, not a supported tool. Rationale and defect list: [../preflight.md](../preflight.md). Spend rules: [../pilot-proposal.md](../pilot-proposal.md).

- `campaign.py`: the **only** paid entry point. Stages `probe`, `calibration`, `generation`, `evaluation` run in order against one persistent ledger (`ledger.py`); see its docstring for the spend, fail-closed-cost, stop-condition and canary rules. Needs `--approval-file` (JSON with numeric `approved_usd`). `status` prints ledger state; `clear-halt --reason` is the only way to lift a halt.
- `asg10.py run --dry-run`: build a fresh pinned workspace per run, install the arm's skill or plugin from git objects and verify it byte-for-byte, and launch nothing. `asg10.py` has no paid path.
- `asg10.py evidence`: write `evidence.md` (tool inputs and result excerpts) for one run.
- `arms.json`: arms, shared settings and the two cases. `prompts/explicit.txt`: arm C.
- `build_ledgerleaf.py`: generates the original synthetic workspace (never committed as files).
- `init_probe.py`: capture only the session init event of a prepared run, then kill the session.
- `tests/`: offline tests with a stub `claude` (no network, no cost).

Sources expected under `--sources`: verified checkouts named `aisdk`, `self`, `official`, `setupaudit`, each with `HEAD` at the pinned SHA in `arms.json`. Do not run against private projects. Review a clone for auto-executing configuration (for example `SessionStart` hooks) before starting any session in it; vercel/ai is safe under the shared tier, Supabase is not without disabling hooks.
