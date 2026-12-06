#!/usr/bin/env python3
"""Summarise a record_run.py CSV: localisation error (map pose vs ground
truth) over time, bumper contacts, rice collected.

    python3 analyze_run.py /tmp/run.csv [origin_x origin_y origin_yaw_deg] [every_n]

`origin` is the dock pose in the world (default: the kitchen dock, as in
kitchen_mission.txt), i.e. where the map frame starts.
"""
import csv
import math
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/run.csv"
ox, oy, oth = (float(v) for v in sys.argv[2:5]) if len(sys.argv) > 4 else (-1.825, -1.0, 180.0)
every = int(sys.argv[5]) if len(sys.argv) > 5 else 150
oth = math.radians(oth)
rows = list(csv.DictReader(open(path)))
errs, contacts = [], 0
for k, r in enumerate(rows):
    contacts += int(r["contact_l"]) + int(r["contact_r"])
    mx, my = float(r["map_x"]), float(r["map_y"])
    if math.isnan(mx):
        continue
    wx = ox + math.cos(oth) * mx - math.sin(oth) * my
    wy = oy + math.sin(oth) * mx + math.cos(oth) * my
    gx, gy = float(r["gt_x"]), float(r["gt_y"])
    e = math.hypot(gx - wx, gy - wy)
    errs.append(e)
    if k % every == 0 or k == len(rows) - 1:
        print(f"t={float(r['t']):7.1f}  gt=({gx:+.2f},{gy:+.2f})  est=({wx:+.2f},{wy:+.2f})  "
              f"err={e:.3f}  bump={r['bumper_l']}{r['bumper_r']}  rice={r['rice']}  {r['mission'][:28]}")
if errs:
    errs.sort()
    print(f"\n{len(rows)} rows; localisation error median {errs[len(errs)//2]:.3f} m, "
          f"95% {errs[int(len(errs)*0.95)]:.3f} m, max {errs[-1]:.3f} m; contact msgs {contacts}; "
          f"rice {rows[-1]['rice']}")
