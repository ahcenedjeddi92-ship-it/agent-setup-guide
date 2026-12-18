#!/usr/bin/env python3
"""Build blinded review packets for human reviewers, with the arm key kept separate.

A packet hides what it reasonably can: arm, repetition, run directory and skill names are removed from file names and
metadata; reports are shuffled within each case; identifying skill names, slash commands, local paths and run-directory
names are scrubbed from the text. It CANNOT hide format: Inspect (current and experimental) share a recognisable roadmap
layout, the explicit prompt does not. A reviewer may infer the family but not tell the two Inspect variants apart by
file name or metadata. Record that limit in the review notes.

  python3 blind.py build --work W --campaign-config C --out OUT --seed N [--per-cell K]
  OUT/packet/   what reviewers receive   (reports, case questions, fact sheets, blank review sheet)
  OUT/sealed/   the key, opened only after all reviews are submitted
"""
import argparse
import csv
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "calibration"))

SCRUB = [  # (pattern, replacement): names that identify an arm, a skill or a run
    (re.compile(r"/?agent-setup-inspect(?:-exp)?", re.I), "the skill"),
    (re.compile(r"(?:claude-code-setup:)?claude-automation-recommender", re.I), "the skill"),
    (re.compile(r"/?setup-audit(?:-lite)?(?::setup-audit(?:-lite)?)?", re.I), "the skill"),
    (re.compile(r"\(?experimental variant\)?", re.I), ""),
    (re.compile(r"/(?:home|tmp|root)/[^\s`'\")]*"), "<path>"),
    (re.compile(r"\b(?:ledgerleaf|aisdk|marigold)-[a-z]-r\d+(?:-a\d+)?\b", re.I), "<run>"),
]
REVIEW_COLUMNS = ["report_id", "reviewer", "false_claims_listed", "decision_critical_facts_missed", "decision_critical_facts_misstated",
                  "recommendation_quality_1to5", "would_act_on_top_recommendation_yes_no", "privacy_concern_yes_no_describe",
                  "unnecessary_exploration_noticed_yes_no", "free_text"]


def scrub(text):
    for rx, rep in SCRUB:
        text = rx.sub(rep, text)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def build_packet(reports, questions, facts_by_case, out, seed, per_cell=None):
    """reports: list of dicts {case, arm, rep, run, report}. Returns the key (id -> cell) that was written to sealed/."""
    out = Path(out)
    packet, sealed = out / "packet", out / "sealed"
    for d in (packet / "reports", packet / "cases", sealed):
        d.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    chosen = list(reports)
    if per_cell:  # stratified sample: the same number of reports per case x arm cell
        cells = {}
        for r in sorted(chosen, key=lambda r: (r["case"], r["arm"], r["rep"])):
            cells.setdefault((r["case"], r["arm"]), []).append(r)
        chosen = [r for rs in cells.values() for r in rng.sample(rs, min(per_cell, len(rs)))]
    cases = sorted({r["case"] for r in chosen})
    rng.shuffle(cases)
    case_code = {c: f"Q{i + 1}" for i, c in enumerate(cases)}
    key, rows = {}, []
    for c in cases:
        group = [r for r in chosen if r["case"] == c]
        rng.shuffle(group)
        for i, r in enumerate(group, 1):
            rid = f"{case_code[c]}-{i:02d}"
            (packet / "reports" / f"{rid}.md").write_text(scrub(r["report"]))
            key[rid] = {"case": r["case"], "arm": r["arm"], "rep": r["rep"], "run": r["run"]}
            rows.append({"report_id": rid})
        (packet / "cases" / f"{case_code[c]}-question.md").write_text(questions[c].strip() + "\n")
        (packet / "cases" / f"{case_code[c]}-facts.md").write_text(facts_by_case[c])
    with open(packet / "review-sheet.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=REVIEW_COLUMNS)
        w.writeheader()
        for row in sorted(rows, key=lambda x: x["report_id"]):
            w.writerow(row)
    json.dump({"seed": seed, "per_cell": per_cell, "key": key}, open(sealed / "key.json", "w"), indent=1)
    return key


def cmd_build(a):
    import asg10
    import calibrate
    from ledger import Ledger
    work = asg10.work_root(a.work)
    cfg = json.loads(Path(a.campaign_config).read_text())
    L = Ledger(work, a.approval_file)
    gens = L.valid_results("generation")
    reports = [{"case": g["case"], "arm": g["arm"], "rep": g["rep"], "run": g["run"], "report": g["report"]} for g in gens.values()]
    cases = sorted({r["case"] for r in reports})
    key = build_packet(reports, {c: cfg["cases"][c]["question"] for c in cases}, {c: calibrate.facts_markdown(c, mark_critical=True) for c in cases},
                       a.out, a.seed, a.per_cell)
    print(f"{len(key)} blinded reports; key in {Path(a.out) / 'sealed'} (do not give to reviewers)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--work", required=True)
    b.add_argument("--approval-file", required=True)
    b.add_argument("--campaign-config", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--seed", type=int, required=True)
    b.add_argument("--per-cell", type=int, default=None)
    b.set_defaults(fn=cmd_build)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
