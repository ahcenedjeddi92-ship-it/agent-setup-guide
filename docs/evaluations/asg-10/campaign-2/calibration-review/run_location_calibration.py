#!/usr/bin/env python3
"""Calibration-only runner for the independently reviewed, location-identified factual calibration set (amendment 9).

It is a SEPARATE entry point. It does not edit, replace or monkey-patch harness/campaign.py, calibration/calibrate.py,
either Inspect variant or any frozen file. It re-uses the frozen harness for everything that spends or guards money:
  * the frozen conditions are verified before anything starts (Campaign.__init__, freeze.verify);
  * every session is reserved in ONE persistent ledger before launch and settled after it (ledger.py), with the
    fail-closed cost rules, the per-session cap and the persistent halt;
  * the billing preflight (first-party login, no API key or provider variable) must pass;
  * sessions use Campaign.aux_session exactly as the frozen calibration stage does (Read tool only, no workspace).
What differs is only the calibration INPUT (6 location-identified reports x 2 repetitions = 12 sessions), the evaluator prompt
(frozen factual prompt + the reviewed location addendum) and the SCORER (review_calibration.score, which keeps G1/G2/G3).

Subcommands
  plan      free: print the planned sessions, the prompt digest and the guards; launches nothing
  run       PAID (subscription only, <= the approved cap): runs the planned sessions and scores them
  rescore   free: re-score the ledger's stored evaluator outputs
  export    free: write the sanitized sessions, evaluator outputs and verdict
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ASG / "harness"), str(ASG / "calibration")]
import asg10  # noqa: E402
import calibrate  # noqa: E402
import campaign  # noqa: E402
import review_calibration as rc  # noqa: E402
from ledger import LedgerError, load_approval  # noqa: E402

STAGE = "calibration"            # the frozen stage name, so the frozen per-session budget applies
REPS = 2
MAX_APPROVED_USD = 2.0           # the operator's approved additional cap for this run
ADDENDUM = HERE / "evaluator-location-addendum.md"
FACTUAL_PROMPT = ASG / "reviewer" / "evaluator-factual.md"
FROZEN_CONFIG = ASG / "campaign-2" / "arms.json"


def build_prompt():
    """Frozen factual prompt + the reviewed addendum rules (its sections from '## MUST' on; the status line is omitted so the
    evaluator is not told the rules are 'not enabled')."""
    text = ADDENDUM.read_text(encoding="utf-8")
    body = text[text.index("## MUST"):].strip()
    return (FACTUAL_PROMPT.read_text(encoding="utf-8").rstrip() + "\n\n# Location addendum (calibration input format)\n\n"
            + body.replace("## ", "### ") + "\n\nEvaluate the files in the working directory now.")


def planned_keys(samples, reps=REPS):
    return [f"{s['id']}#{rep}" for rep in range(1, reps + 1) for s in samples]


def session_files(sample):
    """Files for one evaluator session. The report and evidence are the reviewed synthetic inputs; the fact sheet is the FROZEN
    evaluator fact sheet (calibrate.facts_markdown), so calibration sees what live evaluation will see. No expected label,
    fact-ID key or justification is ever included."""
    inputs = rc.evaluator_inputs(sample)
    files = {"report.md": inputs["report.md"], "facts.md": calibrate.facts_markdown(sample["case"])}
    if "evidence.md" in inputs:
        files["evidence.md"] = inputs["evidence.md"]
    return files


def validate(out):
    """Frozen strict schema check (validate_f: claims, enums, contradiction needs a fact id, count reconciles) plus a
    location string on every claim. Whether the locations are the right ones is scored, not schema-checked."""
    problems = list(calibrate.validate_f(out))
    for i, claim in enumerate(out.get("claims", []) if isinstance(out, dict) else []):
        if isinstance(claim, dict) and not (isinstance(claim.get("location"), str) and claim["location"].strip()):
            problems.append(f"claim {i}: location missing")
    return problems


def parse_key(key):
    sid, rep = key.rsplit("#", 1)
    return sid, int(rep)


def run_sessions(camp, samples, prompt, reps=REPS):
    """Launch every missing planned session through Campaign.aux_session. Stops at the first halt or refusal."""
    stopped = None
    done = camp.ledger.valid_results(STAGE)
    for key in planned_keys(samples, reps):
        if key in done:
            continue
        sample = next(s for s in samples if s["id"] == parse_key(key)[0])
        while key not in done:
            try:
                valid, _data, why = camp.aux_session(STAGE, key, session_files(sample), prompt, ["Read"], calibrate.parse_json, validate)
            except LedgerError as e:  # refused: cap, halt, or attempts used
                return {"stopped": str(e), "key": key}
            done = camp.ledger.valid_results(STAGE)
            if not valid:
                if camp.ledger.halted():
                    return {"stopped": "campaign halted", "key": key, "reasons": why}
                stopped = {"invalid_attempt": key, "reasons": why}
    return stopped


def verdict(samples, expected, results, reps=REPS):
    outputs = {(parse_key(k)): v for k, v in results.items()}
    return rc.campaign_verdict(samples, expected, outputs, reps)


def ledger_records(work):
    path = Path(work) / "ledger.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def export(work, samples, expected, out_dir, reps=REPS):
    recs = ledger_records(work)
    sessions = {}
    for r in recs:
        if r["t"] == "reserve":
            sessions[r["sid"]] = {"sid": r["sid"], "key": r["key"], "attempt": r["attempt"], "reserved_max_usd": r["max"]}
        elif r["t"] == "settle":
            sessions[r["sid"]].update(charged_usd=r["charged"], valid=r["valid"], reasons=r["reasons"])
    results = {r["key"]: r["data"] for r in recs if r["t"] == "settle" and r["valid"] and r["data"] is not None}
    # the latest valid result per key, as Ledger.valid_results does
    verdicts = verdict(samples, expected, results, reps)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    total = round(sum(s.get("charged_usd", 0) for s in sessions.values()), 6)
    (out / "sessions.json").write_text(json.dumps({"cap_usd": recs[0]["cap"], "approval": recs[0]["approval"],
                                                   "total_charged_usd": total, "sessions": list(sessions.values()),
                                                   "halts": [r["reason"] for r in recs if r["t"] == "halt"],
                                                   "clear_halts": [r["reason"] for r in recs if r["t"] == "clear_halt"]},
                                                  indent=1, sort_keys=True) + "\n")
    (out / "evaluator-outputs.json").write_text(json.dumps(results, indent=1, sort_keys=True) + "\n")
    (out / "verdict.json").write_text(json.dumps(
        {"passed": verdicts["passed"], "planned": verdicts["planned"], "missing": verdicts["missing"], "extra": verdicts["extra"],
         "total_charged_usd": total,
         "per_session": {k: {"passed": v["passed"], "gates": v["gates"], "failures": v["failures"],
                             "present_trace_evidence_disagreements": v["present_trace_evidence_disagreements"]}
                         for k, v in verdicts["verdicts"].items()}}, indent=1, sort_keys=True) + "\n")
    return verdicts, total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    for name in ("run", "rescore", "export"):
        p = sub.add_parser(name)
        p.add_argument("--work", required=True)
        p.add_argument("--approval-file", required=True)
        if name == "export":
            p.add_argument("--out", required=True)
    a = ap.parse_args()
    samples, expected = rc.load()
    rc.check(samples, expected)
    prompt = build_prompt()
    if a.cmd == "plan":
        print(json.dumps({"planned_sessions": planned_keys(samples), "reps": REPS,
                          "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                          "frozen_config": str(FROZEN_CONFIG.relative_to(ASG)), "max_approved_usd": MAX_APPROVED_USD,
                          "per_session_cap_usd": json.loads(FROZEN_CONFIG.read_text())["common"]["stage_budgets_usd"][STAGE]}, indent=1))
        return
    _, cap, _ = load_approval(a.approval_file)
    if cap > MAX_APPROVED_USD + 1e-9:
        asg10.die(f"approval file cap ${cap} exceeds the operator's ${MAX_APPROVED_USD} for this run; refusing")
    if a.cmd == "run":
        print("billing preflight:", json.dumps(campaign.billing_preflight()))
    camp = campaign.Campaign(a.work, None, a.approval_file, str(FROZEN_CONFIG))
    if a.cmd == "run":
        note = run_sessions(camp, samples, prompt)
        if note:
            print("note:", json.dumps(note)[:600])
    results = camp.ledger.valid_results(STAGE)
    v = verdict(samples, expected, results)
    if a.cmd == "run":
        camp.ledger.stage_done("calibration-location", v["passed"], {"planned": v["planned"], "missing": v["missing"]})
    if a.cmd == "export":
        v, total = export(a.work, samples, expected, a.out)
        print(f"exported to {a.out}; charged ${total}")
    print(f"location calibration: {'PASSED' if v['passed'] else 'NOT PASSED'}; planned {v['planned']}, missing {len(v['missing'])}, "
          f"scored {len(v['verdicts'])}, failing {sum(not x['passed'] for x in v['verdicts'].values())}")
    sys.exit(0 if v["passed"] else 1)


if __name__ == "__main__":
    main()
