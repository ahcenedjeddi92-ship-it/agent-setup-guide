#!/usr/bin/env python3
"""Export sanitized pilot results from campaign ledgers and run directories. Read-only; writes only under results/.

usage: export_results.py <work-dir> <invalidated-ledger.jsonl> <out-dir>
Raw traces, transcripts, debug logs and credentials are never copied. Local paths are replaced by placeholders.
"""
import json
import re
import sys
from pathlib import Path

work, old_ledger, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
(out / "data").mkdir(parents=True, exist_ok=True)
(out / "reports").mkdir(parents=True, exist_ok=True)


def san(s):
    s = re.sub(r"/home/[^/\s]+/asg10-work/runs/[^/\s`'\"]+/ws", "<workspace>", s)
    s = re.sub(r"/tmp/claude-\d+/s/[^\s`'\"]*", "<scratchpad>", s)
    return s.replace(str(work), "<work>")


def read(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def sessions(recs, tag):
    res = {r["sid"]: r for r in recs if r["t"] == "reserve"}
    out_ = []
    for r in recs:
        if r["t"] == "settle":
            out_.append({"ledger": tag, "sid": r["sid"], "stage": r["stage"], "key": r["key"], "attempt": res[r["sid"]]["attempt"],
                         "reserved_max_usd": res[r["sid"]]["max"], "charged_usd": round(r["charged"], 6), "valid": r["valid"],
                         "reasons": [san(x) for x in r["reasons"]]})
    return out_


cur, old = read(work / "ledger.jsonl"), read(old_ledger)
json.dump({"current_ledger_cap_usd": cur[0]["cap"], "current_ledger_approval": cur[0]["approval"],
           "sessions": sessions(old, "invalidated-scratchpad-location") + sessions(cur, "current")},
          open(out / "data" / "sessions.json", "w"), indent=1)

gen = {r["key"]: r for r in cur if r["t"] == "settle" and r["stage"] == "generation" and r["valid"]}
ev = {r["key"]: r["data"] for r in cur if r["t"] == "settle" and r["stage"] == "evaluation" and r["valid"]}
runs, evals = [], []
for k, r in sorted(gen.items()):
    m = json.loads((work / "runs" / r["data"]["run"] / "out" / "meta.json").read_text())
    s = m["summary"]
    runs.append({"key": k, "case": r["data"]["case"], "arm": r["data"]["arm"], "label": m["label"], "cost_usd": round(r["charged"], 4),
                 "seconds": m["seconds"], "turns": s["result"]["num_turns"], "tool_calls": s["tool_calls"],
                 "activation_verified": m["activation"].get("verified"), "workspace_unchanged": m["workspace_unchanged"],
                 "permission_denials": len(s["result"]["permission_denials"]), "model": s["init"]["model"],
                 "claude_code_version": s["init"]["claude_code_version"], "unavailable_by_design": m["unavailable_by_design"],
                 "report_chars": len(r["data"]["report"])})
    (out / "reports" / f"{k}.md").write_text(san(r["data"]["report"]).rstrip() + "\n")
    for kind in ("F1", "F2", "U"):
        evals.append({"run": k, "pass": kind, "output": json.loads(json.dumps(ev[f"{k}-{kind}"]))})
json.dump(runs, open(out / "data" / "runs.json", "w"), indent=1)
json.dump(evals, open(out / "data" / "evaluations.json", "w"), indent=1)
probes = {r["key"]: san(r["data"]["answer"]) for r in cur if r["t"] == "settle" and r["stage"] == "probe" and r["valid"]}
json.dump(probes, open(out / "data" / "runtime_probes.json", "w"), indent=1)
print(len(runs), "runs,", len(evals), "evaluator outputs,", len(probes), "probes exported")
