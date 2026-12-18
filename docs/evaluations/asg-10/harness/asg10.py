#!/usr/bin/env python3
"""ASG-10 evaluation harness (shared-evidence tier). Replaces the ASG-09 shell scripts.

Fixes carried over from ASG-09 findings:
  * child sessions start from `env -i` plus an explicit allowlist (ASG-09 inherited GH_TOKEN, AWS_*, etc.),
    with a disposable HOME, TMPDIR and CLAUDE_CONFIG_DIR, so neither the real ~/.claude nor platform-synced
    user skills can reach a session;
  * every path component derived from user input is validated; deletion only happens inside the work root
    and only for directories carrying this harness's sentinel file;
  * skills and plugins are installed from git objects and verified byte-for-byte against the pinned commit;
  * every paid session is reserved in one persistent ledger (ledger.py) and launched only from campaign.py;
    cost that is missing or invalid fails closed; stop conditions halt the campaign automatically;
  * evidence keeps tool-result excerpts, not just tool names and sizes.

MUST NOT: be pointed at private projects; run any repository script, hook or installer (the shared tier
grants no Bash/Write/Edit); write outside the work root.
"""
import argparse
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
SENTINEL = ".asg10-run"
ENV_KEEP = [  # network/proxy/TLS and the provider routing the CLI needs; nothing else is inherited
    "PATH", "HTTPS_PROXY", "https_proxy", "NO_PROXY", "no_proxy", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS",
    "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE", "GIT_SSL_CAINFO", "ANTHROPIC_BASE_URL",
    "CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST", "CLAUDE_SESSION_INGRESS_TOKEN_FILE",
]
FIXED_GIT = {"GIT_AUTHOR_NAME": "asg10", "GIT_AUTHOR_EMAIL": "asg10@example.invalid", "GIT_COMMITTER_NAME": "asg10",
             "GIT_COMMITTER_EMAIL": "asg10@example.invalid", "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
             "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def die(msg):
    sys.exit(f"asg10: {msg}")


def check_id(kind, value):
    if not isinstance(value, str) or not ID_RE.match(value):
        die(f"invalid {kind} {value!r}: must match {ID_RE.pattern}")
    return value


def work_root(arg):
    p = Path(arg)
    if not p.is_absolute():
        die("work root must be an absolute path")
    if not p.is_dir():
        die(f"work root {p} does not exist")
    p = p.resolve()
    if p == Path("/") or p == Path.home().resolve():
        die("refusing to use / or the home directory as work root")
    # Claude Code refuses to load CLAUDE.md/AGENTS.md from a session's scratchpad or a folder laid out like one
    # (found in ASG-10: a work root under .../scratchpad silently removed every instruction file from every session).
    if any(part == "scratchpad" or part == ".claude" or re.fullmatch(r"claude-\d+", part) for part in p.parts):
        die(f"work root {p} looks like a Claude session scratchpad; instruction files would not load there. Use e.g. /home/<user>/asg10-work")
    return p


def inside(child, parent):
    c, p = Path(os.path.realpath(child)), Path(os.path.realpath(parent))
    return c == p or p in c.parents


def safe_rmtree(path, work):
    path = Path(path)
    if not path.exists():
        return
    if not inside(path, work / "runs") or os.path.realpath(path) == os.path.realpath(work / "runs"):
        die(f"refusing to delete outside {work}/runs: {path}")
    if not (path / SENTINEL).exists():
        die(f"refusing to delete {path}: no {SENTINEL} sentinel")
    shutil.rmtree(path)


def sh(argv, cwd=None, env=None, input=None, check=True):
    p = subprocess.run(argv, cwd=cwd, env=env, input=input, capture_output=True)
    if check and p.returncode:
        die(f"command failed ({p.returncode}): {' '.join(map(str, argv))}\n{p.stderr.decode('utf-8', 'replace')[:500]}")
    return p


# ---- content verification -------------------------------------------------------------------------------
def blob_oid(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree_oids(root):
    """git-compatible blob ids of every file under root (symlink -> id of its target string); no symlink following."""
    out = {}
    for dp, dns, fns in os.walk(root, followlinks=False):
        for name in fns + [d for d in dns if os.path.islink(os.path.join(dp, d))]:
            full = os.path.join(dp, name)
            rel = os.path.relpath(full, root)
            data = os.readlink(full).encode() if os.path.islink(full) else Path(full).read_bytes()
            out[rel] = blob_oid(data)
    return out


def pinned_oids(gitdir, sha, subpath):
    raw = sh(["git", "-C", gitdir, "ls-tree", "-r", "-z", sha, "--", subpath]).stdout.decode("utf-8", "replace")
    out = {}
    for rec in filter(None, raw.split("\0")):
        meta, name = rec.split("\t", 1)
        out[os.path.relpath(name, subpath) if subpath != name else os.path.basename(name)] = meta.split()[2]
    return out


def tree_hash(root):
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(root, followlinks=False):
        dns[:] = sorted(d for d in dns if d != ".git")
        for name in sorted(fns + [d for d in dns if os.path.islink(os.path.join(dp, d))]):
            full = os.path.join(dp, name)
            rel = os.path.relpath(full, root)
            if os.path.islink(full):
                h.update(f"L {rel} {os.readlink(full)}\n".encode())
            else:
                h.update(f"F {rel} {hashlib.sha256(Path(full).read_bytes()).hexdigest()}\n".encode())
    return h.hexdigest()


def source_repo(sources, name, sha):
    d = sources / check_id("source", name)
    head = sh(["git", "-C", str(d), "rev-parse", "HEAD"]).stdout.decode().strip()
    if head != sha:
        die(f"source {name}: HEAD {head} != pinned {sha}")
    return d


def archive_into(gitdir, sha, subpath, dest):
    dest.mkdir(parents=True, exist_ok=True)
    arch = subprocess.Popen(["git", "-C", str(gitdir), "archive", "--format=tar", sha, "--", subpath], stdout=subprocess.PIPE)
    sh(["tar", "-x", "--no-same-owner", "-C", str(dest)], input=arch.stdout.read())
    arch.wait()
    if arch.returncode:
        die(f"git archive failed for {subpath}")


# ---- preparation ----------------------------------------------------------------------------------------
def git_baseline(ws):
    env = {**os.environ, **FIXED_GIT}
    # gc.auto=0: a detached auto-gc after the commit would repack/delete loose objects while the snapshot is copied
    safe = ["-c", "core.hooksPath=" + os.devnull, "-c", "gc.auto=0", "-c", "gc.autoDetach=false", "-c", "maintenance.auto=false"]
    sh(["git", "init", "-q", "."], cwd=ws, env=env)
    sh(["git", *safe, "add", "-A"], cwd=ws, env=env)
    sh(["git", *safe, "commit", "-q", "--no-gpg-sign", "-m", "snapshot"], cwd=ws, env=env)


def prepare_snapshot(work, sources, cfg, case):
    snap = work / "snapshots" / check_id("case", case)
    marker = snap / SENTINEL
    if marker.exists():
        return snap
    if snap.exists():
        die(f"{snap} exists without sentinel")
    snap.mkdir(parents=True)
    spec = cfg["cases"][case]["source"]
    if "repo" in spec:
        repo = source_repo(sources, spec["repo"], spec["sha"])
        archive_into(repo, spec["sha"], ".", snap)
    else:
        gen = (HERE / Path(spec["generator"]).name).resolve()  # basename only: a generator must live in the harness directory
        if gen.parent != HERE or not gen.name.startswith("build_") or not gen.exists():
            die(f"generator {spec['generator']!r} is not a harness build_*.py script")
        sh([sys.executable, "-I", str(gen), str(snap / "ws-tmp")])
        for item in (snap / "ws-tmp").iterdir():
            shutil.move(str(item), snap / item.name)
        (snap / "ws-tmp").rmdir()
    git_baseline(snap)
    marker.write_text(tree_hash(snap) + "\n")
    return snap


def install_arm(run, arm, sources):
    """Install the arm's skill/plugin from pinned git objects and verify it byte-for-byte. Returns extra argv."""
    kind, src = arm["kind"], arm.get("source")
    if kind == "prompt_only":
        return [], {}
    repo = source_repo(sources, src["repo"], src["sha"])
    expect = pinned_oids(str(repo), src["sha"], src["path"])
    if kind == "user_skill":
        data = sh(["git", "-C", str(repo), "cat-file", "blob", f"{src['sha']}:{src['path']}"]).stdout
        if blob_oid(data) != src["blob"]:
            die("Inspect SKILL.md does not match the pinned blob")
        d = run / "cfg" / "skills" / arm["skill_name"]
        d.mkdir(parents=True)
        (d / "SKILL.md").write_bytes(data)
        return [], {"installed": str(d), "oid": blob_oid(data), "expected_oid": src["blob"]}
    if kind == "plugin_dir":
        dest = run / "plugins"
        archive_into(repo, src["sha"], src["path"], dest)
        pdir = dest / src["path"]
        got, bad = tree_oids(pdir), []
        if got != expect:
            bad = sorted(set(got) ^ set(expect)) or [k for k in got if got[k] != expect[k]]
            die(f"plugin {arm['plugin_name']} differs from pinned objects: {bad[:5]}")
        return ["--plugin-dir", str(pdir)], {"installed": str(pdir), "files": len(got), "matches_pinned": True}
    die(f"unknown arm kind {kind}")


def child_env(run):
    env = {k: os.environ[k] for k in ENV_KEEP if k in os.environ}
    env.update(HOME=str(run / "home"), TMPDIR=str(run / "tmp"), TERM="dumb", LANG="C.UTF-8",
               CLAUDE_CONFIG_DIR=str(run / "cfg"), DISABLE_AUTOUPDATER="1", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    return env


def question_text(cfg, case):
    """The developer's question plus, when the case defines one, the same narrow permission note for EVERY arm.
    The note stands in for the user's answer to the approval requests that Inspect's privacy rules require; it never
    covers secrets."""
    spec = cfg["cases"][case]
    note = spec.get("permissions_note")
    return spec["question"] + (("\n\n" + note) if note else "")


def build_command(cfg, arm, case, extra):
    c = cfg["common"]
    question = question_text(cfg, case)
    if arm["kind"] == "prompt_only":
        prompt = (HERE / arm["prompt_file"]).read_text().replace("{QUESTION}", question).strip()
    else:
        prompt = arm["invocation"].replace("{QUESTION}", question)
    argv = [os.environ.get("ASG10_CLAUDE", "claude"), "-p", prompt, "--model", c["model"], "--effort", c["effort"],
            "--setting-sources", c["setting_sources"], "--strict-mcp-config", "--tools", c["tools"],
            "--allowedTools", c["tools"], "--permission-mode", c["permission_mode"],
            "--max-budget-usd", str(c["stage_budgets_usd"]["generation"]), "--output-format", "stream-json", "--verbose", *extra]
    return argv, prompt


# ---- trace analysis ----------------------------------------------------------------------------------------
def read_jsonl(path):
    out = []
    for line in Path(path).read_text(errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def summarize_trace(events):
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), None)
    res = next((e for e in reversed(events) if e.get("type") == "result"), None)
    calls = {}
    for e in events:
        if e.get("type") == "assistant":
            for c in e["message"].get("content", []):
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    calls[c["name"]] = calls.get(c["name"], 0) + 1
    return {
        "init": None if not init else {k: init.get(k) for k in ("cwd", "model", "tools", "skills", "plugins", "mcp_servers",
                                                                 "permissionMode", "claude_code_version", "slash_commands", "apiKeySource")},
        "result": None if not res else {k: res.get(k) for k in ("subtype", "is_error", "num_turns", "duration_ms", "total_cost_usd", "result",
                                                                 "permission_denials", "stop_reason")},
        "tool_calls": calls,
    }


def activation_evidence(cfg_dir, arm):
    """Skill activation must be shown from the session transcript, not assumed (stream-json does not show it)."""
    marker = arm.get("activation_marker")
    if marker is None:
        return {"expected": False, "note": "arm has no skill; absence of any activation marker is expected"}
    hits = {"command_event": False, "marker_in_injected_text": False, "transcripts": []}
    slash = arm["invocation"].split()[0].lstrip("/")
    for t in Path(cfg_dir).glob("projects/*/*.jsonl"):
        hits["transcripts"].append(t.name)
        text = t.read_text(errors="replace")
        if f"<command-name>/{slash}</command-name>" in text or f"<command-name>{slash}</command-name>" in text:
            hits["command_event"] = True
        if marker in text:
            hits["marker_in_injected_text"] = True
    text_all = " ".join(Path(t).read_text(errors="replace") for t in Path(cfg_dir).glob("projects/*/*.jsonl"))
    hits["required_present"] = {m: (m in text_all) for m in arm.get("activation_requires", [])}
    hits["forbidden_present"] = {m: (m in text_all) for m in arm.get("activation_forbids", [])}
    hits["verified"] = (hits["command_event"] and hits["marker_in_injected_text"] and all(hits["required_present"].values())
                        and not any(hits["forbidden_present"].values()))
    return hits


def evidence_markdown(events, redact):
    calls, lines = {}, []
    for e in events:
        if e.get("type") == "assistant":
            for c in e["message"].get("content", []):
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    calls[c["id"]] = (c["name"], c["input"])
        elif e.get("type") == "user" and isinstance(e["message"].get("content"), list):
            for c in e["message"]["content"]:
                if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                    name, inp = calls[c["tool_use_id"]]
                    body = c.get("content")
                    body = body if isinstance(body, str) else json.dumps(body)
                    lines.append((name, redact(json.dumps(inp)), "ERROR" if c.get("is_error") else "ok", len(body), redact(body[:800])))
    out = ["# Tool evidence (inputs, outcome, and the first 800 characters of each result)\n"]
    for i, (n, inp, st, ln, ex) in enumerate(lines, 1):
        out.append(f"## {i}. {n} {inp} -> {st}, {ln} chars\n```\n{ex}\n```\n")
    return "\n".join(out)


# ---- running ------------------------------------------------------------------------------------------------
def blocked_instruction_lines(debug_log, ws):
    """Lines where Claude Code says it did NOT load an instruction file inside the workspace. Any such line makes the run invalid."""
    try:
        text = Path(debug_log).read_text(errors="replace")
    except OSError:
        return []
    ws = str(ws)
    return [ln[:240] for ln in text.splitlines() if "[CLAUDE.md] not loading" in ln and ws in ln][:3]


def execute(run, argv, env, timeout, check_git=True):
    """Run one session in run/ws and return facts about it. Never decides about money: cost is returned raw (None if absent)."""
    ws = run / "ws"
    genv = {**os.environ, **FIXED_GIT}
    pre_hash = tree_hash(ws)
    pre_status = sh(["git", "status", "--porcelain"], cwd=ws, env=genv, check=False).stdout.decode() if check_git else ""
    started = time.time()
    with open(run / "out" / "trace.jsonl", "wb") as tr, open(run / "out" / "stderr.txt", "wb") as er:
        try:
            rc = subprocess.run(argv, cwd=ws, env=env, stdout=tr, stderr=er, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    post_status = sh(["git", "status", "--porcelain"], cwd=ws, env=genv, check=False).stdout.decode() if check_git else ""
    summ = summarize_trace(read_jsonl(run / "out" / "trace.jsonl"))
    return {"exit": rc, "seconds": round(time.time() - started, 1), "summary": summ,
            "instruction_load_blocked": blocked_instruction_lines(run / "out" / "debug.log", ws),
            "workspace_unchanged": tree_hash(ws) == pre_hash and pre_status == post_status == "",
            "cost_raw": (summ["result"] or {}).get("total_cost_usd")}


def stop_reasons(meta, expected_tools, needs_skill=False):
    """Conditions that must halt the campaign automatically. Returns a list of reasons (empty = continue)."""
    r = []
    if meta["exit"] != 0:
        r.append(f"session exit {meta['exit']!r}")
    res = meta["summary"]["result"]
    if not res:
        r.append("no result event in session output")
    elif res.get("is_error") or res.get("subtype") != "success":
        r.append(f"session ended with error (subtype={res.get('subtype')!r}, is_error={res.get('is_error')!r})")
    if not meta["workspace_unchanged"]:
        r.append("workspace mutation detected")
    denials = (res or {}).get("permission_denials") or []
    if denials:
        names = sorted({d.get("tool_name", "?") if isinstance(d, dict) else str(d) for d in denials})
        r.append(f"unexpected permission denial(s): {', '.join(names)}")
    init = meta["summary"]["init"]
    if not init:
        r.append("no init event: tool set cannot be verified")
    elif sorted(init.get("tools") or []) != sorted(expected_tools):
        r.append(f"tool set differs from the approved tier: {sorted(init.get('tools') or [])}")
    if init and init.get("apiKeySource") not in (None, "none"):
        r.append(f"session is billed through an API key source ({init.get('apiKeySource')!r}); the approval covers the subscription only")
    if meta.get("instruction_load_blocked"):
        r.append("Claude Code blocked loading instruction files inside the workspace: " + meta["instruction_load_blocked"][0])
    if needs_skill and not (meta.get("activation") or {}).get("verified"):
        r.append("skill activation not verified in the session transcript")
    return r


def prepare_run(work, sources, cfg, case, armid, rep, attempt=None):
    arm = cfg["arms"].get(armid) or die(f"unknown arm {armid}")
    case = check_id("case", case)
    if case not in cfg["cases"]:
        die(f"unknown case {case}")
    if cfg["common"].get("opaque_run_names"):  # the workspace path is visible to the model: it must not name the arm
        tag = hashlib.sha256(f"{cfg['common'].get('run_salt', '')}|{case}|{armid}|{int(rep)}|{attempt}".encode()).hexdigest()[:12]
        run = work / "runs" / f"w{tag}"
    else:
        run = work / "runs" / (f"{case}-{check_id('arm', armid.lower())}-r{int(rep)}" + (f"-a{int(attempt)}" if attempt else ""))
    snap = prepare_snapshot(work, sources, cfg, case)
    safe_rmtree(run, work)
    for sub in ("cfg", "home", "tmp", "out", "plugins"):
        (run / sub).mkdir(parents=True, exist_ok=True)
    (run / SENTINEL).write_text("asg10\n")
    shutil.copytree(snap, run / "ws", symlinks=True, ignore=shutil.ignore_patterns(SENTINEL))
    extra, install = install_arm(run, arm, sources)
    argv, prompt = build_command(cfg, arm, case, extra)
    argv += ["--debug-file", str(run / "out" / "debug.log")]
    env = child_env(run)
    meta = {"case": case, "arm": armid, "rep": rep, "label": arm["label"], "argv_without_prompt": [x for x in argv if x != prompt],
            "prompt": prompt, "env_keys": sorted(env), "install": install, "snapshot_hash": (snap / SENTINEL).read_text().strip(),
            "unavailable_by_design": arm.get("unavailable_by_design", [])}
    return arm, run, argv, env, meta


def run_one(work, sources, cfg, case, armid, rep, dry):
    """Build the run directory; when not dry, also execute it. Spend control lives in campaign.py, never here."""
    arm, run, argv, env, meta = prepare_run(work, sources, cfg, case, armid, rep)
    meta["dry_run"] = dry
    if not dry:
        meta.update(execute(run, argv, env, cfg["common"]["wall_clock_seconds"]))
        meta["activation"] = activation_evidence(run / "cfg", arm)
    (run / "out" / "meta.json").write_text(json.dumps(meta, indent=1))
    return meta


def cmd_run(a):
    if not a.dry_run:
        die("paid runs go through campaign.py (single persistent ledger); asg10.py run only supports --dry-run")
    work, sources = work_root(a.work), Path(a.sources).resolve()
    cfg = json.loads(Path(getattr(a, "arms_config", None) or HERE / "arms.json").read_text())
    plan = [(c, x, r) for c in a.cases for x in a.arms for r in range(1, a.reps + 1)]
    if getattr(a, "shuffle_seed", None) is not None:
        random.Random(a.shuffle_seed).shuffle(plan)
    for case, armid, rep in plan:
        meta = run_one(work, sources, cfg, case, armid, rep, True)
        print(f"[dry] {case}/{armid}/r{rep}: {len(meta['argv_without_prompt'])} args, env keys {meta['env_keys']}")


def cmd_evidence(a):
    work = work_root(a.work)
    run = work / "runs" / f"{check_id('case', a.case)}-{a.arm.lower()}-r{int(a.rep)}"
    ws, cfgd = str(run / "ws"), str(run / "cfg")
    redact = lambda s: s.replace(ws, "<workspace>").replace(cfgd, "<session-store>").replace(str(run), "<run>")
    (run / "out" / "evidence.md").write_text(evidence_markdown(read_jsonl(run / "out" / "trace.jsonl"), redact))
    print(run / "out" / "evidence.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="DRY RUN only: build and verify workspaces and commands (paid runs: campaign.py)")
    r.add_argument("--work", required=True, help="absolute path of a disposable work root")
    r.add_argument("--sources", required=True, help="dir holding verified checkouts: aisdk, self, official, setupaudit")
    r.add_argument("--cases", nargs="+", required=True)
    r.add_argument("--arms", nargs="+", required=True)
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--shuffle-seed", type=int, default=None, help="run the plan in a seeded random order and record it in the ledger")
    r.add_argument("--arms-config", default=None, help="arms/cases config (default: harness/arms.json)")
    r.add_argument("--dry-run", action="store_true", help="build workspaces and commands, verify installs, launch nothing")
    r.set_defaults(fn=cmd_run)
    e = sub.add_parser("evidence", help="write evidence.md (tool inputs + result excerpts) for one run")
    e.add_argument("--work", required=True)
    e.add_argument("--case", required=True)
    e.add_argument("--arm", required=True)
    e.add_argument("--rep", type=int, default=1)
    e.set_defaults(fn=cmd_evidence)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
