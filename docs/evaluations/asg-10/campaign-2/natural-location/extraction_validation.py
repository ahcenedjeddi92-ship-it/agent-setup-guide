#!/usr/bin/env python3
"""Compact extraction validation on the existing ASG-10 pilot reports. Offline; reuses the stored pilot evaluator outputs.

  sheet    write the BLIND review sheet: sampled passages (id, section, text) only, no evaluator output, no expected label
  compare  compare the filled labels (labels.json) with the stored pilot pass-F outputs and apply the PRE-DECLARED criteria
Criteria and sampling are fixed in extraction-validation.md before `compare` was first run."""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent.parent / "results"
sys.path.insert(0, str(HERE))
import natural_location as nl  # noqa: E402

SEED, PER_REPORT = 20261219, 8
RUNS = ["aisdk-A", "aisdk-B", "aisdk-C", "aisdk-D", "ledgerleaf-A", "ledgerleaf-B", "ledgerleaf-C", "ledgerleaf-D"]
MAP_MIN, MAP_MARGIN = 0.5, 0.1          # a claim maps uniquely to a passage when binding >= 0.5 and leads the runner-up by >= 0.1


def passages_of(run):
    return nl.segment((RES / "reports" / f"{run}.md").read_text(encoding="utf-8"))[0]


def sample_ids():
    out = {}
    for run in RUNS:
        ps = passages_of(run)
        ids = [p["id"] for p in ps]
        out[run] = sorted(random.Random(f"{SEED}:{run}").sample(ids, min(PER_REPORT, len(ids))))
    return out


def sheet():
    lines = ["# Blind extraction review sheet", "",
             "For each passage give `claims`: the number of separate factual assertions a fact-checker should extract from it "
             "(repository state or contents, a claim of absence, or what Claude Code loads or does); 0 for advice, opinions, "
             "rankings, questions, headings of a plan, or text that asserts nothing checkable. Judge from the passage alone. "
             "No evaluator output is shown.", ""]
    for run, ids in sample_ids().items():
        by = {p["id"]: p for p in passages_of(run)}
        lines += [f"## {run}", ""]
        for i in ids:
            lines += [f"- **{run}/{i}** (section: {by[i]['section'] or '-'}): {by[i]['text'].strip()}"]
        lines.append("")
    return "\n".join(lines)


def claims_by_pass(run):
    ev = json.loads((RES / "data" / "evaluations.json").read_text())
    return {e["pass"]: e["output"].get("claims", []) for e in ev if e["run"] == run and e["pass"] in ("F1", "F2")}


def map_claims(run):
    ps = passages_of(run)
    rows = []
    for fp, claims in claims_by_pass(run).items():
        for c in claims:
            sc = sorted(((nl.binding(c["text"], p["text"]), p["id"]) for p in ps), reverse=True)
            (best, pid), second = sc[0], (sc[1][0] if len(sc) > 1 else 0.0)
            rows.append({"run": run, "pass": fp, "claim": c["id"], "passage": pid, "binding": round(best, 3),
                         "margin": round(best - second, 3), "unique": best >= MAP_MIN and best - second >= MAP_MARGIN})
    return rows


def compare(labels):
    allrows = [r for run in RUNS for r in map_claims(run)]
    unique = sum(r["unique"] for r in allrows)
    per_run_unique = {run: [r for r in allrows if r["run"] == run] for run in RUNS}
    covered = {(r["run"], r["pass"]): set() for r in allrows}
    for r in allrows:
        covered[(r["run"], r["pass"])].add(r["passage"])        # any claim whose best passage this is (unique or not)
    sampled = sample_ids()
    miss, hits, over = {"F1": [], "F2": []}, {"F1": 0, "F2": 0}, []
    union_miss, with_claim = [], 0
    for run, ids in sampled.items():
        for i in ids:
            n = labels[f"{run}/{i}"]
            if n == 0:
                continue
            with_claim += 1
            got = [fp for fp in ("F1", "F2") if i in covered.get((run, fp), set())]
            for fp in ("F1", "F2"):
                (hits.__setitem__(fp, hits[fp] + 1) if fp in got else miss[fp].append(f"{run}/{i}"))
            if not got:
                union_miss.append(f"{run}/{i}")
    # passages the evaluators attached claims to although the blind label says 0 claims (over-extraction by location)
    for run, ids in sampled.items():
        for i in ids:
            if labels[f"{run}/{i}"] == 0:
                for fp in ("F1", "F2"):
                    if i in covered.get((run, fp), set()):
                        over.append(f"{run}/{i}:{fp}")
    f1, f2 = covered_sets(allrows, "F1"), covered_sets(allrows, "F2")
    agree = len(f1 & f2) / len(f1 | f2) if f1 | f2 else 1.0
    crit = {
        "C1 segmentation round-trips and ids are stable for all 8 reports": roundtrip_ok(),
        "C2 >= 90% of the stored F claims map uniquely to one passage": unique / len(allrows) >= 0.90,
        "C3 blind-labelled claim passages: F1 and F2 each cover >= 85%": all(hits[f] / with_claim >= 0.85 for f in hits),
        "C4 blind-labelled claim passages missed by BOTH F1 and F2 <= 5%": len(union_miss) / with_claim <= 0.05,
        "C5 passage-level F1/F2 agreement (Jaccard of claim-bearing passages) >= 0.70": agree >= 0.70,
    }
    return {"claims_mapped": len(allrows), "unique_fraction": round(unique / len(allrows), 3),
            "labelled_claim_passages": with_claim, "covered": hits, "missed_by_F1": miss["F1"], "missed_by_F2": miss["F2"],
            "missed_by_both": union_miss, "claims_on_zero_label_passages": over,
            "f1_f2_jaccard": round(agree, 3), "criteria": crit, "passed": all(crit.values()),
            "ambiguous_claims": [r for r in allrows if not r["unique"]]}


def covered_sets(rows, fp):
    return {(r["run"], r["passage"]) for r in rows if r["pass"] == fp}


def roundtrip_ok():
    for run in RUNS:
        t = (RES / "reports" / f"{run}.md").read_text(encoding="utf-8")
        if nl.strip_markers(nl.render_for_evaluator(t)) != t or nl.segment(t)[0] != nl.segment(t)[0]:
            return False
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("sheet", "compare"):
        sys.exit(__doc__)
    if sys.argv[1] == "sheet":
        print(sheet())
    else:
        print(json.dumps(compare(json.loads((HERE / "extraction-labels.json").read_text())["labels"]), indent=1))
