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
    write_pending(out, len(key))
    return key


REQUIRED_REVIEWERS = 2
SHARED_FRACTION = 1 / 3


def _status_path(out):
    return Path(out) / "sealed" / "status.json"


def read_status(out):
    return json.loads(_status_path(out).read_text())


def write_pending(out, n_reports):
    """A freshly built packet is PENDING: no reviewer has participated, and nothing may be reported as a human result."""
    st = {"status": "pending", "reviewers": {}, "required_reviewers": REQUIRED_REVIEWERS, "reports": n_reports,
          "min_shared_reports_each": max(1, round(n_reports * SHARED_FRACTION)),
          "note": "No reviewer has participated. The key stays sealed and no human-review result exists."}
    _status_path(out).write_text(json.dumps(st, indent=1))
    (Path(out) / "packet" / "REVIEW-STATUS.md").write_text(
        "# Review status: PENDING\n\nNo reviewer has participated yet. There are no human-review results. Do not cite this packet as evidence.\n")
    return st


def record_review(out, reviewer, sheet_csv):
    """Record a submitted sheet. A report counts as reviewed only if the quality rating (1-5) and the act-on yes/no are filled in."""
    st = read_status(out)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", reviewer or ""):
        raise SystemExit("blind: reviewer id must be 1-32 letters, digits, - or _")
    rows = list(csv.DictReader(open(sheet_csv)))
    ids = {r["report_id"] for r in csv.DictReader(open(Path(out) / "packet" / "review-sheet.csv"))}
    done = [r["report_id"] for r in rows if r.get("report_id") in ids and (r.get("recommendation_quality_1to5") or "").strip() in {"1", "2", "3", "4", "5"}
            and (r.get("would_act_on_top_recommendation_yes_no") or "").strip().lower() in {"yes", "no"}]
    st["reviewers"][reviewer] = sorted(set(done))
    complete = [r for r, d in st["reviewers"].items() if len(d) >= st["min_shared_reports_each"]]
    shared = set.intersection(*[set(st["reviewers"][r]) for r in complete]) if len(complete) >= 2 else set()
    st["status"] = "complete" if len(complete) >= st["required_reviewers"] and len(shared) >= st["min_shared_reports_each"] else ("in_progress" if st["reviewers"] else "pending")
    _status_path(out).write_text(json.dumps(st, indent=1))
    (Path(out) / "packet" / "REVIEW-STATUS.md").write_text(f"# Review status: {st['status'].upper().replace('_', ' ')}\n\nReviewers who have submitted: {len(st['reviewers'])} of {st['required_reviewers']} required.\n")
    return st


def unseal(out):
    """Release the arm key only when enough independent reviewers have completed overlapping sheets."""
    st = read_status(out)
    if st["status"] != "complete":
        raise SystemExit(f"blind: review is {st['status'].upper()}; the key stays sealed until {st['required_reviewers']} reviewers have completed "
                         f"at least {st['min_shared_reports_each']} shared reports each")
    return json.loads((Path(out) / "sealed" / "key.json").read_text())["key"]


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
    st = sub.add_parser("status")
    st.add_argument("--out", required=True)
    st.set_defaults(fn=lambda a: print(json.dumps(read_status(a.out), indent=1)))
    rr = sub.add_parser("record-review")
    rr.add_argument("--out", required=True)
    rr.add_argument("--reviewer", required=True)
    rr.add_argument("--sheet", required=True)
    rr.set_defaults(fn=lambda a: print(json.dumps(record_review(a.out, a.reviewer, a.sheet), indent=1)))
    un = sub.add_parser("unseal")
    un.add_argument("--out", required=True)
    un.set_defaults(fn=lambda a: print(json.dumps(unseal(a.out), indent=1)))
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
