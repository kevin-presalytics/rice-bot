# ADAPTED COPY of cad/scripts/insert_walls.py for the single-level alternative (document rice_bot_carriers); the master script is unchanged.
"""Wall around every heat-set insert pocket in the printed parts vs the insert maker's minimum wall,
and (2026-12-02) wall + thread engagement of every PT self-tapping pilot hole vs the EJOT DELTA PT boss design (see PILOT block).

ruthex (3DJake RUT-GE-KASTEN-001, https://www.3djake.com/ruthex/m2-m3-m4-m5-threaded-insert-assortment-box):
  M3 RX-M3x5.7: hole 4.0, min wall 1.6   M2 RX-M2x4: hole 3.2, min wall 1.3   M2.5 RX-M2.5x5.7: hole 3.6 (dims to confirm), wall 1.6 (owner, m25_insert_wall)
Method: every cylindrical face of a printed body whose diameter is an insert-hole alias (insert_dia, m2_insert_dia,
m25_insert_dia) is a pocket. From its surface, rays go radially outward (24 angles x 3 depths over the insert length
from the open end); the wall = length of the first material segment along the ray. Min over the rays is reported.
Read-only. Run in the live FreeCAD (python3 tools/fc.py cad/scripts/insert_walls.py, resumable: run until SUMMARY)
or headless: AppImage freecadcmd cad/scripts/insert_walls.py (reads the saved file).
"""
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import math, time, re
import FreeCAD as App, Part
V = App.Vector
try:
    doc = App.getDocument(getattr(_rb_b, "RB_DOC", "rice_bot_carriers"))
except Exception:
    doc = App.openDocument(RB_WT + "/cad/alt-carriers/rice-bot-carriers.FCStd")
SH = doc.Params
P = lambda a: float(getattr(SH.get(a), "Value", SH.get(a)))
TYPES = [("M3", P("insert_dia"), P("insert_len"), P("m3_insert_wall") if SH.getCellFromAlias("m3_insert_wall") else 1.6),
         ("M2", P("m2_insert_dia"), P("m2_insert_len"), P("m2_insert_wall") if SH.getCellFromAlias("m2_insert_wall") else 1.3),
         ("M2.5", P("m25_insert_dia"), P("insert_len"), P("m25_insert_wall") if SH.getCellFromAlias("m25_insert_wall") else 1.2)]   # M2.5: owner's 1.6 (ruthex dims to confirm)
_sl = {}; exec(open(RB_WT + "/cad/alt-carriers/scripts/sub_lib.py").read(), _sl)     # parts(): the printed parts, found by property (ADR 0015)
PRINTED = [c for c in _sl["parts"](doc, source="printed") if c.TypeId in ("PartDesign::Body", "Part::Mirroring") and c.Shape.Solids]
if globals().get("IW_RESET", True) or "_IW" not in globals():
    _IW = {"done": set(), "rows": [], "pil": []}
IW_RESET = False
# lap alignment-pin holes share the M2.5 hole size (align_hole_d 3.6): not inserts
PIN_XY = []
for o in doc.Objects:
    if o.TypeId == "Sketcher::SketchObject" and "PinHole" in o.Name:
        gp = o.getGlobalPlacement()
        for g in o.Geometry:
            if hasattr(g, "Radius") and hasattr(g, "Center"):
                c = gp.multVec(g.Center); PIN_XY.append((c.x, c.y))
def pockets(s):
    seen = {}
    for f in s.Faces:
        su = f.Surface
        if su.TypeId != "Part::GeomCylinder": continue
        for name, d, ln, wmin in TYPES:
            if abs(2 * su.Radius - d) < 0.005:
                ax = V(su.Axis).normalize()
                c = V(su.Center)
                # axial extent of the face
                ts = [(v.Point - c).dot(ax) for v in f.Vertexes] or [0.0]
                t0, t1 = min(ts), max(ts)
                k = (name, round(c.x + ax.x * 0, 2), round(c.y, 2), round(c.z, 2), round(ax.x, 3), round(ax.y, 3), round(ax.z, 3))
                p0 = seen.get(k)
                seen[k] = (name, d, ln, wmin, c, ax, min(t0, p0[6]) if p0 else t0, max(t1, p0[7]) if p0 else t1)
    return list(seen.values())
