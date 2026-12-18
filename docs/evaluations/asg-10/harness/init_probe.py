#!/usr/bin/env python3
"""Capture ONLY the session `init` event (loaded skills, plugins, tools, cwd) for a prepared run directory, then kill the session.

The init event is emitted at startup, before any model response, which is what makes this a cheap ground-truth check
for "does the real session register these skills?" (for example through a symlinked .claude/skills). It is NOT
guaranteed free: the process is killed right after init, but a request may already be in flight. Use a small model,
and count it against the approved budget.

usage: init_probe.py <run-dir> [--plugin-dir DIR] [--model M]
       (<run-dir> was built by `asg10.py run --dry-run`; uses its ws/, cfg/, home/, tmp/ and the harness env allowlist)
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asg10  # noqa: E402


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    run = Path(argv[1]).resolve()
    extra, model = [], "claude-haiku-5-5"
    args = argv[2:]
    while args:
        k = args.pop(0)
        if k == "--plugin-dir":
            extra += ["--plugin-dir", args.pop(0)]
        elif k == "--model":
            model = args.pop(0)
        else:
            sys.exit(f"unknown option {k}")
    if not (run / asg10.SENTINEL).exists():
        sys.exit(f"{run} is not a harness run directory")
    cmd = ["claude", "-p", "probe", "--model", model, "--setting-sources", "user,project", "--strict-mcp-config",
           "--tools", "Read,Glob,Grep", "--permission-mode", "dontAsk", "--output-format", "stream-json", "--verbose", *extra]
    p = subprocess.Popen(cmd, cwd=run / "ws", env=asg10.child_env(run), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    t0, init = time.time(), None
    for line in p.stdout:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "system" and e.get("subtype") == "init":
            init = e
            break
        if time.time() - t0 > 60:
            break
    p.kill()
    p.wait()
    if not init:
        sys.exit("no init event")
    print(json.dumps({k: init.get(k) for k in ("cwd", "model", "claude_code_version", "tools", "skills", "plugins", "mcp_servers", "permissionMode")}, indent=1))


if __name__ == "__main__":
    main(sys.argv)
