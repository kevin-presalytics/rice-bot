"""Run configuration: a validated, closed set of knobs that map onto `scripts/sim.sh` options.

Nothing here is a free-form shell string. Every value is a bounded number, an
enum, or a string matching a strict pattern, so a caller (or a confused LLM)
cannot inject commands on the machine that runs the simulation.
"""
from __future__ import annotations

import os
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

_TOPIC = re.compile(r"^/[A-Za-z0-9_/]+$")
_PATH = re.compile(r"^[A-Za-z0-9_./-]+$")
_LABEL = re.compile(r"^[A-Za-z0-9 ._:+-]{0,80}$")
_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,100}$")


class RunConfig(BaseModel):
    """One simulation run (maps onto scripts/sim.sh; defaults match it, except where noted)."""

    ref: Optional[str] = Field(
        None, description="Branch of the GitHub remote to test, e.g. 'my-feature'. PUSH IT FIRST: the runner fetches "
        "it from GitHub and never sees local or uncommitted work. Default: whatever is checked out on the sim machine.")
    auto: bool = Field(False, description="Autonomous mission (sim.sh --auto). Turns the camera on unless camera is set.")
    vision: Literal["oracle", "remote"] = Field(
        "oracle", description="With auto: where detection runs. remote = the inference server on the sim machine.")
    variant: Literal["single_level", "master"] = Field(
        "single_level", description="Robot body variant: single_level (whole body under the toe-kick) or master.")
    rtf: float = Field(
        1.0, ge=0, le=100, description="Target sim seconds per wall second. 1 = real time, 0 = as fast as possible.")
    lockstep_ms: int = Field(
        20, ge=1, le=1000, description="How far Gazebo may run ahead of the plant (ms of sim time). Raise for rtf > 1.")
    camera: bool = Field(
        False, description="Render the robot camera. Default off (nothing in the sim uses it yet; it is slow).")
    release: bool = Field(True, description="Use release builds of the Rust nodes (faster plant).")
    soc: float = Field(0.8, ge=0, le=1, description="Starting battery state of charge, 0..1.")
    no_mission: bool = Field(False, description="Bring the stack up without mission_manager (it then just idles until timeout).")
    mission_file: Optional[str] = Field(
        None, description="Plan file path inside the containers (e.g. /workspace/src/modules/ros/...). Default: the variant's kitchen plan.")
    timeout_s: int = Field(1800, ge=30, le=14400, description="Wall-clock seconds to wait for the mission to finish.")
    bag_topics: Optional[list[str]] = Field(
        None, description="Topics to record in the rosbag. Default: every topic except image / pointcloud / depth ones.")
    label: str = Field("", description="Free-text note stored with the run (e.g. what this run is testing).")

    @field_validator("ref")
    @classmethod
    def _branch(cls, v):
        if v is not None and (not _REF.match(v) or ".." in v or "//" in v or v.endswith(("/", ".", ".lock"))):
            raise ValueError("ref: a branch name (letters, digits, . _ - /)")
        return v

    @model_validator(mode="after")
    def _combine(self):
        if self.vision == "remote" and not self.auto:
            raise ValueError("vision: remote needs auto")
        if self.auto and "camera" not in self.model_fields_set:
            self.camera = True
        return self

    @field_validator("mission_file")
    @classmethod
    def _mission(cls, v):
        if v is not None and (not _PATH.match(v) or ".." in v.split("/")):
            raise ValueError("mission_file: letters, digits, . _ - / only, no '..'")
        return v

    @field_validator("bag_topics")
    @classmethod
    def _topics(cls, v):
        if v is not None:
            if not v or len(v) > 100:
                raise ValueError("bag_topics: 1..100 topics")
            for t in v:
                if not _TOPIC.match(t):
                    raise ValueError(f"bad topic name {t!r}")
        return v

    @field_validator("label")
    @classmethod
    def _label(cls, v):
        if not _LABEL.match(v):
            raise ValueError("label: up to 80 chars of letters, digits, space and . _ : + -")
        return v

    def sim_args(self, run_id: str) -> list[str]:
        """Argument vector for scripts/sim.sh (no shell involved: passed to Popen as a list)."""
        a = ["--variant", self.variant, "--rtf", f"{self.rtf:g}", "--lockstep-ms", str(self.lockstep_ms),
             "--soc", f"{self.soc:g}", "--timeout", str(self.timeout_s), "--record", run_id]
        if self.auto:
            a.append("--auto")
        if self.vision == "remote":
            a += ["--vision", "remote", "--vision-url", os.environ.get("RICEBOT_SIM_VISION_URL", "http://127.0.0.1:9200")]
        if not self.camera:
            a.append("--no-camera")
        if self.release:
            a.append("--release")
        if self.no_mission:
            a.append("--no-mission")
        if self.mission_file:
            a += ["--mission", self.mission_file]
        if self.bag_topics:
            a += ["--bag-topics", " ".join(self.bag_topics)]
        return a
