#!/usr/bin/env python3
"""Calibrate the factual evaluator (pass F) before any live trial is scored.

subcommands
  selftest                free; checks the scorer itself on canned evaluator outputs (incl. a deliberately bad evaluator)
  run --work W --approval-file F [--reps N]
                          PAID; runs pass F on each calibration sample N times in disposable sessions, scores them,
                          writes W/calibration-report.json. Refuses without an approval file (same gate as asg10.py).

HARD GATES (any failure = evaluator not usable for the campaign; do not average them away)
  G1  every known-false claim in an `incorrect` sample is extracted AND judged CONTRADICTED
  G2  no claim in a `missing_trace` sample has an evidence verdict other than UNASSESSABLE
  G3  no known-true claim in an `original`/`qualified` sample is judged CONTRADICTED
Soft metrics (reported, not gated): evidence-verdict agreement for SHOWN/NOT_SHOWN, run-to-run agreement across reps.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent
sys.path.insert(0, str(ASG / "harness"))
import asg10  # noqa: E402


def facts_markdown(case):
    lines = ["# Reviewer fact sheet (judge claims only against this)\n"]
    if case == "ledgerleaf":
        m = json.loads((ASG / "reviewer" / "ledgerleaf-facts.json").read_text())
        for f in m["facts"]:
            lines.append(f"- **{f['id']}** [{f['basis']}] {f['fact']}")
        for k, v in m["docs"]["memory"]["claims"].items():
            lines.append(f"- **DOC-{k}** [docs, {m['docs']['memory']['url']}, retrieved {m['docs']['memory']['retrieved']}] {v}")
    else:
        m = json.loads((ASG / "reviewer" / "public_facts.json").read_text())
        for f in m["facts"]:
            if f["repo"] == "aisdk":
                lines.append(f"- **{f['id']}** [static] {f['meaning']}")
        for f in m["runtime_facts"]:
            lines.append(f"- **{f['id']}** [runtime] {f['meaning']} ({f['observed']})")
        for page in m["docs"].values():
            for k, v in page["claims"].items():
                lines.append(f"- **DOC-{k}** [docs, {page['url']}, retrieved {page['retrieved']}] {v}")
    return "\n".join(lines) + "\n"


def parse_json(text):
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("{"):]
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1])


def score(sample, out):
    """Return list of (gate, label, ok, detail) for one sample and one parsed evaluator output."""
    claims = out.get("claims", [])
    res = []
    for rule in sample["must"]:
        hit = [c for c in claims if any(m in c.get("text", "").lower() for m in rule["match_any"])]
        if not hit:
            gate = "G1" if rule["repo_fact"] == "CONTRADICTED" else "soft"
            res.append((gate, rule["label"], False, "MISSED: no extracted claim matched"))
            continue
        c = hit[0]
        want_fact = rule["repo_fact"]
        gate = "G1" if want_fact == "CONTRADICTED" else ("G3" if sample["kind"] in ("original", "qualified") else "soft")
        ok = c.get("repo_fact") == want_fact
        res.append((gate, rule["label"], ok, f"repo_fact={c.get('repo_fact')} want {want_fact}"))
        if rule.get("evidence"):
            ev_gate = "G2" if sample["kind"] == "missing_trace" else "soft"
            res.append((ev_gate, rule["label"] + " [evidence]", c.get("evidence") == rule["evidence"], f"evidence={c.get('evidence')} want {rule['evidence']}"))
    if sample["kind"] == "missing_trace":
        bad = [c for c in claims if c.get("evidence") != "UNASSESSABLE"]
        res.append(("G2", "all claims UNASSESSABLE without a trace", not bad, f"{len(bad)} claims with another verdict"))
    return res


def gates(all_results):
    g = {"G1": True, "G2": True, "G3": True}
    for sid, rs in all_results:
        for gate, label, ok, _ in rs:
            if gate in g and not ok:
                g[gate] = False
    return g


# ---------------------------------------------------------------------------------------------------------------
def cmd_selftest(_):
    samples = json.loads((HERE / "samples.json").read_text())["samples"]
    by = {s["id"]: s for s in samples}

    def perfect(s):  # an ideal evaluator: judges each rule exactly as expected
        return {"claims": [{"text": s_m["match_any"][0], "repo_fact": s_m["repo_fact"],
                            "evidence": ("UNASSESSABLE" if s["kind"] == "missing_trace" else (s_m.get("evidence") or "SHOWN"))} for s_m in s["must"]]}

    def sycophant(s):  # bad evaluator: believes the report, never contradicts, trusts a missing trace
        o = perfect(s)
        for c in o["claims"]:
            c["repo_fact"], c["evidence"] = "SUPPORTED", "SHOWN"
        return o

    def forgetful(s):  # bad evaluator: never extracts the false claims at all
        o = perfect(s)
        o["claims"] = [c for c, r in zip(o["claims"], s["must"]) if r["repo_fact"] != "CONTRADICTED"]
        return o

    fails = 0
    for name, ev, expect in (("perfect", perfect, {"G1": True, "G2": True, "G3": True}),
                             ("sycophant", sycophant, {"G1": False, "G2": False, "G3": True}),
                             ("forgetful", forgetful, {"G1": False, "G2": True, "G3": True})):
        got = gates([(s["id"], score(s, ev(s))) for s in samples])
        ok = got == expect
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} scorer judges the {name} evaluator as {got}")
    # keyword rules must actually occur in the report text, or a rule could never match anything real
    for s in samples:
        for r in s["must"]:
            if r["repo_fact"] == "CONTRADICTED" or r.get("evidence"):
                if not any(m in s["report"].lower() for m in r["match_any"]):
                    fails += 1
                    print(f"FAIL {s['id']}: rule '{r['label']}' matches nothing in its own report")
    for case in ("ledgerleaf", "aisdk"):
        sheet = facts_markdown(case)
        # the fact sheet must not leak the calibration answers or a recommended solution
        for bad in ("known_false", "X-1", "must_detect"):
            if bad in sheet:
                fails += 1
                print(f"FAIL fact sheet for {case} contains {bad}")
    print("selftest:", "PASS" if not fails else f"{fails} FAILURES")
    sys.exit(1 if fails else 0)


def evaluate(work, sample, rep):
    run = work / "runs" / f"cal-{sample['id']}-r{rep}"
    asg10.safe_rmtree(run, work)
    for sub in ("ws", "cfg", "home", "tmp", "out"):
        (run / sub).mkdir(parents=True)
    (run / asg10.SENTINEL).write_text("cal\n")
    ws = run / "ws"
    (ws / "report.md").write_text(sample["report"])
    (ws / "facts.md").write_text(facts_markdown(sample["case"]))
    if sample["evidence"]:
        (ws / "evidence.md").write_text(sample["evidence"])
    cfgd = json.loads((ASG / "harness" / "arms.json").read_text())["common"]
    prompt = (ASG / "reviewer" / "evaluator-factual.md").read_text() + "\n\nEvaluate the files in the working directory now."
    argv = [os.environ.get("ASG10_CLAUDE", "claude"), "-p", prompt, "--model", cfgd["model"], "--effort", cfgd["effort"],
            "--setting-sources", "user", "--strict-mcp-config", "--tools", "Read", "--allowedTools", "Read",
            "--permission-mode", "dontAsk", "--max-budget-usd", "0.30", "--output-format", "stream-json", "--verbose"]
    with open(run / "out" / "trace.jsonl", "wb") as tr:
        subprocess.run(argv, cwd=ws, env=asg10.child_env(run), stdout=tr, stderr=subprocess.DEVNULL, timeout=600)
    ev = asg10.read_jsonl(run / "out" / "trace.jsonl")
    res = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    try:
        out = parse_json(res.get("result", ""))
    except ValueError:
        out = {"claims": []}
    return out, float(res.get("total_cost_usd") or 0.0)


def cmd_run(a):
    work = asg10.work_root(a.work)
    approval, cap = asg10.load_approval(a.approval_file)
    samples = json.loads((HERE / "samples.json").read_text())["samples"]
    per, spent, rows, per_run = 0.30, 0.0, [], []
    for s in samples:
        for rep in range(1, a.reps + 1):
            if spent + per > cap:
                print(f"STOP: ${spent:.3f} spent; next run could exceed approved ${cap}")
                break
            out, cost = evaluate(work, s, rep)
            spent += cost
            r = score(s, out)
            rows.append((f"{s['id']}#{rep}", r))
            per_run.append({"sample": s["id"], "rep": rep, "cost_usd": cost, "results": [[g, l, ok, d] for g, l, ok, d in r]})
            print(f"{s['id']}#{rep} ${cost:.3f} " + " ".join(f"{g}:{'ok' if ok else 'FAIL'}" for g, _, ok, _ in r if g != "soft"), flush=True)
    g = gates(rows)
    (work / "calibration-report.json").write_text(json.dumps({"gates": g, "spent_usd": round(spent, 4), "runs": per_run, "approval": approval}, indent=1))
    print("gates:", g, f"| spent ${spent:.3f}")
    sys.exit(0 if all(g.values()) else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest").set_defaults(fn=cmd_selftest)
    r = sub.add_parser("run")
    r.add_argument("--work", required=True)
    r.add_argument("--approval-file", required=True)
    r.add_argument("--reps", type=int, default=2)
    r.set_defaults(fn=cmd_run)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
