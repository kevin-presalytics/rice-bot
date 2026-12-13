"""MCP server for running Rice-Bot simulations. Runs ON the machine that has the GPU (the Jetson Orin).

Claude Code connects over HTTP (LAN, or an SSH local port forward), submits runs,
polls them, and reads the resulting rosbag / CAN log as small summaries.

Environment (server side):
  RICEBOT_SIM_HOST   bind address, default 127.0.0.1 (use with `ssh -L 9100:127.0.0.1:9100 orin`)
  RICEBOT_SIM_PORT   default 9100
  RICEBOT_SIM_TOKEN  bearer token; REQUIRED when binding anything but loopback
  RICEBOT_SIM_ALLOWED_HOSTS  comma list of Host headers to accept when not on loopback (e.g. "orin.local:9100")
  RICEBOT_REPO       repo checkout (default: this file's repo)
"""
from __future__ import annotations

import asyncio
import hmac
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, PlainTextResponse

from . import bags, canlogs
from .config import RunConfig
from .runs import REPO, RunManager

HOST = os.environ.get("RICEBOT_SIM_HOST", "127.0.0.1")
PORT = int(os.environ.get("RICEBOT_SIM_PORT", "9100"))
TOKEN = os.environ.get("RICEBOT_SIM_TOKEN", "")
LOOPBACK = HOST in ("127.0.0.1", "localhost", "::1")

_security = None
if not LOOPBACK:
    hosts = [h.strip() for h in os.environ.get("RICEBOT_SIM_ALLOWED_HOSTS", "").split(",") if h.strip()]
    _security = TransportSecuritySettings(enable_dns_rebinding_protection=bool(hosts), allowed_hosts=hosts)

mcp = FastMCP(
    "ricebot-sim",
    instructions=(
        "Runs Rice-Bot simulations (Gazebo + ROS 2 + firmware sims on vcan0) on a remote GPU machine, one at a time. "
        "Workflow: submit_run -> wait_run until your runs have finished -> get_results, then dig into "
        "the recordings with bag_info / bag_topic and can_summary / can_signal. Runs can take many minutes: "
        "Several runs may be submitted at once (they are queued, also across runner restarts). To wait, call "
        "wait_run, which blocks until one of your runs finishes; do not poll get_run in a loop.\n"
        "TESTING YOUR OWN CHANGES: the runner only sees code on GitHub. Commit your worktree's branch, push it "
        "(git push -u origin <branch>), then submit_run with ref=<branch>, and check that the run's `commit` is "
        "the one you pushed. Without ref you are testing whatever is checked out on the sim machine, not your work."),
    host=HOST, port=PORT, transport_security=_security)

_mgr: Optional[RunManager] = None


def mgr() -> RunManager:
    global _mgr
    if _mgr is None:
        _mgr = RunManager(docker="docker")
    return _mgr


def _file(run_id: str, name: str) -> Path:
    p = mgr().run_dir(run_id) / name
    if not p.exists():
        raise FileNotFoundError(f"{name} not found for run {run_id}: was the run recorded and has it ended?")
    return p


# ---- runs -------------------------------------------------------------
@mcp.tool()
def runner_info() -> dict:
    """Health of the simulation host: git commit, docker, vcan0, disk, active run. Call first when something fails."""
    def sh(*cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=15, cwd=REPO).stdout.strip()
        except Exception as e:
            return f"unavailable ({e.__class__.__name__})"
    return {
        "host": socket.gethostname(),
        "repo": str(REPO),
        "git": sh("git", "log", "-1", "--format=%h %s"),
        "git_dirty": bool(sh("git", "status", "--porcelain")),
        "docker": "ok" if sh("docker", "info", "--format", "{{.ServerVersion}}") and shutil.which("docker") else "NOT reachable",
        "vcan0": "up" if Path("/sys/class/net/vcan0").exists() else "MISSING (run scripts/vcan-up.sh)",
        "disk_free_gb": round(shutil.disk_usage(mgr().artifacts).free / 1e9, 1),
        "active_run": mgr().active(),
        "auth": "token" if TOKEN else "none (loopback only)",
    }


@mcp.tool()
def submit_run(config: RunConfig = RunConfig()) -> dict:
    """Queue a simulation run (rosbag + CAN log are always recorded). Returns immediately with a run id.
    Runs execute one at a time, in order. Typical: variant, rtf (e.g. 10 with lockstep_ms 100), soc, timeout_s, label.
    To test your changes, first COMMIT AND PUSH your branch, then pass it as `ref`; unpushed work is not tested."""
    return mgr().submit(config)


@mcp.tool()
async def wait_run(run_ids: list[str], timeout_s: int = 240) -> dict:
    """Block until at least one of these runs has finished, or timeout_s (at most 280) passes. Returns
    `finished` (their status) and `pending` (ids still queued or running): call again with `pending`."""
    end = asyncio.get_running_loop().time() + max(0, min(timeout_s, 280))
    while True:
        done, pending = mgr().split_finished(run_ids[:50])
        if done or not pending or asyncio.get_running_loop().time() >= end:
            return {"finished": done, "pending": pending}
        await asyncio.sleep(1)


