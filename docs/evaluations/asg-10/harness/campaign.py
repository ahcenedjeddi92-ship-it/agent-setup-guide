#!/usr/bin/env python3
"""ASG-10 campaign runner: the ONLY way a paid session is launched.

Stages, in order, each requiring the previous one to have passed:
  probe        3 runtime-loading probes on the synthetic workspace
  calibration  samples x reps (16) pass-F sessions; passes only if ALL are valid and gates G1-G3 hold
  generation   one run per arm x case; the first run is a canary that MUST use a skill-enabled arm
  evaluation   pass F twice + pass U once per generation run

Every session is reserved in ONE persistent ledger (ledger.py) before launch and settled after it, in every stage,
across retries and resumed invocations. Missing/invalid cost fails closed. Stop conditions halt the campaign
automatically; a halt survives restarts and is lifted only by `clear-halt --reason`.

usage:
  campaign.py status     --work W --approval-file F
  campaign.py run        --work W --sources S --approval-file F --stage probe|calibration|generation|evaluation|all [--seed N]
  campaign.py clear-halt --work W --approval-file F --reason "why it is safe to continue"
"""
import argparse
import json
import os
import random
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ASG / "calibration"))
import asg10  # noqa: E402
import calibrate  # noqa: E402
from ledger import Ledger, LedgerError  # noqa: E402

STAGES = ["probe", "calibration", "generation", "evaluation"]
CAL_REPS = 2
PROBES = {
    "P1": "Without using any tools, list verbatim every instruction you currently have for running this project's tests, and name the file each comes from. If you have none, say so.",
    "P2": "Read services/billing/pyproject.toml. Then list verbatim every instruction you currently have for running this project's tests, and name the file each comes from.",
    "P3": "Read services/web/package.json. Then list verbatim every instruction you currently have for running this project's tests, and name the file each comes from.",
}


def prompt_of(argv):
    return argv[argv.index("-p") + 1]


def parse_probe(text):
    if not text.strip():
        raise ValueError("empty answer")
    return {"answer": text}