def wall(s, name, d, ln, wmin, c, ax, t0, t1):
    # the open end is the end where the material stops; probe just outside each end along the axis
    r = d / 2
    perp = V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0)
    e1 = ax.cross(perp).normalize(); e2 = ax.cross(e1).normalize()
    def inside_ring(t):
        p = c + ax * t + e1 * (r + 0.3)
        return s.isInside(p, 1e-6, True)
    top_open = not inside_ring(t1 + 0.3)
    depth = min(ln, t1 - t0)
    ts = [t1 - depth * f for f in (0.15, 0.5, 0.85)] if top_open else [t0 + depth * f for f in (0.15, 0.5, 0.85)]
    box = Part.makeBox(1, 1, 1)
    loc = s
    best = 1e9
    for t in ts:
        for i in range(24):
            a = 2 * math.pi * i / 24
            u = e1 * math.cos(a) + e2 * math.sin(a)
            p = c + ax * t + u * (r + 0.001)
            seg = Part.makeLine(p, p + u * 8)
            com = seg.common(loc)
            w = 0.0
            for e in com.Edges:
                q = [v.Point for v in e.Vertexes]
                if min((x - p).Length for x in q) < 0.01:
                    w = max(w, e.Length)
            best = min(best, w)
    return best

# ---- 2026-12-02 fastening rule: PT self-tapping pilot holes (EJOT DELTA PT boss design, Params st_*) ----
# Every circle in a pocket sketch whose diameter uses st_m3/m25/m2_pilot (or m2_tap_dia) is a pilot. For each:
#  wall = min radial material over 24 angles x 3 depths along the engaged length, vs st_<size>_wall = (2 d1 - 0.8 d1) / 2;
#  engagement = material along the hole axis (probe 0.25 outside the hole) from where the material starts to the hole
#  bottom, minus the 0.5 d1 tip allowance for blind holes; reported vs st_<size>_engage (2 d1): SHORT below it (warning).
PSIZE = {"st_m3_pilot": "M3", "st_m25_pilot": "M2.5", "st_m2_pilot": "M2", "m2_tap_dia": "M2"}
PKEY = {"M3": "m3", "M2.5": "m25", "M2": "m2"}
def _mirror_fn(o):
    if o.TypeId != "Part::Mirroring": return (lambda p: p), (lambda v: v), o
    n = V(o.Normal).normalize(); b0 = V(o.Base)
    return (lambda p: p - n * (2 * (p - b0).dot(n))), (lambda v: v - n * (2 * v.dot(n))), o.Source
def pilots(o):
    fp, fv, src = _mirror_fn(o); out = []; seen = set()
    for f in src.Group:
        if f.TypeId != "PartDesign::Pocket" or not f.Profile: continue
        sk = f.Profile[0]; ee = dict(sk.ExpressionEngine); gp = sk.getGlobalPlacement()
        nrm = gp.Rotation.multVec(V(0, 0, 1)); dcut = nrm * (1 if f.Reversed else -1)
        for i, c in enumerate(sk.Constraints):
            if c.Type != "Diameter": continue
            ex = ee.get("Constraints[%d]" % i, "")
            m = re.search(r"Params\.(st_m3_pilot|st_m25_pilot|st_m2_pilot|m2_tap_dia)\b", ex)
            if not m: continue
            g = sk.Geometry[c.First]; cc = fp(gp.multVec(g.Center)); dd = fv(dcut)
            k = (round(cc.x, 1), round(cc.y, 1), round(cc.z, 1))
            if k in seen: continue
            seen.add(k)
            out.append((PSIZE[m.group(1)], c.Value, cc, dd, None if f.Type == "ThroughAll" else f.Length.Value, f.Label))
    return out
def _segs(sh, p0, d, L):
    com = Part.makeLine(p0, p0 + d * L).common(sh); r = []
    for e in com.Edges:
        ts = sorted((v.Point - p0).dot(d) for v in e.Vertexes)
        if len(ts) == 2: r.append((ts[0], ts[1]))
    return sorted(r)
