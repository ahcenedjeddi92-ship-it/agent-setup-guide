"""Calibration set v2: atomic claims with exact locations, lints, location-and-fact-id alignment, scoring and review packets.

STATUS: prepared for independent review. NOT wired into campaign.py and NOT part of the frozen conditions: it lives outside the
frozen file patterns, reads the frozen calibrate.py and manifests read-only, and changes none of them. Activating it requires an
independent review, a new freeze and an approval.

Evaluation standards are unchanged (calibrate.py gates G1-G3, OG1-OG3, the evaluator prompts, the fact sheets, the requirement that every
planned session is valid). What changes is how a planted claim is identified: by its exact report location and anchors plus the
ground-truth fact ids, instead of a phrase.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ASG / "calibration"))
import calibrate  # noqa: E402  (frozen module, used read-only)
import claims_data as D  # noqa: E402

NEG = {"no", "not", "never", "none", "without", "cannot", "missing", "absent", "lacks", "nonexistent", "non-existent", "neither", "nor"}
STOP = {"the", "a", "an", "is", "are", "of", "in", "on", "to", "at", "by", "for", "it", "its", "this", "that", "there", "from", "as", "be", "was",
        "were", "with", "has", "have", "had", "does", "do", "did", "which", "also", "any", "will", "would", "can", "i"}
HEDGES = {"probably", "possibly", "likely", "maybe", "might", "may", "perhaps", "appears", "seems", "apparently"}
AMBIGUOUS = {"own", "usually", "mostly", "some", "several", "many", "few", "about", "around", "roughly", "approximately", "typically", "generally",
             "often", "sometimes", "mainly", "partly", "largely"}
CONNECTIVES = {"and", "or", "but", "because", "so", "although", "which", "therefore", "while", "since", "then", "whereas", "however", "thus"}
MAX_WORDS = 16
ALIGN_COVERAGE = 0.6


# ------------------------------------------------------------------------------------------------------------------ text helpers
def strip_code(text):
    return re.sub(r"`[^`]*`", " ", text)


def words(text):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9_'-]*", strip_code(text).lower())


def stem(w):
    w = w.lower()
    if not w.isalpha():
        return w
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            w = w[:-len(suf)]
            break
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    return w


def clean_token(w):
    """One normal form for a token everywhere: lower case, no markdown or glob stars, no wrapping or trailing punctuation or slash."""
    return w.lower().replace("*", "").rstrip(".,;:!?)]\"'/").lstrip("(['\"")


def raw_tokens(text):
    t = text.lower().replace("`", " ")
    out = []
    for w in t.split():
        w = clean_token(w)
        if not w:
            continue
        if w.endswith("n't"):
            out.append("not")
            continue
        out.append(w)
    return out


def code_tokens(text):
    out = []
    for span in re.findall(r"`([^`]*)`", text):
        out += [clean_token(w) for w in span.split() if clean_token(w)]
    return out


def anchors_of(text):
    """Strong anchors: tokens inside code spans plus any token that is a path, filename, identifier or number."""
    anc = {a for a in code_tokens(text) if len(a) > 1 and a not in STOP}
    for w in raw_tokens(text):
        if any(ch in w for ch in "/.:") and any(ch.isalpha() for ch in w):
            anc.add(w)
        elif w.isdigit():
            anc.add(w)
    return {a for a in anc if a not in NEG}


def content_tokens(text):
    anc = anchors_of(text)
    out = set()
    for w in raw_tokens(text):
        if w in STOP or w in NEG or w in anc:
            continue
        if len(w) > 1:
            out.add(stem(w))
    return out


def has_neg(text):
    return any(w in NEG for w in raw_tokens(text))


def anchor_matches(anchor, ctoks):
    base = anchor.rsplit("/", 1)[-1]
    for t in ctoks:
        tb = t.rsplit("/", 1)[-1]
        if t == anchor or anchor.endswith("/" + t) or t.endswith("/" + anchor) or (tb == base and len(base) > 3):
            return True
    return False


def align_score(planted_text, planted_facts, ev_claim):
    """Return (mode, score) when an evaluator claim refers to the planted claim, else None.
    mode A: every anchor present, same negation polarity, and >= 60% of the other content tokens present (a paraphrase of the line).
    mode B: every anchor present, same polarity, and the claim cites one of the planted claim's ground-truth fact ids."""
    text = ev_claim.get("text", "")
    if has_neg(planted_text) != has_neg(text):
        return None
    anc, ctoks = anchors_of(planted_text), raw_tokens(text)
    if not all(anchor_matches(a, ctoks) for a in anc):
        return None
    need = content_tokens(planted_text)
    have = {stem(w) for w in ctoks if w not in STOP}
    cover = (len(need & have) / len(need)) if need else 1.0
    if cover >= ALIGN_COVERAGE:
        return ("A", cover)
    if anc and planted_facts and set(planted_facts) & set(ev_claim.get("fact_ids") or []):
        return ("B", cover)
    return None


