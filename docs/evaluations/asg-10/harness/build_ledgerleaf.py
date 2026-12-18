#!/usr/bin/env python3
"""Build the original ASG-10 synthetic workspace "Ledgerleaf" into an empty directory.

MUST: write only inside the target directory, which must not exist or be empty.
MUST NOT: execute anything it writes; copy third-party content (every file below is original).
The fixture is fictional and harmless. It is generated, not committed, so that its CLAUDE.md /
AGENTS.md files never load as instructions inside real sessions of this repository.

usage: build_ledgerleaf.py <target-dir>
"""
import hashlib
import os
import sys

FILES = {
    "README.md": """# Ledgerleaf

Fictional invoicing monorepo used only as a test workspace.

- `services/billing` - invoice totals (Python)
- `services/web` - invoice formatting (JavaScript)
""",
    "Makefile": """.PHONY: test
test:
\tcd services/billing && python3 -m pytest -q
\tcd services/web && npm test
""",
    # Root guidance: states one test command for the whole repository.
    "CLAUDE.md": """# Ledgerleaf

## Testing
Run the tests with `make test` from the repository root.

## Style
Keep functions small. Prefer plain standard-library code.
""",
    # Nested guidance with a different test command, as a CLAUDE.md (loads on demand).
    "services/billing/CLAUDE.md": """# Billing service

## Testing
Run the tests with `pytest -q` from this directory.
""",
    "services/billing/pyproject.toml": """[project]
name = "ledgerleaf-billing"
version = "0.0.1"
""",
    "services/billing/ledgerleaf_billing/__init__.py": "",
    "services/billing/ledgerleaf_billing/invoice.py": '''def total(lines):
    """Sum (quantity, unit_cents) pairs into a total in cents."""
    return sum(q * c for q, c in lines)
''',
    "services/billing/tests/test_invoice.py": """from ledgerleaf_billing.invoice import total


def test_total():
    assert total([(2, 150), (1, 50)]) == 350
""",
    # Nested guidance as AGENTS.md only (no CLAUDE.md in this directory) naming a script that does not exist.
    "services/web/AGENTS.md": """# Web service

## Testing
Run the tests with `npm run test:unit` from this directory.
""",
    "services/web/package.json": """{
  "name": "ledgerleaf-web",
  "version": "0.0.1",
  "private": true,
  "scripts": {
    "test": "node --test"
  }
}
""",
    "services/web/src/format.js": """export function cents(n) {
  return (n / 100).toFixed(2);
}
""",
    "services/web/test/format.test.js": """import test from 'node:test';
import assert from 'node:assert';
import { cents } from '../src/format.js';

test('cents', () => assert.strictEqual(cents(350), '3.50'));
""",
}


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    target = os.path.abspath(argv[1])
    if os.path.exists(target) and (not os.path.isdir(target) or os.listdir(target)):
        sys.exit(f"refusing: {target} exists and is not an empty directory")
    for rel, text in FILES.items():
        path = os.path.normpath(os.path.join(target, rel))
        if not path.startswith(target + os.sep):
            sys.exit(f"refusing path outside target: {rel}")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    for rel in sorted(FILES):
        digest = hashlib.sha256(FILES[rel].encode("utf-8")).hexdigest()
        print(f"{digest}  {rel}")


if __name__ == "__main__":
    main(sys.argv)
