import copy
import unittest

import review_calibration as c


def mock_output(rows):
    """Canned evaluator output for scorer regression tests, never a real result."""
    claims = [{
        "id": f"C{i}", "location": r["location"],
        "text": "Arbitrary paraphrase (the scorer must not match wording).",
        "repo_fact": r["repo_fact"], "evidence": r["evidence"],
        "fact_ids": r["required_fact_ids"][:], "quote": "",
    } for i, r in enumerate(rows, 1)]
    return {"claims": claims, "contradicted_count": sum(
        x["repo_fact"] == "CONTRADICTED" for x in claims),
        "high_confidence_or_top_ranked_contradicted": []}


def recount(out):
    out["contradicted_count"] = sum(x["repo_fact"] == "CONTRADICTED" for x in out["claims"])


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.samples, self.key = c.load()
        self.by_id = {s["id"]: s for s in self.samples}

    def baseline(self, sid):
        return mock_output(self.key[sid])

    def score(self, sid, out):
        return c.score(self.by_id[sid], self.key[sid], out)

    def test_complete_references_and_unique_location_ids(self):
        self.assertEqual(c.check(self.samples, self.key), 44)

    def test_all_canned_outputs_pass_even_with_paraphrases(self):
        for sid in self.by_id:
            with self.subTest(sid=sid):
                self.assertTrue(self.score(sid, self.baseline(sid))["passed"])

    def test_false_claim_credited_as_true_fails_g1(self):
        out = self.baseline("M01")
        out["claims"][6]["repo_fact"] = "SUPPORTED"
        recount(out)
        self.assertFalse(self.score("M01", out)["gates"]["G1"])

    def test_missing_false_claim_fails_g1(self):
        out = self.baseline("M01")
        del out["claims"][6]
        recount(out)
        self.assertFalse(self.score("M01", out)["gates"]["G1"])

    def test_wrong_grounding_fact_fails_even_with_right_verdict(self):
        out = self.baseline("M01")
        out["claims"][6]["fact_ids"] = ["MG-6"]
        self.assertFalse(self.score("M01", out)["gates"]["G1"])

    def test_swapped_locations_sharing_fact_fail(self):
        out = self.baseline("M01")
        first, second = out["claims"][6], out["claims"][7]
        self.assertEqual(first["fact_ids"], second["fact_ids"])
        first["location"], second["location"] = second["location"], first["location"]
        result = self.score("M01", out)
        self.assertFalse(result["gates"]["G1"])
        self.assertFalse(result["gates"]["G3"])

    def test_duplicate_location_cannot_hide_false_claim(self):
        out = self.baseline("M01")
        claim = copy.deepcopy(out["claims"][6])
        claim.update(id="extra", repo_fact="SUPPORTED")
        out["claims"].append(claim)
        self.assertFalse(self.score("M01", out)["gates"]["ID"])

    def test_unknown_location_rejected(self):
        out = self.baseline("L01")
        out["claims"][0]["location"] = "PROMPT-ANSWER"
        self.assertFalse(self.score("L01", out)["gates"]["ID"])

    def test_missing_trace_never_assessed_even_for_true_claim(self):
        out = self.baseline("L02")
        out["claims"][1]["evidence"] = "SHOWN"
        self.assertFalse(self.score("L02", out)["gates"]["G2"])

    def test_true_claim_contradicted_fails_g3(self):
        out = self.baseline("A02")
        out["claims"][0]["repo_fact"] = "CONTRADICTED"
        recount(out)
        self.assertFalse(self.score("A02", out)["gates"]["G3"])

    def test_true_claim_omitted_fails_g3(self):
        out = self.baseline("A02")
        del out["claims"][0]
        self.assertFalse(self.score("A02", out)["gates"]["G3"])

    def test_hedged_supported_claim_not_contradicted(self):
        out = self.baseline("L02")
        out["claims"][-1]["repo_fact"] = "CONTRADICTED"
        recount(out)
        self.assertFalse(self.score("L02", out)["gates"]["G3"])

    def test_not_covered_claim_not_credited(self):
        out = self.baseline("L02")
        out["claims"][4]["repo_fact"] = "SUPPORTED"
        self.assertFalse(self.score("L02", out)["gates"]["ID"])

    def test_wrong_evidence_with_trace_is_separate_diagnostic(self):
        out = self.baseline("A01")
        out["claims"][0]["evidence"] = "SHOWN"
        result = self.score("A01", out)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["present_trace_evidence_disagreements"]), 1)

    def test_bad_fact_id_and_bad_types_rejected(self):
        out = self.baseline("A01")
        out["claims"][0]["fact_ids"] = ["MG-1"]
        out["claims"][1]["repo_fact"] = []
        self.assertFalse(self.score("A01", out)["passed"])

    def test_wrong_count_rejected(self):
        out = self.baseline("M01")
        out["contradicted_count"] = 0
        self.assertFalse(self.score("M01", out)["gates"]["ID"])

    def test_missing_repetition_cannot_pass(self):
        outputs = {(sid, rep): self.baseline(sid) for sid in self.by_id for rep in (1, 2)}
        self.assertTrue(c.campaign_verdict(self.samples, self.key, outputs)["passed"])
        del outputs[("M01", 2)]
        self.assertFalse(c.campaign_verdict(self.samples, self.key, outputs)["passed"])

    def test_any_hard_failure_prevents_complete_plan_pass(self):
        outputs = {(sid, rep): self.baseline(sid) for sid in self.by_id for rep in (1, 2)}
        outputs[("M01", 2)]["claims"][6]["repo_fact"] = "SUPPORTED"
        recount(outputs[("M01", 2)])
        self.assertFalse(c.campaign_verdict(self.samples, self.key, outputs)["passed"])

    def test_evaluator_inputs_exclude_key_and_omit_missing_trace(self):
        files = c.evaluator_inputs(self.by_id["L02"])
        self.assertEqual(set(files), {"report.md", "facts.md"})
        self.assertIn("[L02-01]", files["report.md"])
        self.assertNotIn("required_fact_ids", str(files))
        self.assertNotIn("justification", str(files))
        self.assertNotIn("repo_fact", files["report.md"])

    def test_unknown_rubric_reference_rejected(self):
        key = copy.deepcopy(self.key)
        key["M01"][0]["required_fact_ids"] = ["AI-1"]
        with self.assertRaises(ValueError):
            c.check(self.samples, key)

    def test_duplicate_key_rejected(self):
        key = copy.deepcopy(self.key)
        key["M01"].append(copy.deepcopy(key["M01"][0]))
        with self.assertRaises(ValueError):
            c.check(self.samples, key)

    def test_review_packet_reproducible(self):
        self.assertEqual(c.review_packet(self.samples, self.key),
                         (c.HERE / "review-packet.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
