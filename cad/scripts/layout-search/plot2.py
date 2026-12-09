"""Constraint plots (study plots, boxes only). Usage: plot2.py plan|side|front [result.json|-] out.svg
plan: coloured by height class; fixed parts grey, keep-outs hatched. side/front: every part projected, with the height limits."""
import json, math, sys
import search as S
mode, resf, out = sys.argv[1], sys.argv[2], sys.argv[3]
boxes, _, _ = S.load()
for n in S.SKIP: boxes.pop(n, None)
res = json.load(open(resf)) if resf != "-" else None
if res:
    for n in S.NANO: boxes.pop(n, None)
    c = res["centers"]
    for g, (dx, dy, rot, *zm) in res["state"].items():
        for n in S.GROUPS[g]:
            if n in boxes: boxes[n] = S.xf(boxes[n], c[g][0], c[g][1], rot, dx, dy)
R = res["R"] if res else 218
KO = {"QiMetalFree","NanoFanAir","PiCoolerZone","PiPortCables","CANableTerminalAccess","CANableUSB_Plug","ChargePortSpace","PowerSwitchSpace","NanoRJ45_Plug","NanoUSB3_PLACEHOLDER","NanoUSBC_Plug","CameraCone","BumperZone","ScanPlane"}
KO |= {n for n in boxes if n.startswith(("Antenna","MotorTravel","SwingArmZone","WheelWell"))}
member = {n for ns in S.GROUPS.values() for n in ns}
def hcol(b):
    h = b[5] - b[4]
    return "#d62728" if h >= 30 else ("#ff9f1c" if h >= 15 else "#2a9d8f")
sc = 1.7; M = 40
def svg(w, h, body, title):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"><rect width="100%%" height="100%%" fill="white"/>%s%s</svg>' % (w, h, body, "".join('<text x="10" y="%d" font-size="13" font-family="sans-serif">%s</text>' % (18 + 16 * i, t.strip() + ".") for i, t in enumerate(title.rstrip(".").split(". "))))
def label(x, y, t, sz=8): return '<text x="%.0f" y="%.0f" font-size="%d" text-anchor="middle" font-family="sans-serif">%s</text>' % (x, y, sz, t)
o = []
if mode == "plan":
    W = int(2 * 235 * sc) + 2 * M; H = int(300 * sc) + 2 * M + 50
    P = lambda x, y: (M + (235 - y) * sc, M + 50 + (50 - x) * sc)   # front up, +Y left
    for n, b in sorted(boxes.items(), key=lambda kv: (kv[1][5] - kv[1][4]) * (kv[0] not in KO), reverse=False):
        if n in ("Lidar_C1",) or n.startswith(("ToF", "Camera", "Hub", "Shaft", "Gearbox", "Motor", "Encoder", "Wheel_", "Seal", "Filter")) and n not in ("WheelWell_L", "WheelWell_R"): pass
        (xa, ya), (xb, yb) = P(b[1], b[3]), P(b[0], b[2])
        if n in KO:
            o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#777" stroke-dasharray="3 2" stroke-width="0.8"/>' % (xa, ya, xb - xa, yb - ya)); continue
        fill = hcol(b) if (n in member or n in ("Bin", "FanBox", "RiserDuct")) else "#b8b8b8"
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.65" stroke="#333" stroke-width="0.6"/>' % (xa, ya, xb - xa, yb - ya, fill))
        if (xb - xa) > 38 and (yb - ya) > 12: o.append(label((xa + xb) / 2, (ya + yb) / 2 + 3, n[:16], 7))
    cx, cy = P(0, 0)
    o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#c00" stroke-width="1.5"/>' % (cx, cy, R * sc))
    o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#c00" stroke-dasharray="4 4" stroke-width="0.8"/>' % (cx, cy, (R - 5) * sc))
    o.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#c00"/>' % (cx, cy))
    o.append(label(cx, cy - 8, "axle", 9))
    ly = H - 22
    for i, (c, t) in enumerate((("#d62728", "tall, 30 mm or more (cannot stack)"), ("#ff9f1c", "15 to 30 mm"), ("#2a9d8f", "flat, under 15 mm (stackable)"), ("#b8b8b8", "fixed: wheels, motors, lidar, nozzle"))):
        o.append('<rect x="%d" y="%d" width="12" height="12" fill="%s" fill-opacity="0.65"/><text x="%d" y="%d" font-size="11" font-family="sans-serif">%s</text>' % (M + i * 235, ly, c, M + i * 235 + 16, ly + 10, t))
    title = "Plan view, R %.0f (%.0f mm wide). Front up, +Y left. Red ring = turning circle, dashed = 5 mm margin. Dashed boxes = keep-outs. %s" % (R, 2 * R, "No Nano, search layout." if res else "Current R 218 layout (with Nano).")
    open(out, "w").write(svg(W, H, "\n".join(o), title))
else:
    ax = 0 if mode == "side" else 2           # side: horizontal = X (front right); front: horizontal = Y
    zs = 3.2; W = int(520 * sc) + 2 * M; H = int(125 * zs) + 2 * M + 30
    lo, hi = (-230, 60) if mode == "side" else (-235, 235)
    sx = (W - 2 * M) / (hi - lo)
    Z = lambda z: H - M - z * zs
    Hh = lambda v: M + (v - lo) * sx
    for n, b in boxes.items():
        if n in KO or n.startswith(("Wheel", "Seal")) and n not in ("Wheel_L",): continue
        a0, a1 = b[ax], b[ax + 1]
        xa, xb = sorted((Hh(a0), Hh(a1)))
        fill = hcol(b) if (n in member or n in ("Bin", "FanBox", "RiserDuct")) else "#b8b8b8"
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.35" stroke="#333" stroke-width="0.5"/>' % (xa, Z(b[5]), max(xb - xa, 0.6), (b[5] - b[4]) * zs, fill))
    for z, t, c in ((0, "floor", "#000"), (21, "underside of the body, z 21", "#888"), (25, "base-plate top, z 25", "#888"), (71, "top-plate underside, z 71", "#888"), (78.5, "top-plate top, z 78.5 (highest part except the lidar)", "#1f77b4"), (83.5, "laser plane, z 83.5", "#2ca02c"), (95, "lidar top, z 95", "#2ca02c"), (101.6, "toe kick, z 101.6", "#d62728")):
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1" stroke-dasharray="5 3"/><text x="%d" y="%.1f" font-size="10" fill="%s" font-family="sans-serif">%s</text>' % (M, W - M, Z(z), Z(z), c, M + 4, Z(z) - 3, c, t))
    title = "%s view (all parts projected, R %.0f). Horizontal: %s. Red = tall (30 mm or more), orange 15-30, green flat. The usable band is z 25 to 71 (46 mm)." % ("Side" if mode == "side" else "Front", R, "front is on the right" if mode == "side" else "+Y left")
    open(out, "w").write(svg(W, H, "\n".join(o), title))
