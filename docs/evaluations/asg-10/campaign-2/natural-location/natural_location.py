#!/usr/bin/env python3
"""Deterministic passage identifiers for NATURAL reports (amendment 10). Offline; never calls a model.

A report is split into passages in document order. A passage is the unit an evaluator must account for:
  * each non-blank physical line is one passage, EXCEPT
  * an indented, non-bullet line directly under a list item continues that item (same passage),
  * a fenced code block (``` ... ```) is one passage,
  * headings (#...) and table separator rows (|---|) are structure, not passages (headings are reported as context),
  * blank lines separate nothing and are never passages.
IDs are P001, P002, ... by position, so the same text always gets the same IDs and no wording is ever used to match.

render_for_evaluator(report) puts "[Pnnn] " in front of each passage's first line and leaves everything else untouched, so
strip_markers(render_for_evaluator(r)) == r exactly (tested). Only the factual pass F receives the marked copy; U and O see
the original report.
"""
import json
import re
import sys
from pathlib import Path

BULLET = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
FENCE = re.compile(r"^\s*```")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
MARKER = re.compile(r"^\[(P\d{3,})\] ")


def segment(report):
    """Return (passages, lines). passages: list of {"id","start","end","text","kind","section"} (0-based inclusive line span)."""
    lines = report.split("\n")
    passages, section, i, in_item, indent = [], "", 0, False, 0

    def add(start, end, kind):
        passages.append({"id": f"P{len(passages) + 1:03d}", "start": start, "end": end, "kind": kind, "section": section,
                         "text": "\n".join(lines[start:end + 1])})

    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            in_item = False
        elif FENCE.match(ln):
            j = i + 1
            while j < len(lines) and not FENCE.match(lines[j]):
                j += 1
            add(i, min(j, len(lines) - 1), "code")
            i, in_item = min(j, len(lines) - 1), False
        elif HEADING.match(ln):
            section, in_item = ln.strip().lstrip("#").strip(), False
        elif TABLE_SEP.match(ln) and "|" in ln:
            pass
        elif in_item and not BULLET.match(ln) and (len(ln) - len(ln.lstrip())) > indent:
            passages[-1]["end"] = i
            passages[-1]["text"] = "\n".join(lines[passages[-1]["start"]:i + 1])
        else:
            m = BULLET.match(ln)
            in_item, indent = bool(m), (len(m.group(1)) if m else 0)
            add(i, i, "item" if m else "row" if ln.lstrip().startswith("|") else "line")
        i += 1
    return passages, lines


def render_for_evaluator(report):
    passages, lines = segment(report)
    for p in passages:
        lines[p["start"]] = f"[{p['id']}] {lines[p['start']]}"
    return "\n".join(lines)


def strip_markers(marked):
    return "\n".join(MARKER.sub("", ln, count=1) for ln in marked.split("\n"))


def validate_locations(out, passages):
    """Accounting check for one pass-F output on a natural report. Returns a list of problems (empty = complete).
    Every claim names exactly one real passage; several claims may share a passage; every passage is either the location of
    at least one claim or listed in `no_claim_locations`, never both; nothing is unknown or duplicated."""
    ids = {p["id"] for p in passages}
    problems = []
    if not isinstance(out, dict):
        return ["output is not an object"]
    at = {}
    for i, c in enumerate(out.get("claims", [])):
        loc = c.get("location") if isinstance(c, dict) else None
        if not isinstance(loc, str) or loc not in ids:
            problems.append(f"claim {i}: unknown or missing location {loc!r}")
        else:
            at.setdefault(loc, []).append(i)
    none = out.get("no_claim_locations")
    if not isinstance(none, list) or not all(isinstance(x, str) for x in none):
        return problems + ["no_claim_locations missing or not a list of strings"]
    if len(none) != len(set(none)):
        problems.append("duplicate entries in no_claim_locations")
    for x in set(none):
        if x not in ids:
            problems.append(f"no_claim_locations: unknown location {x!r}")
        if x in at:
            problems.append(f"{x}: listed both as having claims and as having none")
    missing = sorted(ids - set(at) - set(none))
    if missing:
        problems.append(f"{len(missing)} passage(s) not accounted for, first: {missing[:5]}")
    return problems


_STOP = set("a an and are as at be by can for from has have in is it its no not of on or so that the there this to was were with you your if then than "
            "will would may must does do did only any all each other into out up per via when what which who how also".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9_./:-]+", re.sub(r"[`*_]", " ", text.lower())) if w not in _STOP and len(w) > 1}


def binding(claim_text, passage_text):
    """Share of the claim's content words that occur in the passage (0..1). A diagnostic for 'claim text matches its location';
    it is never used to assign or change a verdict."""
    cw = words(claim_text)
    return len(cw & words(passage_text)) / len(cw) if cw else 0.0


def main():
    args = sys.argv[1:]
    if len(args) != 2 or args[0] not in ("passages", "render"):
        sys.exit("usage: natural_location.py passages|render REPORT.md")
    report = Path(args[1]).read_text(encoding="utf-8")
    if args[0] == "render":
        sys.stdout.write(render_for_evaluator(report))
    else:
        print(json.dumps(segment(report)[0], indent=1))


if __name__ == "__main__":
    main()
