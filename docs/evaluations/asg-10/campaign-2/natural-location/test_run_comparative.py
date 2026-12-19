import json
import tempfile
import unittest
from pathlib import Path

import run_comparative as rcmp  # first: puts the frozen harness on sys.path
import natural_location as nl
from ledger import Ledger


def approval(tmp, **kw):
    p = Path(tmp) / "approval.json"
    p.write_text(json.dumps({"approved_usd": 24.0, **kw}))
    return p


class ComparativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_refuses_without_fresh_scoped_approval(self):
        for kw in ({}, {"scope": "comparative"}, {"amendment_10_accepted": True}, {"scope": "calibration", "amendment_10_accepted": True}):
            with self.assertRaises(SystemExit):
                rcmp.require_scoped_approval(approval(self.tmp.name, **kw))
        self.assertEqual(rcmp.require_scoped_approval(approval(self.tmp.name, scope="ASG-10 comparative runs", amendment_10_accepted=True)), 24.0)

    def test_plan_counts_and_estimate_match_the_frozen_design(self):
        e = rcmp.estimate(json.loads(rcmp.FROZEN_CONFIG.read_text()))
        self.assertEqual((e["runs"], e["evaluation_sessions"]), (60, 240))
        u = e["usd"]
        self.assertTrue(u["low"]["total"] < u["expected"]["total"] < u["high"]["total"])

    def test_prompt_is_frozen_prompt_plus_natural_addendum(self):
        p = rcmp.natural_prompt()
        self.assertTrue(p.startswith(rcmp.ASG.joinpath("reviewer/evaluator-factual.md").read_text().rstrip()))
        for s in ("no_claim_locations", "[P012]", "STOP IF"):
            self.assertIn(s, p)
        self.assertNotIn("not enabled", p)

    def test_validator_requires_frozen_schema_and_full_accounting(self):
        report = "- a claim\n- advice\n"
        v = rcmp.make_validator(report)
        good = {"claims": [{"id": "C1", "text": "t", "repo_fact": "SUPPORTED", "fact_ids": ["X"], "evidence": "SHOWN", "location": "P001"}],
                "contradicted_count": 0, "no_claim_locations": ["P002"]}
        self.assertEqual(v(good), [])
        bad = dict(good, no_claim_locations=[])
        self.assertTrue(v(bad))
        bad2 = json.loads(json.dumps(good)); bad2["claims"][0]["repo_fact"] = "MAYBE"
        self.assertTrue(v(bad2))

    def test_evaluation_refuses_a_partial_generation_set(self):
        work = tempfile.mkdtemp(dir=self.tmp.name)
        camp = rcmp.NaturalLocationCampaign.__new__(rcmp.NaturalLocationCampaign)
        camp.work, camp.seed = Path(work), 20261219
        camp.cfg = json.loads(rcmp.FROZEN_CONFIG.read_text())
        camp.camp = camp.cfg["campaign"]
        camp.ledger = Ledger(work, approval(self.tmp.name, scope="comparative", amendment_10_accepted=True))
        key = camp.gen_key(*camp.generation_plan()[0])
        sid = camp.ledger.reserve("generation", key, 0.75)
        camp.ledger.settle(sid, 0.1, True, data={"report": "- x\n", "run": "r", "arm": "A", "case": "ledgerleaf", "rep": 1})
        launched = []
        camp.aux_session = lambda *a, **k: launched.append(a)
        passed, detail = camp.stage_evaluation()
        self.assertFalse(passed)
        self.assertEqual((launched, detail["valid_generation"], len(detail["missing_generation"])), ([], 1, 59))

    def test_only_pass_f_receives_markers(self):
        work = tempfile.mkdtemp(dir=self.tmp.name)
        camp = rcmp.NaturalLocationCampaign.__new__(rcmp.NaturalLocationCampaign)
        camp.work = Path(work)
        camp.cfg = json.loads(rcmp.FROZEN_CONFIG.read_text())
        camp.camp = dict(camp.cfg["campaign"], cases=["ledgerleaf"], arms=["A"], reps=1)
        camp.seed = 20261219
        camp.ledger = Ledger(work, approval(self.tmp.name, scope="comparative", amendment_10_accepted=True))
        report = "# T\n- one\n- two\n"
        sid = camp.ledger.reserve("generation", "ledgerleaf-A-r1", 0.75)
        camp.ledger.settle(sid, 0.1, True, data={"report": report, "run": "r1", "arm": "A", "case": "ledgerleaf", "rep": 1})
        seen = {}
        camp.aux_session = lambda stage, key, files, prompt, tools, parse, validator: seen.setdefault(key, (files, prompt))
        camp.stage_evaluation()
        self.assertEqual(sorted(seen), [f"ledgerleaf-A-r1-{k}" for k in ("F1", "F2", "O", "U")])
        self.assertIn("[P001] - one", seen["ledgerleaf-A-r1-F1"][0]["report.md"])
        self.assertEqual(seen["ledgerleaf-A-r1-U"][0]["report.md"], report)
        self.assertEqual(seen["ledgerleaf-A-r1-O"][0]["report.md"], report)
        self.assertNotIn("[P001]", seen["ledgerleaf-A-r1-U"][0]["report.md"])
        self.assertIn("no_claim_locations", seen["ledgerleaf-A-r1-F2"][1])
        self.assertNotIn("no_claim_locations", seen["ledgerleaf-A-r1-U"][1])


