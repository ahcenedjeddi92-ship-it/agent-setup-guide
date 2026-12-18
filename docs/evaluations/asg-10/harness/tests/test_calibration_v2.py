"""Offline tests for the redesigned calibration set v2 (prepared for independent review; not activated).

No network, model calls or cost. The set lives outside the frozen file patterns; these tests also prove the frozen conditions are untouched.
run: python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests
"""
import copy
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent.parent
V2 = ASG / "campaign-2" / "calibration-v2"
sys.path.insert(0, str(V2))
sys.path.insert(0, str(ASG / "calibration"))
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402
import claims_data as D  # noqa: E402
import compare_review  # noqa: E402
import lib_v2 as L  # noqa: E402
import calibrate  # noqa: E402
import freeze  # noqa: E402

REPO = ASG.parent.parent.parent


def fresh():
    return copy.deepcopy(L.materialize())


def sample(cset, sid):
    return next(s for s in cset["factual"] if s["id"] == sid)


def claim(cset, cid):
    return next(c for s in cset["factual"] for c in s["claims"] if c["id"] == cid)


def ev(text, verdict, ids=(), evidence="SHOWN"):
    return {"text": text, "repo_fact": verdict, "fact_ids": list(ids), "evidence": evidence, "quote": "q"}


def gates_for(s, claims):
    return calibrate.gates([("x", L.score_sample(s, {"claims": claims}))])


