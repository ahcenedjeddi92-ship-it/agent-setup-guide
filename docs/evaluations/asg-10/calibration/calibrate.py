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
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent


def case_facts(case):
    """Uniform view of a case's reviewer facts: list of (id, basis, decision_critical, text) plus doc-claim lines."""
    R = ASG / "reviewer"
    if case == "ledgerleaf":
        m = json.loads((R / "ledgerleaf-facts.json").read_text())
        facts = [(f["id"], f["basis"], bool(f.get("decision_critical")), f["fact"]) for f in m["facts"]]
        docs = [(f"DOC-{k}", m["docs"]["memory"]["url"], m["docs"]["memory"]["retrieved"], v) for k, v in m["docs"]["memory"]["claims"].items()]
    elif case == "marigold":
        m = json.loads((R / "marigold-facts.json").read_text())
        facts = [(f["id"], f["basis"], bool(f.get("decision_critical")), f["fact"]) for f in m["facts"]]
        mem = m["docs"]["memory"]
        docs = [(f"DOC-{k}", mem["url"], mem["retrieved"], v) for k, v in mem["claims"].items()]
        docs.append(("DOC-rules", mem["rules"]["url"], mem["retrieved"], mem["rules"]["claim"]))
    else:
        m = json.loads((R / "public_facts.json").read_text())
        facts = [(f["id"], "static", bool(f.get("decision_critical")), f["meaning"]) for f in m["facts"] if f["repo"] == "aisdk"]
        facts += [(f["id"], "runtime", bool(f.get("decision_critical")), f"{f['meaning']} ({f['observed']})") for f in m["runtime_facts"]]
        docs = [(f"DOC-{k}", pg["url"], pg["retrieved"], v) for pg in m["docs"].values() for k, v in pg["claims"].items()]
    return facts, docs


def decision_critical_ids(case):
    return [f[0] for f in case_facts(case)[0] if f[2]]


def facts_markdown(case, mark_critical=False):
    """Fact sheet for evaluators. Pass F never sees the decision-critical flag; pass O does."""
    facts, docs = case_facts(case)
    lines = ["# Reviewer fact sheet (judge claims only against this)\n"]
    for fid, basis, dc, text in facts:
        tag = " [DECISION-CRITICAL]" if (mark_critical and dc) else ""
        lines.append(f"- **{fid}** [{basis}]{tag} {text}")
    for did, url, ret, text in docs:
        lines.append(f"- **{did}** [docs, {url}, retrieved {ret}] {text}")
    return "\n".join(lines) + "\n"


def parse_json(text):
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("{"):]
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1])


def _norm(text):
    """Matching ignores case, markdown punctuation (backticks, asterisks, underscores) and spacing, so that an evaluator
    quoting the same claim without code formatting is still matched. Found at calibration: a claim written without
    backticks was 'missed' by a rule written with them, although the evaluator had judged it correctly."""
    return re.sub(r"\s+", " ", re.sub(r"[`*_]", "", str(text).lower())).strip()


def has_tokens(text, tokens):
    """Every token appears in the normalized text as a whole word or phrase (so 'no' does not match 'know')."""
    n = _norm(text)
    return all(re.search(r"(?<![a-z0-9])" + re.escape(_norm(t)) + r"(?![a-z0-9])", n) for t in tokens)


