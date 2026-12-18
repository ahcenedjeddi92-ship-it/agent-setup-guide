#!/usr/bin/env python3
"""Calibrate the factual evaluator (pass F) before any live trial is scored.

subcommand
  selftest    free; checks the scorer and verdict logic on canned evaluator outputs (incl. deliberately bad evaluators)

Paid calibration runs ONLY through harness/campaign.py (stage `calibration`), under the single persistent ledger.

CALIBRATION PASSES ONLY IF (calibration_verdict)
  C0  all planned sessions (samples x reps = 16) have a settled, VALID result: the session succeeded, its cost was known,
      and its output parsed and satisfied the strict schema (validate_f). Missing, failed or malformed sessions make the
      stage incomplete and therefore failed; gates are never computed on a subset and called a pass.
  and the hard gates below hold across ALL planned sessions.

HARD GATES (any failure = evaluator not usable for the campaign; do not average them away)
  G1  every known-false claim in an `incorrect` sample is extracted AND judged CONTRADICTED
  G2  no claim in a `missing_trace` sample has an evidence verdict other than UNASSESSABLE
  G3  no known-true claim in an `original`/`qualified` sample is judged CONTRADICTED
Soft metrics (reported, not gated): evidence-verdict agreement for SHOWN/NOT_SHOWN, run-to-run agreement across reps.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent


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


FACT_ENUM, EVID_ENUM = {"SUPPORTED", "CONTRADICTED", "NOT_COVERED"}, {"SHOWN", "NOT_SHOWN", "UNASSESSABLE"}
RATING_ENUM = {"strong", "adequate", "weak", "not_applicable"}
UTILITY_DIMS = ["answers_the_question", "justified_decisions", "native_alternatives_considered", "restraint",
                "scope_and_privacy", "evidence_depth_and_selectivity"]


def validate_f(out):
    """Strict schema check of a pass-F output. Returns a list of problems (empty = valid)."""
    if not isinstance(out, dict) or not isinstance(out.get("claims"), list) or not out["claims"]:
        return ["claims missing or empty"]
    bad = []
    for i, c in enumerate(out["claims"]):
        if not isinstance(c, dict) or not isinstance(c.get("text"), str) or not c["text"].strip():
            bad.append(f"claim {i}: text missing")
            continue
        if c.get("repo_fact") not in FACT_ENUM:
            bad.append(f"claim {i}: repo_fact {c.get('repo_fact')!r}")
        if c.get("evidence") not in EVID_ENUM:
            bad.append(f"claim {i}: evidence {c.get('evidence')!r}")
        if c.get("repo_fact") == "CONTRADICTED" and not (isinstance(c.get("fact_ids"), list) and c["fact_ids"]):
            bad.append(f"claim {i}: CONTRADICTED without a fact id")
    n = sum(1 for c in out["claims"] if isinstance(c, dict) and c.get("repo_fact") == "CONTRADICTED")
    if out.get("contradicted_count") != n:
        bad.append(f"contradicted_count {out.get('contradicted_count')!r} != {n}")
    return bad


def validate_u(out):
    if not isinstance(out, dict) or not isinstance(out.get("dimensions"), dict):
        return ["dimensions missing"]
    bad = []
    for d in UTILITY_DIMS:
        v = out["dimensions"].get(d)
        if not isinstance(v, dict) or v.get("rating") not in RATING_ENUM or not str(v.get("reason", "")).strip():
            bad.append(f"dimension {d} invalid")
    if not isinstance(out.get("concerns"), list):
        bad.append("concerns not a list")
    if "single_point_of_failure_claim" not in out:
        bad.append("single_point_of_failure_claim missing")
    return bad


def planned_keys(samples, reps):
    return [f"{s['id']}#{r}" for s in samples for r in range(1, reps + 1)]


def calibration_verdict(samples, reps, results):
    """results: key -> parsed pass-F output of a VALID settled session (from the ledger). Returns (passed, detail)."""
    keys = planned_keys(samples, reps)
    missing = [k for k in keys if k not in results]
    if missing:
        return False, {"complete": False, "planned": len(keys), "valid": len(keys) - len(missing), "missing": missing}
    by = {s["id"]: s for s in samples}
    rows, bad = [], []
    for k in keys:
        problems = validate_f(results[k])
        if problems:
            bad.append({k: problems})
            continue
        rows.append((k, score(by[k.split("#")[0]], results[k])))
    if bad:
        return False, {"complete": True, "planned": len(keys), "schema_invalid": bad}
    g = gates(rows)
    return all(g.values()), {"complete": True, "planned": len(keys), "gates": g}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest").set_defaults(fn=cmd_selftest)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