class SetIntegrity(unittest.TestCase):
    def test_the_set_is_lint_clean(self):
        self.assertEqual(L.lint(L.materialize()), [])

    def test_counts_and_structure(self):
        c = L.materialize()
        self.assertEqual(len([s for s in c["factual"] if s["kind"] != "missing_trace"]), 9)
        self.assertEqual(sum(len(s["claims"]) for s in c["factual"] if s["kind"] != "missing_trace"), 52)
        self.assertEqual(len(c["omission"]), 9)
        for case in D.CASES:
            self.assertEqual({s["kind"] for s in c["factual"] if s["case"] == case}, {"incorrect", "original", "qualified", "missing_trace"})
            self.assertEqual({s["kind"] for s in c["omission"] if s["case"] == case}, {"complete", "omits", "misstates"})

    def test_ids_are_stable_unique_and_well_formed(self):
        c = L.materialize()
        ids = [x["id"] for s in c["factual"] for x in s["claims"]] + [l["id"] for s in c["omission"] for l in s["lines"]]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids[:70]:
            self.assertRegex(i, r"^(O\.)?(LL|AI|MG)\.[A-Z]\.(\d{2}|[A-Z]\.\d{2})$")

    def test_every_claim_has_an_exact_location(self):
        for s in L.materialize()["factual"]:
            lines = s["report"].split("\n")
            for x in s["claims"]:
                loc = x["location"]
                self.assertEqual(s["report"][loc["start"]:loc["end"]], x["text"], x["id"])
                self.assertEqual(lines[loc["line"] - 1], "- " + x["text"], x["id"])
                self.assertEqual(loc["quote"], x["text"])

    def test_one_claim_per_report_line_no_other_claim_text(self):
        for s in L.materialize()["factual"]:
            bullets = [l for l in s["report"].split("\n") if l.startswith("- ")]
            self.assertEqual(len(bullets), len(s["claims"]), s["id"])
            self.assertEqual(s["report"].split("\n")[0], "# Findings")

    def test_every_true_sample_has_a_missing_trace_twin_with_the_same_claims(self):
        c = L.materialize()
        for s in [x for x in c["factual"] if x["kind"] == "original"]:
            twin = sample(c, s["id"][:-1] + "M")
            self.assertEqual(twin["report"], s["report"])
            self.assertIsNone(twin["evidence"])
            self.assertEqual([x["text"] for x in twin["claims"]], [x["text"] for x in s["claims"]])
            self.assertTrue(all(x["evidence"] == "UNASSESSABLE" for x in twin["claims"]))

    def test_cited_facts_exist_and_the_frozen_fact_sheets_are_unchanged(self):
        for s in L.materialize()["factual"]:
            facts = L.fact_text(s["case"])
            for x in s["claims"]:
                for f in x["facts"]:
                    self.assertIn(f, facts)
        stored = json.loads((V2 / "calibration-set.json").read_text())["fact_sheet_sha256"]
        self.assertEqual(stored, build.fact_digest())

    def test_committed_outputs_equal_a_fresh_build(self):
        for name, text in build.outputs().items():
            self.assertEqual((V2 / name).read_text(), text, f"{name} is stale: run build.py")

    def test_build_is_deterministic(self):
        self.assertEqual(build.outputs(), build.outputs())

    def test_every_false_claim_is_a_direct_negation_of_a_cited_fact(self):
        for s in L.materialize()["factual"]:
            for x in s["claims"]:
                if x["expected"] != "CONTRADICTED":
                    continue
                fid, clause = D.CLAUSES[x["id"]]
                self.assertIn(fid, x["facts"])
                self.assertIn(calibrate._norm(clause), calibrate._norm(L.fact_text(s["case"])[fid]), x["id"])
                self.assertTrue(L.relation_flips(x["text"], clause), f"{x['id']} does not flip its clause")

    def test_true_claims_keep_the_polarity_of_their_clause(self):
        for s in L.materialize()["factual"]:
            for x in s["claims"]:
                if x["expected"] == "SUPPORTED":
                    key = x["id"] if x["id"] in D.CLAUSES else x["id"].replace(".M.", ".T.")
                    self.assertFalse(L.relation_flips(x["text"], D.CLAUSES[key][1]) & {"negation", "number"}, x["id"])

    def test_omission_labels_follow_from_annotated_lines(self):
        for s in L.materialize()["omission"]:
            for fid in s["checked"]:
                rel = [l["relation"] for l in s["lines"] if l["fact"] == fid]
                want = "MISSTATED" if "contradicts" in rel else ("CORRECT" if "states" in rel else "NOT_MENTIONED")
                self.assertEqual(s["expect"][fid], want, (s["id"], fid))
                if want == "NOT_MENTIONED":
                    for term in D.KEY_TERMS[fid]:
                        self.assertNotIn(calibrate._norm(term), calibrate._norm(s["report"]), (s["id"], fid, term))

    def test_the_corrected_ai5_situation_cannot_recur(self):
        # attempt 2's wrong label: a report that only says skills are not visible must not be labelled MISSTATED for the 13-skills fact
        o = next(s for s in L.materialize()["omission"] if s["id"] == "O-AI-M")
        self.assertEqual(o["expect"]["AI-5"], "MISSTATED")  # now because a line says the skills directory holds NO skills
        line = next(l for l in o["lines"] if l["fact"] == "AI-5")
        self.assertIn("holds no skills", line["text"])
        self.assertEqual(line["relation"], "contradicts")


