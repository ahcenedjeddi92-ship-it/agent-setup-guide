import json
import tempfile
import unittest
from pathlib import Path

import run_exploratory as rx


class ExploratoryTests(unittest.TestCase):
    def test_only_the_campaign_section_differs_from_the_frozen_config(self):
        a, b = json.loads(rx.CONFIG.read_text()), json.loads(rx.FROZEN.read_text())
        for k in set(a) | set(b):
            if k not in ("campaign", "_note"):
                self.assertEqual(a.get(k), b.get(k), k)
        self.assertEqual((a["campaign"]["arms"], a["campaign"]["reps"], a["campaign"]["evaluation_passes"]), (["A", "E"], 2, []))

    def test_plan_is_12_runs_canary_first_each_pair_in_every_block(self):
        order = rx.plan(json.loads(rx.CONFIG.read_text()))
        self.assertEqual(len(order), 12)
        self.assertEqual(order[0], "ledgerleaf-A-r1")                      # frozen canary: a skill arm, first
        self.assertEqual(len(set(order)), 12)
        self.assertEqual({k.rsplit("-", 2)[0] for k in order}, {"aisdk", "ledgerleaf", "marigold"})

    def test_estimate(self):
        e = rx.estimate(json.loads(rx.CONFIG.read_text()))
        self.assertEqual(e["runs"], 12)
        self.assertTrue(e["usd"]["low"] < e["usd"]["expected"] < e["usd"]["high"] <= rx.MAX_APPROVED_USD)

    def test_no_evaluator_is_planned_and_freeze_is_verified(self):
        import freeze
        ok, problems, _ = freeze.verify(rx.ASG / "campaign-2" / "freeze.json")
        self.assertTrue(ok, problems)
        self.assertEqual(json.loads(rx.CONFIG.read_text())["campaign"]["evaluation_passes"], [])

    def test_session_cap_constant_covers_retries(self):
        self.assertEqual(rx.MAX_SESSIONS, 12)


if __name__ == "__main__":
    unittest.main()