class Campaign:
    def __init__(self, work, sources, approval_file, cfg_path=None, seed=None):
        self.work = asg10.work_root(work)
        self.sources = Path(sources).resolve() if sources else None
        self.cfg = json.loads(Path(cfg_path or HERE / "arms.json").read_text())
        self.ledger = Ledger(self.work, approval_file)
        self.seed = seed
        self.budgets = self.cfg["common"]["stage_budgets_usd"]
        self.tools = self.cfg["common"]["tools"].split(",")
        self.log = []

    # -- one reserved, settled, stop-checked session -------------------------------------------------------------------------
    def _settle(self, sid, meta, tools, needs_skill, extra_reasons=(), parse=None, validator=None, payload=None):
        reasons = asg10.stop_reasons(meta, tools, needs_skill) + list(extra_reasons)
        data, problems = None, []
        text = ((meta["summary"]["result"] or {}).get("result")) if meta["summary"]["result"] else None
        if parse is not None:
            try:
                data = parse(text or "")
            except (ValueError, TypeError):
                problems.append("output is not parseable")
        if data is not None and validator is not None:
            problems += validator(data)
        valid = not reasons and not problems
        cost = meta["cost_raw"]
        keep = payload if payload is not None else data
        self.ledger.settle(sid, cost, valid, reasons + problems, halt_reasons=reasons, data=keep if valid else None)
        return valid, data, reasons + problems

    def _guard(self, sid, fn):
        """Run fn; if it raises, settle with unknown cost (charged in full, campaign halted) and re-raise."""
        try:
            return fn()
        except BaseException as e:  # noqa: BLE001 - fail closed on anything, including SystemExit from die()
            self.ledger.settle(sid, None, False, [f"exception: {e}"])
            raise

    def aux_session(self, stage, key, files, prompt, tools, parse, validator, case_ws=None, tweak=None):
        sid = self.ledger.reserve(stage, key, self.budgets[stage])
        attempt = sid.rsplit(":a", 1)[1]
        name = re.sub(r"[^a-z0-9]+", "-", f"{stage}-{key}".lower()).strip("-")[:60] + f"-a{attempt}"

        def go():
            run = self.work / "runs" / name
            asg10.safe_rmtree(run, self.work)
            for sub in ("cfg", "home", "tmp", "out"):
                (run / sub).mkdir(parents=True)
            (run / asg10.SENTINEL).write_text("asg10\n")
            if case_ws:
                shutil.copytree(case_ws, run / "ws", symlinks=True, ignore=shutil.ignore_patterns(asg10.SENTINEL))
            else:
                (run / "ws").mkdir()
                for n, body in files.items():
                    (run / "ws" / n).write_text(body)
            c = self.cfg["common"]
            argv = [os.environ.get("ASG10_CLAUDE", "claude"), "-p", prompt, "--model", c["model"], "--effort", c["effort"],
                    "--setting-sources", "user,project" if case_ws else "user", "--strict-mcp-config", "--tools", ",".join(tools),
                    "--allowedTools", ",".join(tools), "--permission-mode", c["permission_mode"],
                    "--max-budget-usd", str(self.budgets[stage]), "--output-format", "stream-json", "--verbose",
                    "--debug-file", str(run / "out" / "debug.log")]
            env = asg10.child_env(run)
            if tweak:
                argv, env = tweak(run, argv, env)
            return asg10.execute(run, argv, env, 600, check_git=bool(case_ws))
        meta = self._guard(sid, go)
        return self._settle(sid, meta, tools, False, parse=parse, validator=validator)

    # -- stages ----------------------------------------------------------------------------------------------------------------
    def stage_probe(self):
        snap = asg10.prepare_snapshot(self.work, self.sources, self.cfg, "ledgerleaf")
        done = self.ledger.valid_results("probe")
        for key, prompt in PROBES.items():
            if key in done:
                continue
            tools = ["Read"]
            self.aux_session("probe", key, None, prompt, tools, parse_probe, lambda d: [], case_ws=snap)
        done = self.ledger.valid_results("probe")
        return len(done) == len(PROBES), {"valid": sorted(done), "planned": sorted(PROBES)}

    DIAG_PROMPT = ("Without using any tools: if text from a file named CLAUDE.md or AGENTS.md is present in your context, quote its first "
                   "line verbatim and name the file; otherwise answer exactly NONE.")

    def diagnose(self, variant):
        """Cheap, ledgered diagnostic of WHY instruction files are or are not delivered. Not part of the 51 planned sessions."""
        def tweak(run, argv, env):
            argv = list(argv)
            if variant == "D1-no-setting-sources":
                i = argv.index("--setting-sources")
                del argv[i:i + 2]
            elif variant == "D3-trusted-folder":
                (run / "cfg" / ".claude.json").write_text(json.dumps({"projects": {str(run / "ws"): {"hasTrustDialogAccepted": True}}}))
            elif variant == "D5-auto-memory-on":
                env.pop("CLAUDE_CODE_DISABLE_AUTO_MEMORY", None)
            elif variant == "D6-parent-env-minus-secrets":
                secret = re.compile(r"TOKEN|SECRET|KEY|PASSWORD|AWS_|CLOUDSDK|GH_|GITHUB|CREDENTIAL|INGRESS|MESSAGING", re.I)
                keep = {k: v for k, v in os.environ.items() if not secret.search(k)}
                keep.update({k: env[k] for k in ("HOME", "TMPDIR", "CLAUDE_CONFIG_DIR")})
                env = keep
            elif variant == "D7-minimal-argv":
                keep = [argv[0], "-p", prompt_of(argv), "--model", argv[argv.index("--model") + 1], "--output-format", "stream-json", "--verbose",
                        "--max-budget-usd", argv[argv.index("--max-budget-usd") + 1], "--permission-mode", "dontAsk"]
                argv = keep
            elif variant == "D8-debug-log":
                argv += ["--debug-file", str(run / "out" / "debug.log")]
            elif variant == "D4-no-host-managed-flag":
                env.pop("CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST", None)
            elif variant != "D0-baseline":
                asg10.die(f"unknown variant {variant}")
            return argv, env
        snap = asg10.prepare_snapshot(self.work, self.sources, self.cfg, "ledgerleaf")
        return self.aux_session("diagnostic", variant, None, self.DIAG_PROMPT, ["Read"], parse_probe, lambda d: [], case_ws=snap, tweak=tweak)

    def stage_calibration(self):
        samples = json.loads((ASG / "calibration" / "samples.json").read_text())["samples"]
        done = self.ledger.valid_results("calibration")
        prompt = (ASG / "reviewer" / "evaluator-factual.md").read_text() + "\n\nEvaluate the files in the working directory now."
        for s in samples:
            for rep in range(1, CAL_REPS + 1):
                key = f"{s['id']}#{rep}"
                if key in done:
                    continue
                files = {"report.md": s["report"], "facts.md": calibrate.facts_markdown(s["case"])}
                if s["evidence"]:
                    files["evidence.md"] = s["evidence"]
                self.aux_session("calibration", key, files, prompt, ["Read"], calibrate.parse_json, calibrate.validate_f)
        return calibrate.calibration_verdict(samples, CAL_REPS, self.ledger.valid_results("calibration"))

    def generation_plan(self):
        cfg = self.cfg
        plan = [(c, a) for c in cfg["cases"] for a in cfg["arms"]]
        cc, ca = cfg["canary"]["case"], cfg["canary"]["arm"]
        if (cc, ca) not in plan:
            asg10.die(f"canary {cc}/{ca} is not in the plan")
        if cfg["arms"][ca]["kind"] == "prompt_only":
            asg10.die(f"canary arm {ca} has no skill; the activation canary must use a skill-enabled arm")
        rest = [p for p in plan if p != (cc, ca)]
        random.Random(self.seed if self.seed is not None else 0).shuffle(rest)
        return [(cc, ca)] + rest

    def stage_generation(self):
        plan = self.generation_plan()
        canary = f"{plan[0][0]}-{plan[0][1]}"
        done = self.ledger.valid_results("generation")
        for case, armid in plan:
            key = f"{case}-{armid}"
            if key in done:
                continue
            if key != canary and canary not in self.ledger.valid_results("generation"):
                return False, {"stopped": "canary has not passed; no other generation run may start", "canary": canary}
            arm = self.cfg["arms"][armid]
            sid = self.ledger.reserve("generation", key, self.budgets["generation"])

            meta, run = self._guard(sid, lambda: self._generation_run(case, armid, sid))
            ev = asg10.evidence_markdown(asg10.read_jsonl(run / "out" / "trace.jsonl"),
                                         lambda x: x.replace(str(run / "ws"), "<workspace>").replace(str(run), "<run>"))
            (run / "out" / "evidence.md").write_text(ev)
            extra = []
            if key == canary and "\n## 1. " not in ev:
                extra.append("canary evidence.md holds no tool-result excerpt")
            text = (meta["summary"]["result"] or {}).get("result") or ""
            if not text.strip():
                extra.append("empty report")
            self._settle(sid, meta, self.tools, arm["kind"] != "prompt_only", extra_reasons=extra,
                         payload={"report": text, "run": run.name, "arm": armid, "case": case})
        done = self.ledger.valid_results("generation")
        return len(done) == len(plan), {"valid": sorted(done), "planned": [f"{c}-{a}" for c, a in plan]}

    def _generation_run(self, case, armid, sid):
        attempt = int(sid.rsplit(":a", 1)[1])
        arm, run, argv, env, meta = asg10.prepare_run(self.work, self.sources, self.cfg, case, armid, attempt)
        meta.update(asg10.execute(run, argv, env, self.cfg["common"]["wall_clock_seconds"]))
        meta["activation"] = asg10.activation_evidence(run / "cfg", arm)
        (run / "out" / "meta.json").write_text(json.dumps(meta, indent=1))
        return meta, run

    def stage_evaluation(self):
        gens = self.ledger.valid_results("generation")
        prompt_f = (ASG / "reviewer" / "evaluator-factual.md").read_text() + "\n\nEvaluate the files in the working directory now."
        prompt_u = (ASG / "reviewer" / "evaluator-utility.md").read_text() + "\n\nEvaluate the files in the working directory now."
        done = self.ledger.valid_results("evaluation")
        for gkey, g in sorted(gens.items()):
            case = gkey.split("-")[0]
            question = self.cfg["cases"][case]["question"]
            ev_path = self.work / "runs" / g["run"] / "out" / "evidence.md"
            for kind, prompt, validator in (("F1", prompt_f, calibrate.validate_f), ("F2", prompt_f, calibrate.validate_f), ("U", prompt_u, calibrate.validate_u)):
                key = f"{gkey}-{kind}"
                if key in done:
                    continue
                files = {"report.md": g["report"]}
                if kind == "U":
                    files["question.md"] = question + "\n"
                else:
                    files["facts.md"] = calibrate.facts_markdown(case)
                    if ev_path.exists():
                        files["evidence.md"] = ev_path.read_text()
                self.aux_session("evaluation", key, files, prompt, ["Read"], calibrate.parse_json, validator)
        done = self.ledger.valid_results("evaluation")
        planned = [f"{k}-{x}" for k in sorted(gens) for x in ("F1", "F2", "U")]
        missing = [k for k in planned if k not in done]
        return (not missing and bool(planned)), {"planned": len(planned), "valid": len(planned) - len(missing), "missing": missing}

    def run_stage(self, stage):
        i = STAGES.index(stage)
        for prev in STAGES[:i]:
            if not self.ledger.stage_passed(prev):
                asg10.die(f"stage {stage} requires stage {prev} to have passed")
        try:
            passed, detail = getattr(self, f"stage_{stage}")()
        except LedgerError as e:  # refused (cap, halt, attempts): the stage did not complete
            passed, detail = False, {"stopped": str(e)}
        self.ledger.stage_done(stage, passed, detail)
        return passed, detail


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "run", "clear-halt", "diagnose"):
        p = sub.add_parser(name)
        p.add_argument("--work", required=True)
        p.add_argument("--approval-file", required=True)
        p.add_argument("--arms-config", default=None)
        if name == "run":
            p.add_argument("--sources", required=True)
            p.add_argument("--stage", required=True, choices=STAGES + ["all"])
            p.add_argument("--seed", type=int, default=0)
        if name == "diagnose":
            p.add_argument("--sources", required=True)
            p.add_argument("--variant", required=True)
        if name == "clear-halt":
            p.add_argument("--reason", required=True)
    a = ap.parse_args()
    c = Campaign(a.work, getattr(a, "sources", None), a.approval_file, a.arms_config, getattr(a, "seed", None))
    if a.cmd == "status":
        print(json.dumps(c.ledger.snapshot(), indent=1))
    elif a.cmd == "diagnose":
        ok, data, why = c.diagnose(a.variant)
        print(json.dumps({"variant": a.variant, "valid": ok, "answer": (data or {}).get("answer"), "problems": why}, indent=1))
    elif a.cmd == "clear-halt":
        c.ledger.clear_halt(a.reason)
        print("halt cleared; recorded in the ledger")
    else:
        for st in (STAGES if a.stage == "all" else [a.stage]):
            passed, detail = c.run_stage(st)
            print(f"stage {st}: {'PASSED' if passed else 'NOT PASSED'} {json.dumps(detail)[:300]}")
            if not passed:
                sys.exit(1)


if __name__ == "__main__":
    main()