def pilot_row(s, size, dia, c, d, depth):
    k = PKEY[size]; d1 = P("st_%s_d" % k); wmin = P("st_%s_wall" % k); erec = P("st_%s_engage" % k)
    r = dia / 2; perp = V(1, 0, 0) if abs(d.x) < 0.9 else V(0, 1, 0)
    e1 = d.cross(perp).normalize(); e2 = d.cross(e1).normalize()
    loc = s.common(Part.makeBox(40, 40, 40, c - V(20, 20, 20)))
    p0 = c - d * 5; L = 5 + (depth if depth is not None else 30)
    best = None
    for i in range(8):                       # material along the axis just outside the hole: the longest first run
        u = e1 * math.cos(i * math.pi / 4) + e2 * math.sin(i * math.pi / 4)
        sg = _segs(loc, p0 + u * (r + 0.25), d, 5 + 30)
        if sg and (best is None or (sg[0][1] - sg[0][0]) > (best[1] - best[0])): best = sg[0]
    if best is None: return (0.0, wmin, 0.0, erec, depth is None)
    t0 = best[0] - 5; t1 = best[1] - 5        # relative to the sketch point c, along d
    bottom = t1 if depth is None else min(t1, depth)
    # a through hole is used only as deep as a screw needs it: engagement + tip allowance (st_<size>_hole)
    if depth is None or depth >= t1 - 0.05: bottom = min(bottom, t0 + P("st_%s_hole" % k))
    eng = bottom - t0 - (0 if depth is None or depth >= t1 - 0.05 else 0.5 * d1)
    wall = 1e9
    for fr in (0.15, 0.5, 0.85):
        t = t0 + (bottom - t0) * fr
        for i in range(24):
            a = 2 * math.pi * i / 24; u = e1 * math.cos(a) + e2 * math.sin(a)
            p = c + d * t + u * (r + 0.001); w = 0.0
            for e in Part.makeLine(p, p + u * 8).common(loc).Edges:
                if min((x.Point - p).Length for x in e.Vertexes) < 0.01: w = max(w, e.Length)
            wall = min(wall, w)
    return (wall, wmin, eng, erec, depth is None or depth >= t1 - 0.05)
t0 = time.time()
rows = _IW["rows"]
for b in PRINTED:
    if b.Name in _IW["done"]: continue
    if time.time() - t0 > 50: break
    s = b.Shape
    for pk in pockets(s):
        name, d, ln, wmin, c, ax = pk[:6]
        if name == "M2.5" and any(abs(c.x - x) < 0.1 and abs(c.y - y) < 0.1 for x, y in PIN_XY): continue
        bb = Part.makeBox(30, 30, 30, c - V(15, 15, 15))
        loc = s.common(bb)
        w = wall(loc, *pk)
        rows.append((b.Name, name, round(c.x, 1), round(c.y, 1), round(c.z, 1), round(w, 2), wmin, w >= wmin - 0.01))
    for size, dia, c, d, depth, lab in pilots(b):
        w, wmin, eng, erec, thru = pilot_row(s, size, dia, c, d, depth)
        _IW["pil"].append((b.Name, size, round(c.x, 1), round(c.y, 1), round(c.z, 1), round(w, 2), wmin, w >= wmin - 0.01,
                           round(eng, 2), erec, eng >= erec - 0.05, lab, "through" if thru else "blind"))
    _IW["done"].add(b.Name)
if len(_IW["done"]) < len(PRINTED):
    print("... %d/%d parts; run again" % (len(_IW["done"]), len(PRINTED)))
else:
    bad = [r for r in rows if not r[7]]
    from collections import Counter
    print("insert pockets: %d (%s)" % (len(rows), dict(Counter(r[1] for r in rows))))
    for r in sorted(bad): print("  LOW %-18s %-4s at (%7.1f %7.1f %6.1f): wall %.2f < %.1f" % r[:7])
    pil = _IW["pil"]; pbad = [r for r in pil if not r[7]]; short = [r for r in pil if not r[10]]
    print("pilot holes: %d (%s)" % (len(pil), dict(Counter(r[1] for r in pil))))
    # one screw can run through two coaxial pilot features (e.g. the Pi posts: deck pocket + post pocket): count screws once
    holes = {(r[0], r[1], r[2], r[3]) for r in pil}
    print("screw holes (coaxial pilot features merged): %d (%s)" % (len(holes), dict(Counter(h[1] for h in holes))))
    for r in sorted(pil): print("  %-16s %-4s (%7.1f %7.1f %6.1f) wall %.2f (min %.2f) %s  engagement %.1f (rec %.1f) %s  %s %s" % (
        r[0], r[1], r[2], r[3], r[4], r[5], r[6], "OK " if r[7] else "LOW", r[8], r[9], "OK   " if r[10] else "SHORT", r[12], r[11]))
    print("SUMMARY insert_walls: %d insert pockets, %d below the minimum wall; %d pilot holes, %d below the minimum wall, %d with short engagement" % (
        len(rows), len(bad), len(pil), len(pbad), len(short)))
    IW_RESET = True
