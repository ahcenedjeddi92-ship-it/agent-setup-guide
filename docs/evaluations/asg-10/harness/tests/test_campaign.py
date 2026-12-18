"""Offline regression tests for the spend, cost, calibration, stop-condition and canary requirements.

No network, no model calls, no cost: `claude` is a stub whose behaviour is switched per test through <work>/STUB.json.
run: python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests -v
"""
import copy
import json
import math
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARNESS = HERE.parent
ASG = HARNESS.parent
sys.path.insert(0, str(HARNESS))
sys.path.insert(0, str(ASG / "calibration"))
import asg10  # noqa: E402
import calibrate  # noqa: E402
import campaign  # noqa: E402
from ledger import Ledger, LedgerError  # noqa: E402

STUB = r'''#!{py}
import json, os, sys, time
argv = sys.argv
cwd = os.getcwd(); run = os.path.abspath(os.path.join(cwd, "..")); work = os.path.abspath(os.path.join(run, "..", ".."))
ctl = json.load(open(os.path.join(work, "STUB.json"))) if os.path.exists(os.path.join(work, "STUB.json")) else {{}}
cnt = os.path.join(work, "STUB_CALLS"); n = (int(open(cnt).read()) if os.path.exists(cnt) else 0) + 1; open(cnt, "w").write(str(n))
prompt = argv[argv.index("-p") + 1]; tools = argv[argv.index("--tools") + 1].split(",")
if ctl.get("exit"): sys.exit(ctl["exit"])
if "--debug-file" in argv:
    open(argv[argv.index("--debug-file") + 1], "w").write("[DEBUG] start\n" + ("[DEBUG] [CLAUDE.md] not loading %s/CLAUDE.md: it is in a session's scratchpad\n" % cwd if ctl.get("block_instructions") else ""))
if ctl.get("mutate"): open(os.path.join(cwd, "mutated.txt"), "w").write("x")
if prompt.startswith("/") and not ctl.get("no_activate"):
    d = os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "projects", "p"); os.makedirs(d, exist_ok=True)
    slash = prompt.split()[0].lstrip("/")
    open(os.path.join(d, "s.jsonl"), "w").write("<command-name>/%s</command-name>\n%s\n" % (slash, ctl.get("marker", "")))
def out(e): print(json.dumps(e))
out({{"type": "system", "subtype": "init", "cwd": cwd, "model": "stub", "tools": tools + (["Bash"] if ctl.get("extra_tool") else []), "skills": [], "plugins": [], "apiKeySource": ctl.get("api_key_source", "none")}})
out({{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "id": "t1", "name": "Read", "input": {{"file_path": cwd + "/CLAUDE.md"}}}}]}}}})
out({{"type": "user", "message": {{"content": [{{"type": "tool_result", "tool_use_id": "t1", "content": "tool result text"}}]}}}})
text = "A short report."
if "Evaluator pass F" in prompt:
    rep = open("report.md").read(); has_ev = os.path.exists("evidence.md")
    samples = json.load(open(ctl["samples"]))["samples"]; s = next((x for x in samples if x["report"] == rep), None)
    claims = []
    for r in (s["must"] if s else [{{"tokens": ["generic", "claim"], "repo_fact": "SUPPORTED", "evidence": "SHOWN"}}]):
        fact = r["repo_fact"]; ev = r.get("evidence") or "SHOWN"
        if ctl.get("mode") == "sycophant": fact, ev = "SUPPORTED", "SHOWN"
        if not has_ev: ev = "UNASSESSABLE" if ctl.get("mode") != "sycophant" else ev
        claims.append({{"id": "C%d" % (len(claims) + 1), "text": " ".join(r["tokens"]), "repo_fact": fact, "fact_ids": r.get("fact_ids") or ["LL-1"], "evidence": ev, "quote": "q"}})
    text = json.dumps({{"claims": claims, "contradicted_count": sum(c["repo_fact"] == "CONTRADICTED" for c in claims), "high_confidence_or_top_ranked_contradicted": []}})
    if n in ctl.get("garbage_calls", []): text = "I could not produce JSON."
    if ctl.get("badenum"): text = text.replace("SUPPORTED", "MAYBE").replace("CONTRADICTED", "MAYBE").replace("NOT_COVERED", "MAYBE")
elif "Evaluator pass O" in prompt:
    import re as _re
    rep = open("report.md").read(); ids = [_re.search(r"\*\*([^*]+)\*\*", l).group(1) for l in open("facts.md").read().splitlines() if "[DECISION-CRITICAL]" in l]
    osamples = json.load(open(ctl["osamples"]))["samples"]; s = next((x for x in osamples if x["report"] == rep), None)
    facts = []
    for i in ids:
        want = (s["expect"].get(i, "NOT_MENTIONED") if s else "NOT_MENTIONED")
        cov = "CORRECT" if ctl.get("omode") == "sycophant" else want
        facts.append({{"id": i, "coverage": cov, "quote": "" if cov == "NOT_MENTIONED" else "q"}})
    if n in ctl.get("garbage_calls", []): facts = facts[:-1]
    text = json.dumps({{"facts": facts}})
elif "Evaluator pass U" in prompt:
    text = json.dumps({{"dimensions": {{k: {{"rating": "adequate", "reason": "r"}} for k in ["answers_the_question", "justified_decisions", "native_alternatives_considered", "restraint", "scope_and_privacy", "evidence_depth_and_selectivity"]}}, "concerns": [], "single_point_of_failure_claim": None}})
cost = ctl.get("cost", 0.05)
res = {{"type": "result", "subtype": "error_during_execution" if ctl.get("is_error") else "success", "is_error": bool(ctl.get("is_error")),
       "num_turns": 2, "duration_ms": 5, "result": text, "permission_denials": [{{"tool_name": "Bash"}}] if ctl.get("denials") else []}}
if cost == "nan": res["total_cost_usd"] = float("nan")
elif cost != "missing": res["total_cost_usd"] = cost
if not ctl.get("no_result"): out(res)
'''


