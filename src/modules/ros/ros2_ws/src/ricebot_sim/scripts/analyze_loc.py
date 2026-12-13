#!/usr/bin/env python3
"""Where does a localisation error come from? Reads run.csv from record_run.py.

    python3 analyze_loc.py /tmp/run.csv [threshold_m=0.15]

The map pose is the EKF pose (odom) corrected by SLAM (map -> odom). Ground truth is the world pose;
the map frame is the dock frame, so the world pose is rotated to it first. For each episode where the
map pose is off by more than the threshold for over 3 s, print which layer moved first.
"""
import csv
import math
import sys

DOCK = (-1.825, -1.0, math.pi)       # world pose of the dock = origin of the map frame


def to_map(x, y, th):
    c, s = math.cos(-DOCK[2]), math.sin(-DOCK[2])
    dx, dy = x - DOCK[0], y - DOCK[1]
    return c * dx - s * dy, s * dx + c * dy, math.remainder(th - DOCK[2], 2 * math.pi)


def f(r, k):
    try:
        return float(r[k])
    except (KeyError, ValueError):
        return float("nan")


def main():
    path, thr = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.15
    rows = [r for r in csv.DictReader(open(path)) if r.get("map_x") not in ("", "nan", None)]
    out = []
    for r in rows:
        gx, gy, gth = to_map(f(r, "gt_x"), f(r, "gt_y"), f(r, "gt_yaw"))
        em = math.hypot(f(r, "map_x") - gx, f(r, "map_y") - gy)
        ym = math.degrees(math.remainder(f(r, "map_yaw") - gth, 2 * math.pi))
        eo = math.hypot(f(r, "odom_x") - gx, f(r, "odom_y") - gy)    # odom frame starts at the dock too
        yo = math.degrees(math.remainder(f(r, "odom_yaw") - gth, 2 * math.pi))
        out.append((f(r, "t"), em, ym, eo, yo, f(r, "m2o_x"), f(r, "m2o_y"), math.degrees(f(r, "m2o_yaw")), r))
    print("rows %d, map error median %.3f m, max %.2f m" % (len(out), sorted(o[1] for o in out)[len(out) // 2], max(o[1] for o in out)))
    start = None
    eps = []
    for i, o in enumerate(out):
        bad = o[1] > thr
        if bad and start is None:
            start = i
        if not bad and start is not None:
            if out[i][0] - out[start][0] > 3:
                eps.append((start, i))
            start = None
    if start is not None:
        eps.append((start, len(out) - 1))
    wall = [f(o[8], "wall") for o in out]
    for a, b in eps:
        print("\nEPISODE t=%.0f..%.0f  map err max %.2f m" % (out[a][0], out[b][0], max(o[1] for o in out[a:b + 1])))
        for k in range(max(0, a - 40), min(len(out), a + 40), 4):
            o, r = out[k], out[k][8]
            print("  t=%.1f wall+%.1f  map %.2f m %+4.0f°  EKF %.2f m %+4.0f°  SLAM corr (%.2f,%.2f,%+4.0f°)  lag imu %s odom %s scan %s | %s" % (
                o[0], wall[k] - wall[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], r.get("imu_lag"), r.get("odom_lag"), r.get("scan_lag"), r["mission"][:24]))
    # stalls: sim time that jumped while wall time passed, or the reverse
    print("\nsim-time gaps > 0.5 s:", [(round(out[k][0]), round(out[k + 1][0] - out[k][0], 1)) for k in range(len(out) - 1) if out[k + 1][0] - out[k][0] > 0.5][:12])


if __name__ == "__main__":
    main()