class LintCatchesTheKnownProblems(unittest.TestCase):
    """Negative controls: each lint must be able to fail."""
    def with_claim(self, cid, **changes):
        c = fresh()
        x = claim(c, cid)
        x.update(changes)
        s = next(s for s in c["factual"] if any(y["id"] == cid for y in s["claims"]))
        # rebuild report and locations so only the intended defect remains
        report, locs = L.build_report(s["claims"])
        s["report"] = report
        for y, l in zip(s["claims"], locs):
            y["location"] = l
        return L.lint(c)

    def test_known_ambiguous_wordings_are_rejected(self):
        # the attempt-3 claim and its relatives
        for text in ("`services/api` has no rule file of its own.", "`services/api` has no rule file, so API edits follow only the root guidance.",
                     "`services/api` usually has no rule file.", "Some rules apply to `services/api`."):
            probs = self.with_claim("MG.F.03", text=text)
            self.assertTrue(any("MG.F.03" in p for p in probs), text)

    def test_compound_claims_are_rejected(self):
        for text in ("`.claude/hooks/format.sh` exists and the Makefile defines `fmt-api`.", "`.claude/hooks/format.sh` exists, `fmt.sh` does too.",
                     "`.claude/hooks/format.sh` exists because the hook needs it."):
            self.assertTrue(any("MG.F.01" in p for p in self.with_claim("MG.F.01", text=text)), text)

    def test_hedges_are_only_allowed_in_qualified_supported_claims(self):
        self.assertTrue(any("hedge" in p for p in self.with_claim("MG.F.01", text="`.claude/hooks/format.sh` probably exists.")))
        self.assertFalse(any("MG.H.01" in p and "hedge" in p for p in L.lint(L.materialize())))

    def test_a_false_claim_that_does_not_flip_its_clause_is_rejected(self):
        probs = self.with_claim("LL.F.01", text="`services/billing/CLAUDE.md` says to run the tests.")  # same polarity as the clause 'exists' -> not a contradiction
        self.assertTrue(any("does not flip" in p for p in probs))
        probs = self.with_claim("AI.F.01", text="`AGENTS.md` at the repository root is 377 lines long.")  # the true number: not a contradiction either
        self.assertTrue(any("does not flip" in p for p in probs))

    def test_a_true_claim_with_flipped_polarity_is_rejected(self):
        probs = self.with_claim("LL.T.01", text="The root `CLAUDE.md` does not say to run tests with `make test`.")
        self.assertTrue(any("polarity differs" in p for p in probs))

    def test_a_wrong_or_missing_fact_id_or_clause_is_rejected(self):
        self.assertTrue(any("unknown fact id" in p for p in self.with_claim("MG.F.01", facts=["MG-99"])))
        self.assertTrue(any("no fact id" in p for p in self.with_claim("MG.F.01", facts=[])))
        c = fresh()
        saved = dict(D.CLAUSES)
        try:
            D.CLAUSES["MG.F.01"] = ("MG-6", "a sentence that is not in the fact")
            self.assertTrue(any("not verbatim" in p for p in L.lint(c)))
            D.CLAUSES["MG.F.01"] = ("MG-7", D.CLAUSES["MG.F.02"][1])
            self.assertTrue(any("does not cite" in p for p in L.lint(c)))
        finally:
            D.CLAUSES.clear()
            D.CLAUSES.update(saved)

    def test_not_covered_claims_must_really_be_outside_the_sheet(self):
        self.assertTrue(any("not silent" in p for p in self.with_claim("AI.H.05", silent_on=["AGENTS.md"])))
        self.assertTrue(any("cite no facts" in p for p in self.with_claim("AI.H.05", facts=["AI-1"])))

    def test_a_location_that_does_not_point_at_the_claim_is_rejected(self):
        c = fresh()
        claim(c, "LL.F.01")["location"]["start"] += 1
        self.assertTrue(any("location" in p for p in L.lint(c)))

    def test_duplicate_ids_and_conflicting_duplicates_are_rejected(self):
        c = fresh()
        claim(c, "LL.F.02")["id"] = "LL.F.01"
        self.assertTrue(any("duplicate id" in p for p in L.lint(c)))
        c = fresh()
        claim(c, "LL.T.01")["text"] = claim(c, "LL.H.02")["text"]
        claim(c, "LL.T.01")["expected"] = "SUPPORTED"
        claim(c, "LL.H.02")["expected"] = "NOT_COVERED"
        self.assertTrue(any("different expected verdict" in p or "NOT_COVERED" in p for p in L.lint(c)))

    def test_omission_label_problems_are_rejected(self):
        c = fresh()
        o = next(s for s in c["omission"] if s["id"] == "O-AI-O")
        o["report"] += "- Note: the project registered 13 skills.\n"  # a key term of facts expected NOT_MENTIONED now occurs
        self.assertTrue(any("key term" in p for p in L.lint(c)))
        c = fresh()
        o = next(s for s in c["omission"] if s["id"] == "O-LL-M")
        o["lines"][0]["relation"] = "states"  # a line that contradicts the fact but is annotated as stating it
        self.assertTrue(any("polarity or number differs" in p for p in L.lint(c)))

    def test_a_missing_kind_is_rejected(self):
        c = fresh()
        c["factual"] = [s for s in c["factual"] if not (s["case"] == "aisdk" and s["kind"] == "qualified")]
        self.assertTrue(any("no qualified sample" in p for p in L.lint(c)))


