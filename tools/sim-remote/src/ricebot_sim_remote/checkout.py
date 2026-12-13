"""Prepare the code and containers for a run.

A run with `ref` uses that branch of `origin`, checked out in a worktree of its own, under a compose
project of its own: its build volumes are separate, so switching code can never leave the main
checkout with another branch's binaries. The server's own checkout is never switched or modified.
"""
from __future__ import annotations

import hashlib
import os
import re
import time
from pathlib import Path
from typing import Callable

MAIN_PROJECT, REF_PROJECT = "ricebot", "ricebot-ref"
NODES = ["drive-node", "sensor-node", "vacuum-node", "power-node"]
SERVICES = ["sim", "pi", "jetson", *NODES]
# What a branch run needs from the main checkout's .env; nothing else (in particular not the sim server's token).
ENV_KEYS = ("ROS_BASE", "RENDER_GID", "NVIDIA_VISIBLE_DEVICES", "RICEBOT_VISION_TOKEN")
# A change to one of these means the images must be rebuilt.
IMAGE_INPUTS = ("compose.yaml", "src/modules/ros/Dockerfile", "src/modules/ros/rust-toolchain.toml",
                "src/modules/firmware/Dockerfile", "src/modules/firmware/rust-toolchain.toml",
                "src/modules/models/Dockerfile")

# cargo colours its output, even into a log: a code sits between "Running" and the space after it.
_COLOUR = re.compile(r"\x1b\[[0-9;]*m")

Step = Callable[..., str]   # step(argv, cwd, env=None) -> output; raises on a non-zero exit or cancel


def checkout(step: Step, repo: Path, worktree: Path, ref: str, sha: str, artifacts: Path) -> str:
    """Put commit `sha` of branch `ref` in the worktree."""
    step(["git", "fetch", "--no-tags", "origin", f"refs/heads/{ref}"], repo)
    if (worktree / ".git").exists():
        step(["git", "checkout", "--detach", "--force", sha], worktree)
        step(["git", "clean", "-fd"], worktree)          # not -x: build output and run/ stay
    else:
        step(["git", "worktree", "add", "--detach", str(worktree), sha], repo)

    env = repo / ".env"
    keep = [l for l in env.read_text().splitlines() if l.split("=", 1)[0] in ENV_KEYS] if env.exists() else []
    out = worktree / ".env"
    out.touch(mode=0o600)
    out.write_text("".join(l + "\n" for l in keep))

    # Recordings belong with all the others, not in the worktree.
    (worktree / "run" / "sim-wires").mkdir(parents=True, exist_ok=True)
    link = worktree / "run" / "artifacts"
    if link.is_dir() and not link.is_symlink():
        link.rmdir()
    if not link.is_symlink():
        link.symlink_to(artifacts.resolve(), target_is_directory=True)

    # Cargo and colcon compare modification times: make this code newer than whatever was built before.
    for f in step(["git", "ls-files", "-z", "src"], worktree).split("\0"):
        if f and (worktree / f).is_file():
            os.utime(worktree / f)
    return sha


def _image_hash(root: Path) -> str:
    h = hashlib.sha256()
    for name in IMAGE_INPUTS:
        p = root / name
        h.update(name.encode() + b"\0" + (p.read_bytes() if p.exists() else b"") + b"\0")
    return h.hexdigest()


def containers(step: Step, docker: str, repo: Path, root: Path, project: str, stamp: Path,
               node_timeout: float = 1800) -> None:
    """Leave `project` ready for sim.sh to run from `root`."""
    env = {"COMPOSE_PROJECT_NAME": project}
    other = MAIN_PROJECT if project == REF_PROJECT else REF_PROJECT
    # Both use the host network and vcan0: only one may be up.
    step([docker, "compose", "stop", *SERVICES], repo, {"COMPOSE_PROJECT_NAME": other})

    # The images are shared by both projects. Without a stamp, assume they match the main checkout.
    want = _image_hash(root)
    have = stamp.read_text() if stamp.exists() else _image_hash(repo)
    if want != have:
        stamp.write_text("unknown")                       # until the build finishes
        step([docker, "compose", "build", "sim", "drive-node", "jetson"], root, env)
    stamp.write_text(want)

    # The node sims build and start their firmware on `up`: recreate them so they run this code, and
    # wait, because sim.sh gives them only a few minutes to connect.
    step([docker, "compose", "up", "-d", "--force-recreate", *NODES], root, env)
    end = time.time() + node_timeout
    for node in NODES:
        retried = False
        while not re.search(rf"Running .*{node}", _COLOUR.sub("", step([docker, "compose", "logs", node], root, env))):
            if not step([docker, "compose", "ps", "--status", "running", "-q", node], root, env).strip():
                if retried:
                    raise RuntimeError(f"{node} exited while building: see `docker compose -p {project} logs {node}`")
                # On empty volumes the four nodes unpack into one cargo registry at once, and one can lose.
                retried = True
                step([docker, "compose", "up", "-d", node], root, env)
            if time.time() > end:
                raise RuntimeError(f"{node} was not running after {node_timeout:.0f} s")
            time.sleep(5)
