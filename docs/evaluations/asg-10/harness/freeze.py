#!/usr/bin/env python3
"""Freeze the experimental conditions of a campaign: hash every file that defines them, and refuse to run if any changed.

`create` writes a manifest of sha256 digests (harness code, prompts, evaluator prompts, calibration samples, reviewer facts,
the campaign config including its pins and seed, the experimental variant, and the production skill). `verify` recomputes
and fails on any difference, addition to a frozen directory, or missing file. campaign.py verifies before every paid stage
and binds the manifest digest into the persistent ledger, so a resumed campaign cannot silently run under different conditions.

Tests and documentation are deliberately not frozen: they do not define the conditions.
usage: freeze.py create --config <arms.json> --out <freeze.json>
       freeze.py verify --manifest <freeze.json>
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASG = HERE.parent
REPO = ASG.parent.parent.parent
FILES = ["harness/*.py", "harness/prompts/*", "reviewer/*", "calibration/*.py", "calibration/*.json", "campaign-2/arms.json",
         "campaign-2/variant/**/SKILL.md"]
EXTRA = [".claude/skills/agent-setup-inspect/SKILL.md"]  # the production skill, relative to the repository root


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def collect(root=ASG, repo=REPO):
    out = {}
    for pat in FILES:
        for p in sorted(Path(root).glob(pat)):
            if p.is_file() and "__pycache__" not in p.parts:
                out[str(p.relative_to(root))] = sha(p)
    for e in EXTRA:
        if (Path(repo) / e).is_file():
            out[f"repo:{e}"] = sha(Path(repo) / e)
    return out


def digest(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def create(config, out, root=ASG, repo=REPO):
    cfg = json.loads(Path(config).read_text())
    files = collect(root, repo)
    manifest = {"name": cfg.get("campaign", {}).get("name"), "seed": cfg.get("campaign", {}).get("seed"),
                "pins": {a: v.get("source") for a, v in cfg["arms"].items() if v.get("source")}, "files": files, "digest": digest(files)}
    Path(out).write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return manifest


def verify(manifest_path, root=ASG, repo=REPO):
    """Return (ok, problems, digest). A frozen file that changed, vanished or appeared is a problem."""
    m = json.loads(Path(manifest_path).read_text())
    now = collect(root, repo)
    problems = [f"changed: {k}" for k in m["files"] if k in now and now[k] != m["files"][k]]
    problems += [f"missing: {k}" for k in m["files"] if k not in now]
    problems += [f"unfrozen file added: {k}" for k in now if k not in m["files"]]
    if digest(m["files"]) != m["digest"]:
        problems.append("manifest digest does not match its own file list")
    return (not problems), problems, m["digest"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create")
    c.add_argument("--config", required=True)
    c.add_argument("--out", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--manifest", required=True)
    a = ap.parse_args()
    if a.cmd == "create":
        m = create(a.config, a.out)
        print(f"froze {len(m['files'])} files; digest {m['digest']}")
    else:
        ok, problems, d = verify(a.manifest)
        print("FROZEN CONDITIONS INTACT" if ok else "FROZEN CONDITIONS CHANGED:\n  " + "\n  ".join(problems), d)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