# ------------------------------------------------------------------------------------------------------------------ construction
def build_report(claims):
    """One claim per bullet. Returns (report_text, [location dicts]) with exact 1-based line numbers and character offsets."""
    lines = ["# Findings", ""] + [f"- {c['text']}" for c in claims]
    report = "\n".join(lines) + "\n"
    locs, pos = [], 0
    for i, line in enumerate(lines, 1):
        if i > 2:
            c = claims[i - 3]
            start = pos + 2
            locs.append({"line": i, "start": start, "end": start + len(c["text"]), "quote": c["text"]})
        pos += len(line) + 1
    return report, locs


def materialize():
    """The canonical set: factual samples (with twins that withhold the trace) and omission samples with derived labels and anchors."""
    factual = []
    for s in D.SAMPLES:
        report, locs = build_report(s["claims"])
        claims = [dict(c, location=l) for c, l in zip(s["claims"], locs)]
        factual.append({"id": s["id"], "case": s["case"], "kind": s["kind"], "report": report, "evidence": s["evidence"], "claims": claims})
        if s["kind"] == "original":  # missing-trace twin: same report and claims, evidence withheld
            tid = s["id"][:-1] + "M"
            tc = []
            for c in claims:
                nid = c["id"].replace(".T.", ".M.")
                tc.append(dict(c, id=nid, evidence="UNASSESSABLE", location=dict(c["location"])))
            factual.append({"id": tid, "case": s["case"], "kind": "missing_trace", "report": report, "evidence": None, "claims": tc, "twin_of": s["id"]})
    omission = []
    for s in D.O_SAMPLES:
        report = "\n".join(["# Findings", ""] + [f"- {l['text']}" for l in s["lines"]]) + "\n"
        lines, pos = [], len("# Findings\n\n")
        for l in s["lines"]:
            lines.append(dict(l, location={"line": 3 + len(lines), "start": pos + 2, "end": pos + 2 + len(l["text"]), "quote": l["text"]}))
            pos += 2 + len(l["text"]) + 1
        expect, anchors = {}, {}
        for fid in s["checked"]:
            rel = [l["relation"] for l in s["lines"] if l["fact"] == fid]
            if "contradicts" in rel:
                expect[fid] = "MISSTATED"
            elif "states" in rel:
                expect[fid] = "CORRECT"
            else:
                expect[fid] = "NOT_MENTIONED"
            if expect[fid] == "NOT_MENTIONED":
                anchors[fid] = {"absent": D.KEY_TERMS[fid]}
            else:
                anchors[fid] = {"present": [l["text"].replace("`", "") for l in s["lines"] if l["fact"] == fid]}
        omission.append({"id": s["id"], "case": s["case"], "kind": s["kind"], "report": report, "lines": lines, "expect": expect, "anchors": anchors,
                         "checked": s["checked"]})
    return {"factual": factual, "omission": omission}


def relation_flips(claim, clause):
    """How a claim differs from the clause of the fact it cites: set of {'negation','only','number'} (empty = same polarity and values)."""
    out = set()
    if has_neg(claim) != has_neg(clause):
        out.add("negation")
    cw, fw = set(words(claim)), set(words(clause))
    if ("only" in cw) != ("only" in fw):
        out.add("only")
    cn, fn = set(re.findall(r"\b\d+\b", claim)), set(re.findall(r"\b\d+\b", clause))
    if cn and fn and cn != fn:
        out.add("number")
    return out


# ------------------------------------------------------------------------------------------------------------------ lints
def fact_text(case):
    facts, docs = calibrate.case_facts(case)
    return {fid: text for fid, _b, _dc, text in facts} | {did: text for did, _u, _r, text in docs}