class Gate0Tests(unittest.TestCase):
    def perfect(self, run, labels):
        ps = nl.segment((rcmp.RES / "reports" / f"{run}.md").read_text())[0]
        want = {k.split("/")[1] for k, n in labels.items() if k.startswith(run + "/") and n > 0}
        claims = [{"id": f"C{i}", "text": p["text"][:120], "repo_fact": "NOT_COVERED", "fact_ids": [], "evidence": "UNASSESSABLE", "location": p["id"]}
                  for i, p in enumerate(ps, 1) if p["id"] in want]
        return {"claims": claims, "contradicted_count": 0, "no_claim_locations": [p["id"] for p in ps if p["id"] not in want]}

    def test_gate0_passes_a_faithful_output_and_fails_a_lazy_one(self):
        labels = json.loads((rcmp.HERE / "extraction-labels.json").read_text())["labels"]
        outs = {(r, f): self.perfect(r, labels) for r in rcmp.GATE0_RUNS for f in ("F1", "F2")}
        self.assertTrue(rcmp.gate0_score(outs, labels)["passed"])
        lazy = {k: dict(v, claims=[], no_claim_locations=[p["id"] for p in nl.segment((rcmp.RES / "reports" / f"{k[0]}.md").read_text())[0]]) for k, v in outs.items()}
        self.assertFalse(rcmp.gate0_score(lazy, labels)["passed"])
        incomplete = dict(outs); incomplete[("aisdk-A", "F1")] = dict(outs[("aisdk-A", "F1")], no_claim_locations=[])
        self.assertFalse(rcmp.gate0_score(incomplete, labels)["criteria"]["G0-1 all 16 sessions valid, every passage accounted for"])


class Round2Tests(unittest.TestCase):
    def test_round2_needs_both_sets_to_pass_and_v2_prompt_differs(self):
        orig = json.loads((rcmp.HERE / "extraction-labels.json").read_text())["labels"]
        held = json.loads((rcmp.HERE / "extraction-labels-heldout.json").read_text())["labels"]
        self.assertEqual(len(held), 56)
        self.assertFalse(set(held) & set(orig))                      # disjoint from the 64 seen passages
        g = Gate0Tests()
        both = {**orig, **held}
        outs = {(r, f): g.perfect(r, both) for r in rcmp.GATE0_RUNS for f in ("F1", "F2")}
        self.assertTrue(rcmp.gate0_round2(outs, held, orig)["passed"])
        p1, p2 = rcmp.natural_prompt("v1"), rcmp.natural_prompt("v2")
        self.assertNotEqual(p1, p2)
        self.assertIn("still yields a claim for the factual part", p2)
        self.assertNotIn("may not be on PATH", p2)                    # the wording does not echo the missed passages
        self.assertNotIn("already in X", p2)


if __name__ == "__main__":
    unittest.main()