@mcp.tool()
def queue_status() -> dict:
    """The run in progress and those waiting, in order (they may belong to other callers)."""
    return mgr().queue()


@mcp.tool()
def get_run(run_id: str) -> dict:
    """Status of one run: queued / running / succeeded / failed / timeout / cancelled / error, plus the latest mission progress line."""
    return mgr().describe(run_id)


@mcp.tool()
def list_runs(limit: int = 20) -> list[dict]:
    """Most recent runs first."""
    return mgr().list(max(1, min(limit, 100)))


@mcp.tool()
def get_log(run_id: str, tail: int = 40) -> str:
    """Last `tail` lines of the run's console log (sim.sh output: build, startup, mission progress, result)."""
    return "\n".join(mgr().log_tail(run_id, max(1, min(tail, 400))))


@mcp.tool()
def get_results(run_id: str) -> dict:
    """Outcome of a finished run: status, the result block sim.sh printed (rice collected, plant rate, run analysis,
    mission_manager/can_bridge warnings) and the files available. For time series use bag_topic / can_signal."""
    m = mgr().describe(run_id)
    d = mgr().run_dir(run_id)
    files = sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file())
    sizes = {f: (d / f).stat().st_size for f in files if f.count("/") == 0 or f.startswith("bag/")}
    return {**m, "result": mgr().result_section(run_id), "files": sizes,
            "download": "GET /runs/<id>/files/<path> on the same host and port (same bearer token)"}


@mcp.tool()
def cancel_run(run_id: str) -> dict:
    """Cancel a queued run, or stop the running one (recordings are saved first, then the stack is restarted)."""
    return mgr().cancel(run_id)


@mcp.tool()
def delete_run(run_id: str) -> str:
    """Delete a finished run and its recordings from the remote disk."""
    mgr().delete(run_id)
    return f"deleted {run_id}"


# ---- rosbag -----------------------------------------------------------
@mcp.tool()
def bag_info(run_id: str) -> dict:
    """Rosbag summary: duration, and each topic's type, message count and rate."""
    return bags.info(bags.find_bag(mgr().run_dir(run_id)))


@mcp.tool()
def bag_topic(run_id: str, topic: str, field: Optional[str] = None, start_s: float = 0.0,
              end_s: Optional[float] = None, max_samples: int = 50) -> dict:
    """Samples of one topic, times in seconds from bag start, evenly downsampled to max_samples (<=500).
    With `field` (dotted path such as 'pose.pose.position.x' or 'twist.twist.linear.x') returns a numeric series
    plus min/max/mean/first/last; without it, whole messages (long arrays truncated)."""
    return bags.topic_series(bags.find_bag(mgr().run_dir(run_id)), topic, field, start_s, end_s, max_samples)


# ---- CAN log ----------------------------------------------------------
@mcp.tool()
def can_summary(run_id: str) -> dict:
    """CAN log summary decoded with can-network/ricebot.dbc: per message count and rate, plus any unknown ids."""
    return canlogs.summary(_file(run_id, "can.log"))


@mcp.tool()
def can_signal(run_id: str, message: str, signals: Optional[list[str]] = None, start_s: float = 0.0,
               end_s: Optional[float] = None, max_samples: int = 50) -> dict:
    """Decoded signals of one DBC message over time (seconds from first frame), downsampled, with min/max/mean per signal."""
    return canlogs.signal_series(_file(run_id, "can.log"), message, signals, start_s, end_s, max_samples)


# ---- plain HTTP routes (not MCP): health + artifact download ----------
@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request):
    return PlainTextResponse("ok")


@mcp.custom_route("/runs/{run_id}/files/{path:path}", methods=["GET"])
async def download(request: Request):
    try:
        base = mgr().run_dir(request.path_params["run_id"]).resolve()
    except KeyError:
        return JSONResponse({"error": "no such run"}, status_code=404)
    p = (base / request.path_params["path"]).resolve()
    if base not in p.parents or not p.is_file():   # also blocks ../ and symlinks that leave the run
        return JSONResponse({"error": "not found"}, status_code=404)
    return FileResponse(p)


class BearerAuth:
    """ASGI middleware: require `Authorization: Bearer <token>` on everything except /health."""

    def __init__(self, app, token: str):
        self.app, self.token = app, token.encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] != "/health":
            got = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(got, b"Bearer " + self.token):
                await JSONResponse({"error": "unauthorized"}, status_code=401)(scope, receive, send)
                return
        await self.app(scope, receive, send)


def main():
    import uvicorn
    if not LOOPBACK and not TOKEN:
        sys.exit(f"refusing to listen on {HOST} without RICEBOT_SIM_TOKEN (bind 127.0.0.1 and use an SSH forward, or set a token)")
    mgr()   # recover stale runs before accepting requests
    app = mcp.streamable_http_app()
    if TOKEN:
        app = BearerAuth(app, TOKEN)
    print(f"ricebot-sim MCP on http://{HOST}:{PORT}/mcp  (repo {REPO}, auth {'token' if TOKEN else 'none'})", flush=True)
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