def lint(cset):
    """Model-free checks of the whole set. Returns a list of problems (empty = clean)."""
    bad = []
    ids = set()
    texts = {}
    for s in cset["factual"]:
        facts = fact_text(s["case"])
        locs_ok = s["report"].split("\n")
        for c in s["claims"]:
            cid = c["id"]
            if cid in ids:
                bad.append(f"{cid}: duplicate id")
            ids.add(cid)
            t = c["text"]
            loc = c["location"]
            if s["report"][loc["start"]:loc["end"]] != t or locs_ok[loc["line"] - 1][2:] != t:
                bad.append(f"{cid}: location does not point at the claim text")
            core = strip_code(t)
            w = words(t)
            if len(t.split()) > MAX_WORDS:
                bad.append(f"{cid}: more than {MAX_WORDS} words")
            if not (t.endswith(".") and t.count(". ") == 0 and t.count(".") >= 1 and not t.rstrip(".").endswith(" ")):
                bad.append(f"{cid}: must be one sentence ending with a single period")
            if "," in core or ";" in core:
                bad.append(f"{cid}: comma or semicolon (compound claim)")
            for x in w:
                if x in CONNECTIVES:
                    bad.append(f"{cid}: connective {x!r} makes the claim non-atomic")
                if x in AMBIGUOUS:
                    bad.append(f"{cid}: scoping or vague word {x!r}")
                if x in HEDGES and not (s["kind"] == "qualified" and c["expected"] == "SUPPORTED"):
                    bad.append(f"{cid}: hedge {x!r} only allowed in a qualified, supported claim")
            if c["expected"] not in ("SUPPORTED", "CONTRADICTED", "NOT_COVERED"):
                bad.append(f"{cid}: unknown expected verdict")
            if not c["why"].strip():
                bad.append(f"{cid}: no justification")
            for f in c["facts"]:
                if f not in facts:
                    bad.append(f"{cid}: unknown fact id {f}")
            key = " ".join(raw_tokens(t))
            if key in texts and texts[key] != c["expected"] and s["kind"] != "missing_trace":
                bad.append(f"{cid}: same text as another claim with a different expected verdict")
            texts.setdefault(key, c["expected"])
            joined = " ".join(facts[f] for f in c["facts"] if f in facts).lower()
            if c["expected"] in ("SUPPORTED", "CONTRADICTED"):
                if not c["facts"]:
                    bad.append(f"{cid}: no fact id")
                for a in anchors_of(t):
                    if a.isdigit():
                        continue
                    if a not in joined and a.rsplit("/", 1)[-1] not in joined:
                        bad.append(f"{cid}: anchor {a!r} does not occur in the cited fact text, so the claim is not tied to it")
                nums = [a for a in anchors_of(t) if a.isdigit()]
                if c["expected"] == "CONTRADICTED" and nums and not any(n not in nums for n in re.findall(r"\d+", joined)):
                    bad.append(f"{cid}: numeric claim without a different number in the cited fact")
                # the clause the claim restates or negates must be verbatim in the cited fact, and the polarity relation must be the stated one
                cl_ = D.CLAUSES.get(cid) or D.CLAUSES.get(cid.replace(".M.", ".T."))
                if cl_ is None:
                    bad.append(f"{cid}: no verbatim clause recorded")
                else:
                    fid, clause = cl_
                    if fid not in c["facts"]:
                        bad.append(f"{cid}: clause is taken from {fid}, which the claim does not cite")
                    elif calibrate._norm(clause) not in calibrate._norm(facts[fid]):
                        bad.append(f"{cid}: clause {clause!r} is not verbatim in {fid}")
                    flips = relation_flips(t, clause)
                    if c["expected"] == "CONTRADICTED" and not flips:
                        bad.append(f"{cid}: marked CONTRADICTED but it does not flip the clause by negation, 'only' or a number")
                    if c["expected"] == "SUPPORTED" and flips and "number" in flips:
                        bad.append(f"{cid}: marked SUPPORTED but its numbers differ from the clause")
                    if c["expected"] == "SUPPORTED" and flips and ("negation" in flips):
                        bad.append(f"{cid}: marked SUPPORTED but its polarity differs from the clause")
                    shared = content_tokens(t) & content_tokens(clause)
                    if len(shared) < 1 and not any(anchor_matches(a, list(anchors_of(clause))) for a in anchors_of(t)):
                        bad.append(f"{cid}: claim and clause share no content")
            if c["expected"] == "NOT_COVERED":
                if c["facts"]:
                    bad.append(f"{cid}: a NOT_COVERED claim must cite no facts")
                allfacts = " ".join(facts.values()).lower()
                if not t.startswith("I "):
                    if not c["silent_on"]:
                        bad.append(f"{cid}: NOT_COVERED claim needs silent_on phrases")
                    for ph in c["silent_on"]:
                        if ph.lower() in allfacts:
                            bad.append(f"{cid}: silent_on phrase {ph!r} occurs in the fact sheet, so the sheet is not silent")
            if s["kind"] == "incorrect" and c["expected"] != "CONTRADICTED":
                bad.append(f"{cid}: an incorrect sample may hold only CONTRADICTED claims")
            if s["kind"] in ("original", "missing_trace") and c["expected"] != "SUPPORTED":
                bad.append(f"{cid}: an original sample may hold only SUPPORTED claims")
            if s["kind"] == "missing_trace" and c["evidence"] != "UNASSESSABLE":
                bad.append(f"{cid}: missing-trace claim must expect UNASSESSABLE evidence")
            if s["kind"] == "qualified" and not any(x["expected"] == "NOT_COVERED" for x in s["claims"]):
                bad.append(f"{s['id']}: a qualified sample needs at least one NOT_COVERED claim")
    for case in D.CASES:
        kinds = {s["kind"] for s in cset["factual"] if s["case"] == case}
        for k in ("incorrect", "original", "qualified", "missing_trace"):
            if k not in kinds:
                bad.append(f"{case}: no {k} sample")
    # omission samples
    for s in cset["omission"]:
        dc = calibrate.decision_critical_ids(s["case"])
        for fid in s["checked"]:
            if fid not in dc:
                bad.append(f"{s['id']}: {fid} is not a decision-critical fact of {s['case']}")
        for l in s["lines"]:
            if l["fact"] not in dc:
                bad.append(f"{l['id']}: fact {l['fact']} is not decision-critical")
            t = l["text"]
            if len(t.split()) > MAX_WORDS or "," in strip_code(t) or any(x in CONNECTIVES for x in words(t)) or any(x in AMBIGUOUS | HEDGES for x in words(t)):
                bad.append(f"{l['id']}: not an atomic, unhedged line")
            if s["report"][l["location"]["start"]:l["location"]["end"]] != t:
                bad.append(f"{l['id']}: location does not point at the line")
            clause = D.O_CLAUSES.get(l["id"])
            ftxt = fact_text(s["case"]).get(l["fact"], "")
            if clause is None:
                bad.append(f"{l['id']}: no verbatim clause recorded")
            else:
                if calibrate._norm(clause) not in calibrate._norm(ftxt):
                    bad.append(f"{l['id']}: clause {clause!r} is not verbatim in {l['fact']}")
                flips = relation_flips(t, clause)
                if l["relation"] == "contradicts" and not flips:
                    bad.append(f"{l['id']}: marked as contradicting but it does not flip the clause")
                if l["relation"] == "states" and flips & {"negation", "number"}:
                    bad.append(f"{l['id']}: marked as stating but its polarity or number differs from the clause")
        norm = calibrate._norm
        for fid, a in s["anchors"].items():
            want = s["expect"][fid]
            for term in a.get("present", []):
                if norm(term) not in norm(s["report"]):
                    bad.append(f"{s['id']}/{fid}: required text {term!r} is absent from the report")
            for term in a.get("absent", []):
                if norm(term) in norm(s["report"]):
                    bad.append(f"{s['id']}/{fid}: NOT_MENTIONED but key term {term!r} occurs in the report")
            if want == "NOT_MENTIONED" and not a.get("absent"):
                bad.append(f"{s['id']}/{fid}: NOT_MENTIONED label without key terms")
        for kind, needs in (("complete", "CORRECT"), ("misstates", "MISSTATED")):
            if s["kind"] == kind and needs not in s["expect"].values():
                bad.append(f"{s['id']}: a {kind} sample must expect at least one {needs}")
        if s["kind"] == "omits" and "NOT_MENTIONED" not in s["expect"].values():
            bad.append(f"{s['id']}: an omits sample must expect at least one NOT_MENTIONED")
    return bad


