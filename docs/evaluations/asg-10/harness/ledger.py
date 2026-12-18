"""Persistent spending ledger shared by every paid ASG-10 session (probes, calibration, generation, evaluation).

Properties (each covered by tests/test_campaign.py):
  * ONE append-only file, <work>/ledger.jsonl, guarded by an exclusive file lock. Resumed campaigns, retries and every
    stage read and extend the same history, so cumulative cost can never reset.
  * A session must be reserved BEFORE it launches. A reservation counts at its full per-session cap until it is
    settled; a reservation that is never settled (crash, kill) keeps counting at its cap. Launch is refused when
    settled spend + open reservations + the new reservation would exceed the approved cap.
  * FAIL CLOSED on cost: a missing, non-numeric, boolean, NaN, infinite or negative cost is charged at the full
    reservation, marks the session invalid, and halts the campaign.
  * A halt is persistent. Nothing launches while halted; only an explicit `clear-halt` with a reason, itself recorded,
    lifts it.
  * The ledger file is never rewritten. A line that cannot be parsed stops everything rather than being skipped.
  * Approval is bound to the ledger on first use; a resume with a different approval file is refused.
"""
import contextlib
import fcntl
import hashlib
import json
import math
import os
import time
from pathlib import Path

MAX_ATTEMPTS_PER_KEY = 2  # one initial attempt and at most one retry; every attempt is reserved and charged


class LedgerError(SystemExit):
    pass


def die(msg):
    raise LedgerError(f"ledger: {msg}")


