# Fastening rule 2026-12-02, step e (read-only): PT screw length per pilot hole = clamped part + engagement.
# Resumable (run until SCREWS; SL_RESET = True to restart). Run after insert_walls.py in the same session (uses its pilots() / pilot_row()). Set DOCN.
# Clamped part: printed material of OTHER bodies along the screw axis just outside the pilot entry, probed 2.6 mm off the
# axis (under the screw head, outside an M3 clearance hole), from the entry backwards until the first gap. Boards: PCB
# thickness (pcb_t). Length = clamp + engagement available, rounded DOWN to a kit length (4 5 6 8 10 12 14 16 20).
import FreeCAD as App, Part, math
V = App.Vector
doc = App.getDocument(DOCN)
KIT = [4, 5, 6, 8, 10, 12, 14, 16, 20]
PR = []
def _walk(g):
    for c in g.Group:
        if c.TypeId == "App::DocumentObjectGroup": _walk(c)
        elif c.TypeId in ("PartDesign::Body", "Part::Mirroring") and c.Shape.Solids: PR.append(c)
_walk(doc.Printed)
import time
if globals().get("SL_RESET", True) or "_SL" not in globals(): _SL = {"done": set(), "out": []}
SL_RESET = False
OUTL = _SL["out"]; _t0 = time.time()
for b in PR:
    if b.Name in _SL["done"]: continue
    if time.time() - _t0 > 45: break
    for size, dia, c, d, depth, lab in pilots(b):
        k = PKEY[size]; d1 = P("st_%s_d" % k)
        w, wmin, eng, erec, thru = pilot_row(b.Shape, size, dia, c, d, depth)
        perp = V(1, 0, 0) if abs(d.x) < 0.9 else V(0, 1, 0); e1 = d.cross(perp).normalize(); e2 = d.cross(e1).normalize()
        # entry of the material run along d (t0 from pilot_row is internal; recompute the entry: first material along d)
        loc = b.Shape.common(Part.makeBox(40, 40, 40, c - V(20, 20, 20)))
        sg = _segs(loc, c - d * 5 + e1 * (dia / 2 + 0.25), d, 35)
        t_in = (sg[0][0] - 5) if sg else 0.0
        entry = c + d * t_in
        clamp, who = 0.0, ""
        for o in PR:
            if o is b: continue
            if not o.Shape.BoundBox.isInside(entry - d * 1.0): continue
            best = 0.0
            for u in (e1, -e1, e2, -e2):
                p0 = entry + u * 2.6
                ss = _segs(o.Shape, p0 - d * 30, d, 30.05)
                for a, bb_ in ss:
                    if abs(bb_ - 30.0) < 0.3: best = max(best, bb_ - a)
            if best > clamp: clamp, who = best, o.Name
        if clamp == 0.0:
            # a board on a post: its PCB
            clamp, who = P("pcb_t") if doc.Params.getCellFromAlias("pcb_t") else 1.6, "board PCB"
        Lmax = clamp + eng
        L = max([x for x in KIT if x <= Lmax + 0.25] or [KIT[0]])
        OUTL.append((b.Name, size, lab, round(c.x, 1), round(c.y, 1), round(c.z, 1), who, round(clamp, 2), round(eng, 1), L, round(L - clamp, 1)))
    _SL["done"].add(b.Name)
if len(_SL["done"]) < len(PR):
    print("... %d/%d bodies; run again" % (len(_SL["done"]), len(PR)))
else:
    from collections import Counter
    OUTL = sorted({(r[0], r[1], r[3], r[4]): r for r in OUTL}.values())
    for r in OUTL: print("%-16s %-4s %-22s (%6.1f %6.1f %5.1f) clamp %-16s %.2f  eng avail %.1f -> %s x %d (engaged %.1f)" % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[1], r[9], r[10]))
    OUTL = sorted({(r[0], r[1], r[3], r[4]): r for r in OUTL}.values())   # coaxial pilot features: one screw
    print("SCREWS", dict(Counter("%s x %d" % (r[1], r[9]) for r in OUTL)))
    SL_RESET = True