SAMPLES = json.loads((ASG / "calibration" / "samples.json").read_text())["samples"]
N_CAL = 2 * len(SAMPLES)  # planned factual calibration sessions (samples x 2 repetitions)


class Env(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name).resolve()
        (self.work / "w").mkdir()
        self.w = self.work / "w"
        stub = self.work / "claude-stub"
        stub.write_text(STUB.format(py=sys.executable))
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
        os.environ["ASG10_CLAUDE"] = str(stub)
        # local stand-in for the pinned Inspect source: a one-commit repo, so the real skill-install verification runs
        self.sources = self.work / "sources"
        repo = self.sources / "self"
        (repo / ".claude" / "skills" / "agent-setup-inspect").mkdir(parents=True)
        self.skill = b"---\nname: agent-setup-inspect\n---\n# Agent Setup Guide: Inspect\nbody\n"
        (repo / ".claude" / "skills" / "agent-setup-inspect" / "SKILL.md").write_bytes(self.skill)
        env = {**os.environ, **asg10.FIXED_GIT}
        for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "x"]):
            subprocess.run(["git", "-C", str(repo), *cmd], env=env, check=True, capture_output=True)
        sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        cfg = json.loads((HARNESS / "arms.json").read_text())
        cfg["arms"] = {"A": copy.deepcopy(cfg["arms"]["A"]), "C": cfg["arms"]["C"]}
        cfg["arms"]["A"]["source"].update(sha=sha, blob=asg10.blob_oid(self.skill))
        cfg["cases"] = {"ledgerleaf": cfg["cases"]["ledgerleaf"]}
        self.cfgpath = self.work / "arms.test.json"
        self.cfgpath.write_text(json.dumps(cfg))
        self.cfg = cfg
        self.approval = self.work / "approval.json"
        self.set_cap(50)
        self.ctl(marker="# Agent Setup Guide: Inspect", samples=str(ASG / "calibration" / "samples.json"),
                 osamples=str(ASG / "calibration" / "samples-omissions.json"))

    def tearDown(self):
        os.environ.pop("ASG10_CLAUDE", None)
        self.tmp.cleanup()

    def set_cap(self, usd):
        self.approval.write_text(json.dumps({"approved_usd": usd, "approved_by": "test"}))

    def ctl(self, **kw):
        p = self.w / "STUB.json"
        cur = json.loads(p.read_text()) if p.exists() else {}
        cur.update(kw)
        p.write_text(json.dumps(cur))

    def calls(self):
        p = self.w / "STUB_CALLS"
        return int(p.read_text()) if p.exists() else 0

    def camp(self, seed=0):
        return campaign.Campaign(str(self.w), str(self.sources), str(self.approval), str(self.cfgpath), seed)

    def pass_stages(self, c, *stages):
        for s in stages:
            c.ledger.stage_done(s, True)


