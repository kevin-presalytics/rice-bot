"""Read rosbag2 recordings (mcap or sqlite3) without ROS, using the pure-Python `rosbags` library.

Everything returns small, JSON-able summaries: the caller asks for a topic and
a field path and gets a downsampled series plus min/max/mean, never a raw dump.
"""
from __future__ import annotations

import math
from dataclasses import fields, is_dataclass
from pathlib import Path
from typing import Any

from rosbags.highlevel import AnyReader


def find_bag(run_dir: Path) -> Path:
    b = run_dir / "bag"
    if b.is_dir() and (b / "metadata.yaml").exists():
        return b
    raise FileNotFoundError("this run has no finished rosbag (bag/metadata.yaml missing): was it recorded, "
                            "and has the run ended?")


def info(bag: Path) -> dict:
    with AnyReader([bag]) as r:
        t0 = r.start_time / 1e9
        topics = sorted(({"topic": c.topic, "type": c.msgtype, "count": c.msgcount} for c in r.connections),
                        key=lambda x: x["topic"])
        merged: dict[str, dict] = {}
        for t in topics:   # a topic can appear once per connection (e.g. several publishers)
            m = merged.setdefault(t["topic"], {**t, "count": 0})
            m["count"] += t["count"]
        dur = (r.end_time - r.start_time) / 1e9
        out = []
        for t in merged.values():
            t["hz"] = round(t["count"] / dur, 2) if dur > 0 else None
            out.append(t)
        return {"start_unix": t0, "duration_s": round(dur, 3), "message_count": r.message_count, "topics": out}


def _to_plain(v: Any, depth: int = 0) -> Any:
    if is_dataclass(v):
        if depth > 6:
            return "…"
        return {f.name: _to_plain(getattr(v, f.name), depth + 1) for f in fields(v)}
    if hasattr(v, "tolist"):          # numpy
        v = v.tolist()
    if isinstance(v, (list, tuple)):
        return [_to_plain(x, depth + 1) for x in v[:16]] + (["…"] if len(v) > 16 else [])
    if isinstance(v, float) and not math.isfinite(v):
        return None
    if isinstance(v, bytes):
        return f"<{len(v)} bytes>"
    return v


def _get(msg: Any, path: str) -> Any:
    for part in path.split("."):
        msg = msg[int(part)] if part.isdigit() else getattr(msg, part)
    return msg


def topic_series(bag: Path, topic: str, field: str | None = None, start_s: float = 0.0,
                 end_s: float | None = None, max_samples: int = 50) -> dict:
    """Samples of one topic. With `field` (dotted path, e.g. 'pose.pose.position.x') the series is numeric
    and gets summary stats; without it, whole messages (truncated arrays) are returned."""
    max_samples = max(1, min(max_samples, 500))
    with AnyReader([bag]) as r:
        conns = [c for c in r.connections if c.topic == topic]
        if not conns:
            raise KeyError(f"topic {topic!r} not in bag; have: {sorted({c.topic for c in r.connections})}")
        t0 = r.start_time
        lo = t0 + int(start_s * 1e9)
        hi = t0 + int(end_s * 1e9) if end_s is not None else r.end_time + 1
        rows = []
        for conn, ts, raw in r.messages(connections=conns, start=lo, stop=hi):
            msg = r.deserialize(raw, conn.msgtype)
            rows.append(((ts - t0) / 1e9, msg))
    n = len(rows)
    step = max(1, math.ceil(n / max_samples))
    pick = rows[::step]
    out: dict = {"topic": topic, "msgtype": conns[0].msgtype, "matched": n, "returned": len(pick), "stride": step}
    if field:
        series = []
        for t, m in rows:
            v = _get(m, field)
            if isinstance(v, (int, float, bool)):
                series.append((t, float(v)))
            else:
                raise TypeError(f"{field!r} is {type(v).__name__}, not a number; narrow the path")
        if series:
            vals = [v for _, v in series]
            out["stats"] = {"min": min(vals), "max": max(vals), "mean": sum(vals) / len(vals),
                            "first": vals[0], "last": vals[-1], "t_first": series[0][0], "t_last": series[-1][0]}
        out["samples"] = [[round(t, 3), v] for t, v in series[::step]]
    else:
        out["samples"] = [{"t": round(t, 3), "msg": _to_plain(m)} for t, m in pick]
    return out