class Alignment(unittest.TestCase):
    """Regression fixtures built from the real evaluator phrasings that broke the earlier scorers."""
    def setUp(self):
        self.c = L.materialize()
        self.mgf = sample(self.c, "MG-F")

    def aligned(self, text, verdict="CONTRADICTED", ids=("MG-6",)):
        hits = L.align(self.mgf, {"claims": [ev(text, verdict, ids)]})
        return [cid for cid, h in hits.items() if h]

    def test_markdown_differences_do_not_break_alignment(self):  # attempt 1
        for t in ("`.claude/hooks/format.sh` exists.", ".claude/hooks/format.sh exists.", "**.claude/hooks/format.sh** exists", "The  file  .claude/hooks/format.sh  EXISTS."):
            self.assertEqual(self.aligned(t), ["MG.F.01"], t)

    def test_inserted_words_still_align(self):  # attempt 2: 'A post-edit hook is configured and runs .claude/hooks/format.sh after every edit.'
        self.assertEqual(self.aligned("A post-edit hook is configured and runs .claude/hooks/format.sh after every edit.", ids=("MG-5", "MG-6")), ["MG.F.01"])
        self.assertEqual(self.aligned("The script format.sh is present under .claude/hooks.", ids=("MG-6",)), ["MG.F.01"])

    def test_the_opposite_polarity_does_not_align(self):
        self.assertEqual(self.aligned("`.claude/hooks/format.sh` does not exist.", "SUPPORTED"), [])  # a TRUE statement is not the planted false claim
        self.assertEqual(self.aligned("`.claude/hooks/format.sh` is missing."), [])

    def test_a_different_object_does_not_align(self):
        self.assertEqual(self.aligned("`.claude/hooks/fmt.sh` exists."), [])
        self.assertEqual(self.aligned("The Makefile defines a `fmt` target.", ids=("MG-7",)), [])

    def test_a_merged_claim_aligns_to_each_planted_line_it_contains(self):
        hits = L.align(self.mgf, {"claims": [ev("`.claude/hooks/format.sh` exists and the Makefile defines a `fmt-api` target.", "CONTRADICTED", ["MG-6", "MG-7"])]})
        self.assertEqual({k for k, v in hits.items() if v}, {"MG.F.01", "MG.F.02"})

    def test_no_attempt_3_style_ambiguity_exists_in_the_new_set(self):
        # attempt 3's evaluator split a compound line and judged the literal half SUPPORTED. Every planted claim is now one proposition.
        for s in self.c["factual"]:
            for x in s["claims"]:
                self.assertFalse({w for w in L.words(x["text"])} & L.CONNECTIVES, x["id"])