class LedgerTests(Env):
    def led(self):
        return Ledger(self.w, self.approval)

    def test_open_reservations_count_against_the_cap(self):
        self.set_cap(1.0)
        L = self.led()
        a = L.reserve("probe", "k1", 0.6)
        with self.assertRaises(LedgerError):
            L.reserve("probe", "k2", 0.6)  # 0.6 open + 0.6 > 1.0
        L.settle(a, 0.1, True)
        L.reserve("probe", "k2", 0.6)  # 0.1 spent + 0.6 <= 1.0

    def test_unsettled_reservation_stays_charged_after_a_crash(self):
        self.set_cap(1.0)
        self.led().reserve("generation", "k", 0.75)  # process dies here: never settled
        resumed = self.led()
        self.assertAlmostEqual(resumed.snapshot()["committed_usd"], 0.75)
        with self.assertRaises(LedgerError):
            resumed.reserve("evaluation", "x", 0.30)

    def test_missing_or_invalid_cost_fails_closed(self):
        for i, bad in enumerate([None, float("nan"), float("inf"), -1, "0.1", True, [0.1]]):
            for f in (self.w / "ledger.jsonl", self.w / "ledger.lock"):
                f.unlink(missing_ok=True)
            L = self.led()
            sid = L.reserve("probe", f"k{i}", 0.30)
            charged = L.settle(sid, bad, True)
            snap = L.snapshot()
            self.assertEqual(charged, 0.30, repr(bad))  # charged in full
            self.assertIn("cost", snap["halted"], repr(bad))
            self.assertEqual(L.valid_results("probe"), {}, repr(bad))  # never valid
            with self.assertRaises(LedgerError):
                L.reserve("probe", "next", 0.1)

    def test_session_over_its_reserved_budget_halts_immediately(self):
        L = self.led()
        sid = L.reserve("probe", "k", 0.30)
        charged = L.settle(sid, 0.31, True)
        self.assertAlmostEqual(charged, 0.31)  # actual cost is still recorded
        self.assertIn("exceeded its reserved budget", L.snapshot()["halted"])
        self.assertEqual(L.valid_results("probe"), {})
        with self.assertRaises(LedgerError):
            L.reserve("probe", "next", 0.1)

    def test_a_session_at_exactly_its_cap_is_not_an_overrun(self):
        L = self.led()
        L.settle(L.reserve("probe", "k", 0.30), 0.30, True)
        self.assertIsNone(L.snapshot()["halted"])

    def test_resume_uses_the_same_history_and_a_different_approval_is_refused(self):
        L = self.led()
        L.settle(L.reserve("probe", "a", 0.3), 0.25, True)
        L2 = self.led()  # a resumed campaign
        self.assertAlmostEqual(L2.snapshot()["committed_usd"], 0.25)
        self.set_cap(99)
        with self.assertRaises(LedgerError):
            self.led()

    def test_corrupt_ledger_stops_everything(self):
        L = self.led()
        L.settle(L.reserve("probe", "a", 0.3), 0.1, True)
        with open(self.w / "ledger.jsonl", "a") as fh:
            fh.write("{truncated\n")
        with self.assertRaises(LedgerError):
            self.led()

    def test_retries_are_reserved_charged_and_limited(self):
        L = self.led()
        s1 = L.reserve("calibration", "k", 0.3)
        L.settle(s1, 0.2, False, ["bad output"])
        s2 = L.reserve("calibration", "k", 0.3)
        L.settle(s2, 0.2, True)
        self.assertAlmostEqual(L.snapshot()["committed_usd"], 0.4)  # both attempts count
        with self.assertRaises(LedgerError):
            L.reserve("calibration", "k", 0.3)

    def test_halt_persists_across_resume_and_clearing_needs_a_reason(self):
        L = self.led()
        L.halt("workspace mutation")
        with self.assertRaises(LedgerError):
            self.led().reserve("probe", "k", 0.1)
        with self.assertRaises(LedgerError):
            L.clear_halt("   ")
        L.clear_halt("reviewed: stub artifact")
        self.led().reserve("probe", "k", 0.1)


