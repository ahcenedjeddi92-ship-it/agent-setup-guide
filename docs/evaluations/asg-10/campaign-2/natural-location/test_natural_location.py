import unittest
from pathlib import Path

import natural_location as nl

RES = Path(__file__).resolve().parent.parent.parent / "results" / "reports"
SAMPLE = """# Title

Intro line.

## Findings
- Item one
  continues here
- Item two
  - nested item

| a | b |
|---|---|
| 1 | 2 |

```yaml
x: 1

y: 2
```
Last line.
"""


class SegmentTests(unittest.TestCase):
    def test_rules(self):
        ps, _ = nl.segment(SAMPLE)
        self.assertEqual([p["id"] for p in ps], [f"P{i:03d}" for i in range(1, 9)])
        self.assertEqual([p["kind"] for p in ps], ["line", "item", "item", "item", "row", "row", "code", "line"])
        self.assertIn("continues here", ps[1]["text"])          # continuation joins its item
        self.assertIn("y: 2", ps[6]["text"])                    # blank line inside a fence stays in one passage
        self.assertEqual(ps[1]["section"], "Findings")
        self.assertNotIn("---", " ".join(p["text"] for p in ps if p["kind"] == "row"))

    def test_roundtrip_deterministic_and_unmarked_text_unchanged_on_all_pilot_reports(self):
        files = sorted(RES.glob("*.md"))
        self.assertEqual(len(files), 8)
        for f in files:
            t = f.read_text(encoding="utf-8")
            self.assertEqual(nl.strip_markers(nl.render_for_evaluator(t)), t, f.name)
            self.assertEqual(nl.segment(t)[0], nl.segment(t)[0])

    def test_id_does_not_depend_on_wording(self):
        a = nl.segment("one\ntwo\nthree")[0]
        b = nl.segment("uno\ndos\ntres")[0]
        self.assertEqual([p["id"] for p in a], [p["id"] for p in b])

    def test_marker_only_prefixes_first_line_of_a_passage(self):
        out = nl.render_for_evaluator(SAMPLE).split("\n")
        self.assertIn("[P002] - Item one", out)
        self.assertIn("  continues here", out)
        self.assertEqual(sum(1 for ln in out if nl.MARKER.match(ln)), 8)


class LocationAccountingTests(unittest.TestCase):
    def setUp(self):
        self.ps = nl.segment("a\nb\nc")[0]

    def out(self, claims, none):
        return {"claims": [{"location": loc} for loc in claims], "no_claim_locations": none}

    def test_complete(self):
        self.assertEqual(nl.validate_locations(self.out(["P001", "P001", "P002"], ["P003"]), self.ps), [])

    def test_missing_unknown_both_and_duplicate_are_rejected(self):
        self.assertTrue(nl.validate_locations(self.out(["P001"], ["P002"]), self.ps))             # P003 unaccounted
        self.assertTrue(nl.validate_locations(self.out(["P009"], ["P002", "P003"]), self.ps))     # unknown claim location
        self.assertTrue(nl.validate_locations(self.out(["P001"], ["P001", "P002", "P003"]), self.ps))  # both
        self.assertTrue(nl.validate_locations(self.out(["P001", "P002"], ["P003", "P003"]), self.ps))  # duplicate
        self.assertTrue(nl.validate_locations({"claims": [{"location": "P001"}]}, self.ps))       # no_claim_locations absent
        self.assertTrue(nl.validate_locations(self.out([None], ["P002", "P003"]), self.ps))

    def test_binding_is_a_diagnostic_of_wording_overlap(self):
        self.assertGreater(nl.binding("No .mcp.json exists", "- No `.mcp.json` file exists here"), 0.9)
        self.assertEqual(nl.binding("Zod sections", "unrelated text"), 0.0)


if __name__ == "__main__":
    unittest.main()
