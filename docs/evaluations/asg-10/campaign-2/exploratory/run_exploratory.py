#!/usr/bin/env python3
"""PREPARED, NOT LAUNCHED. Exploratory A-vs-E study: 12 generation sessions, no model evaluator (see protocol.md).

Re-uses the frozen Campaign (freeze verification, billing preflight, ledger, canary, stop conditions) and the existing metrics.py and
blind.py. It adds no evaluator, scorer or prompt, and never calls run_stage, so no stage record of the stopped campaign is needed.

  plan        free: the 12 planned runs (randomized order) and the cost estimate
  generation  PAID: run the 12 sessions (canary first). Refuses without an approval file whose scope contains 'exploratory'
  metrics     free: cost, latency, turns, tool usage, exploration and privacy per settled run -> JSON (no model)
Blinded packets: harness/blind.py build, exactly as documented in protocol.md.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ASG / "harness"), str(ASG / "calibration")]
import asg10  # noqa: E402
import campaign  # noqa: E402
import metrics  # noqa: E402
from ledger import LedgerError, load_approval  # noqa: E402

CONFIG = HERE / "arms.json"
FROZEN = ASG / "campaign-2" / "arms.json"
MAX_APPROVED_USD = 2.5
MAX_SESSIONS = 12
PER_RUN = {"A": (0.095, 0.116, 0.165), "E": (0.105, 0.128, 0.180)}   # low / expected / high USD per generation run (protocol.md)


def estimate(cfg):
    n = len(cfg["campaign"]["cases"]) * cfg["campaign"]["reps"]
    return {"runs": 2 * n, "usd": {k: round(n * (PER_RUN["A"][i] + PER_RUN["E"][i]), 2) for i, k in enumerate(("low", "expected", "high"))}}


def plan(cfg):
    camp = campaign.Campaign.__new__(campaign.Campaign)
    camp.cfg, camp.camp, camp.seed = cfg, cfg["campaign"], cfg["campaign"]["seed"]
    return [camp.gen_key(*cell) for cell in camp.generation_plan()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    g = sub.add_parser("generation")
    for p in (g,):
        p.add_argument("--work", required=True); p.add_argument("--sources", required=True); p.add_argument("--approval-file", required=True)
    m = sub.add_parser("metrics")
    m.add_argument("--work", required=True); m.add_argument("--approval-file", required=True)
    a = ap.parse_args()
    cfg = json.loads(CONFIG.read_text())
    if a.cmd == "plan":
        print(json.dumps({"order": plan(cfg), "estimate": estimate(cfg), "launches": "nothing"}, indent=1))
        return
    approval, cap, _ = load_approval(a.approval_file)
    if "exploratory" not in str(approval.get("scope", "")).lower() or cap > MAX_APPROVED_USD + 1e-9:
        asg10.die(f"needs an approval file with scope 'exploratory' and approved_usd <= {MAX_APPROVED_USD}; refusing")
    if a.cmd == "generation":
        print("billing preflight:", json.dumps(campaign.billing_preflight()))
    camp = campaign.Campaign(a.work, getattr(a, "sources", None), a.approval_file, str(CONFIG))
    if a.cmd == "generation":
        used = sum(1 for line in (Path(camp.work) / "ledger.jsonl").read_text().splitlines() if '"t": "reserve"' in line)
        if used >= MAX_SESSIONS:  # the approval allows 12 sessions in total INCLUDING retries
            asg10.die(f"{used} sessions already reserved; the approval allows at most {MAX_SESSIONS} including retries; refusing")
        try:
            passed, detail = camp.stage_generation()
        except LedgerError as e:
            passed, detail = False, {"stopped": str(e)}
        camp.ledger.stage_done("generation", passed, detail)
        print(f"generation: {'COMPLETE' if passed else 'NOT COMPLETE'} {json.dumps(detail)[:400]}")
        sys.exit(0 if passed else 1)
    out = {}
    for key, g_ in sorted(camp.ledger.valid_results("generation").items()):
        out[key] = metrics.run_metrics(camp.work / "runs" / g_["run"], cfg["cases"][g_["case"]]["metrics"])
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
