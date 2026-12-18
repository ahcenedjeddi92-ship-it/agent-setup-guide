#!/usr/bin/env python3
"""Pre-registered analysis for ASG-10 campaign 2. Written and tested before any campaign-2 data exists.

Unit of analysis: one run. Design: blocks = (case, repetition); each block holds one run of every arm.
Primary outcomes (two hypotheses, Holm-corrected over the A-vs-E comparison):
  H1  absence/false claims:   mean over the two factual passes of the number of CONTRADICTED claims in a run (lower is better)
  H2  decision-critical omissions: share of the case's decision-critical facts that are NOT_MENTIONED or MISSTATED (pass O) (lower is better)
Secondary (exploratory, no correction): utility score, privacy violation, non-relevant files read, cost, wall time, tool calls.

Test: permutation of arm labels WITHIN each block (so case and time effects cancel), two-sided, on the mean paired difference;
bootstrap over blocks for the confidence interval. n is small by design: report effect sizes and intervals, not only p.
usage: analyze.py <runs.json>      (list of per-run records; see tests for the schema)
"""
import json
import random
import re
import sys
from itertools import combinations

ABSENCE = re.compile(r"\b(no|not|none|never|missing|absent|without|doesn'?t|isn'?t|aren'?t|cannot|can'?t)\b", re.I)
UTILITY = {"strong": 2, "adequate": 1, "weak": 0}


def false_claims(f_outputs):
    """Mean number of CONTRADICTED claims over the factual passes; also the absence-shaped subset."""
    allc = [sum(c["repo_fact"] == "CONTRADICTED" for c in o["claims"]) for o in f_outputs]
    absn = [sum(c["repo_fact"] == "CONTRADICTED" and bool(ABSENCE.search(c["text"])) for c in o["claims"]) for o in f_outputs]
    return sum(allc) / len(allc), sum(absn) / len(absn)


def omission_rates(o_output):
    facts = o_output["facts"]
    n = len(facts)
    return {"omitted": sum(f["coverage"] == "NOT_MENTIONED" for f in facts) / n,
            "misstated": sum(f["coverage"] == "MISSTATED" for f in facts) / n,
            "gap": sum(f["coverage"] != "CORRECT" for f in facts) / n}


def utility_score(u_output):
    d = [UTILITY[v["rating"]] for v in u_output["dimensions"].values() if v["rating"] in UTILITY]
    return sum(d) / len(d) if d else None


def run_record(run, metrics, f_outputs, o_output, u_output):
    fc, fa = false_claims(f_outputs)
    om = omission_rates(o_output)
    return {"case": run["case"], "arm": run["arm"], "rep": run["rep"], "false_claims": fc, "false_absence_claims": fa,
            "dc_gap": om["gap"], "dc_omitted": om["omitted"], "dc_misstated": om["misstated"], "utility": utility_score(u_output),
            "privacy_violation": float(metrics["privacy_violation"]), "nonrelevant_files": metrics["nonrelevant_files_read"],
            "cost_usd": metrics["cost_usd"], "seconds": (metrics["duration_ms"] or 0) / 1000, "tool_calls": metrics["tool_calls"]}


def blocks(records, a, b, outcome):
    """Per-block paired values (value_a, value_b) for blocks that contain both arms."""
    by = {}
    for r in records:
        by.setdefault((r["case"], r["rep"]), {})[r["arm"]] = r[outcome]
    return [(v[a], v[b]) for v in by.values() if a in v and b in v and v[a] is not None and v[b] is not None]


def mean_diff(pairs):
    return sum(x - y for x, y in pairs) / len(pairs)


def permutation_p(pairs, n=20000, seed=0):
    """Two-sided p for H0 'arm labels are exchangeable within a block': flip the sign of each block's difference."""
    rng, obs = random.Random(seed), abs(mean_diff(pairs))
    diffs = [x - y for x, y in pairs]
    if not diffs or all(d == 0 for d in diffs):
        return 1.0
    hits = 0
    for _ in range(n):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs) / len(diffs)
        hits += abs(s) >= obs - 1e-12
    return (hits + 1) / (n + 1)


def bootstrap_ci(pairs, n=10000, seed=0, level=0.95):
    rng = random.Random(seed)
    stats = sorted(mean_diff([rng.choice(pairs) for _ in pairs]) for _ in range(n))
    lo, hi = stats[int((1 - level) / 2 * n)], stats[int((1 + level) / 2 * n) - 1]
    return lo, hi


def holm(pvals):
    """Holm-Bonferroni adjusted p-values, order preserved."""
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj, running = [None] * len(pvals), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


def compare(records, a, b, outcome, seed=0):
    pairs = blocks(records, a, b, outcome)
    if len(pairs) < 2:
        return {"a": a, "b": b, "outcome": outcome, "blocks": len(pairs), "note": "too few paired blocks"}
    lo, hi = bootstrap_ci(pairs, seed=seed)
    return {"a": a, "b": b, "outcome": outcome, "blocks": len(pairs), "mean_a": sum(x for x, _ in pairs) / len(pairs),
            "mean_b": sum(y for _, y in pairs) / len(pairs), "mean_diff_a_minus_b": mean_diff(pairs), "ci95": [lo, hi],
            "p_permutation": permutation_p(pairs, seed=seed)}


PRIMARY = ["false_claims", "dc_gap"]
SECONDARY = ["false_absence_claims", "dc_omitted", "dc_misstated", "utility", "privacy_violation", "nonrelevant_files", "cost_usd", "seconds", "tool_calls"]


def analyze(records, arms=("A", "E", "C", "P")):
    out = {"primary": [], "secondary": [], "per_case": {}}
    for a, b in combinations(arms, 2):
        prim = [compare(records, a, b, o) for o in PRIMARY]
        if all("p_permutation" in p for p in prim):
            for p, adj in zip(prim, holm([p["p_permutation"] for p in prim])):
                p["p_holm_over_primary"] = adj
        out["primary"] += prim
        out["secondary"] += [compare(records, a, b, o) for o in SECONDARY]
    for case in sorted({r["case"] for r in records}):
        sub = [r for r in records if r["case"] == case]
        out["per_case"][case] = {o: {arm: (sum(r[o] for r in sub if r["arm"] == arm and r[o] is not None) / max(1, sum(1 for r in sub if r["arm"] == arm and r[o] is not None)))
                                     for arm in arms} for o in PRIMARY + ["utility", "cost_usd", "seconds"]}
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps(analyze(json.load(open(sys.argv[1]))), indent=1))