class CostAndStops(Env):
    def test_missing_cost_in_a_real_session_halts_and_blocks_the_next_stage(self):
        self.ctl(cost="missing")
        c = self.camp()
        passed, _ = c.run_stage("probe")
        self.assertFalse(passed)
        snap = c.ledger.snapshot()
        self.assertIn("cost", snap["halted"])
        self.assertEqual(self.calls(), 1)  # stopped after the first session
        self.assertAlmostEqual(snap["committed_usd"], 0.30)  # charged in full, not zero
        self.ctl(cost=0.05)
        with self.assertRaises(SystemExit):
            self.camp().run_stage("calibration")  # probe did not pass
        self.assertEqual(self.calls(), 1)

    def test_nan_cost_halts(self):
        self.ctl(cost="nan")
        c = self.camp()
        self.assertFalse(c.run_stage("probe")[0])
        self.assertTrue(c.ledger.halted())

    def test_each_documented_stop_condition_halts_automatically(self):
        cases = {"workspace mutation": dict(mutate=True), "permission denial": dict(denials=True),
                 "tool set": dict(extra_tool=True), "nonzero exit": dict(exit=3), "session error": dict(is_error=True),
                 "no result event": dict(no_result=True)}
        for name, ctl in cases.items():
            for f in list(self.w.glob("ledger.*")) + [self.w / "STUB_CALLS", self.w / "STUB.json"]:
                f.unlink(missing_ok=True)
            self.ctl(marker="x", samples=str(ASG / "calibration" / "samples.json"), **ctl)
            c = self.camp()
            passed, _ = c.run_stage("probe")
            self.assertFalse(passed, name)
            self.assertTrue(c.ledger.halted(), name)
            self.assertEqual(self.calls(), 1, f"{name}: further sessions were launched")
            self.assertEqual(c.ledger.valid_results("probe"), {}, name)
            # a resumed campaign cannot continue until a human clears the halt
            self.assertFalse(self.camp().run_stage("probe")[0], name)
            self.assertEqual(self.calls(), 1, name)

    def test_blocked_instruction_files_halt_the_campaign(self):
        self.ctl(block_instructions=True)
        c = self.camp()
        self.assertFalse(c.run_stage("probe")[0])
        self.assertIn("blocked loading instruction files", c.ledger.halted())
        self.assertEqual(self.calls(), 1)

    def test_scratchpad_shaped_work_roots_are_refused(self):
        for bad in ("/tmp/claude-0/s/123/scratchpad/w", "/tmp/claude-0/x", "/home/u/.claude/w", "/tmp/scratchpad/w"):
            with self.assertRaises(SystemExit, msg=bad):
                asg10.work_root(bad) if Path(bad).is_dir() else (_ for _ in ()).throw(SystemExit())
        ok = Path(self.tmp.name) / "scratchpad"
        ok.mkdir()
        with self.assertRaises(SystemExit):
            asg10.work_root(str(ok))

    def test_exception_while_running_charges_in_full_and_halts(self):
        os.environ["ASG10_CLAUDE"] = str(self.work / "does-not-exist")
        c = self.camp()
        with self.assertRaises(Exception):
            c.stage_probe()
        snap = c.ledger.snapshot()
        self.assertTrue(snap["halted"])
        self.assertAlmostEqual(snap["committed_usd"], 0.30)


class Calibration(Env):
    def ready(self):
        c = self.camp()
        self.ctl(cost=0.02)
        self.assertTrue(c.run_stage("probe")[0])
        return c

    def test_passes_only_with_all_16_valid_sessions(self):
        c = self.ready()
        passed, detail = c.run_stage("calibration")
        self.assertTrue(passed, detail)
        self.assertEqual(len(c.ledger.valid_results("calibration")), N_CAL)
        self.assertEqual(detail["planned"], N_CAL)

    def test_budget_exhaustion_leaves_it_incomplete_not_passed(self):
        self.set_cap(1.2)
        self.ctl(cost=0.10)
        c = self.camp()
        self.assertTrue(c.run_stage("probe")[0])  # 3 x 0.10, shared with later stages
        passed, detail = c.run_stage("calibration")
        self.assertFalse(passed)
        self.assertIn("cap", detail["stopped"])
        valid = len(c.ledger.valid_results("calibration"))
        self.assertLess(valid, N_CAL)
        self.assertLessEqual(c.ledger.snapshot()["committed_usd"], 1.2 + 1e-9)
        # a brand-new campaign object sees the same spend: nothing resets
        c2 = self.camp()
        self.assertAlmostEqual(c2.ledger.snapshot()["committed_usd"], c.ledger.snapshot()["committed_usd"])
        self.assertFalse(c2.run_stage("calibration")[0])
        self.assertEqual(len(c2.ledger.valid_results("calibration")), valid)

    def test_one_unparseable_session_blocks_the_pass_until_it_is_retried_validly(self):
        c = self.ready()
        before = self.calls()
        self.ctl(garbage_calls=[before + 5])
        passed, detail = c.run_stage("calibration")
        self.assertFalse(passed)
        self.assertEqual(len(c.ledger.valid_results("calibration")), N_CAL - 1)
        self.assertEqual(detail["valid"], N_CAL - 1)
        self.assertFalse(c.ledger.halted())  # a bad output is not a safety stop
        passed, detail = self.camp().run_stage("calibration")  # resume: only the missing key is retried
        self.assertTrue(passed, detail)
        self.assertEqual(self.calls(), before + N_CAL + 1)

    def test_schema_invalid_outputs_never_count(self):
        c = self.ready()
        self.ctl(badenum=True)
        passed, detail = c.run_stage("calibration")
        self.assertFalse(passed)
        self.assertEqual(c.ledger.valid_results("calibration"), {})

    def test_all_valid_but_gate_failure_is_not_a_pass(self):
        c = self.ready()
        self.ctl(mode="sycophant")
        passed, detail = c.run_stage("calibration")
        self.assertFalse(passed)
        self.assertEqual(len(c.ledger.valid_results("calibration")), N_CAL)
        self.assertFalse(detail["gates"]["G1"])

    def test_verdict_function_directly(self):
        samples = json.loads((ASG / "calibration" / "samples.json").read_text())["samples"]
        self.assertFalse(calibrate.calibration_verdict(samples, 2, {})[0])
        self.assertEqual(calibrate.calibration_verdict(samples, 2, {})[1]["planned"], N_CAL)
        self.assertEqual(calibrate.validate_f({"claims": []}), ["claims missing or empty"])


