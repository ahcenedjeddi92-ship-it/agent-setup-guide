#!/usr/bin/env python3
"""PREPARED, NOT LAUNCHED. Entry point for the 60 comparative generation runs and their evaluation (amendment 10).

A separate wrapper: it edits no frozen file. It re-uses the frozen Campaign class (ledger, billing preflight, canary, stop
conditions, freeze verification) and overrides only ONE thing: pass F (F1, F2) is run on the passage-marked report with the
natural-report location addendum and a validator that requires every passage to be accounted for. Passes U and O, the
generation stage and every gate are the frozen ones. It never calls run_stage, so it does not need the stopped campaign's
probe/calibration stage records; the calibration evidence it relies on is listed in execution-plan.md.

  plan        free: sessions, per-stage cost estimate, prompt digest, guards. Launches nothing.
  gate0       PAID, small (16 sessions): pass F with passage markers on the 8 pilot reports; prints the pre-declared gate-0 verdict
  generation  PAID: 60 runs (canary first). Refuses without a fresh, scoped approval file.
  evaluation  PAID: F1, F2, U, O for every settled run. Same refusal.
No subcommand runs by itself; nothing here has been executed against a live session.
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
import natural_location as nl  # noqa: E402
from ledger import LedgerError, load_approval  # noqa: E402

FROZEN_CONFIG = ASG / "campaign-2" / "arms.json"
ADDENDA = {"v1": HERE / "evaluator-natural-location-addendum.md", "v2": HERE / "evaluator-natural-location-addendum-v2.md"}
ADDENDUM = ADDENDA["v1"]
# usage-equivalent expectations per session, from stored actuals (see execution-plan.md); low / expected / high
COST = {"generation": {"A": (0.095, 0.116, 0.165), "E": (0.105, 0.128, 0.180), "C": (0.090, 0.111, 0.155), "P": (0.090, 0.111, 0.155)},
        "F": (0.055, 0.069, 0.103), "U": (0.018, 0.020, 0.027), "O": (0.011, 0.013, 0.017)}


def natural_prompt(version="v1"):
    body = ADDENDA[version].read_text(encoding="utf-8")
    body = body[body.index("## MUST"):].strip().replace("## ", "### ")
    return ((ASG / "reviewer" / "evaluator-factual.md").read_text(encoding="utf-8").rstrip()
            + "\n\n# Location addendum (natural reports)\n\n" + body + "\n\nEvaluate the files in the working directory now.")


def gate0_round2(outputs, heldout, original, heldout_second=None, original_second=None):
    """Round 2 (amendment 10b), bars unchanged: every bar on the held-out sample (primary labels), AND the coverage bars G0-3 and G0-4
    again on the original 64 passages (regression). Second-reader labels, if given, only add sensitivity blocks."""
    h = gate0_score(outputs, heldout, heldout_second)
    o = gate0_score(outputs, original, original_second)
    keep = ("G0-3", "G0-4")
    reg = {f"regression {k}": v for k, v in o["criteria"].items() if k.startswith(keep)}
    crit = dict(h["criteria"], **reg)
    return {"passed": all(crit.values()), "criteria": crit, "heldout": h, "original": o}


def make_validator(report):
    passages = nl.segment(report)[0]

    def validate(out):
        problems = list(calibrate.validate_f(out))
        if isinstance(out, dict) and out.get("error"):
            return problems
        return problems + nl.validate_locations(out, passages)
    return validate


def require_scoped_approval(path):
    approval, cap, _ = load_approval(path)
    if "comparative" not in str(approval.get("scope", "")).lower() or approval.get("amendment_10_accepted") is not True:
        asg10.die("approval file must state scope 'comparative' and amendment_10_accepted: true (fresh operator approval); refusing")
    return cap


class NaturalLocationCampaign(campaign.Campaign):
    def stage_evaluation(self):
        gens = self.ledger.valid_results("generation")
        planned_gen = [self.gen_key(*cell) for cell in self.generation_plan()]
        missing_gen = [k for k in planned_gen if k not in gens]
        if missing_gen:  # never evaluate (or declare complete) on a partial generation set
            return False, {"stopped": "generation set incomplete; no evaluation session may start", "planned_generation": len(planned_gen),
                           "valid_generation": len(planned_gen) - len(missing_gen), "missing_generation": missing_gen}
        read = lambda n: (ASG / "reviewer" / n).read_text() + "\n\nEvaluate the files in the working directory now."
        prompts = {"F": natural_prompt(), "U": read("evaluator-utility.md"), "O": read("evaluator-omissions.md")}
        passes = self.camp.get("evaluation_passes", ["F1", "F2", "U", "O"])
        done = self.ledger.valid_results("evaluation")
        for gkey, g in sorted(gens.items()):
            case = g["case"]
            ev_path = self.work / "runs" / g["run"] / "out" / "evidence.md"
            for kind in passes:
                key = f"{gkey}-{kind}"
                if key in done:
                    continue
                if kind == "U":
                    files = {"report.md": g["report"], "question.md": self.cfg["cases"][case]["question"] + "\n"}
                    validator = calibrate.validate_u
                elif kind == "O":
                    files = {"report.md": g["report"], "facts.md": calibrate.facts_markdown(case, mark_critical=True)}
                    validator = lambda d, case=case: calibrate.validate_o(d, case)
                else:
                    files = {"report.md": nl.render_for_evaluator(g["report"]), "facts.md": calibrate.facts_markdown(case)}
                    if ev_path.exists():
                        files["evidence.md"] = ev_path.read_text()
                    validator = make_validator(g["report"])
                self.aux_session("evaluation", key, files, prompts[kind[0]], ["Read"], calibrate.parse_json, validator)
        done = self.ledger.valid_results("evaluation")
        planned = [f"{k}-{x}" for k in sorted(planned_gen) for x in passes]
        missing = [k for k in planned if k not in done]
        return (not missing and bool(planned)), {"planned": len(planned), "valid": len(planned) - len(missing), "missing": missing}


GATE0_RUNS = ["aisdk-A", "aisdk-B", "aisdk-C", "aisdk-D", "ledgerleaf-A", "ledgerleaf-B", "ledgerleaf-C", "ledgerleaf-D"]
RES = ASG / "results"


def gate0_score(outputs, labels, second_labels=None):
    """Pre-declared live check (execution-plan.md, gate 0) on the 8 pilot reports. outputs: {(run, 'F1'|'F2'): parsed output}.
    Same bars as the retrospective extraction check, but claims now carry real locations, so no word-overlap mapping is needed."""
    reports = {r: (RES / "reports" / f"{r}.md").read_text(encoding="utf-8") for r in GATE0_RUNS}
    ps = {r: {p["id"]: p for p in nl.segment(t)[0]} for r, t in reports.items()}
    complete = all(k in outputs and not make_validator(reports[k[0]])(outputs[k]) for k in [(r, f) for r in GATE0_RUNS for f in ("F1", "F2")])
    claims = [(k, c) for k, o in outputs.items() for c in o.get("claims", [])]
    bound = [nl.binding(c["text"], ps[k[0]][c["location"]]["text"]) >= 0.5 for k, c in claims if c.get("location") in ps[k[0]]]
    at = {k: {c["location"] for c in o.get("claims", [])} for k, o in outputs.items()}
    want = [(k.split("/")[0], k.split("/")[1]) for k, n in labels.items() if n > 0]
    cov = {f: sum(p in at.get((r, f), set()) for r, p in want) / len(want) for f in ("F1", "F2")}
    both_missed = sum(all(p not in at.get((r, f), set()) for f in ("F1", "F2")) for r, p in want) / len(want)
    a, b = {(k[0], x) for k, v in at.items() if k[1] == "F1" for x in v}, {(k[0], x) for k, v in at.items() if k[1] == "F2" for x in v}
    jac = len(a & b) / len(a | b) if a | b else 1.0
    crit = {"G0-1 all 16 sessions valid, every passage accounted for": complete,
            "G0-2 >= 90% of claims share >= 50% of their content words with their own passage": bool(bound) and sum(bound) / len(bound) >= 0.9,
            "G0-3 F1 and F2 each cover >= 85% of blind-labelled claim passages": all(v >= 0.85 for v in cov.values()),
            "G0-4 passages missed by both <= 5%": both_missed <= 0.05,
            "G0-5 F1/F2 agreement (Jaccard) >= 0.70": jac >= 0.70}
    out = {"criteria": crit, "passed": all(crit.values()), "coverage": cov, "missed_by_both": both_missed, "jaccard": round(jac, 3)}
    if second_labels:  # sensitivity only: same bars, other labeller; never changes "passed"
        want2 = [(k.split("/")[0], k.split("/")[1]) for k, n in second_labels.items() if n > 0]
        cov2 = {f: sum(p in at.get((r, f), set()) for r, p in want2) / len(want2) for f in ("F1", "F2")}
        bm2 = sum(all(p not in at.get((r, f), set()) for f in ("F1", "F2")) for r, p in want2) / len(want2)
        out["sensitivity_second_reader"] = {"coverage": cov2, "missed_by_both": bm2, "would_pass_G0-3": all(v >= 0.85 for v in cov2.values()),
                                            "would_pass_G0-4": bm2 <= 0.05,
                                            "passages_missed_by_both": [f"{r}/{p}" for r, p in want2 if all(p not in at.get((r, f), set()) for f in ("F1", "F2"))]}
    out["primary_missed_by_both"] = [f"{r}/{p}" for r, p in want if all(p not in at.get((r, f), set()) for f in ("F1", "F2"))]
    return out


def estimate(cfg):
    camp = cfg["campaign"]
    n_cases, arms, reps = len(camp["cases"]), camp["arms"], camp["reps"]
    runs = n_cases * len(arms) * reps
    out = {}
    for i, label in enumerate(("low", "expected", "high")):
        gen = n_cases * reps * sum(COST["generation"][a][i] for a in arms)
        ev = runs * (2 * COST["F"][i] + COST["U"][i] + COST["O"][i])
        out[label] = {"generation": round(gen, 2), "evaluation": round(ev, 2), "total": round(gen + ev, 2)}
    return {"runs": runs, "generation_sessions": runs, "evaluation_sessions": runs * len(camp["evaluation_passes"]), "usd": out}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    for name in ("gate0", "generation", "evaluation"):
        p = sub.add_parser(name)
        p.add_argument("--work", required=True)
        p.add_argument("--sources", required=(name != "gate0"))
        p.add_argument("--approval-file", required=True)
        if name == "gate0":
            p.add_argument("--round", type=int, choices=(1, 2), default=1, help="2 = amendment 10b: addendum v2, held-out sample")
    a = ap.parse_args()
    cfg = json.loads(FROZEN_CONFIG.read_text())
    if a.cmd == "plan":
        print(json.dumps({"estimate": estimate(cfg), "factual_prompt_sha256": hashlib.sha256(natural_prompt().encode()).hexdigest(),
                          "launches": "nothing"}, indent=1))
        return
    if a.cmd == "gate0":
        _, cap, _ = load_approval(a.approval_file)
        want = "gate0-round2" if a.round == 2 else "gate0"
        if want not in str(load_approval(a.approval_file)[0].get("scope", "")).lower() or cap > 2.0:
            asg10.die(f"gate0 round {a.round} needs an approval file with scope '{want}' and approved_usd <= 2.0; refusing")
    else:
        require_scoped_approval(a.approval_file)
    print("billing preflight:", json.dumps(campaign.billing_preflight()))
    camp = NaturalLocationCampaign(a.work, a.sources, a.approval_file, str(FROZEN_CONFIG))
    if a.cmd == "gate0":
        labels = json.loads((HERE / "extraction-labels.json").read_text())["labels"]
        version, tag = ("v2", "gate0r2") if a.round == 2 else ("v1", "gate0")
        outs = {}
        for run in GATE0_RUNS:
            report = (RES / "reports" / f"{run}.md").read_text(encoding="utf-8")
            case = run.split("-")[0]
            files = {"report.md": nl.render_for_evaluator(report), "facts.md": calibrate.facts_markdown(case)}
            for f in ("F1", "F2"):
                key = f"{tag}-{run}-{f}"
                if key not in camp.ledger.valid_results("diagnostic"):
                    camp.aux_session("diagnostic", key, files, natural_prompt(version), ["Read"], calibrate.parse_json, make_validator(report))
        done = camp.ledger.valid_results("diagnostic")
        outs = {(r, f): done[f"{tag}-{r}-{f}"] for r in GATE0_RUNS for f in ("F1", "F2") if f"{tag}-{r}-{f}" in done}
        second = json.loads((HERE / "extraction-labels-second-reader.json").read_text())["labels"]
        if a.round == 2:
            ho = json.loads((HERE / "extraction-labels-heldout.json").read_text())["labels"]
            sp = HERE / "extraction-labels-heldout-second-reader.json"
            ho2 = json.loads(sp.read_text())["labels"] if sp.exists() else None
            v = gate0_round2(outs, ho, labels, ho2, second)
        else:
            v = gate0_score(outs, labels, second)
        print(json.dumps(v, indent=1))
        sys.exit(0 if v["passed"] else 1)
    try:
        passed, detail = getattr(camp, f"stage_{a.cmd}")()
    except LedgerError as e:
        passed, detail = False, {"stopped": str(e)}
    camp.ledger.stage_done(a.cmd, passed, detail)
    print(f"{a.cmd}: {'COMPLETE' if passed else 'NOT COMPLETE'} {json.dumps(detail)[:400]}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