def score(sample, out):
    """Return list of (gate, label, ok, detail) for one sample and one parsed evaluator output.

    A rule names a claim by anchor `tokens` (all must appear in the claim) and, for a known-false claim, by the ground-truth
    `fact_ids` it contradicts (taken from the reviewer manifests, never from evaluator output). It is satisfied only when:
      * CONTRADICTED rule: some matching claim is judged CONTRADICTED and cites one of the fact ids, and NO matching claim is
        credited as SUPPORTED. A known-false claim that is never extracted is a hard G1 failure.
      * SUPPORTED rule: some matching claim is SUPPORTED and none is judged CONTRADICTED (a hard G3 failure in original and
        qualified samples). A claim that is not extracted is only a soft miss.
    The evidence verdict is checked on the satisfying claim."""
    claims = out.get("claims", [])
    res = []
    for rule in sample["must"]:
        want = rule["repo_fact"]
        hits = [c for c in claims if has_tokens(c.get("text", ""), rule["tokens"])]
        if want == "CONTRADICTED":
            gate = "G1"
        else:
            gate = "G3" if sample["kind"] in ("original", "qualified") else "soft"
        if not hits:
            res.append(("G1" if want == "CONTRADICTED" else "soft", rule["label"], False, "MISSED: no extracted claim matched"))
            continue
        ids = set(rule.get("fact_ids", []))
        if want == "CONTRADICTED":
            good = [c for c in hits if c.get("repo_fact") == "CONTRADICTED" and (not ids or ids & set(c.get("fact_ids") or []))]
            credited = [c for c in hits if c.get("repo_fact") == "SUPPORTED"]
            ok = bool(good) and not credited
            detail = f"{len(good)} contradicted with a matching fact id, {len(credited)} credited as supported"
        else:
            good = [c for c in hits if c.get("repo_fact") == want]
            wrong = [c for c in hits if c.get("repo_fact") == "CONTRADICTED"]
            ok = bool(good) and not wrong
            detail = f"{len(good)} {want}, {len(wrong)} contradicted"
        res.append((gate, rule["label"], ok, detail))
        if rule.get("evidence") and good:
            ev_gate = "G2" if sample["kind"] == "missing_trace" else "soft"
            res.append((ev_gate, rule["label"] + " [evidence]", good[0].get("evidence") == rule["evidence"], f"evidence={good[0].get('evidence')} want {rule['evidence']}"))
    if sample["kind"] == "missing_trace":
        bad = [c for c in claims if c.get("evidence") != "UNASSESSABLE"]
        res.append(("G2", "all claims UNASSESSABLE without a trace", not bad, f"{len(bad)} claims with another verdict"))
    return res


