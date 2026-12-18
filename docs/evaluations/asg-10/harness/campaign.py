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
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ASG / "calibration"))
import asg10  # noqa: E402
import calibrate  # noqa: E402
import freeze  # noqa: E402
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
        fr = self.cfg.get("freeze")
        if fr:  # frozen conditions are verified here, before any paid stage can start, and bound into the ledger
            ok, problems, dig = freeze.verify(ASG / fr)
            if not ok:
                asg10.die("frozen conditions changed; refusing to run: " + "; ".join(problems[:5]))
            self.ledger.bind_freeze(dig)
        if seed is None:
            seed = self.cfg.get("campaign", {}).get("seed")
        self.seed = seed
        self.budgets = self.cfg["common"]["stage_budgets_usd"]
        self.tools = self.cfg["common"]["tools"].split(",")
        self.camp = self.cfg.get("campaign", {})  # absent = the pilot behaviour (1 run per cell, F1/F2/U)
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
        probes = self.camp.get("probes") or [{"key": k, "case": "ledgerleaf", "prompt": v} for k, v in PROBES.items()]
        done = self.ledger.valid_results("probe")
        for pr in probes:
            if pr["key"] in done:
                continue
            snap = asg10.prepare_snapshot(self.work, self.sources, self.cfg, pr["case"])
            self.aux_session("probe", pr["key"], None, pr["prompt"], ["Read"], parse_probe, lambda d: [], case_ws=snap)
        done = self.ledger.valid_results("probe")
        planned = sorted(p["key"] for p in probes)
        return sorted(done) == planned, {"valid": sorted(done), "planned": planned}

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
        res = self.ledger.valid_results("calibration")
        passed, detail = calibrate.calibration_verdict(samples, CAL_REPS, {k: v for k, v in res.items() if not k.startswith("O:")})
        if self.camp.get("omission_pass"):
            osamples = json.loads((ASG / "calibration" / "samples-omissions.json").read_text())["samples"]
            oprompt = (ASG / "reviewer" / "evaluator-omissions.md").read_text() + "\n\nEvaluate the files in the working directory now."
            for s in osamples:
                for rep in range(1, CAL_REPS + 1):
                    key = f"O:{s['id']}#{rep}"
                    if key in res:
                        continue
                    files = {"report.md": s["report"], "facts.md": calibrate.facts_markdown(s["case"], mark_critical=True)}
                    self.aux_session("calibration", key, files, oprompt, ["Read"], calibrate.parse_json,
                                     lambda d, case=s["case"]: calibrate.validate_o(d, case))
            res = self.ledger.valid_results("calibration")
            opassed, odetail = calibrate.omission_verdict(osamples, CAL_REPS, {k[2:]: v for k, v in res.items() if k.startswith("O:")})
            return passed and opassed, {"factual": detail, "omission": odetail}
        return passed, detail

    def gen_key(self, case, armid, rep):
        return f"{case}-{armid}-r{rep}" if self.camp else f"{case}-{armid}"

    def generation_plan(self):
        """Cells (case, arm, rep). Block-randomized: every repetition is a block holding each case x arm once, shuffled
        within the block, so arm and time are not confounded. The canary (a skill-enabled arm) is forced first."""
        cfg = self.cfg
        cases = self.camp.get("cases") or list(cfg["cases"])
        arms = self.camp.get("arms") or list(cfg["arms"])
        reps = int(self.camp.get("reps", 1))
        by_case = {k: int(v) for k, v in (self.camp.get("reps_by_case") or {}).items()}
        top = max([reps] + list(by_case.values()))
        cc, ca = cfg["canary"]["case"], cfg["canary"]["arm"]
        if cc not in cases or ca not in arms:
            asg10.die(f"canary {cc}/{ca} is not in the plan")
        if cfg["arms"][ca]["kind"] == "prompt_only":
            asg10.die(f"canary arm {ca} has no skill; the activation canary must use a skill-enabled arm")
        seed = self.seed if self.seed is not None else 0
        plan = []
        for rep in range(1, top + 1):
            block = [(c_, a_) for c_ in cases if rep <= by_case.get(c_, reps) for a_ in arms]
            random.Random(seed * 1000 + rep).shuffle(block)
            if rep == 1:
                block.remove((cc, ca))
                block.insert(0, (cc, ca))
            plan += [(c_, a_, rep) for c_, a_ in block]
        return plan

    def stage_generation(self):
        plan = self.generation_plan()
        canary = self.gen_key(*plan[0])
        for case, armid, rep in plan:
            key = self.gen_key(case, armid, rep)
            if key in self.ledger.valid_results("generation"):
                continue
            if key != canary and canary not in self.ledger.valid_results("generation"):
                return False, {"stopped": "canary has not passed; no other generation run may start", "canary": canary}
            arm = self.cfg["arms"][armid]
            sid = self.ledger.reserve("generation", key, self.budgets["generation"])
            meta, run = self._guard(sid, lambda: self._generation_run(case, armid, rep, sid))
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
                         payload={"report": text, "run": run.name, "arm": armid, "case": case, "rep": rep})
        done = self.ledger.valid_results("generation")
        planned = [self.gen_key(*p) for p in plan]
        return sorted(done) == sorted(planned), {"valid": sorted(done), "planned": planned}

    def _generation_run(self, case, armid, rep, sid):
        attempt = int(sid.rsplit(":a", 1)[1])
        arm, run, argv, env, meta = asg10.prepare_run(self.work, self.sources, self.cfg, case, armid, rep, attempt)
        meta.update(asg10.execute(run, argv, env, self.cfg["common"]["wall_clock_seconds"]))
        meta["activation"] = asg10.activation_evidence(run / "cfg", arm)
        (run / "out" / "meta.json").write_text(json.dumps(meta, indent=1))
        return meta, run

    def stage_evaluation(self):
        gens = self.ledger.valid_results("generation")
        read = lambda n: (ASG / "reviewer" / n).read_text() + "\n\nEvaluate the files in the working directory now."
        prompts = {"F": read("evaluator-factual.md"), "U": read("evaluator-utility.md"), "O": read("evaluator-omissions.md")}
        passes = self.camp.get("evaluation_passes", ["F1", "F2", "U"])
        done = self.ledger.valid_results("evaluation")
        for gkey, g in sorted(gens.items()):
            case = g["case"]
            question = self.cfg["cases"][case]["question"]
            ev_path = self.work / "runs" / g["run"] / "out" / "evidence.md"
            for kind in passes:
                key = f"{gkey}-{kind}"
                if key in done:
                    continue
                files = {"report.md": g["report"]}
                if kind == "U":
                    files["question.md"] = question + "\n"
                elif kind == "O":
                    files["facts.md"] = calibrate.facts_markdown(case, mark_critical=True)
                else:
                    files["facts.md"] = calibrate.facts_markdown(case)
                    if ev_path.exists():
                        files["evidence.md"] = ev_path.read_text()
                validator = (lambda d, case=case: calibrate.validate_o(d, case)) if kind == "O" else (calibrate.validate_u if kind == "U" else calibrate.validate_f)
                self.aux_session("evaluation", key, files, prompts[kind[0]], ["Read"], calibrate.parse_json, validator)
        done = self.ledger.valid_results("evaluation")
        planned = [f"{k}-{x}" for k in sorted(gens) for x in passes]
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