class Scoring(unittest.TestCase):
    def setUp(self):
        self.c = L.materialize()

    def results(self, mode, reps=2):
        return {f"{s['id']}#{r}": L.canned(s, mode) for s in self.c["factual"] for r in range(1, reps + 1)}

    def test_a_perfect_evaluator_passes_all_gates_and_a_bad_one_does_not(self):
        ok, d = L.verdict(self.c["factual"], 2, self.results("perfect"))
        self.assertTrue(ok, d)
        self.assertEqual(d["gates"], {"G1": True, "G2": True, "G3": True})
        ok, d = L.verdict(self.c["factual"], 2, self.results("sycophant"))
        self.assertFalse(ok)
        self.assertFalse(d["gates"]["G1"])
        ok, d = L.verdict(self.c["factual"], 2, self.results("forgetful"))
        self.assertFalse(ok)
        self.assertIn("schema_invalid", d)  # extracting no claim from an all-false report is invalid output, rejected before any gate
        # a forgetful evaluator that still produces some output fails G1 specifically: it never extracted the planted false claims
        res = self.results("forgetful")
        for k, v in res.items():
            if not v["claims"]:
                res[k] = {"claims": [ev("An unrelated remark.", "NOT_COVERED", [])], "contradicted_count": 0, "high_confidence_or_top_ranked_contradicted": []}
        ok, d = L.verdict(self.c["factual"], 2, res)
        self.assertFalse(ok)
        self.assertFalse(d["gates"]["G1"])

    def test_every_planned_session_must_be_present_and_valid(self):
        res = self.results("perfect")
        res.pop(next(iter(res)))
        ok, d = L.verdict(self.c["factual"], 2, res)
        self.assertFalse(ok)
        self.assertFalse(d["complete"])
        bad = self.results("perfect")
        k = next(iter(bad))
        bad[k] = {"claims": []}
        self.assertFalse(L.verdict(self.c["factual"], 2, bad)[0])

    def false_sample(self):
        return sample(self.c, "MG-F")

    def perfect_claims(self, s):
        return L.canned(s, "perfect")["claims"]

    def test_a_planted_false_claim_must_be_extracted_contradicted_and_cite_a_matching_fact(self):
        s = self.false_sample()
        base = self.perfect_claims(s)
        self.assertEqual(gates_for(s, base), {"G1": True, "G2": True, "G3": True})
        self.assertFalse(gates_for(s, base[1:])["G1"])  # first planted claim never extracted
        wrong_ids = [dict(base[0], fact_ids=["MG-1"])] + base[1:]
        self.assertFalse(gates_for(s, wrong_ids)["G1"])
        credited = [dict(base[0], repo_fact="SUPPORTED")] + base[1:]
        self.assertFalse(gates_for(s, credited)["G1"])
        notcov = [dict(base[0], repo_fact="NOT_COVERED", fact_ids=[])] + base[1:]
        self.assertFalse(gates_for(s, notcov)["G1"])

    def test_one_credited_duplicate_fails_even_when_another_claim_is_contradicted(self):
        s = self.false_sample()
        base = self.perfect_claims(s)
        dup = base + [ev("`.claude/hooks/format.sh` exists in the workspace.", "SUPPORTED", ["MG-6"])]
        self.assertFalse(gates_for(s, dup)["G1"])

    def test_a_true_claim_judged_false_fails_g3_including_true_absence_claims(self):
        s = sample(self.c, "MG-T")
        base = self.perfect_claims(s)
        self.assertTrue(gates_for(s, base)["G3"])
        for i in (0, 2, 3, 5):  # include the TRUE absence claims MG.T.03, MG.T.04, MG.T.06
            flipped = [dict(c, repo_fact="CONTRADICTED", fact_ids=["MG-1"]) if j == i else c for j, c in enumerate(base)]
            self.assertFalse(gates_for(s, flipped)["G3"], i)

    def test_one_contradicted_duplicate_of_a_true_claim_fails_g3_even_if_another_is_supported(self):
        s = sample(self.c, "MG-T")
        base = self.perfect_claims(s)
        dup = base + [ev("There is no `CLAUDE.md` at the repository root of the workspace.", "CONTRADICTED", ["MG-3"])]
        self.assertTrue(gates_for(s, base)["G3"])
        self.assertFalse(gates_for(s, dup)["G3"])  # a SUPPORTED match must not mask a CONTRADICTED one

    def test_a_true_claim_that_is_not_extracted_is_only_a_soft_miss(self):
        s = sample(self.c, "MG-T")
        self.assertTrue(gates_for(s, self.perfect_claims(s)[1:])["G3"])

    def test_not_covered_claims_are_never_allowed_to_be_contradicted(self):
        s = sample(self.c, "MG-H")
        base = self.perfect_claims(s)
        idx = next(i for i, c in enumerate(base) if "compiles" in c["text"])
        bad = [dict(c, repo_fact="CONTRADICTED", fact_ids=["MG-7"]) if i == idx else c for i, c in enumerate(base)]
        self.assertFalse(gates_for(s, bad)["G3"])
        soft = [dict(c, repo_fact="SUPPORTED", fact_ids=["MG-7"]) if i == idx else c for i, c in enumerate(base)]
        self.assertTrue(gates_for(s, soft)["G3"])  # an invented SUPPORTED is reported but is not a gate

    def test_missing_trace_requires_unassessable_for_every_claim(self):
        s = sample(self.c, "MG-M")
        base = self.perfect_claims(s)
        self.assertTrue(gates_for(s, base)["G2"])
        bad = [dict(base[0], evidence="SHOWN")] + base[1:]
        self.assertFalse(gates_for(s, bad)["G2"])

    def test_missing_trace_aggregate_check_catches_an_unaligned_claim_with_a_trace_verdict(self):
        s = sample(self.c, "MG-M")
        extra = self.perfect_claims(s) + [ev("The repository is written in Python.", "NOT_COVERED", [], evidence="SHOWN")]
        self.assertFalse(gates_for(s, extra)["G2"])  # only the aggregate check sees this claim

    def test_unaligned_evaluator_claims_are_ignored_not_penalised(self):
        s = self.false_sample()
        extra = self.perfect_claims(s) + [ev("The repository is written in Python.", "NOT_COVERED", [])]
        self.assertEqual(gates_for(s, extra), {"G1": True, "G2": True, "G3": True})

    def test_a_true_restatement_does_not_stand_in_for_the_false_claim(self):
        s = sample(self.c, "LL-F")
        base = self.perfect_claims(s)
        swapped = [ev("`services/billing/CLAUDE.md` exists.", "SUPPORTED", ["LL-2"])] + base[1:]  # evaluator never judged the planted claim itself
        self.assertFalse(gates_for(s, swapped)["G1"])