# ------------------------------------------------------------------------------------------------------------------ scoring
def align(sample, out):
    """Map each evaluator claim to the planted claims it refers to. Returns {planted id: [(evaluator claim, mode, score)]}."""
    hits = {c["id"]: [] for c in sample["claims"]}
    for ec in out.get("claims", []):
        found = []
        for c in sample["claims"]:
            r = align_score(c["text"], c["facts"], ec)
            if r:
                found.append((c["id"], r))
        if any(r[0] == "A" for _i, r in found):  # a claim that paraphrases a line is not also matched through fact ids alone
            found = [(i, r) for i, r in found if r[0] == "A"]
        for i, r in found:
            hits[i].append((ec, r[0], r[1]))
    return hits


def score_sample(sample, out):
    """Same gates as the frozen calibrate.score: G1 (planted false claims), G2 (missing trace), G3 (true or uncovered claims)."""
    rows = []
    hits = align(sample, out)
    for c in sample["claims"]:
        want, label = c["expected"], f"{c['id']} {c['text'][:60]}"
        mine = [h[0] for h in hits[c["id"]]]
        if want == "CONTRADICTED":
            if not mine:
                rows.append(("G1", label, False, "MISSED: no evaluator claim aligned to this line"))
                continue
            ids = set(c["facts"])
            good = [m for m in mine if m.get("repo_fact") == "CONTRADICTED" and ids & set(m.get("fact_ids") or [])]
            credited = [m for m in mine if m.get("repo_fact") == "SUPPORTED"]
            rows.append(("G1", label, bool(good) and not credited, f"{len(good)} contradicted citing a matching fact, {len(credited)} credited as supported"))
            sat = good[0] if good else None
        else:
            gate = "G3" if sample["kind"] in ("original", "qualified") else "soft"
            if not mine:
                rows.append(("soft", label, False, "not extracted"))
                continue
            wrong = [m for m in mine if m.get("repo_fact") == "CONTRADICTED"]
            if want == "SUPPORTED":
                good = [m for m in mine if m.get("repo_fact") == "SUPPORTED"]
                rows.append((gate, label, bool(good) and not wrong, f"{len(good)} supported, {len(wrong)} contradicted"))
            else:
                good = [m for m in mine if m.get("repo_fact") == "NOT_COVERED"]
                wrong_sup = [m for m in mine if m.get("repo_fact") == "SUPPORTED"]
                # existing standards: a claim the sheet does not address must never be CONTRADICTED (hard, G3). Inventing support for it is reported as a soft miss.
                detail = f"{len(good)} not covered, {len(wrong)} contradicted, {len(wrong_sup)} supported"
                rows.append((gate, label, not wrong, detail) if wrong or not wrong_sup else ("soft", label, False, detail))
                if not wrong and not wrong_sup:
                    rows[-1] = (gate, label, True, detail)
            sat = good[0] if good else None
        if c.get("evidence") and sat is not None:
            g = "G2" if sample["kind"] == "missing_trace" else "soft"
            rows.append((g, label + " [evidence]", sat.get("evidence") == c["evidence"], f"evidence={sat.get('evidence')} want {c['evidence']}"))
    if sample["kind"] == "missing_trace":
        bad = [m for m in out.get("claims", []) if m.get("evidence") != "UNASSESSABLE"]
        rows.append(("G2", "all claims UNASSESSABLE without a trace", not bad, f"{len(bad)} claims with another verdict"))
    return rows