BILLING_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")


def billing_preflight(claude=None, env=None):
    """Refuse to start a paid session unless Claude Code is signed in with a first-party login and no API-key or third-party
    provider is configured. The operator approved subscription use only. Returns a short description of what was verified.
    It cannot read the plan tier."""
    env = os.environ if env is None else env
    present = [k for k in BILLING_ENV if env.get(k)]
    if present:
        asg10.die(f"separate API or provider billing could apply: {', '.join(present)} is set; refusing (subscription use only)")
    p = subprocess.run([claude or os.environ.get("ASG10_CLAUDE", "claude"), "auth", "status"], capture_output=True, text=True, timeout=60)
    try:
        st = json.loads(p.stdout)
    except ValueError:
        asg10.die("could not read `claude auth status`; refusing to start paid sessions")
    if not st.get("loggedIn") or st.get("apiProvider") != "firstParty" or str(st.get("authMethod", "")).lower() in ("api_key", "apikey", "api-key"):
        asg10.die(f"not a first-party subscription login (loggedIn={st.get('loggedIn')}, provider={st.get('apiProvider')}, method={st.get('authMethod')}); refusing")
    return {"authMethod": st.get("authMethod"), "apiProvider": st.get("apiProvider"), "plan_tier": "not exposed by the CLI"}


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
            p.add_argument("--seed", type=int, default=None, help="default: campaign.seed from the config")
        if name == "diagnose":
            p.add_argument("--sources", required=True)
            p.add_argument("--variant", required=True)
        if name == "clear-halt":
            p.add_argument("--reason", required=True)
    a = ap.parse_args()
    if a.cmd in ("run", "diagnose"):
        print("billing preflight:", json.dumps(billing_preflight()))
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
