"""Offline tests for asg10.py using a stub `claude`. No network, no model calls, no cost.

run: python3 -I -m unittest discover -s docs/evaluations/asg-10/harness/tests -v
(needs `git`; the fixture generator and harness are imported from the parent directory)
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import asg10  # noqa: E402

STUB = '''#!{py}
import json, os, sys
cwd = os.getcwd()
work = os.path.abspath(os.path.join(cwd, "..", "..", ".."))
out = os.path.abspath(os.path.join(cwd, "..", "out"))
open(os.path.join(out, "stub-env.json"), "w").write(json.dumps(dict(os.environ)))
if os.path.exists(os.path.join(work, "STUB_MUTATE")):
    open(os.path.join(cwd, "mutated.txt"), "w").write("x")
cost = float(open(os.path.join(work, "STUB_COST")).read()) if os.path.exists(os.path.join(work, "STUB_COST")) else 0.1
ev = [{{"type": "system", "subtype": "init", "cwd": cwd, "model": "stub", "tools": ["Read"], "skills": [], "plugins": []}},
      {{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "id": "t1", "name": "Read", "input": {{"file_path": cwd + "/CLAUDE.md"}}}}]}}}},
      {{"type": "user", "message": {{"content": [{{"type": "tool_result", "tool_use_id": "t1", "content": "hello world"}}]}}}},
      {{"type": "result", "subtype": "success", "is_error": False, "num_turns": 2, "duration_ms": 5, "total_cost_usd": cost, "permission_denials": []}}]
for e in ev: print(json.dumps(e))
'''


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name).resolve()
        stub = self.work / "claude-stub"
        stub.write_text(STUB.format(py=sys.executable))
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
        os.environ["ASG10_CLAUDE"] = str(stub)
        self.cfg = json.loads((HERE.parent / "arms.json").read_text())
        self.sources = self.work / "sources"
        self.sources.mkdir()

    def tearDown(self):
        os.environ.pop("ASG10_CLAUDE", None)
        self.tmp.cleanup()


class PathSafety(Base):
    def test_ids(self):
        for bad in ["../x", "A", "", "a/b", "-x", "x" * 60, "a b"]:
            with self.assertRaises(SystemExit, msg=bad):
                asg10.check_id("case", bad)
        self.assertEqual(asg10.check_id("case", "ledgerleaf"), "ledgerleaf")

    def test_work_root(self):
        for bad in ["relative/dir", "/", str(Path.home()), str(self.work / "missing")]:
            with self.assertRaises(SystemExit, msg=bad):
                asg10.work_root(bad)
        self.assertEqual(asg10.work_root(str(self.work)), self.work)

    def test_rmtree_guards(self):
        (self.work / "runs").mkdir()
        outside = self.work / "outside"
        outside.mkdir()
        (outside / asg10.SENTINEL).write_text("x")
        with self.assertRaises(SystemExit):  # sentinel present but not under runs/
            asg10.safe_rmtree(outside, self.work)
        nosent = self.work / "runs" / "a"
        nosent.mkdir()
        with self.assertRaises(SystemExit):  # under runs/ but no sentinel
            asg10.safe_rmtree(nosent, self.work)
        ok = self.work / "runs" / "b"
        ok.mkdir()
        (ok / asg10.SENTINEL).write_text("x")
        asg10.safe_rmtree(ok, self.work)
        self.assertFalse(ok.exists())
        with self.assertRaises(SystemExit):  # the runs root itself
            (self.work / "runs" / asg10.SENTINEL).write_text("x")
            asg10.safe_rmtree(self.work / "runs", self.work)

    def test_symlink_escape_is_not_followed(self):
        (self.work / "runs").mkdir()
        victim = self.work / "victim"
        victim.mkdir()
        (victim / asg10.SENTINEL).write_text("x")
        (victim / "keep.txt").write_text("keep")
        os.symlink(victim, self.work / "runs" / "link")
        with self.assertRaises(SystemExit):
            asg10.safe_rmtree(self.work / "runs" / "link", self.work)
        self.assertTrue((victim / "keep.txt").exists())


class Hashing(Base):
    def test_oids_match_git(self):
        d = self.work / "t"
        (d / "sub").mkdir(parents=True)
        (d / "a.txt").write_bytes(b"hello\n")
        (d / "sub" / "b.txt").write_bytes(b"")
        os.symlink("../skills", d / "sub" / "link")
        got = asg10.tree_oids(d)
        want = {"a.txt": subprocess.run(["git", "hash-object", "--stdin"], input=b"hello\n", capture_output=True).stdout.decode().strip(),
                "sub/b.txt": subprocess.run(["git", "hash-object", "--stdin"], input=b"", capture_output=True).stdout.decode().strip(),
                "sub/link": subprocess.run(["git", "hash-object", "--stdin"], input=b"../skills", capture_output=True).stdout.decode().strip()}
        self.assertEqual(got, want)

    def test_tree_hash_sees_symlink_retarget_and_ignores_git(self):
        d = self.work / "t"
        d.mkdir()
        os.symlink("x", d / "l")
        h1 = asg10.tree_hash(d)
        (d / ".git").mkdir()
        (d / ".git" / "junk").write_text("1")
        self.assertEqual(h1, asg10.tree_hash(d))
        os.unlink(d / "l")
        os.symlink("y", d / "l")
        self.assertNotEqual(h1, asg10.tree_hash(d))


class Execution(Base):
    def run_arm(self, rep=1):
        return asg10.run_one(self.work, self.sources, self.cfg, "ledgerleaf", "C", rep, False)

    def test_env_allowlist_blocks_secrets_and_disposable_home(self):
        planted = {"GH_TOKEN": "gh-secret", "GITHUB_TOKEN": "gh2", "AWS_SECRET_ACCESS_KEY": "aws", "CLOUDSDK_AUTH_ACCESS_TOKEN": "g",
                   "CLAUDE_CODE_REMOTE": "true", "CLAUDE_CODE_SYNC_SKILLS": "1", "OPENAI_API_KEY": "o"}
        os.environ.update(planted)
        try:
            self.run_arm()
        finally:
            for k in planted:
                os.environ.pop(k, None)
        env = json.loads((self.work / "runs" / "ledgerleaf-c-r1" / "out" / "stub-env.json").read_text())
        for k in planted:
            self.assertNotIn(k, env, k)
        run = self.work / "runs" / "ledgerleaf-c-r1"
        self.assertEqual(env["HOME"], str(run / "home"))
        self.assertEqual(env["CLAUDE_CONFIG_DIR"], str(run / "cfg"))
        self.assertTrue(env["TMPDIR"].startswith(str(run)))

    def test_prompt_and_argv(self):
        meta, cost = self.run_arm()
        self.assertIn("test instructions across directories", meta["prompt"])
        self.assertNotIn("{QUESTION}", meta["prompt"])
        a = meta["argv_without_prompt"]
        self.assertIn("--max-budget-usd", a)
        self.assertEqual(a[a.index("--tools") + 1], "Read,Glob,Grep,WebFetch,WebSearch")
        self.assertNotIn("Bash", a[a.index("--tools") + 1])
        self.assertAlmostEqual(cost, 0.1)
        self.assertTrue(meta["workspace_unchanged"])
        self.assertEqual(meta["summary"]["tool_calls"], {"Read": 1})

    def test_mutation_is_detected(self):
        (self.work / "STUB_MUTATE").write_text("1")
        meta, _ = self.run_arm()
        self.assertFalse(meta["workspace_unchanged"])

    def test_snapshot_is_fresh_per_run(self):
        self.run_arm(1)
        (self.work / "STUB_MUTATE").write_text("1")
        self.run_arm(2)
        self.assertFalse((self.work / "snapshots" / "ledgerleaf" / "mutated.txt").exists())
        self.assertFalse((self.work / "runs" / "ledgerleaf-c-r1" / "ws" / "mutated.txt").exists())

    def test_ledgerleaf_fixture_has_no_claude_config(self):
        self.run_arm()
        ws = self.work / "runs" / "ledgerleaf-c-r1" / "ws"
        names = {p.name for p in ws.rglob("*")}
        self.assertFalse({".claude", ".mcp.json", "settings.json"} & names)
        self.assertTrue((ws / "services" / "web" / "AGENTS.md").exists())
        self.assertFalse((ws / "services" / "web" / "CLAUDE.md").exists())

    def test_evidence_keeps_result_excerpt(self):
        self.run_arm()
        ns = type("A", (), {"work": str(self.work), "case": "ledgerleaf", "arm": "C", "rep": 1})
        asg10.cmd_evidence(ns)
        text = (self.work / "runs" / "ledgerleaf-c-r1" / "out" / "evidence.md").read_text()
        self.assertIn("hello world", text)
        self.assertIn("<workspace>/CLAUDE.md", text)


class ApprovalGate(Base):
    def args(self, **kw):
        base = dict(work=str(self.work), sources=str(self.sources), cases=["ledgerleaf"], arms=["C"], reps=3, approval_file=None, dry_run=False)
        base.update(kw)
        return type("A", (), base)

    def test_refuses_without_approval_file(self):
        with self.assertRaises(SystemExit):
            asg10.cmd_run(self.args())
        with self.assertRaises(SystemExit):
            asg10.load_approval(self.work / "nope.json")
        bad = self.work / "bad.json"
        bad.write_text('{"approved_usd": "lots"}')
        with self.assertRaises(SystemExit):
            asg10.load_approval(bad)
        bad.write_text('{"approved_usd": 0}')
        with self.assertRaises(SystemExit):
            asg10.load_approval(bad)

    def test_cap_below_per_session_budget_starts_nothing(self):
        ap = self.work / "a.json"
        ap.write_text('{"approved_usd": 0.5}')
        asg10.cmd_run(self.args(approval_file=str(ap)))
        self.assertFalse((self.work / "runs").exists() and any((self.work / "runs").iterdir()))

    def test_stops_before_a_run_that_could_exceed_cap(self):
        (self.work / "STUB_COST").write_text("0.40")
        ap = self.work / "a.json"
        ap.write_text('{"approved_usd": 1.0, "approved_by": "test"}')
        asg10.cmd_run(self.args(approval_file=str(ap)))
        led = json.loads((self.work / "ledger.json").read_text())
        self.assertEqual(len(led["runs"]), 1)  # 0 + 0.75 <= 1.0 runs; 0.40 + 0.75 > 1.0 stops
        self.assertAlmostEqual(led["spent_usd"], 0.4)

    def test_shuffle_is_seeded_and_recorded(self):
        (self.work / "STUB_COST").write_text("0.01")
        ap = self.work / "a.json"
        ap.write_text('{"approved_usd": 50}')
        orders = []
        for _ in range(2):
            asg10.cmd_run(self.args(approval_file=str(ap), arms=["C"], reps=6, shuffle_seed=7))
            orders.append(json.loads((self.work / "ledger.json").read_text())["planned_order"])
        self.assertEqual(orders[0], orders[1])  # same seed, same order
        self.assertEqual(sorted(x[2] for x in orders[0]), [1, 2, 3, 4, 5, 6])
        self.assertNotEqual([x[2] for x in orders[0]], [1, 2, 3, 4, 5, 6])  # actually shuffled

    def test_dry_run_launches_nothing_and_needs_no_approval(self):
        asg10.cmd_run(self.args(dry_run=True))
        run = self.work / "runs" / "ledgerleaf-c-r1"
        self.assertTrue((run / "out" / "meta.json").exists())
        self.assertFalse((run / "out" / "trace.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
