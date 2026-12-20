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
import tempfile
import threading
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from . import checkout
from .config import RunConfig

REPO = Path(os.environ.get("RICEBOT_REPO") or Path(__file__).resolve().parents[4])
ARTIFACTS = Path(os.environ.get("RICEBOT_ARTIFACTS") or REPO / "run" / "artifacts")
SIM_SCRIPT = Path(os.environ.get("RICEBOT_SIM_SCRIPT") or REPO / "scripts" / "sim.sh")

RUN_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")
ACTIVE = ("queued", "running")


class Cancelled(Exception):
    pass


def now() -> float:
    return time.time()


class RunManager:
    def __init__(self, artifacts: Path = ARTIFACTS, script: Path = SIM_SCRIPT, repo: Path = REPO,
                 worktree: Optional[Path] = None, docker: Optional[str] = None):
        """`docker` None: do not manage containers (tests)."""
        self.artifacts, self.script, self.repo, self.docker = artifacts, script, repo, docker
        self.worktree = worktree or Path(os.environ.get("RICEBOT_SIM_WORKTREE")
                                         or repo.parent / f"{repo.name}.worktrees" / "sim-runner")
        self.artifacts.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._queue: deque[str] = deque()
        self._proc: Optional[subprocess.Popen] = None
        self._current: Optional[str] = None
        self._cancel: set[str] = set()
        self._wake = threading.Event()
        self._recover()
        threading.Thread(target=self._worker, daemon=True, name="run-worker").start()
        if self._queue:
            self._wake.set()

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
        """After a restart: queued runs are queued again; the one that was running cannot be resumed."""
        queued = []
        for d in self.artifacts.iterdir():
            if RUN_ID.match(d.name) and (d / "meta.json").exists():
                m = json.loads((d / "meta.json").read_text())
                if m.get("status") == "running":
                    self._save(d.name, status="error", ended=now(), detail="runner restarted during this run")
                elif m.get("status") == "queued":
                    queued.append((m.get("submitted", 0), d.name))
        self._queue.extend(i for _, i in sorted(queued))

    # ---- API ---------------------------------------------------------
    def resolve(self, ref: str) -> str:
        """The commit `ref` points to on GitHub now, so a queued run tests what its caller pushed."""
        try:
            p = subprocess.run(["git", "ls-remote", "origin", f"refs/heads/{ref}"], cwd=self.repo,
                               capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            raise ValueError("cannot reach the GitHub remote (timed out)")
        if p.returncode:
            raise ValueError(f"cannot reach the GitHub remote: {p.stderr.strip()[-200:]}")
        if not p.stdout.strip():
            raise ValueError(f"no branch {ref!r} on the remote: commit and push it first")
        return p.stdout.split()[0]

    def submit(self, cfg: RunConfig) -> dict:
        pinned = {"commit": self.resolve(cfg.ref)} if cfg.ref else {}
        run_id = f"{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
        (self.artifacts / run_id).mkdir(parents=True)
        with self._lock:
            m = self._save(run_id, id=run_id, status="queued", submitted=now(),
                           config=cfg.model_dump(), args=cfg.sim_args(run_id), **pinned)
            self._queue.append(run_id)
        self._wake.set()
        return self.describe(run_id)

    def queue(self) -> dict:
        with self._lock:
            current, waiting = self._current, list(self._queue)
        return {"running": self.describe(current) if current else None,
                "queued": [self.describe(i) for i in waiting]}

    def split_finished(self, run_ids: list[str]) -> tuple[list[dict], list[str]]:
        done, pending = [], []
        for i in run_ids:
            d = self.describe(i)
            if d["status"] in ACTIVE:
                pending.append(i)
            else:
                done.append(d)
        return done, pending

    def cancel(self, run_id: str) -> dict:
        self.run_dir(run_id)
        with self._lock:
            st = self.meta(run_id)["status"]
            if st == "queued":
                self._queue.remove(run_id)
                self._save(run_id, status="cancelled", ended=now())
            elif st == "running" and self._current == run_id:
                self._cancel.add(run_id)
                if self._proc:
                    self._signal(signal.SIGTERM)   # sim.sh's trap saves the bag and CAN log
        return self.describe(run_id)

    def list(self, limit: int = 20) -> list[dict]:
        ids = sorted((d.name for d in self.artifacts.iterdir() if RUN_ID.match(d.name)), reverse=True)
        return [self._brief(self.meta(i)) for i in ids[:limit] if (self.artifacts / i / "meta.json").exists()]

    def describe(self, run_id: str) -> dict:
        m = self.meta(run_id)
        out = self._brief(m)
        out["config"] = m.get("config")
        out["ref"], out["commit"] = (m.get("config") or {}).get("ref"), m.get("commit")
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

    def _step(self, run_id: str, log, argv: list, cwd: Path, env: Optional[dict] = None) -> str:
        """One preparation command: logged, cancellable, and its output returned."""
        with self._lock:
            if run_id in self._cancel:
                raise Cancelled
            log.write(f"$ {' '.join(map(str, argv))}\n".encode())
            log.flush()
            out = tempfile.TemporaryFile()
            self._proc = proc = subprocess.Popen(list(map(str, argv)), cwd=cwd, stdout=out, stderr=log,
                                                 env={**os.environ, **(env or {})}, stdin=subprocess.DEVNULL,
                                                 start_new_session=True)
        with out:
            try:
                proc.wait(timeout=3600)
            except subprocess.TimeoutExpired:
                self._signal(signal.SIGKILL)
                raise RuntimeError(f"timed out: {argv[0]} {argv[1]}")
            out.seek(0)
            text = out.read().decode("utf-8", "replace")
        with self._lock:
            self._proc = None
            if run_id in self._cancel:
                raise Cancelled
        if proc.returncode:
            raise RuntimeError(f"`{' '.join(map(str, argv[:3]))}` failed ({proc.returncode}): see the run log")
        return text

    def _prepare(self, run_id: str, ref: Optional[str], log) -> tuple[Path, Path, dict]:
        """(sim.sh, the directory to run it in, its extra environment)."""
        def step(argv, cwd, env=None):
            return self._step(run_id, log, argv, cwd, env)

        root, script, project = self.repo, self.script, checkout.MAIN_PROJECT
        if ref:
            sha = checkout.checkout(step, self.repo, self.worktree, ref, self.meta(run_id)["commit"], self.artifacts)
            log.write(f"== testing {ref} at {sha}\n".encode())
            root, project = self.worktree, checkout.REF_PROJECT
            script = root / self.script.relative_to(self.repo)
        elif self.docker:
            self._save(run_id, commit=step(["git", "rev-parse", "HEAD"], self.repo).strip())
        if self.docker:
            checkout.containers(step, self.docker, self.repo, root, project, self.artifacts.parent / "images.stamp")
        return script, root, {"COMPOSE_PROJECT_NAME": project}

    def _execute(self, run_id: str):
        with self._lock:
            self._current = run_id
        try:
            self._run_sim(run_id)
        except Cancelled:
            self._save(run_id, status="cancelled", ended=now())
        finally:
            with self._lock:
                self._proc = self._current = None
                self._cancel.discard(run_id)

    def _run_sim(self, run_id: str):
        self._save(run_id, status="running", started=now())
        m = self.meta(run_id)
        d = self.artifacts / run_id
        with (d / "run.log").open("wb") as log:
            script, root, extra = self._prepare(run_id, m["config"].get("ref"), log)
            env = {**os.environ, **extra}
            try:
                with self._lock:
                    if run_id in self._cancel:
                        raise Cancelled
                    self._proc = proc = subprocess.Popen(
                        [str(script), *m["args"]], cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT,
                        stdin=subprocess.DEVNULL, start_new_session=True)
            except OSError as e:
                self._save(run_id, status="error", ended=now(), detail=f"cannot start {script}: {e}")
                return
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
                subprocess.run([str(script), "stop"], cwd=root, env=env, capture_output=True, timeout=120)
        rc = proc.returncode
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
        self._save(run_id, status=status, exit_code=rc, ended=now())
