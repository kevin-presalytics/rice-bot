"""Run manager: a FIFO queue with one worker, because the sim stack is a singleton.

`scripts/sim.sh` restarts the shared sim/pi containers and owns vcan0, so two
runs can never overlap. Each run is a folder `run/artifacts/<id>/` holding
`meta.json`, `run.log` (sim.sh's stdout) and whatever `sim.sh --record` wrote
(bag/, can.log, run.csv, sim.log, pi.log).
"""
from __future__ import annotations

import json
import os
import re
import secrets
import signal
import subprocess
import threading
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .config import RunConfig

REPO = Path(os.environ.get("RICEBOT_REPO") or Path(__file__).resolve().parents[4])
ARTIFACTS = Path(os.environ.get("RICEBOT_ARTIFACTS") or REPO / "run" / "artifacts")
SIM_SCRIPT = Path(os.environ.get("RICEBOT_SIM_SCRIPT") or REPO / "scripts" / "sim.sh")

RUN_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")
ACTIVE = ("queued", "running")


def now() -> float:
    return time.time()


class RunManager:
    def __init__(self, artifacts: Path = ARTIFACTS, script: Path = SIM_SCRIPT, repo: Path = REPO):
        self.artifacts, self.script, self.repo = artifacts, script, repo
        self.artifacts.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._queue: deque[str] = deque()
        self._proc: Optional[subprocess.Popen] = None
        self._current: Optional[str] = None
        self._cancel: set[str] = set()
        self._wake = threading.Event()
        self._recover()
        threading.Thread(target=self._worker, daemon=True, name="run-worker").start()

    # ---- persistence -------------------------------------------------
    def run_dir(self, run_id: str) -> Path:
        if not RUN_ID.match(run_id):
            raise KeyError(f"bad run id {run_id!r}")
        d = self.artifacts / run_id
        if not d.is_dir():
            raise KeyError(f"no such run {run_id}")
        return d

    def meta(self, run_id: str) -> dict:
        return json.loads((self.run_dir(run_id) / "meta.json").read_text())

    def _save(self, run_id: str, **upd) -> dict:
        with self._lock:
            d = self.artifacts / run_id
            p = d / "meta.json"
            m = json.loads(p.read_text()) if p.exists() else {}
            m.update(upd)
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(m, indent=1))
            tmp.replace(p)
            return m

    def _recover(self):
        """A runner restart orphans whatever was running: mark it, don't pretend."""
        for d in self.artifacts.iterdir():
            if RUN_ID.match(d.name) and (d / "meta.json").exists():
                m = json.loads((d / "meta.json").read_text())
                if m.get("status") in ACTIVE:
                    self._save(d.name, status="error", ended=now(),
                               detail="runner restarted while this run was active")

    # ---- API ---------------------------------------------------------
    def submit(self, cfg: RunConfig) -> dict:
        run_id = f"{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
        (self.artifacts / run_id).mkdir(parents=True)
        with self._lock:
            m = self._save(run_id, id=run_id, status="queued", submitted=now(),
                           config=cfg.model_dump(), args=cfg.sim_args(run_id))
            self._queue.append(run_id)
        self._wake.set()
        return self.describe(run_id)

    def cancel(self, run_id: str) -> dict:
        self.run_dir(run_id)
        with self._lock:
            st = self.meta(run_id)["status"]
            if st == "queued":
                self._queue.remove(run_id)
                self._save(run_id, status="cancelled", ended=now())
            elif st == "running" and self._current == run_id and self._proc:
                self._cancel.add(run_id)
                self._signal(signal.SIGTERM)   # sim.sh's trap saves the bag and CAN log
        return self.describe(run_id)

    def list(self, limit: int = 20) -> list[dict]:
        ids = sorted((d.name for d in self.artifacts.iterdir() if RUN_ID.match(d.name)), reverse=True)
        return [self._brief(self.meta(i)) for i in ids[:limit] if (self.artifacts / i / "meta.json").exists()]

    def describe(self, run_id: str) -> dict:
        m = self.meta(run_id)
        out = self._brief(m)
        out["config"] = m.get("config")
        out["queue_position"] = (list(self._queue).index(run_id) + 1) if run_id in self._queue else None
        log = self.log_tail(run_id, 400)
        prog = [l for l in log if l.lstrip().startswith(("state", "MISSION", "FAULT", "timed out"))]
        out["progress"] = prog[-1].strip() if prog else None
        if m.get("detail"):
            out["detail"] = m["detail"]
        return out

    @staticmethod
    def _brief(m: dict) -> dict:
        b = {k: m.get(k) for k in ("id", "status", "exit_code")}
        b["label"] = (m.get("config") or {}).get("label", "")
        for k in ("submitted", "started", "ended"):
            if m.get(k):
                b[k] = datetime.fromtimestamp(m[k], timezone.utc).isoformat(timespec="seconds")
        if m.get("started"):
            b["wall_s"] = round((m.get("ended") or now()) - m["started"], 1)
        return b

    def log_tail(self, run_id: str, n: int = 50) -> list[str]:
        p = self.run_dir(run_id) / "run.log"
        if not p.exists():
            return []
        with p.open("rb") as f:   # tail without reading a huge file
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - 256 * 1024))
            data = f.read().decode("utf-8", "replace")
        return data.splitlines()[-n:]

    def result_section(self, run_id: str) -> list[str]:
        """Lines sim.sh printed after '== result' (rice count, plant rate, run analysis, warnings)."""
        p = self.run_dir(run_id) / "run.log"
        lines = p.read_text(errors="replace").splitlines() if p.exists() else []
        for i in range(len(lines) - 1, -1, -1):
            if lines[i].startswith("== result"):
                return lines[i + 1:]
        return []

    def delete(self, run_id: str) -> None:
        import shutil
        with self._lock:
            if self.meta(run_id)["status"] in ACTIVE:
                raise ValueError("run is active: cancel it first")
            shutil.rmtree(self.run_dir(run_id))

    def active(self) -> Optional[str]:
        return self._current

    # ---- worker ------------------------------------------------------
    def _signal(self, sig: int):
        try:
            os.killpg(self._proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass

    def _worker(self):
        while True:
            self._wake.wait()
            while True:
                with self._lock:
                    if not self._queue:
                        self._wake.clear()
                        break
                    run_id = self._queue.popleft()
                try:
                    self._execute(run_id)
                except Exception as e:   # never let the worker die
                    self._save(run_id, status="error", ended=now(), detail=f"runner error: {e!r}")

    def _execute(self, run_id: str):
        m = self.meta(run_id)
        d = self.artifacts / run_id
        self._save(run_id, status="running", started=now())
        with (d / "run.log").open("wb") as log:
            try:
                proc = subprocess.Popen([str(self.script), *m["args"]], cwd=self.repo, stdout=log,
                                        stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                        start_new_session=True)
            except OSError as e:
                self._save(run_id, status="error", ended=now(), detail=f"cannot start {self.script}: {e}")
                return
            with self._lock:
                self._proc, self._current = proc, run_id
            # Hard stop a little after sim.sh's own timeout (build + startup are not counted by it).
            deadline = now() + m["config"]["timeout_s"] + 1800
            while proc.poll() is None:
                if now() > deadline:
                    self._cancel.add(run_id)
                    self._signal(signal.SIGTERM)
                    deadline = float("inf")
                time.sleep(0.5)
            if run_id in self._cancel:
                try:
                    proc.wait(timeout=60)
                except subprocess.TimeoutExpired:
                    self._signal(signal.SIGKILL)
                # A restart is the only reliable way to clear the launch tree.
                subprocess.run([str(self.script), "stop"], cwd=self.repo, capture_output=True, timeout=120)
        rc = proc.returncode
        with self._lock:
            self._proc = self._current = None
        tail = "\n".join(self.log_tail(run_id, 200))
        if run_id in self._cancel:
            status = "cancelled"
        elif rc == 0:
            status = "succeeded"
        elif "timed out" in tail:
            status = "timeout"
        elif rc == 2:
            status = "error"
        else:
            status = "failed"
        self._cancel.discard(run_id)
        self._save(run_id, status=status, exit_code=rc, ended=now())