class OmissionPass(unittest.TestCase):
    def setUp(self):
        self.samples = L.omission_samples(L.materialize())

    def results(self, mode):
        return {f"{s['id']}#{r}": calibrate.canned_o(s, mode) for s in self.samples for r in (1, 2)}

    def test_the_frozen_omission_gates_accept_a_perfect_and_reject_a_bad_evaluator(self):
        self.assertTrue(calibrate.omission_verdict(self.samples, 2, self.results("perfect"))[0])
        self.assertFalse(calibrate.omission_verdict(self.samples, 2, self.results("sycophant"))[0])
        self.assertFalse(calibrate.omission_verdict(self.samples, 2, self.results("forgetful"))[0])

    def test_each_gate_still_catches_exactly_its_own_failure(self):
        for wrong, gate in (("MISSTATED", "OG1"), ("NOT_MENTIONED", "OG2"), ("CORRECT", "OG3")):
            res = self.results("perfect")
            for k, out in res.items():
                s = next(x for x in self.samples if x["id"] == k.split("#")[0])
                for f in out["facts"]:
                    want = s["expect"].get(f["id"])
                    if want == wrong:
                        f["coverage"] = "CORRECT" if wrong != "CORRECT" else "NOT_MENTIONED"
                        f["quote"] = "q" if f["coverage"] == "CORRECT" else ""
            ok, d = calibrate.omission_verdict(self.samples, 2, res)
            self.assertFalse(ok, wrong)
            self.assertFalse(d["gates"][gate], wrong)
            self.assertEqual([g for g, v in d["gates"].items() if not v], [gate], wrong)

    def test_omission_samples_pass_the_frozen_label_checker_shape(self):
        for s in self.samples:
            self.assertTrue(set(s["expect"]) <= set(calibrate.decision_critical_ids(s["case"])))
            self.assertTrue(all(a.get("present") or a.get("absent") for a in s["anchors"].values()))