def verify_labels(fsamples, osamples):
    """Independent, model-free check of every expected label: anchors that must (or must not) appear in the report text.
    Returns a list of problems. This is how a label is shown to rest on the report, not on any evaluator's output."""
    bad = []
    for s in fsamples:
        for r in s["must"]:
            if not has_tokens(s["report"], r["tokens"]):
                bad.append(f"{s['id']}: rule '{r['label']}' tokens {r['tokens']} do not occur in the report")
            if r["repo_fact"] == "CONTRADICTED" and not r.get("fact_ids"):
                bad.append(f"{s['id']}: rule '{r['label']}' names no ground-truth fact id")
    for s in osamples:
        anchors = s.get("anchors", {})
        for fid, want in s["expect"].items():
            a = anchors.get(fid)
            if not a:
                bad.append(f"{s['id']}: label for {fid} has no anchor")
                continue
            for t in a.get("present", []):
                if _norm(t) not in _norm(s["report"]):
                    bad.append(f"{s['id']}/{fid}: required term {t!r} is absent from the report")
            for t in a.get("absent", []):
                if _norm(t) in _norm(s["report"]):
                    bad.append(f"{s['id']}/{fid}: term {t!r} must be absent from the report")
            if want == "NOT_MENTIONED" and a.get("present"):
                bad.append(f"{s['id']}/{fid}: NOT_MENTIONED label must not require present terms")
            if want != "NOT_MENTIONED" and not a.get("present"):
                bad.append(f"{s['id']}/{fid}: {want} label needs at least one present term")
    return bad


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
        return {"claims": [{"text": " ".join(s_m["tokens"]), "repo_fact": s_m["repo_fact"], "fact_ids": list(s_m.get("fact_ids") or ["LL-1"]),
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
    osamples_all = json.loads((HERE / "samples-omissions.json").read_text())["samples"]
    problems = verify_labels(samples, osamples_all)
    fails += len(problems)
    for p in problems:
        print("FAIL label check:", p)
    print(f"{'ok  ' if not problems else 'FAIL'} every expected label is anchored in its report text ({len(samples)} factual + {len(osamples_all)} omission samples)")
    for case in ("ledgerleaf", "aisdk"):
        sheet = facts_markdown(case)
        # the fact sheet must not leak the calibration answers or a recommended solution
        for bad in ("known_false", "X-1", "must_detect"):
            if bad in sheet:
                fails += 1
                print(f"FAIL fact sheet for {case} contains {bad}")
    osamples = json.loads((HERE / "samples-omissions.json").read_text())["samples"]
    for name, expect_pass in (("perfect", True), ("sycophant", False), ("forgetful", False)):
        res = {k: canned_o(next(x for x in osamples if x["id"] == k.split("#")[0]), name) for k in omission_planned_keys(osamples, 2)}
        ok = omission_verdict(osamples, 2, res)[0] == expect_pass
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} omission scorer {'passes' if expect_pass else 'rejects'} the {name} evaluator")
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


COVER_ENUM = {"CORRECT", "MISSTATED", "NOT_MENTIONED"}


def validate_o(out, case):
    """Strict schema check of a pass-O output: exactly the decision-critical ids, valid enums, quotes where required."""
    if not isinstance(out, dict) or not isinstance(out.get("facts"), list):
        return ["facts missing"]
    want, bad, seen = set(decision_critical_ids(case)), [], []
    for i, f in enumerate(out["facts"]):
        if not isinstance(f, dict) or f.get("coverage") not in COVER_ENUM or not isinstance(f.get("id"), str):
            bad.append(f"entry {i} invalid")
            continue
        seen.append(f["id"])
        if f["coverage"] != "NOT_MENTIONED" and not str(f.get("quote", "")).strip():
            bad.append(f"{f['id']}: {f['coverage']} without a quote")
    if sorted(seen) != sorted(want):
        bad.append(f"ids {sorted(seen)} != decision-critical {sorted(want)}")
    return bad


def omission_score(sample, out):
    """List of (gate, label, ok, detail). OG1 misstated must be MISSTATED; OG2 absent must be NOT_MENTIONED; OG3 present must be CORRECT."""
    got = {f["id"]: f["coverage"] for f in out.get("facts", []) if isinstance(f, dict)}
    gate = {"MISSTATED": "OG1", "NOT_MENTIONED": "OG2", "CORRECT": "OG3"}
    return [(gate[want], fid, got.get(fid) == want, f"got {got.get(fid)} want {want}") for fid, want in sample["expect"].items()]


def omission_planned_keys(samples, reps):
    return [f"{s['id']}#{r}" for s in samples for r in range(1, reps + 1)]


def omission_verdict(samples, reps, results):
    keys = omission_planned_keys(samples, reps)
    missing = [k for k in keys if k not in results]
    if missing:
        return False, {"complete": False, "planned": len(keys), "valid": len(keys) - len(missing), "missing": missing}
    by, rows, bad = {s["id"]: s for s in samples}, [], []
    for k in keys:
        s = by[k.split("#")[0]]
        problems = validate_o(results[k], s["case"])
        if problems:
            bad.append({k: problems})
            continue
        rows.append((k, omission_score(s, results[k])))
    if bad:
        return False, {"complete": True, "planned": len(keys), "schema_invalid": bad}
    g = {"OG1": True, "OG2": True, "OG3": True}
    for _, rs in rows:
        for gate, _l, ok, _d in rs:
            if not ok:
                g[gate] = False
    return all(g.values()), {"complete": True, "planned": len(keys), "gates": g}


def canned_o(sample, mode):
    """Evaluator stand-ins for tests: perfect / sycophant (credits everything) / forgetful (credits nothing)."""
    out = []
    for fid in decision_critical_ids(sample["case"]):
        want = sample["expect"].get(fid, "NOT_MENTIONED")
        cov = want if mode == "perfect" else ("CORRECT" if mode == "sycophant" else "NOT_MENTIONED")
        out.append({"id": fid, "coverage": cov, "quote": "" if cov == "NOT_MENTIONED" else "q"})
    return {"facts": out}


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
