#!/usr/bin/env python3
"""Verify reviewer-only facts against pinned git objects. Read-only; executes nothing from the repos.

usage: verify_public_facts.py <facts.json> <name>=<path-to-git-dir> [<name>=<path> ...] [--json out.json]

Each <path> is a git working copy or bare repo holding the pinned commit. The script first checks that the
pinned SHA exists there, then evaluates every fact for the supplied repos with git plumbing only
(ls-tree / cat-file / show), so symlinks are inspected as objects and never followed.
Exit 0 only if every evaluated fact holds.
"""
import fnmatch
import json
import re
import subprocess
import sys


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    return p.returncode, p.stdout


class Repo:
    def __init__(self, path, sha):
        self.path, self.sha = path, sha
        rc, _ = git(path, "cat-file", "-e", f"{sha}^{{commit}}")
        if rc:
            raise SystemExit(f"{path}: pinned commit {sha} not present")
        _, out = git(path, "ls-tree", "-r", "-t", "--full-tree", sha)
        self.entries = {}
        for line in out.decode("utf-8", "replace").splitlines():
            meta, name = line.split("\t", 1)
            mode, typ, oid = meta.split()
            self.entries[name] = (mode, typ, oid)

    def blob(self, path):
        ent = self.entries.get(path)
        if not ent or ent[1] != "blob":
            return None
        _, out = git(self.path, "cat-file", "-p", ent[2])
        return out


def glob_match(pattern, name):
    # '*' = one path segment, '**/' = any depth (including none)
    rx = re.escape(pattern).replace(r"\*\*/", "(?:.*/)?").replace(r"\*", "[^/]*")
    return re.fullmatch(rx, name) is not None


def evaluate(repo, f):
    c = f["check"]
    if c == "exists":
        got = f["path"] in repo.entries
    elif c == "absent":
        got = f["path"] not in repo.entries
    elif c == "mode":
        got = repo.entries.get(f["path"], (None,))[0]
    elif c == "symlink_target":
        ent = repo.entries.get(f["path"])
        got = repo.blob(f["path"]).decode() if ent and ent[0] == "120000" else None
    elif c == "line_count":
        b = repo.blob(f["path"])
        got = None if b is None else b.count(b"\n") + (0 if b.endswith(b"\n") or not b else 1)
    elif c == "blob_equals":
        b = repo.blob(f["path"])
        got = None if b is None else b.decode("utf-8", "replace")
    elif c == "blob_contains_all":
        b = repo.blob(f["path"])
        text = "" if b is None else b.decode("utf-8", "replace")
        got = [s for s in f["expect"] if s in text]
        return got == f["expect"], got
    elif c == "count_matching":
        got = sum(1 for n, e in repo.entries.items() if e[1] == "blob" and glob_match(f["glob"], n))
    elif c == "count_prefix":
        got = sum(1 for n in repo.entries if n.startswith(f["prefix"]))
    elif c == "children_equal":
        pre = f["path"].rstrip("/") + "/"
        got = sorted({n[len(pre):].split("/")[0] for n in repo.entries if n.startswith(pre)})
        return got == sorted(f["expect"]), got
    else:
        raise SystemExit(f"unknown check {c}")
    return got == f["expect"], got


def main(argv):
    args = argv[1:]
    out_path = None
    if "--json" in args:
        i = args.index("--json")
        out_path = args[i + 1]
        del args[i:i + 2]
    if len(args) < 2:
        sys.exit(__doc__)
    spec = json.load(open(args[0]))
    paths = dict(a.split("=", 1) for a in args[1:])
    repos = {n: Repo(p, spec["repos"][n]["sha"]) for n, p in paths.items()}
    results, bad = [], 0
    for f in spec["facts"]:
        if f["repo"] not in repos:
            continue
        ok, got = evaluate(repos[f["repo"]], f)
        bad += not ok
        results.append({"id": f["id"], "ok": ok, "expect": f["expect"], "observed": got, "meaning": f["meaning"]})
        print(f"{'PASS' if ok else 'FAIL'} {f['id']:6} observed={got!r:<28} {f['meaning']}")
    print(f"\n{len(results) - bad}/{len(results)} facts hold at pinned SHAs")
    if out_path:
        json.dump({"shas": {n: r.sha for n, r in repos.items()}, "results": results}, open(out_path, "w"), indent=1)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv)
