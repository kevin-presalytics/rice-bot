"""Plan-view SVG of a search result (study plot, not a CAD drawing). Usage: plot.py result.json out.svg"""
import json, sys, math
sys.argv += [None] * 3
import search as S
res = json.load(open(sys.argv[1])); R = res["R"]
boxes, _, _ = S.load()
for n in S.NANO | S.SKIP: boxes.pop(n, None)
member = {n: g for g, ns in S.GROUPS.items() for n in ns}
sc = 1.6; W = 2 * 260 * sc
def P(x, y): return (260 * sc - y * sc, 260 * sc - x * sc)   # +X up the page (front), +Y left
def rect(b, fill, op, stroke="#444"):
    (xa, ya), (xb, yb) = P(b[1], b[3]), P(b[0], b[2])
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-width="0.6"/>' % (xa, ya, xb - xa, yb - ya, fill, op, stroke)
o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><rect width="100%%" height="100%%" fill="white"/>' % (W, W, W, W)]
cx, cy = P(0, 0)
o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#c00" stroke-dasharray="6 4"/>' % (cx, cy, R * sc))
col = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#46f0f0", "#f032e6", "#bcf60c", "#008080", "#9a6324", "#800000", "#808000", "#000075", "#fabebe", "#aaffc3", "#e6beff", "#ffd8b1", "#808080"]
gi = {g: i for i, g in enumerate(S.GROUPS)}
kos = {"QiMetalFree", "PiCoolerZone", "PiPortCables", "CANableTerminalAccess", "CANableUSB_Plug", "ChargePortSpace", "PowerSwitchSpace"} | {n for n in boxes if n.startswith("Antenna") or "Keep" in n or "Travel" in n or "Well" in n or "Zone" in n}
for n, b in boxes.items():
    if n not in member: o.append(rect(b, "#bbb", 0.35 if n not in kos else 0.12))
for g, (dx, dy, rot) in res["state"].items():
    c = res["centers"][g]
    for n in S.GROUPS[g]:
        if n not in boxes: continue
        b = S.xf(boxes[n], c[0], c[1], rot, dx, dy)
        o.append(rect(b, col[gi[g] % len(col)], 0.12 if n in kos else 0.6))
        (x, y) = P((b[0] + b[1]) / 2, (b[2] + b[3]) / 2)
        if n not in kos: o.append('<text x="%.0f" y="%.0f" font-size="8" text-anchor="middle" font-family="sans-serif">%s</text>' % (x, y, n[:14]))
o.append('<text x="10" y="18" font-size="14" font-family="sans-serif">No-Nano layout study: R %.0f mm (%.0f mm wide). Front is up, +Y left. Boxes only, no walls or ducts.</text></svg>' % (R, 2 * R))
open(sys.argv[2], "w").write("\n".join(o))
