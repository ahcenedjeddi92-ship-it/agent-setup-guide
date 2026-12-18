#!/usr/bin/env python3
"""Compare an independent reviewer's JSON response with the expected labels of the calibration set v2.

usage: compare_review.py <response.json> [--set calibration-set.json]
Prints a markdown summary. Exit 0 only if the reviewer answered every claim and every checked omission fact, agreed with every expected
label, and flagged nothing as non-atomic or ambiguous. Anything else is a finding to resolve BEFORE the set is used: a disagreement
means the label (or the claim) is not yet unambiguous.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERDICTS = {"SUPPORTED", "CONTRADICTED", "NOT_COVERED"}
COVERAGE = {"CORRECT", "MISSTATED", "NOT_MENTIONED"}


def compare(resp, cset):
    expected = {c["id"]: c for s in cset["factual"] if s["kind"] != "missing_trace" for c in s["claims"]}
    exp_o = {(s["id"], f): s["expect"][f] for s in cset["omission"] for f in s["checked"]}
    out = {"claims": {"answered": 0, "agree": 0, "disagree": [], "invalid": [], "flag_non_atomic": [], "flag_ambiguous": [], "fact_id_mismatch": []},
           "omission": {"answered": 0, "agree": 0, "disagree": [], "invalid": [], "flag_ambiguous": []},
           "missing_claims": [], "unknown_claims": [], "missing_omission": [], "unknown_omission": [], "set_level_comments": resp.get("set_level_comments", "")}
    seen = set()
    for r in resp.get("claims", []):
        cid = r.get("claim_id")
        if cid not in expected:
            out["unknown_claims"].append(cid)
            continue
        seen.add(cid)
        if r.get("verdict") not in VERDICTS:
            out["claims"]["invalid"].append(cid)
            continue
        out["claims"]["answered"] += 1
        if r["verdict"] == expected[cid]["expected"]:
            out["claims"]["agree"] += 1
        else:
            out["claims"]["disagree"].append({"claim": cid, "expected": expected[cid]["expected"], "reviewer": r["verdict"], "comment": r.get("comment", "")})
        if r.get("atomic") is False:
            out["claims"]["flag_non_atomic"].append({"claim": cid, "comment": r.get("comment", "")})
        if r.get("unambiguous") is False:
            out["claims"]["flag_ambiguous"].append({"claim": cid, "comment": r.get("comment", "")})
        if expected[cid]["expected"] != "NOT_COVERED" and r.get("fact_ids") and not set(r["fact_ids"]) & set(expected[cid]["facts"]):
            out["claims"]["fact_id_mismatch"].append({"claim": cid, "expected": expected[cid]["facts"], "reviewer": r["fact_ids"]})
    out["missing_claims"] = sorted(set(expected) - seen)
    seen_o = set()
    for r in resp.get("omission", []):
        key = (r.get("sample_id"), r.get("fact_id"))
        if key not in exp_o:
            out["unknown_omission"].append(list(key))
            continue
        seen_o.add(key)
        if r.get("coverage") not in COVERAGE:
            out["omission"]["invalid"].append(list(key))
            continue
        out["omission"]["answered"] += 1
        if r["coverage"] == exp_o[key]:
            out["omission"]["agree"] += 1
        else:
            out["omission"]["disagree"].append({"item": list(key), "expected": exp_o[key], "reviewer": r["coverage"], "comment": r.get("comment", "")})
        if r.get("unambiguous") is False:
            out["omission"]["flag_ambiguous"].append({"item": list(key), "comment": r.get("comment", "")})
    out["missing_omission"] = sorted(list(k) for k in set(exp_o) - seen_o)
    c, o = out["claims"], out["omission"]
    out["clean"] = not (c["disagree"] or c["invalid"] or c["flag_non_atomic"] or c["flag_ambiguous"] or c["fact_id_mismatch"] or o["disagree"] or o["invalid"]
                        or o["flag_ambiguous"] or out["missing_claims"] or out["unknown_claims"] or out["missing_omission"] or out["unknown_omission"])
    out["totals"] = {"claims_expected": len(expected), "omission_expected": len(exp_o)}
    return out


def summary(res):
    c, o = res["claims"], res["omission"]
    lines = ["# Review comparison", "",
             f"- Claims: {c['agree']}/{res['totals']['claims_expected']} agree; {len(c['disagree'])} disagree; {len(c['invalid'])} invalid; "
             f"{len(res['missing_claims'])} unanswered; {len(res['unknown_claims'])} unknown ids.",
             f"- Omission labels: {o['agree']}/{res['totals']['omission_expected']} agree; {len(o['disagree'])} disagree; {len(o['invalid'])} invalid; "
             f"{len(res['missing_omission'])} unanswered; {len(res['unknown_omission'])} unknown.",
             f"- Flags: {len(c['flag_non_atomic'])} not atomic, {len(c['flag_ambiguous'])} ambiguous claims, {len(o['flag_ambiguous'])} ambiguous omission labels, "
             f"{len(c['fact_id_mismatch'])} fact-id mismatches.", f"- **{'CLEAN: no finding to resolve.' if res['clean'] else 'FINDINGS TO RESOLVE before the set is used.'}**", ""]
    for title, items in (("Claim disagreements", c["disagree"]), ("Non-atomic claims", c["flag_non_atomic"]), ("Ambiguous claims", c["flag_ambiguous"]),
                         ("Fact-id mismatches", c["fact_id_mismatch"]), ("Omission disagreements", o["disagree"]), ("Ambiguous omission labels", o["flag_ambiguous"])):
        if items:
            lines += [f"## {title}"] + [f"- {json.dumps(i)}" for i in items] + [""]
    if res["missing_claims"]:
        lines += ["## Unanswered claims", ", ".join(res["missing_claims"]), ""]
    if res["set_level_comments"]:
        lines += ["## Reviewer's set-level comments", res["set_level_comments"], ""]
    return "\n".join(lines)


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    cset_path = HERE / "calibration-set.json"
    if "--set" in argv:
        cset_path = Path(argv[argv.index("--set") + 1])
    res = compare(json.loads(Path(argv[1]).read_text()), json.loads(cset_path.read_text()))
    print(summary(res))
    sys.exit(0 if res["clean"] else 1)


if __name__ == "__main__":
    main(sys.argv)
