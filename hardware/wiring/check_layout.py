#!/usr/bin/env python3
"""Layout lint for pages/*.xml: overlapping components, and wires whose
orthogonal route (exit → mid-x → entry) passes through a third component."""
import glob, re, xml.etree.ElementTree as ET

def boxes(root):
    out, pins = {}, {}
    cells = {c.get("id"): c for c in root.iter("mxCell")}
    for cid, c in cells.items():
        g = c.find("mxGeometry")
        if g is None or c.get("vertex") != "1":
            continue
        x, y, w, h = (float(g.get(k, 0)) for k in ("x", "y", "width", "height"))
        if c.get("parent") == "1" and "swimlane" in (c.get("style") or ""):
            out[cid] = (x, y, x + w, y + h)
        elif c.get("parent") in cells and "swimlane" in (cells[c.get("parent")].get("style") or ""):
            pins[cid] = (c.get("parent"), x, y, w, h)
    return out, pins, cells

def pin_point(pid, side_x, comps, pins):
    par, x, y, w, h = pins[pid]
    bx = comps[par]
    return bx[0] + x + side_x * w, bx[1] + y + h / 2, par

def hits(seg, box, pad=2):
    (x1, y1), (x2, y2) = seg
    bx1, by1, bx2, by2 = box
    if y1 == y2:
        return by1 + pad < y1 < by2 - pad and min(x1, x2) < bx2 - pad and max(x1, x2) > bx1 + pad
    return bx1 + pad < x1 < bx2 - pad and min(y1, y2) < by2 - pad and max(y1, y2) > by1 + pad

for f in sorted(glob.glob("pages/*.xml"), key=lambda s: int(re.findall(r"\d+", s)[0])):
    root = ET.parse(f).getroot()
    comps, pins, cells = boxes(root)
    title = cells["title"].get("value")
    ov = [(a, b) for a in comps for b in comps if a < b and not (
        comps[a][2] <= comps[b][0] or comps[b][2] <= comps[a][0] or comps[a][3] <= comps[b][1] or comps[b][3] <= comps[a][1])]
    bad = []
    for c in root.iter("mxCell"):
        if c.get("edge") != "1" or not c.get("source"):
            continue
        st = c.get("style")
        ex = float(re.search(r"exitX=([\d.]+)", st).group(1)); en = float(re.search(r"entryX=([\d.]+)", st).group(1))
        ax, ay, pa = pin_point(c.get("source"), ex, comps, pins)
        bx, by, pb = pin_point(c.get("target"), en, comps, pins)
        mx = (ax + bx) / 2
        segs = [((ax, ay), (mx, ay)), ((mx, ay), (mx, by)), ((mx, by), (bx, by))]
        crossed = [k for k, b in comps.items() if k not in (pa, pb) and any(hits(s, b) for s in segs)]
        if crossed:
            bad.append(f"{c.get('source')}→{c.get('target')} crosses {','.join(crossed)}")
    print(f"{f}: {len(comps)} comps, overlaps={ov or 'none'}, wires crossing boxes={len(bad)}")
    for b in bad[:12]:
        print("   ", b)