def valid_cost(x):
    """A usable cost is a real, finite, non-negative number. bool is rejected explicitly (True == 1 in Python)."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0


def load_approval(path):
    try:
        raw = Path(path).read_bytes()
        a = json.loads(raw)
        cap = a["approved_usd"]
    except (OSError, ValueError, KeyError, TypeError):
        die(f"approval file {path} missing or invalid (needs JSON with numeric approved_usd)")
    if not valid_cost(cap) or cap <= 0:
        die("approved_usd must be a positive finite number")
    return a, float(cap), hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest()


class Ledger:
    def __init__(self, work, approval_file):
        self.path, self.lockpath = Path(work) / "ledger.jsonl", Path(work) / "ledger.lock"
        approval, cap, digest = load_approval(approval_file)
        with self._locked():
            recs = self._read()
            if not recs:
                self._append({"t": "budget", "cap": cap, "approval_sha": digest, "approval": approval})
            elif recs[0].get("t") != "budget":
                die("first record is not the budget record")
            elif recs[0]["cap"] != cap or recs[0]["approval_sha"] != digest:
                die("approval file differs from the one this ledger was started with; refusing to resume")
        self.cap = cap

    # -- storage -----------------------------------------------------------------------------------------------
    @contextlib.contextmanager
    def _locked(self):
        with open(self.lockpath, "a") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)

    def _read(self):
        if not self.path.exists():
            return []
        out = []
        for n, line in enumerate(self.path.read_text().splitlines(), 1):
            try:
                out.append(json.loads(line))
            except ValueError:
                die(f"line {n} of {self.path} is not valid JSON; refusing to continue (fail closed)")
        return out

    def _append(self, rec):
        rec = {**rec, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with open(self.path, "a") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    # -- derived state -------------------------------------------------------------------------------------------
    @staticmethod
    def _state(recs):
        reserves, settles, halted, stages = {}, {}, None, {}
        for r in recs:
            t = r["t"]
            if t == "reserve":
                reserves[r["sid"]] = r
            elif t == "settle":
                settles[r["sid"]] = r
            elif t == "halt":
                halted = r["reason"]
            elif t == "clear_halt":
                halted = None
            elif t == "stage_done":
                stages[r["stage"]] = r
        committed = sum(s["charged"] for s in settles.values()) + sum(r["max"] for sid, r in reserves.items() if sid not in settles)
        return reserves, settles, halted, stages, committed

    def snapshot(self):
        with self._locked():
            reserves, settles, halted, stages, committed = self._state(self._read())
        return {"cap": self.cap, "committed_usd": round(committed, 6), "halted": halted,
                "open_reservations": sorted(s for s in reserves if s not in settles),
                "sessions": len(reserves), "stages": {k: {"passed": v["passed"], "detail": v.get("detail")} for k, v in stages.items()}}

    def bind_freeze(self, digest):
        """Record the frozen-conditions digest the first time; refuse to continue under a different one."""
        with self._locked():
            recs = self._read()
            bound = [r["digest"] for r in recs if r["t"] == "freeze"]
            if bound and bound[0] != digest:
                die("frozen conditions differ from the ones this ledger was started under; refusing to continue")
            if not bound:
                self._append({"t": "freeze", "digest": digest})

    def halted(self):
        return self.snapshot()["halted"]

    def stage_passed(self, stage):
        return bool(self.snapshot()["stages"].get(stage, {}).get("passed"))

    # -- operations ---------------------------------------------------------------------------------------------
    def reserve(self, stage, key, max_usd):
        """Reserve one session. Returns its session id, or raises LedgerError when it must not launch."""
        if not valid_cost(max_usd) or max_usd <= 0:
            die("reservation must be a positive finite number")
        with self._locked():
            reserves, settles, halted, _stages, committed = self._state(self._read())
            if halted:
                die(f"campaign is halted: {halted}")
            attempts = sum(1 for r in reserves.values() if r["stage"] == stage and r["key"] == key)
            if attempts >= MAX_ATTEMPTS_PER_KEY:
                die(f"{stage}/{key}: already attempted {attempts} times")
            if committed + max_usd > self.cap + 1e-9:
                die(f"cap: committed ${committed:.4f} + reservation ${max_usd} would exceed approved ${self.cap}")
            sid = f"{stage}:{key}:a{attempts + 1}"
            self._append({"t": "reserve", "sid": sid, "stage": stage, "key": key, "attempt": attempts + 1, "max": float(max_usd)})
        return sid

    def settle(self, sid, cost, valid, reasons=(), halt_reasons=(), data=None):
        """Close a reservation. Unknown cost is charged at the full reservation, forces invalid, and halts."""
        reasons, halt_reasons = list(reasons), list(halt_reasons)
        with self._locked():
            reserves, settles, _halted, _stages, _committed = self._state(self._read())
            if sid not in reserves:
                die(f"unknown session {sid}")
            if sid in settles:
                die(f"{sid} already settled")
            mx = reserves[sid]["max"]
            if valid_cost(cost):
                charged = float(cost)
                if charged > mx + 1e-9:  # a session over its reserved budget halts the campaign immediately
                    reasons.append(f"cost ${charged} exceeded its session cap ${mx}")
                    valid = False
                    halt_reasons.append(f"{sid}: session exceeded its reserved budget (${charged} > ${mx})")
            else:
                charged, valid = mx, False
                reasons.append(f"cost_unknown ({cost!r}); charged the full reservation ${mx}")
                halt_reasons.append(f"{sid}: session cost missing or invalid")
            self._append({"t": "settle", "sid": sid, "stage": reserves[sid]["stage"], "key": reserves[sid]["key"],
                          "cost": cost if valid_cost(cost) else None, "charged": charged, "valid": bool(valid),
                          "reasons": reasons, "data": data})
            if halt_reasons:
                self._append({"t": "halt", "reason": "; ".join(halt_reasons)})
        return charged

    def halt(self, reason):
        with self._locked():
            self._append({"t": "halt", "reason": reason})

    def clear_halt(self, reason):
        if not reason or not reason.strip():
            die("clear-halt needs a written reason")
        with self._locked():
            self._append({"t": "clear_halt", "reason": reason})

    def stage_done(self, stage, passed, detail=None):
        with self._locked():
            self._append({"t": "stage_done", "stage": stage, "passed": bool(passed), "detail": detail})

    def valid_results(self, stage):
        """key -> data of the latest VALID settled session for every key of a stage."""
        with self._locked():
            recs = self._read()
        out = {}
        for r in recs:
            if r["t"] == "settle" and r["stage"] == stage and r["valid"]:
                out[r["key"]] = r["data"]
        return out
