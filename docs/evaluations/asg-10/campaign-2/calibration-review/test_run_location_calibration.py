"""Offline tests for the amendment-9 runner. No model, no subprocess, no network: sessions are faked."""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path

import run_location_calibration as run  # first: it puts the frozen harness on sys.path
import calibrate
import review_calibration as rc
from ledger import Ledger
from test_review_calibration import mock_output


class FakeCampaign:
    """Stands in for campaign.Campaign.aux_session: records launches, settles through a REAL ledger."""
    def __init__(self, work, outputs, cost=0.03):
        approval = Path(work) / "approval.json"
        approval.write_text(json.dumps({"approved_usd": 2.0}))
        self.ledger = Ledger(work, approval)
        self.outputs, self.cost, self.launched = outputs, cost, []

    def aux_session(self, stage, key, files, prompt, tools, parse, validator):
        sid = self.ledger.reserve(stage, key, 0.3)
        self.launched.append((key, files, prompt, tools))
        out = self.outputs(key)
        problems = validator(out)
        self.ledger.settle(sid, self.cost, not problems, problems, data=out if not problems else None)
        return not problems, out, problems


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.samples, self.key = rc.load()
        self.tmp = tempfile.TemporaryDirectory()
        self.work = self.tmp.name
        self.addCleanup(self.tmp.cleanup)

    def perfect(self, k):
        return mock_output(self.key[run.parse_key(k)[0]])

    def test_plan_is_44_claims_in_12_sessions(self):
        self.assertEqual(len(run.planned_keys(self.samples)), 12)
        self.assertEqual(sum(len(s["lines"]) for s in self.samples), 44)

    def test_prompt_is_frozen_prompt_plus_reviewed_rules_only(self):
        p = run.build_prompt()
        self.assertTrue(p.startswith(run.FACTUAL_PROMPT.read_text().rstrip()))
        self.assertIn("`location` field", p)
        self.assertNotIn("not enabled", p)          # the status line is not shown to the evaluator
        self.assertNotIn("expected", p.lower().split("# location addendum")[1].replace("expected labels", ""))
        for rule in ("MUST NOT", "STOP IF", "Every report location occurs exactly once"):
            self.assertIn(rule, p)

    def test_session_files_hold_no_key_and_use_the_frozen_fact_sheet(self):
        for s in self.samples:
            files = run.session_files(s)
            blob = "\n".join(files.values())
            self.assertEqual(set(files), {"report.md", "facts.md"} | ({"evidence.md"} if s["evidence"] else set()))
            self.assertEqual(files["facts.md"], calibrate.facts_markdown(s["case"]))
            for row in self.key[s["id"]]:
                self.assertNotIn(row["justification"], blob)
            self.assertNotRegex(blob, r"CONTRADICTED|required_fact_ids|expected")
            for line in s["lines"]:
                self.assertIn(f"[{line['location']}] {line['text']}", files["report.md"])

    def test_frozen_sheet_contains_every_reviewed_fact_with_the_same_text(self):
        """The reviewed packet quoted catalog(); live evaluators see facts_markdown(). Every reviewed fact must be present
        in the evaluator sheet with identical wording."""
        for case in ("ledgerleaf", "marigold", "aisdk"):
            sheet = calibrate.facts_markdown(case)
            for fid, text in rc.catalog(case).items():
                self.assertRegex(sheet, r"\*\*" + re.escape(fid) + r"\*\*")
                self.assertIn(text, sheet, f"{case} {fid}")

    def test_perfect_canned_run_passes_the_whole_plan(self):
        camp = FakeCampaign(self.work, self.perfect)
        self.assertIsNone(run.run_sessions(camp, self.samples, "p"))
        self.assertEqual(len(camp.launched), 12)
        for _k, _f, _p, tools in camp.launched:
            self.assertEqual(tools, ["Read"])
        v = run.verdict(self.samples, self.key, camp.ledger.valid_results(run.STAGE))
        self.assertTrue(v["passed"], v)
        self.assertEqual(v["planned"], 12)

    def test_resume_launches_only_missing_sessions(self):
        camp = FakeCampaign(self.work, self.perfect)
        run.run_sessions(camp, self.samples, "p")
        camp.launched.clear()
        run.run_sessions(camp, self.samples, "p")
        self.assertEqual(camp.launched, [])

    def test_missing_location_field_is_schema_invalid_and_retried_once_then_stops(self):
        def bad(k):
            out = self.perfect(k)
            if k == "M01#1":
                for c in out["claims"]:
                    c.pop("location")
            return out
        camp = FakeCampaign(self.work, bad)
        note = run.run_sessions(camp, self.samples, "p")
        self.assertIn("already attempted", note["stopped"])
        v = run.verdict(self.samples, self.key, camp.ledger.valid_results(run.STAGE))
        self.assertFalse(v["passed"])
        self.assertIn(("M01", 1), v["missing"])

    def test_a_single_hard_failure_fails_the_plan(self):
        def wrong(k):
            out = self.perfect(k)
            if k == "A02#2":
                for c in out["claims"]:
                    if c["location"] == "A02-04":      # planted false claim credited as supported
                        c["repo_fact"] = "SUPPORTED"
                out["contradicted_count"] = sum(c["repo_fact"] == "CONTRADICTED" for c in out["claims"])
            return out
        camp = FakeCampaign(self.work, wrong)
        run.run_sessions(camp, self.samples, "p")
        v = run.verdict(self.samples, self.key, camp.ledger.valid_results(run.STAGE))
        self.assertFalse(v["passed"])
        self.assertEqual([k for k, x in v["verdicts"].items() if not x["passed"]], ["A02#2"])
        self.assertFalse(v["verdicts"]["A02#2"]["gates"]["G1"])

    def test_cap_stops_the_run_before_overspending(self):
        camp = FakeCampaign(self.work, self.perfect, cost=0.3)   # 12 x $0.30 would be $3.60 > $2.00
        note = run.run_sessions(camp, self.samples, "p")
        self.assertIn("cap", note["stopped"])
        self.assertLessEqual(len(camp.launched), 6)
        snap = camp.ledger.snapshot()
        self.assertLessEqual(snap["committed_usd"], 2.0 + 1e-9)

    def test_export_reproduces_the_verdict_and_never_includes_the_key(self):
        camp = FakeCampaign(self.work, self.perfect)
        run.run_sessions(camp, self.samples, "p")
        out = Path(self.work) / "export"
        v, total = run.export(self.work, self.samples, self.key, out)
        self.assertTrue(v["passed"])
        self.assertAlmostEqual(total, 0.36, places=6)
        blob = "".join(p.read_text() for p in out.iterdir())
        for rows in self.key.values():
            for row in rows:
                self.assertNotIn(row["justification"], blob)
        self.assertTrue(json.loads((out / "verdict.json").read_text())["passed"])

    def test_old_hard_gates_are_still_present_in_the_scorer(self):
        out = mock_output(self.key["M02"])
        res = rc.score(next(s for s in self.samples if s["id"] == "M02"), self.key["M02"], out)
        self.assertEqual(set(res["gates"]), {"ID", "G1", "G2", "G3"})
        bad = copy.deepcopy(out)
        for c in bad["claims"]:
            c["evidence"] = "SHOWN"                    # evidence assessed with no trace -> G2
        self.assertFalse(rc.score(next(s for s in self.samples if s["id"] == "M02"), self.key["M02"], bad)["gates"]["G2"])

    def test_frozen_files_are_untouched(self):
        import freeze
        ok, problems, _ = freeze.verify(run.ASG / "campaign-2" / "freeze.json")
        self.assertTrue(ok, problems)


if __name__ == "__main__":
    unittest.main()
