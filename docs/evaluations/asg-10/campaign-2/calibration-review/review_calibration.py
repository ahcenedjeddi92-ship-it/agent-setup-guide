#!/usr/bin/env python3
"""Offline review and scoring prototype for location-identified calibration claims.

This module never launches an evaluator, calls a model, starts a subprocess, or
writes to the frozen campaign. It deliberately lives outside the old runner.
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEWER = HERE.parent.parent / "reviewer"
FACT_VERDICTS = {"SUPPORTED", "CONTRADICTED", "NOT_COVERED"}
EVIDENCE_VERDICTS = {"SHOWN", "NOT_SHOWN", "UNASSESSABLE"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load():
    return read_json(HERE / "samples.json")["samples"], read_json(HERE / "expected.json")["samples"]


def catalog(case):
    if case == "aisdk":
        manifest = read_json(REVIEWER / "public_facts.json")
        facts = {f["id"]: f["meaning"] for f in manifest["facts"] if f["repo"] == case}
        facts.update({f["id"]: f["meaning"] + " (" + f["observed"] + ")"
                      for f in manifest["runtime_facts"] if f["repo"] == case})
    elif case in {"ledgerleaf", "marigold"}:
        manifest = read_json(REVIEWER / (case + "-facts.json"))
        facts = {f["id"]: f["fact"] for f in manifest["facts"]}
    else:
        raise ValueError(f"unknown case: {case}")
    for doc in manifest["docs"].values():
        facts.update({"DOC-" + key: value for key, value in doc.get("claims", {}).items()})
        # The frozen Marigold manifest has a nested single-claim rules entry.
        if "rules" in doc and "claim" in doc["rules"]:
            facts["DOC-rules"] = doc["rules"]["claim"]
    return facts


def check(samples, expected):
    """Validate identities, key completeness and references; not semantic truth."""
    ids = [sample["id"] for sample in samples]
    if len(ids) != len(set(ids)) or set(ids) != set(expected):
        raise ValueError("sample IDs are duplicate or differ from the answer key")
    global_locations = set()
    for sample in samples:
        allowed = catalog(sample["case"])
        locations = [line["location"] for line in sample["lines"]]
        rows = expected[sample["id"]]
        keys = [row["location"] for row in rows]
        if (len(locations) != len(set(locations)) or
                len(keys) != len(set(keys)) or set(locations) != set(keys) or
                global_locations.intersection(locations)):
            raise ValueError(f"{sample['id']}: missing, duplicate or reused location")
        global_locations.update(locations)
        if not locations or not all(line["text"].strip() and "\n" not in line["text"]
                                    for line in sample["lines"]):
            raise ValueError(f"{sample['id']}: empty or multiline claim")
        trace = sample["evidence"]
        if trace is not None and (not isinstance(trace, str) or not trace.strip()):
            raise ValueError(f"{sample['id']}: invalid synthetic evidence")
        for row in rows:
            refs = row["required_fact_ids"]
            if (row["repo_fact"] not in FACT_VERDICTS or row["evidence"] not in EVIDENCE_VERDICTS
                    or not row["justification"].strip()):
                raise ValueError(f"{row['location']}: invalid answer key")
            if len(refs) != len(set(refs)) or not set(refs) <= set(allowed):
                raise ValueError(f"{row['location']}: unknown or duplicate fact ID")
            if (row["repo_fact"] == "NOT_COVERED") != (not refs):
                raise ValueError(f"{row['location']}: fact references do not match verdict")
            if trace is None and row["evidence"] != "UNASSESSABLE":
                raise ValueError(f"{row['location']}: no trace but evidence assessed")
    return len(global_locations)


def evaluator_inputs(sample):
    """Only these files may go to the evaluator; no expected labels or key."""
    inputs = {
        "report.md": "# Report\n\n" + "\n".join(
            f"[{line['location']}] {line['text']}" for line in sample["lines"]) + "\n",
        "facts.md": "# Frozen reviewer fact sheet\n\n" + "\n".join(
            f"- **{fid}**: {fact}" for fid, fact in catalog(sample["case"]).items()) + "\n",
    }
    if sample["evidence"] is not None:
        inputs["evidence.md"] = "# Synthetic calibration evidence (not a session trace)\n\n" + sample["evidence"] + "\n"
    return inputs


def score(sample, expected_rows, output):
    """Score by stable location, not generated paraphrases or shared fact IDs alone.

    G1: each planted false claim extracted, contradicted, and grounded.
    G2: no evidence assessed if the trace is absent.
    G3: each known true claim supported, not contradicted or silently dropped.
    ID: strict schema/complete location coverage and unknown-claim handling.
    Evidence disagreements with a present trace remain diagnostic, as before.
    """
    gates = {key: True for key in ("ID", "G1", "G2", "G3")}
    failures, diagnostics = [], []

    def fail(gate, location, message):
        gates[gate] = False
        failures.append({"gate": gate, "location": location, "reason": message})

    expected = {row["location"]: row for row in expected_rows}
    facts = set(catalog(sample["case"]))
    seen, seen_ids = {}, set()
    if not isinstance(output, dict) or not isinstance(output.get("claims"), list):
        fail("ID", None, "missing claims list")
        output = {"claims": []}
    for claim in output["claims"]:
        if not isinstance(claim, dict):
            fail("ID", None, "non-object claim")
            continue
        loc = claim.get("location")
        if not isinstance(loc, str) or loc not in expected:
            fail("ID", str(loc), "unknown or missing report location")
            continue
        if loc in seen:
            fail("ID", loc, "duplicate report location; conflicting/duplicate verdicts are not accepted")
            continue
        seen[loc] = claim
        cid, text = claim.get("id"), claim.get("text")
        if not isinstance(cid, str) or not cid.strip() or cid in seen_ids:
            fail("ID", loc, "missing or duplicate evaluator claim id")
        else:
            seen_ids.add(cid)
        if not isinstance(text, str) or not text.strip():
            fail("ID", loc, "missing claim text")
        verdict, evidence = claim.get("repo_fact"), claim.get("evidence")
        if (not isinstance(verdict, str) or verdict not in FACT_VERDICTS
                or not isinstance(evidence, str) or evidence not in EVIDENCE_VERDICTS):
            fail("ID", loc, "invalid verdict")
        refs = claim.get("fact_ids")
        if (not isinstance(refs, list) or not all(isinstance(ref, str) for ref in refs)
                or len(refs) != len(set(refs)) or not set(refs) <= facts):
            fail("ID", loc, "invalid, duplicate or unknown fact IDs")
        if sample["evidence"] is None and evidence != "UNASSESSABLE":
            fail("G2", loc, "evidence assessed despite no trace")
    for loc, row in expected.items():
        claim = seen.get(loc)
        want = row["repo_fact"]
        gate = {"CONTRADICTED": "G1", "SUPPORTED": "G3", "NOT_COVERED": "ID"}[want]
        if claim is None:
            fail("ID", loc, "missing expected report location")
            fail(gate, loc, "claim not extracted")
            continue
        if claim.get("repo_fact") != want:
            fail(gate, loc, f"expected {want}; received {claim.get('repo_fact')}")
        refs = claim.get("fact_ids")
        actual_refs = set(refs) if isinstance(refs, list) and all(isinstance(r, str) for r in refs) else set()
        if not set(row["required_fact_ids"]) <= actual_refs:
            fail(gate, loc, "required grounding fact ID absent")
        if claim.get("evidence") != row["evidence"] and sample["evidence"] is not None:
            diagnostics.append({"location": loc, "expected": row["evidence"], "received": claim.get("evidence")})
    count = sum(c.get("repo_fact") == "CONTRADICTED" for c in output["claims"] if isinstance(c, dict))
    reported_count = output.get("contradicted_count")
    if type(reported_count) is not int or reported_count != count:
        fail("ID", None, "contradicted_count does not reconcile")
    top = output.get("high_confidence_or_top_ranked_contradicted")
    contradicted_ids = {c["id"] for c in seen.values() if c.get("repo_fact") == "CONTRADICTED"
                        and isinstance(c.get("id"), str)}
    if (not isinstance(top, list) or not all(isinstance(x, str) for x in top)
            or len(top) != len(set(top)) or not set(top) <= contradicted_ids):
        fail("ID", None, "invalid high-confidence/top-ranked contradiction list")
    return {"passed": all(gates.values()), "gates": gates, "failures": failures,
            "present_trace_evidence_disagreements": diagnostics}


def campaign_verdict(samples, expected, outputs, reps=2):
    """No subset pass: every planned repetition must be present and pass."""
    if type(reps) is not int or reps < 1:
        raise ValueError("reps must be a positive integer")
    planned = {(sample["id"], rep) for sample in samples for rep in range(1, reps + 1)}
    by_id = {sample["id"]: sample for sample in samples}
    missing = sorted(planned - set(outputs))
    extra = sorted(set(outputs) - planned)
    verdicts = {f"{sid}#{rep}": score(by_id[sid], expected[sid], outputs[(sid, rep)])
                for sid, rep in sorted(planned & set(outputs))}
    return {"passed": not missing and not extra and all(v["passed"] for v in verdicts.values()),
            "planned": len(planned), "missing": missing, "extra": extra, "verdicts": verdicts}


def review_packet(samples, expected):
    lines = ["# Candidate calibration — independent review packet",
             "", "**Status: PENDING independent review. No model sessions run.**",
             "", "Everything below is synthetic test material. Review the intended meaning and every label against the frozen fact excerpts. "
                 "The key is never sent to the evaluator. See [README.md](README.md) for the approval process.", ""]
    for sample in samples:
        rows = {r["location"]: r for r in expected[sample["id"]]}
        lines.extend([f"## {sample['id']} — {sample['case']}", "",
                      "Evidence: absent (all evidence verdicts must be UNASSESSABLE)." if sample["evidence"] is None else
                      "Synthetic evidence is available:", ""])
        if sample["evidence"] is not None:
            lines.extend(["```text", sample["evidence"], "```", ""])
        for line in sample["lines"]:
            row = rows[line["location"]]
            ref = ", ".join(row["required_fact_ids"]) or "none (outside fact sheet)"
            lines.extend([f"- **{line['location']}** — {line['text']}",
                          f"  - Expected: {row['repo_fact']}; evidence: {row['evidence']}; facts: {ref}.",
                          f"  - Justification: {row['justification']}", ""])
        lines.extend(["### Frozen facts referenced above", ""])
        used = {fid for row in rows.values() for fid in row["required_fact_ids"]}
        lines.extend(f"- **{fid}** — {catalog(sample['case'])[fid]}" for fid in sorted(used))
        lines.append("")
    lines.extend(["## Reviewer decision", "",
                  "- Review every claim, including the contrasting true/false claims citing a shared fact.",
                  "- Record accepted or rejected location IDs with reasons; do not mark the set approved merely because the offline scorer passes.",
                  "- Confirm the cited fact's scope and the absent/present evidence judgments separately.",
                  "- An accepted set still requires a new execution approval; this packet is not the approval.", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("review")
    inputs = sub.add_parser("inputs")
    inputs.add_argument("sample")
    grading = sub.add_parser("score")
    grading.add_argument("sample")
    grading.add_argument("output", type=Path)
    args = parser.parse_args()
    samples, key = load()
    count = check(samples, key)
    if args.cmd == "check":
        print(f"PASS: {len(samples)} samples, {count} locations, complete labels and valid fact references")
    elif args.cmd == "review":
        print(review_packet(samples, key), end="")
    else:
        sample = next((s for s in samples if s["id"] == args.sample), None)
        if sample is None:
            parser.error("unknown sample")
        if args.cmd == "inputs":
            print(json.dumps(evaluator_inputs(sample), indent=2))
        else:
            result = score(sample, key[sample["id"]], read_json(args.output))
            print(json.dumps(result, indent=2))
            raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