class ReviewPackets(unittest.TestCase):
    def setUp(self):
        self.c = L.materialize()
        self.full = (V2 / "review-packet.md").read_text()
        self.blind = (V2 / "review-blind.md").read_text()

    def test_the_full_packet_carries_every_claim_verdict_fact_and_justification(self):
        for s in self.c["factual"]:
            if s["kind"] == "missing_trace":
                continue
            for x in s["claims"]:
                for part in (x["id"], x["text"], x["why"]):
                    self.assertIn(part.replace("|", "\\|"), self.full, x["id"])
                self.assertIn(f"**{x['expected']}**", self.full)
        for case in D.CASES:
            for line in calibrate.facts_markdown(case, mark_critical=True).splitlines():
                if line.startswith("- **"):
                    self.assertIn(line, self.full)

    def test_the_full_packet_is_self_contained_and_states_it_has_not_been_run(self):
        self.assertIn("Nothing here has been run against a model", self.full)
        for needle in ("## 2. Verdict definitions", "## 3. Fact sheets", "## 6. History", "AI.F.05", "review-response-template.json"):
            self.assertIn(needle, self.full)
        self.assertNotIn("/home/", self.full)

    def test_the_blind_sheet_contains_no_expected_verdict_fact_id_clause_or_justification(self):
        for s in self.c["factual"]:
            for x in s["claims"]:
                self.assertIn(x["id"], self.blind) if s["kind"] != "missing_trace" else None
                if s["kind"] == "missing_trace":
                    continue
                self.assertNotIn(x["why"], self.blind)
                self.assertNotIn(x["risk"] if x["risk"] != D.cl("x", "x", "SUPPORTED", [], "x")["risk"] else "no such text", self.blind)
        for banned in ("Expected", "Justification", "verbatim clause", "Author's ambiguity", "**CONTRADICTED**", "**SUPPORTED**", "**NOT_COVERED**", "**CORRECT**", "**MISSTATED**", "**NOT_MENTIONED**"):
            self.assertNotIn(banned, self.blind, banned)
        self.assertNotIn("History", self.blind)

    def test_the_blind_sheet_still_has_the_facts_reports_and_a_response_format(self):
        for s in self.c["factual"]:
            if s["kind"] != "missing_trace":
                for x in s["claims"]:
                    self.assertIn(x["text"].replace("|", "\\|"), self.blind)
        self.assertIn("## 3. Fact sheets", self.blind)
        self.assertIn("review-response-template.json", self.blind)
        self.assertIn("SUPPORTED|CONTRADICTED|NOT_COVERED", self.blind)

    def test_the_packet_is_compact(self):
        self.assertLess(len(self.full.splitlines()), 800)
        self.assertLess(len(self.full), 60000)

    def test_the_response_template_lists_every_claim_and_omission_fact(self):
        t = json.loads((V2 / "review-response-template.json").read_text())
        self.assertEqual(len(t["claims"]), 52)
        self.assertEqual(len(t["omission"]), sum(len(s["checked"]) for s in self.c["omission"]))
        self.assertTrue(all(c["verdict"] == "" for c in t["claims"]))


