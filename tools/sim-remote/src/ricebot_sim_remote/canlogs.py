"""Read `candump -L` logs and decode them with the project DBC (can-network/ricebot.dbc)."""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterator

import cantools

from .runs import REPO

DBC = REPO / "can-network" / "ricebot.dbc"
# (1700000000.123456) vcan0 123#DEADBEEF     (extended ids print as 8 hex digits; CAN FD uses '##')
LINE = re.compile(r"^\((\d+\.\d+)\)\s+(\S+)\s+([0-9A-Fa-f]+)#(#[0-9A-Fa-f]\s*)?([0-9A-Fa-f]*)")

_db = None


def db(path: Path = DBC):
    global _db
    if _db is None or _db[0] != path:
        _db = (path, cantools.database.load_file(str(path)))
    return _db[1]


def frames(path: Path) -> Iterator[tuple[float, int, bytes]]:
    with path.open(errors="replace") as f:
        for line in f:
            m = LINE.match(line)
            if not m:
                continue
            fid = int(m.group(3), 16)
            if len(m.group(3)) > 3:        # candump prints 8 hex digits for extended ids
                fid |= 0x80000000
            yield float(m.group(1)), fid, bytes.fromhex(m.group(5))


def _msg(d, fid: int):
    for key in (fid, fid & 0x7FFFFFFF):
        try:
            return d.get_message_by_frame_id(key)
        except KeyError:
            continue
    return None


def summary(path: Path, dbc: Path = DBC) -> dict:
    d = db(dbc)
    per: dict[str, dict] = defaultdict(lambda: {"count": 0, "first": None, "last": None})
    unknown: dict[str, int] = defaultdict(int)
    t_first = t_last = None
    total = 0
    for ts, fid, _ in frames(path):
        total += 1
        t_first = ts if t_first is None else t_first
        t_last = ts
        m = _msg(d, fid)
        if m is None:
            unknown[hex(fid & 0x1FFFFFFF)] += 1
            continue
        e = per[m.name]
        e["count"] += 1
        e["first"] = ts if e["first"] is None else e["first"]
        e["last"] = ts
    dur = (t_last - t_first) if total else 0.0
    msgs = []
    for name, e in sorted(per.items()):
        span = e["last"] - e["first"]
        msgs.append({"message": name, "count": e["count"],
                     "hz": round((e["count"] - 1) / span, 2) if span > 0 else None})
    return {"frames": total, "duration_s": round(dur, 3), "start_unix": t_first, "messages": msgs,
            "unknown_ids": dict(unknown)}


def signal_series(path: Path, message: str, signals: list[str] | None = None, start_s: float = 0.0,
                  end_s: float | None = None, max_samples: int = 50, dbc: Path = DBC) -> dict:
    max_samples = max(1, min(max_samples, 500))
    d = db(dbc)
    try:
        want = d.get_message_by_name(message)
    except KeyError:
        raise KeyError(f"no message {message!r} in the DBC; have: {sorted(m.name for m in d.messages)}")
    names = signals or [s.name for s in want.signals]
    bad = [s for s in names if s not in {x.name for x in want.signals}]
    if bad:
        raise KeyError(f"{message} has no signals {bad}; have: {[s.name for s in want.signals]}")
    rows: list[tuple[float, dict[str, Any]]] = []
    t0 = None
    for ts, fid, data in frames(path):
        t0 = ts if t0 is None else t0
        rel = ts - t0
        if rel < start_s or (end_s is not None and rel > end_s):
            continue
        m = _msg(d, fid)
        if m is None or m.name != message:
            continue
        try:
            dec = m.decode(data, decode_choices=False)
        except Exception:
            continue     # short/garbled frame: skip, don't abort the whole read
        rows.append((rel, {k: dec[k] for k in names}))
    n = len(rows)
    step = max(1, -(-n // max_samples))
    stats = {}
    for s in names:
        vals = [r[s] for _, r in rows if isinstance(r[s], (int, float))]
        if vals:
            stats[s] = {"min": min(vals), "max": max(vals), "mean": sum(vals) / len(vals),
                        "first": vals[0], "last": vals[-1]}
    return {"message": message, "matched": n, "returned": len(rows[::step]), "stride": step, "stats": stats,
            "samples": [{"t": round(t, 3), **r} for t, r in rows[::step]]}
