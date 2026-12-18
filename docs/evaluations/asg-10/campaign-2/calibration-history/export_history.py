#!/usr/bin/env python3
"""Export a failed calibration attempt from its ledger so the failure is preserved as evidence.

usage: export_history.py <work-dir> <label> <out-dir>
Writes <label>-sessions.json (every session's stage, key, attempt, cost, validity, reasons) and <label>-evaluator-outputs.json
(the evaluators' parsed outputs for the calibration sessions; these are synthetic samples, not project data).
"""
import json
import sys
from pathlib import Path

work, label, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
recs = [json.loads(l) for l in (work / "ledger.jsonl").read_text().splitlines() if l.strip()]
res = {r["sid"]: r for r in recs if r["t"] == "reserve"}
sessions, outputs = [], {}
for r in recs:
    if r["t"] == "settle":
        sessions.append({"sid": r["sid"], "stage": r["stage"], "key": r["key"], "attempt": res[r["sid"]]["attempt"], "charged_usd": round(r["charged"], 6),
                         "valid": r["valid"], "reasons": r["reasons"]})
        if r["stage"] == "calibration" and r["valid"]:
            outputs[r["key"]] = r["data"]
stages = [{"stage": r["stage"], "passed": r["passed"], "detail": r.get("detail")} for r in recs if r["t"] == "stage_done"]
(out / f"{label}-sessions.json").write_text(json.dumps({"cap": recs[0]["cap"], "approval": recs[0]["approval"], "stages": stages, "sessions": sessions,
                                                        "total_charged_usd": round(sum(s["charged_usd"] for s in sessions), 6)}, indent=1))
(out / f"{label}-evaluator-outputs.json").write_text(json.dumps(outputs, indent=1))
print(label, len(sessions), "sessions,", len(outputs), "calibration outputs")