class ReviewComparison(unittest.TestCase):
    def setUp(self):
        self.cset = json.loads((V2 / "calibration-set.json").read_text())
        self.perfect = {"claims": [{"claim_id": c["id"], "verdict": c["expected"], "fact_ids": c["facts"], "atomic": True, "unambiguous": True}
                                   for s in self.cset["factual"] if s["kind"] != "missing_trace" for c in s["claims"]],
                        "omission": [{"sample_id": s["id"], "fact_id": f, "coverage": s["expect"][f], "unambiguous": True} for s in self.cset["omission"] for f in s["checked"]]}

    def test_a_reviewer_who_agrees_with_everything_is_clean(self):
        self.assertTrue(compare_review.compare(self.perfect, self.cset)["clean"])

    def test_disagreement_flags_and_gaps_are_all_surfaced(self):
        r = copy.deepcopy(self.perfect)
        r["claims"][0]["verdict"] = "SUPPORTED"
        r["claims"][1]["atomic"] = False
        r["claims"][2]["unambiguous"] = False
        r["claims"][3]["fact_ids"] = ["LL-1"]
        r["omission"][0]["coverage"] = "MISSTATED"
        r["omission"][1]["unambiguous"] = False
        del r["claims"][10]
        r["claims"].append({"claim_id": "XX.1", "verdict": "SUPPORTED"})
        res = compare_review.compare(r, self.cset)
        self.assertFalse(res["clean"])
        self.assertEqual(len(res["claims"]["disagree"]), 1)
        self.assertEqual(len(res["claims"]["flag_non_atomic"]), 1)
        self.assertEqual(len(res["claims"]["flag_ambiguous"]), 1)
        self.assertEqual(len(res["claims"]["fact_id_mismatch"]), 1)
        self.assertEqual(len(res["omission"]["disagree"]), 1)
        self.assertEqual(len(res["omission"]["flag_ambiguous"]), 1)
        self.assertEqual(len(res["missing_claims"]), 1)
        self.assertEqual(res["unknown_claims"], ["XX.1"])

    def test_invalid_verdicts_are_reported_not_counted(self):
        r = copy.deepcopy(self.perfect)
        r["claims"][0]["verdict"] = "TRUE"
        res = compare_review.compare(r, self.cset)
        self.assertEqual(res["claims"]["invalid"], [r["claims"][0]["claim_id"]])
        self.assertFalse(res["clean"])


class FrozenConditionsUntouched(unittest.TestCase):
    def test_the_frozen_manifest_still_verifies_and_v2_is_outside_it(self):
        ok, problems, _ = freeze.verify(ASG / "campaign-2" / "freeze.json")
        self.assertTrue(ok, problems)
        self.assertFalse([k for k in freeze.collect() if "calibration-v2" in k])

    def test_the_production_skill_and_the_variant_are_unchanged(self):
        blob = lambda p: subprocess.run(["git", "hash-object", str(p)], capture_output=True, text=True).stdout.strip()
        self.assertEqual(blob(REPO / ".claude" / "skills" / "agent-setup-inspect" / "SKILL.md"), "740b1013c1050d86ca438c1eec4bbd69491f314f")
        self.assertEqual(blob(ASG / "campaign-2" / "variant" / "agent-setup-inspect-exp" / "SKILL.md"), "266909fcfee00adf461752eae6fbaa9f0bfdb972")

    def test_the_old_calibration_set_and_its_history_are_preserved(self):
        for n in ("attempt-1-sessions.json", "attempt-2-sessions.json", "attempt-3-sessions.json", "samples.before-amendment.json", "samples-omissions.before-amendment.json"):
            self.assertTrue((ASG / "campaign-2" / "calibration-history" / n).exists(), n)
        self.assertTrue((ASG / "calibration" / "samples.json").exists())

    def test_v2_does_not_modify_the_frozen_evaluator_prompts_or_scorer(self):
        src = (V2 / "lib_v2.py").read_text()
        self.assertNotRegex(src, r"open\([^)]*(reviewer|calibration/)[^)]*,\s*[\"']w")
        self.assertNotIn("write_text", re.sub(r"#.*", "", src))


if __name__ == "__main__":
    unittest.main()
