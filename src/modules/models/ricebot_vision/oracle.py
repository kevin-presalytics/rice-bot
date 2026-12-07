"""Ground truth through the camera model, then degraded the way a detector would be (ADR 0009 §6 A).

Stateless about the world: everything it needs arrives in `frame.hints`:
  camera  {x, z, pitch, hfov, width, height}      (robot*.yaml `camera:`)
  robot   [x, y, yaw]                             world pose at the image stamp
  objects [{id, class, shape: circle|rect, x, y, r | w+d, h}]
  patches [{id, grains: [[x, y], ...]}]           grains still on the floor

`labels` are the true boxes (no noise, misses or false alarms) for training. Occlusion is not checked.
"""
import math
import random

from .backends import Backend, Result, Unavailable

# class -> (base confidence, apparent size in px at which 63 % of it is reached). ASSUMED.
CLASSES = {
    "rice_patch": (0.90, 15.0),
    "dog_bowl": (0.92, 22.0),
    "chair": (0.90, 35.0),
    "table": (0.90, 35.0),
    "unlabelled": (0.38, 25.0),
}
MIN_BOX_PX = 8


def project(cam, robot, pts):
    """World points -> [(u, v)], or None if any is behind the camera."""
    x, y, yaw = robot
    c, s = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(cam["pitch"]), math.sin(cam["pitch"])
    f = (cam["width"] / 2.0) / math.tan(cam["hfov"] / 2.0)
    out = []
    for px, py, pz in pts:
        dx, dy = px - x, py - y
        rx, ry, rz = c * dx + s * dy - cam["x"], -s * dx + c * dy, pz - cam["z"]
        zo = rx * cp - rz * sp
        if zo <= 0.03:
            return None
        yo = -(rx * sp + rz * cp)
        out.append((cam["width"] / 2.0 - f * ry / zo, cam["height"] / 2.0 + f * yo / zo))
    return out


def box_of(cam, robot, pts):
    pr = project(cam, robot, pts)
    if pr is None:
        return None
    us, vs = [p[0] for p in pr], [p[1] for p in pr]
    x0, y0, x1, y1 = min(us), min(vs), max(us), max(vs)
    area = max((x1 - x0) * (y1 - y0), 1e-6)
    cx0, cy0 = max(x0, 0), max(y0, 0)
    cx1, cy1 = min(x1, cam["width"]), min(y1, cam["height"])
    if cx1 <= cx0 or cy1 <= cy0 or (cx1 - cx0) * (cy1 - cy0) / area < 0.6:
        return None
    w, h = cx1 - cx0, cy1 - cy0
    if min(w, h) < 2 or max(w, h) < MIN_BOX_PX:
        return None
    return [cx0, cy0, cx1, cy1]


def _corners(x0, x1, y0, y1, h):
    return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0.0, h)]


def true_boxes(hints):
    cam, robot = hints["camera"], hints["robot"]
    out = []
    for o in hints.get("objects", []):
        hw, hd = (o["r"], o["r"]) if o["shape"] == "circle" else (o["w"] / 2.0, o["d"] / 2.0)
        box = box_of(cam, robot, _corners(o["x"] - hw, o["x"] + hw, o["y"] - hd, o["y"] + hd, o["h"]))
        if box:
            out.append({"cls": o["class"], "id": o["id"], "box": box})
    for p in hints.get("patches", []):
        if not p["grains"]:
            continue
        xs, ys = [g[0] for g in p["grains"]], [g[1] for g in p["grains"]]
        pad = 0.006
        box = box_of(cam, robot, _corners(min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad, 0.004))
        if box:
            out.append({"cls": "rice_patch", "id": p["id"], "box": box})
    return out


class Oracle(Backend):
    def __init__(self, seed=1, p_miss=0.1, p_false=0.02):
        self.rng = random.Random(seed)
        self.p_miss, self.p_false = p_miss, p_false

    def infer(self, frame):
        if not frame.hints:
            raise Unavailable("the oracle needs sim hints")
        try:
            labels = true_boxes(frame.hints)
            cam = frame.hints["camera"]
            dets = []
            for t in labels:
                x0, y0, x1, y1 = t["box"]
                base, s0 = CLASSES.get(t["cls"], CLASSES["unlabelled"])
                conf = base * (1 - math.exp(-math.sqrt((x1 - x0) * (y1 - y0)) / s0)) + self.rng.gauss(0, 0.04)
                if conf < 0.15 or self.rng.random() < self.p_miss:
                    continue
                dets.append({"cls": t["cls"], "conf": round(max(min(conf, 0.99), 0.0), 3),
                             "box": [round(v + self.rng.gauss(0, 1.5), 1) for v in t["box"]]})
            if self.rng.random() < self.p_false:
                u = self.rng.uniform(100, cam["width"] - 100)
                v = self.rng.uniform(cam["height"] * 0.7, cam["height"] * 0.95)
                dets.append({"cls": "rice_patch", "conf": round(self.rng.uniform(0.25, 0.5), 3),
                             "box": [u - 20, v - 6, u + 20, v + 6]})
        except (KeyError, TypeError, ValueError, IndexError) as e:
            raise Unavailable("bad hints: %r" % e)
        return Result(dets, "oracle", labels)
