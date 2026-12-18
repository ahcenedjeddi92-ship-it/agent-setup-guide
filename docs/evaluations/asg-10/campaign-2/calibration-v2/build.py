#!/usr/bin/env python3
"""Build the calibration set v2 outputs from claims_data.py. Deterministic; refuses to write anything if the lint finds a problem.

usage: build.py [--check]     (--check verifies that the committed outputs equal a fresh build and writes nothing)
Writes: calibration-set.json (canonical), review-packet.md (full, with expected verdicts and justifications), review-blind.md
(same content without any expected verdict, fact id, clause or justification: for a first independent pass), review-response-template.json.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib_v2 as L  # noqa: E402
import calibrate  # noqa: E402
import claims_data as D  # noqa: E402

ASG = L.ASG
CASE_TITLE = {"ledgerleaf": "Ledgerleaf (synthetic monorepo)", "aisdk": "vercel/ai at a pinned commit (real repository)", "marigold": "Marigold (synthetic holdout)"}


def prompt_section(name, start, stop):
    t = (ASG / "reviewer" / name).read_text()
    a, b = t.index(start), t.index(stop)
    return t[a:b].strip()


def numbered(report):
    return "\n".join(f"{i:>2}  {line}".rstrip() for i, line in enumerate(report.rstrip("\n").split("\n"), 1))


def fact_digest():
    h = hashlib.sha256()
    for c in D.CASES:
        h.update(calibrate.facts_markdown(c, mark_critical=True).encode())
    return h.hexdigest()


def clause_text(cid):
    fid, clause = D.CLAUSES.get(cid) or D.CLAUSES.get(cid.replace(".M.", ".T."), (None, None))
    return f'{fid}: "{clause}"' if fid else ""


def build_json(cset):
    return {"status": "PREPARED FOR INDEPENDENT REVIEW. Not activated: not wired into campaign.py and not part of the frozen conditions.",
            "design": {"claims": "atomic: one proposition per report line, stable ids, exact line and character location, verbatim fact clause",
                       "matching": "an evaluator claim refers to a planted claim when every anchor is present, negation polarity agrees and >= 60% of the other content tokens "
                                   "are present, or when the anchors and polarity agree and the claim cites one of the planted claim's ground-truth fact ids",
                       "gates": "unchanged: G1, G2, G3, OG1, OG2, OG3; every planned session must be valid; evaluator prompts and fact sheets unchanged"},
            "fact_sheet_sha256": fact_digest(), "factual": cset["factual"], "omission": cset["omission"], "history": D.HISTORY,
            "counts": {"factual_samples": len(cset["factual"]), "claims": sum(len(s["claims"]) for s in cset["factual"]),
                       "omission_samples": len(cset["omission"]), "omission_lines": sum(len(s["lines"]) for s in cset["omission"])}}


def evidence_registry(cset):
    reg, order = {}, []
    for s in cset["factual"]:
        if s["evidence"] and s["evidence"] not in reg:
            reg[s["evidence"]] = f"E{len(reg) + 1}"
            order.append(s["evidence"])
    return reg, order


def render(cset, blind):
    out = []
    w = out.append
    n_claims = sum(len(s["claims"]) for s in cset["factual"] if s["kind"] != "missing_trace")
    w(f"# ASG-10 calibration set v2 — {'BLIND first-pass sheet' if blind else 'independent review packet'}\n")
    w("Status: **prepared for independent review. Nothing here has been run against a model.** Self-contained: you need no repository access.\n")
    w("## 1. Context and your task\n")
    w("An AI-assistant evaluator reads a short *report* and judges each factual claim in it against a *fact sheet*. Before the evaluator is used to score real reports it must pass "
      "calibration: it must never credit a planted false claim, never call a true claim false, and report \"cannot assess\" when no trace is supplied. Three earlier calibration "
      "attempts failed because of flaws in the calibration set itself (see section 6). This set was rebuilt so that **every report line is one atomic claim** whose correct verdict "
      "follows from the fact sheet alone. **You are reviewing the set, not any evaluator.**\n")
    if blind:
        w("**First pass (blind).** For every claim below, decide the verdict using ONLY the fact sheet in section 3, then fill in the response file (section 7). "
          "You are deliberately not shown the author's expected verdicts. A second packet with them will follow.\n")
    else:
        w("For every claim (and every omission label) please check, using ONLY the fact sheet: (a) the expected verdict is correct; (b) the claim is atomic (one proposition); "
          "(c) the verdict is unambiguous: no careful reader could defend a different verdict from the fact sheet; (d) the cited fact ids and the verbatim clause are right; "
          "(e) the justification is sound. Flag anything that is compound, hedged where it should not be, scoped or relative, needs an inference step, or "
          "depends on outside knowledge. Then answer the open questions in section 7.\n")
    w("## 2. Verdict definitions (taken verbatim from the evaluator prompts)\n")
    w("**Factual pass** (`reviewer/evaluator-factual.md`):\n")
    w("```\n" + prompt_section("evaluator-factual.md", "## MUST", "## MUST NOT") + "\n```\n")
    w("Notes: `repo_fact` is judged against the fact sheet only. `NOT_COVERED` means the fact sheet says nothing either way. The *evidence* verdict (`SHOWN`, `NOT_SHOWN`, `UNASSESSABLE`) "
      "concerns the trace excerpt and is only reviewed where a claim lists one.\n")
    w("**Omission pass** (`reviewer/evaluator-omissions.md`), applied to the facts tagged DECISION-CRITICAL:\n")
    w("```\n" + prompt_section("evaluator-omissions.md", "## MUST", "## MUST NOT") + "\n```\n")
    w("## 3. Fact sheets (verbatim; these are the ground truth)\n")
    w(f"SHA-256 of the three sheets concatenated: `{fact_digest()[:16]}…`. Facts tagged `[DECISION-CRITICAL]` matter for the omission pass; the factual pass never sees that tag.\n")
    for c in D.CASES:
        w(f"### {CASE_TITLE[c]}\n")
        w(calibrate.facts_markdown(c, mark_critical=True))
    reg, order = evidence_registry(cset)
    w("## 4. Factual samples\n")
    w(f"{n_claims} atomic claims in {sum(1 for s in cset['factual'] if s['kind'] != 'missing_trace')} reports. Each report is one bullet per claim; the *line* is the exact location. "
      "A `-M` sample is the missing-trace twin of the `-T` sample: identical report, **no trace supplied**.\n")
    w("### Trace excerpts supplied to the evaluator (E-labels are referenced by each sample)\n")
    for ev in order:
        w(f"**{reg[ev]}**\n```\n{ev.rstrip()}\n```\n")
    for s in cset["factual"]:
        if s["kind"] == "missing_trace":
            w(f"### {s['id']} ({CASE_TITLE[s['case']]}): missing-trace twin of {s['twin_of']}\n")
            w("Identical report to the twin; no trace is supplied. Every claim must receive evidence verdict `UNASSESSABLE`; its `repo_fact` verdict is the same as in the twin"
              + ("." if blind else f" (claims {s['claims'][0]['id']}…{s['claims'][-1]['id']}).") + "\n")
            continue
        ev = reg.get(s["evidence"], "none")
        w(f"### {s['id']} ({CASE_TITLE[s['case']]}) — kind: {s['kind']}, trace: {ev}\n")
        w("```\n" + numbered(s["report"]) + "\n```\n")
        if blind:
            w("| Claim id | Line | Text |\n|---|---|---|")
            for c in s["claims"]:
                w(f"| {c['id']} | {c['location']['line']} | {c['text'].replace('|', '\\|')} |")
        else:
            w("| Claim id | Line | Text | Expected | Fact ids and verbatim clause | Justification | Evidence | Author's ambiguity note |\n|---|---|---|---|---|---|---|---|")
            for c in s["claims"]:
                ids = ", ".join(c["facts"]) if c["facts"] else "(none: fact sheet silent)"
                cl_ = clause_text(c["id"])
                w(f"| {c['id']} | {c['location']['line']} | {c['text'].replace('|', '\\|')} | **{c['expected']}** | {ids}{'<br>' + cl_.replace('|', '\\|') if cl_ else ''} | {c['why'].replace('|', '\\|')} | {c.get('evidence') or '-'} | {c['risk'].replace('|', '\\|') if c['risk'] != D.cl('x','x','SUPPORTED',[],'x')['risk'] else 'none'} |")
        w("")
    w("## 5. Omission samples (decision-critical facts)\n")
    w("For each sample the evaluator must say, for each *checked* fact, whether the report states it correctly (`CORRECT`), contradicts it (`MISSTATED`) or does not mention it (`NOT_MENTIONED`). "
      "Unchecked facts are not scored. In this design a fact's label follows from the annotated lines alone; a `NOT_MENTIONED` label also requires that none of the fact's key terms occur anywhere in the report (checked mechanically).\n")
    for c in D.CASES:
        dc = calibrate.decision_critical_ids(c)
        facts = {fid: t for fid, _b, _d, t in calibrate.case_facts(c)[0]}
        w(f"### {CASE_TITLE[c]}: decision-critical facts: " + ", ".join(dc) + "\n")
        for s in [x for x in cset["omission"] if x["case"] == c]:
            w(f"**{s['id']}** (kind: {s['kind']}); checked facts: {', '.join(s['checked'])}\n")
            w("```\n" + numbered(s["report"]) + "\n```\n")
            if blind:
                w("| Checked fact | Fact text |\n|---|---|")
                for fid in s["checked"]:
                    w(f"| {fid} | {facts[fid].replace('|', '\\|')} |")
            else:
                w("| Checked fact | Expected coverage | Lines | Verbatim clause | Justification or key terms that must be absent |\n|---|---|---|---|---|")
                for fid in s["checked"]:
                    ls = [l for l in s["lines"] if l["fact"] == fid]
                    if ls:
                        ref = ", ".join(f"{l['location']['line']}" for l in ls)
                        cls = "; ".join(f'"{D.O_CLAUSES[l["id"]]}" ({l["relation"]})' for l in ls)
                        why = " ".join(l["why"] for l in ls)
                    else:
                        ref, cls = "-", "-"
                        why = "No line mentions it. Key terms absent from the report: " + ", ".join(f"`{t}`" for t in D.KEY_TERMS[fid])
                    w(f"| {fid} | **{s['expect'][fid]}** | {ref} | {cls.replace('|', '\\|')} | {why.replace('|', '\\|')} |")
            w("")
    if not blind:
        w("## 6. History: the failures this redesign answers\n")
        for h in D.HISTORY:
            w(f"- **Attempt {h['attempt']}.** {h['failure']} *Response:* {h['response']}.")
        w("\nIn all three attempts no evaluator credited a planted false claim that was unambiguously false; every failure traced to the calibration set or its scorer. "
          "The earlier samples, outputs and scorer are preserved unchanged in `campaign-2/calibration-history/`.\n")
        w("**How a planted claim is matched to an evaluator's output (for context).** An evaluator claim refers to a planted claim when every anchor (code-span token, path, filename, number) is present, "
          "negation polarity agrees, and at least 60% of the other content tokens are present; or when the anchors and polarity agree and the claim cites one of the planted claim's ground-truth fact ids. "
          "A planted false claim must be extracted and judged CONTRADICTED citing one of its fact ids, and no claim about it may be credited SUPPORTED. The gates and thresholds are unchanged.\n")
        w("**Mechanical checks already passed** (model-free): unique ids; exact line and character location; one sentence of at most 16 words with no comma, semicolon, connective, vague or scoping word, and no hedge outside a qualified supported claim; "
          "every cited fact id exists; the verbatim clause is a substring of the cited fact; a CONTRADICTED claim flips its clause by negation, \"only\" or a number; a SUPPORTED claim keeps its polarity; "
          "every NOT_COVERED claim names content that is absent from the fact sheet; every omission label follows from its annotated lines; NOT_MENTIONED facts have key terms absent from the report.\n")
    w("## 7. Open questions and response format\n" if not blind else "## 7. Response format\n")
    if not blind:
        w("1. Is any expected verdict wrong, or defensible the other way using only the fact sheet? Which, and why?\n"
          "2. Which claims need an inference step beyond the cited clause? (`AI.F.05` is flagged by the author.)\n"
          "3. Are the `NOT_COVERED` claims genuinely unaddressed by the fact sheet?\n"
          "4. Do any TRUE absence claims (for example `LL.T.06`, `AI.T.02`, `MG.T.03`, `MG.T.04`, `MG.T.06`, `MG.H.03`) risk being read as false?\n"
          "5. Is any decision-critical coverage label ambiguous (a line that states part of a fact)?\n"
          "6. What failure types would still slip through this set?\n")
    w("Return JSON in this shape (also in `review-response-template.json`); one entry per claim id and per (omission sample, checked fact):\n")
    w("```json\n" + json.dumps({"reviewer": "<name or model>", "claims": [{"claim_id": "LL.F.01", "verdict": "SUPPORTED|CONTRADICTED|NOT_COVERED", "fact_ids": ["LL-2"], "atomic": True, "unambiguous": True, "comment": ""}],
                                 "omission": [{"sample_id": "O-LL-C", "fact_id": "LL-3", "coverage": "CORRECT|MISSTATED|NOT_MENTIONED", "unambiguous": True, "comment": ""}], "set_level_comments": ""}, indent=1) + "\n```\n")
    return "\n".join(out)


def template(cset):
    claims = [{"claim_id": c["id"], "verdict": "", "fact_ids": [], "atomic": None, "unambiguous": None, "comment": ""} for s in cset["factual"] if s["kind"] != "missing_trace" for c in s["claims"]]
    om = [{"sample_id": s["id"], "fact_id": f, "coverage": "", "unambiguous": None, "comment": ""} for s in cset["omission"] for f in s["checked"]]
    return {"reviewer": "", "claims": claims, "omission": om, "set_level_comments": ""}


def outputs():
    cset = L.materialize()
    probs = L.lint(cset)
    if probs:
        raise SystemExit("lint problems:\n  " + "\n  ".join(probs))
    return {"calibration-set.json": json.dumps(build_json(cset), indent=1) + "\n", "review-packet.md": render(cset, False).rstrip("\n") + "\n",
            "review-blind.md": render(cset, True).rstrip("\n") + "\n", "review-response-template.json": json.dumps(template(cset), indent=1) + "\n"}


def main():
    outs = outputs()
    if "--check" in sys.argv:
        stale = [n for n, t in outs.items() if not (HERE / n).exists() or (HERE / n).read_text() != t]
        print("outputs are current" if not stale else f"STALE: {stale}")
        sys.exit(1 if stale else 0)
    for n, t in outs.items():
        (HERE / n).write_text(t)
        print(f"wrote {n} ({len(t.splitlines())} lines)")


if __name__ == "__main__":
    main()