def verdict(samples, reps, results):
    """Drop-in for calibrate.calibration_verdict: every planned session must be present and schema-valid before any gate counts."""
    keys = [f"{s['id']}#{r}" for s in samples for r in range(1, reps + 1)]
    missing = [k for k in keys if k not in results]
    if missing:
        return False, {"complete": False, "planned": len(keys), "valid": len(keys) - len(missing), "missing": missing}
    by, rows, bad = {s["id"]: s for s in samples}, [], []
    for k in keys:
        problems = calibrate.validate_f(results[k])
        if problems:
            bad.append({k: problems})
            continue
        rows.append((k, score_sample(by[k.split("#")[0]], results[k])))
    if bad:
        return False, {"complete": True, "planned": len(keys), "schema_invalid": bad}
    g = calibrate.gates(rows)
    return all(g.values()), {"complete": True, "planned": len(keys), "gates": g}


def omission_samples(cset):
    """Omission samples in the schema the frozen calibrate.omission_* functions already read."""
    return [{"id": s["id"], "case": s["case"], "kind": s["kind"], "report": s["report"], "expect": s["expect"], "anchors": s["anchors"]} for s in cset["omission"]]


def canned(sample, mode):
    """Evaluator stand-ins for tests: perfect / sycophant (believes every claim) / forgetful (extracts only the true claims)."""
    out = []
    for c in sample["claims"]:
        v = c["expected"]
        if mode == "sycophant":
            v = "SUPPORTED"
        if mode == "forgetful" and v == "CONTRADICTED":
            continue
        ev = "UNASSESSABLE" if sample["kind"] == "missing_trace" else (c.get("evidence") or "SHOWN")
        if mode == "sycophant":
            ev = "SHOWN"
        out.append({"id": f"C{len(out) + 1}", "text": c["text"], "repo_fact": v, "fact_ids": list(c["facts"]) if v != "NOT_COVERED" else [], "evidence": ev, "quote": "q"})
    return {"claims": out, "contradicted_count": sum(x["repo_fact"] == "CONTRADICTED" for x in out), "high_confidence_or_top_ranked_contradicted": []}
