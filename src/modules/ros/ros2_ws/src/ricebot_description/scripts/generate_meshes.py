#!/usr/bin/env python3
"""Generate placeholder body meshes (binary STL, metres) from config/robot.yaml.

The real shell isn't modelled in CAD yet, so the sim body is the envelope the
CAD checks enforce: a D-shaped prism up to front_top_z, plus a rear block
(X < front_zone_x) up to rear_top_z, with the bumper as a separate part.
Replace with STL exports from cad/rice-bot.FCStd once the printed parts exist.

    python3 scripts/generate_meshes.py                 # master: meshes/body_*.stl
    python3 scripts/generate_meshes.py single_level    # meshes/single_level_body_*.stl
"""
import math
import pathlib
import struct
import sys

import yaml

PKG = pathlib.Path(__file__).resolve().parents[1]


def d_outline(r, x_front, x_back=None, n=96):
    """Convex D polygon: arc of radius r about the origin, cut by x <= x_front
    (and x >= x_back if given). Counter-clockwise (x, y) points."""
    a0 = math.acos(x_front / r)
    pts = [(r * math.cos(a), r * math.sin(a))
           for a in (a0 + (2 * math.pi - 2 * a0) * i / n for i in range(n + 1))]
    if x_back is not None:
        pts = [p for p in pts if p[0] <= x_back]
        yb = math.sqrt(r * r - x_back * x_back)
        pts = [(x_back, yb)] + pts + [(x_back, -yb)]
    return pts


def prism(poly, z0, z1):
    """Triangles of a closed prism over a convex CCW polygon."""
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    tris = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        tris.append(((cx, cy, z1), (a[0], a[1], z1), (b[0], b[1], z1)))  # top
        tris.append(((cx, cy, z0), (b[0], b[1], z0), (a[0], a[1], z0)))  # bottom
        tris.append(((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1)))  # side
        tris.append(((a[0], a[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)))
    return tris


def write_stl(path, tris):
    with open(path, "wb") as f:
        f.write(b"ricebot placeholder mesh".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for t in tris:
            f.write(struct.pack("<3f", 0, 0, 0))
            for v in t:
                f.write(struct.pack("<3f", *v))
            f.write(b"\0\0")
    print(f"wrote {path.relative_to(PKG)} ({len(tris)} triangles)")


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else "master"
    cfg = "robot.yaml" if variant == "master" else f"robot_{variant}.yaml"
    prefix = "" if variant == "master" else f"{variant}_"
    o = yaml.safe_load((PKG / "config" / cfg).read_text())["outline"]
    r = o["turn_radius"]
    x_body_front = o["front_offset"] - o["bumper_depth"]
    out = PKG / "meshes"
    out.mkdir(exist_ok=True)
    # Lower body: full D behind the bumper, base plate underside to front-zone height.
    write_stl(out / f"{prefix}body_lower.stl",
              prism(d_outline(r, x_body_front), o["base_z"], o["front_top_z"]))
    # Rear block: behind the front zone, up to the tallest parts (lidar sits on
    # top). None for a single-level body.
    if o["rear_top_z"] > o["front_top_z"]:
        write_stl(out / f"{prefix}body_upper.stl",
                  prism(d_outline(r, o["front_zone_x"]), o["front_top_z"], o["rear_top_z"]))


if __name__ == "__main__":
    main()