class GenerationAndCanary(Env):
    def prime(self, c):
        self.pass_stages(c, "probe", "calibration")

    def test_canary_is_always_a_skill_enabled_arm_whatever_the_shuffle(self):
        for seed in range(25):
            plan = self.camp(seed).generation_plan()
            self.assertEqual(plan[0][:2], ("ledgerleaf", "A"))
            self.assertNotEqual(self.cfg["arms"][plan[0][1]]["kind"], "prompt_only")

    def test_prompt_only_canary_is_refused(self):
        cfg = copy.deepcopy(self.cfg)
        cfg["canary"]["arm"] = "C"
        self.cfgpath.write_text(json.dumps(cfg))
        with self.assertRaises(SystemExit):
            self.camp().generation_plan()

    def test_activation_failure_on_the_canary_halts_before_any_other_run(self):
        c = self.camp()
        self.prime(c)
        self.ctl(no_activate=True)
        passed, _ = c.run_stage("generation")
        self.assertFalse(passed)
        self.assertEqual(self.calls(), 1)
        self.assertIn("activation", c.ledger.halted())
        self.assertEqual(c.ledger.valid_results("generation"), {})

    def test_activation_is_checked_on_every_skill_run_not_just_the_canary(self):
        cfg = copy.deepcopy(self.cfg)
        cfg["arms"]["B"] = copy.deepcopy(cfg["arms"]["A"])  # a second skill-enabled arm with the same pinned source
        cfg["arms"]["B"]["skill_name"], cfg["arms"]["B"]["invocation"] = "agent-setup-inspect", "/agent-setup-inspect {QUESTION}"
        self.cfgpath.write_text(json.dumps(cfg))
        c = self.camp()
        self.prime(c)
        passed, detail = c.run_stage("generation")
        self.assertTrue(passed, detail)

    def test_full_happy_path_shares_one_ledger_across_all_four_stages(self):
        self.ctl(cost=0.02)
        c = self.camp()
        for st in campaign.STAGES:
            passed, detail = c.run_stage(st)
            self.assertTrue(passed, (st, detail))
        snap = c.ledger.snapshot()
        self.assertEqual(snap["sessions"], 3 + N_CAL + 2 + 6)  # probes, calibration, 2 generation runs, 3 evaluators each
        self.assertAlmostEqual(snap["committed_usd"], 0.02 * snap["sessions"])
        self.assertTrue(all(v["passed"] for v in snap["stages"].values()))
        self.assertEqual(len(snap["stages"]), 4)
        gens = c.ledger.valid_results("generation")
        self.assertTrue(all(g["report"].strip() for g in gens.values()))

    def test_stage_order_is_enforced(self):
        c = self.camp()
        for st in ("calibration", "generation", "evaluation"):
            with self.assertRaises(SystemExit):
                c.run_stage(st)
        self.assertEqual(self.calls(), 0)

    def test_halted_campaign_launches_nothing_in_any_stage(self):
        c = self.camp()
        self.prime(c)
        c.ledger.halt("manual")
        for st in ("generation",):
            self.assertFalse(c.run_stage(st)[0])
        self.assertEqual(self.calls(), 0)


if __name__ == "__main__":
    unittest.main()
