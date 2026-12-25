# Carriers variant: helpers for tiled plates (R 258 does not fit the 220 x 220 bed in 2 halves), run after sl_lib.py in the same session.
#   clip_rect(s, xa, xb, ya, yb, R)  fully constrained sketch of (rectangle) intersect (disc of radius R about the origin)
#   tiles / items / seam search live in ca_plates.py
import math
from collections import namedtuple

def _isn(e):
    try: float(e); return True
    except Exception: return False

def clip_rect_geo(xa, xb, ya, yb, R):
    """Boundary loop of rect AND disc as a list of ('L', P0, P1, edge_index) / ('A', P0, P1) (CCW)."""
    pts = [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]
    segs = []
    for i in range(4):
        P0 = pts[i]; P1 = pts[(i + 1) % 4]
        d = (P1[0] - P0[0], P1[1] - P0[1])
        a = d[0] ** 2 + d[1] ** 2; b = 2 * (P0[0] * d[0] + P0[1] * d[1]); c = P0[0] ** 2 + P0[1] ** 2 - R * R
        disc = b * b - 4 * a * c
        if disc < 0: continue
        sq = math.sqrt(disc); t0 = (-b - sq) / (2 * a); t1 = (-b + sq) / (2 * a)
        t0 = max(t0, 0.0); t1 = min(t1, 1.0)
        if t1 - t0 < 1e-9: continue
        segs.append(["L", (P0[0] + t0 * d[0], P0[1] + t0 * d[1]), (P0[0] + t1 * d[0], P0[1] + t1 * d[1]), i, t0 > 1e-9, t1 < 1 - 1e-9])
    out = []
    n = len(segs)
    for k in range(n):
        out.append(segs[k])
        nx = segs[(k + 1) % n]
        e, s0 = segs[k][2], nx[1]
        if math.hypot(e[0] - s0[0], e[1] - s0[1]) > 1e-6:
            out.append(["A", e, s0])
    return out

def clip_rect(s, xa_e, xb_e, ya_e, yb_e, R_e):
    """Sketch of rect(xa..xb, ya..yb) intersect disc(R) as a closed wire; fully constrained. Arguments are Params expressions (strings) or numbers."""
    xa_e, xb_e, ya_e, yb_e, R_e = (E(v) if isinstance(v, str) and not _isn(v) else (float(v) if isinstance(v, str) else v) for v in (xa_e, xb_e, ya_e, yb_e, R_e))
    xa, xb, ya, yb, R = (ev(v) for v in (xa_e, xb_e, ya_e, yb_e, R_e))
    loop = clip_rect_geo(xa, xb, ya, yb, R)
    ids = []
    for it in loop:
        if it[0] == "L":
            ids.append(s.addGeometry(Part.LineSegment(V(it[1][0], it[1][1], 0), V(it[2][0], it[2][1], 0))))
        else:
            a0 = math.atan2(it[1][1], it[1][0]); a1 = math.atan2(it[2][1], it[2][0])
            while a1 <= a0: a1 += 2 * math.pi
            ids.append(s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a0, a1)))
    cons = []; n = len(loop)
    for k in range(n):
        it, nx = loop[k], loop[(k + 1) % n]; gi, gj = ids[k], ids[(k + 1) % n]
        # end of item k joins start of item k+1
        ek = 2 if it[0] == "L" else 2; sk = 1
        cons.append(Sketcher.Constraint("Coincident", gi, 2, gj, 1))
    s.addConstraint(cons)
    arcs = [ids[k] for k in range(n) if loop[k][0] == "A"]
    # arcs from line cuts need a circle too: lines that end on the circle (cut) are tied to arcs by coincidence; arcs carry the radius
    for g in arcs:
        s.addConstraint(Sketcher.Constraint("Coincident", g, 3, -1, 1))
    if arcs:
        dim(s, "Radius", (arcs[0],), R_e)
        for g in arcs[1:]: s.addConstraint(Sketcher.Constraint("Equal", arcs[0], g))
    for k in range(n):
        it = loop[k]
        if it[0] != "L": continue
        g = ids[k]; i = it[3]
        if i in (0, 2):   # horizontal edge, y fixed
            s.addConstraint(Sketcher.Constraint("Horizontal", g)); expr = ya_e if i == 0 else yb_e
            val = ya if i == 0 else yb
            if abs(val) < 1e-9 and (not isinstance(expr, str)): s.addConstraint(Sketcher.Constraint("PointOnObject", g, 1, -1))
            else: dim(s, "DistanceY", (-1, 1, g, 1), expr if isinstance(expr, str) else val)
        else:
            s.addConstraint(Sketcher.Constraint("Vertical", g)); expr = xb_e if i == 1 else xa_e
            val = xb if i == 1 else xa
            if abs(val) < 1e-9 and (not isinstance(expr, str)): s.addConstraint(Sketcher.Constraint("PointOnObject", g, 1, -2))
            else: dim(s, "DistanceX", (-1, 1, g, 1), expr if isinstance(expr, str) else val)
    # line ends that are true rect corners: the other end of the edge is fixed by the neighbouring line (coincident) -> ok.
    # line ends that were cut by the circle: coincident with an arc end (above).  A free end at a rect corner shared with a cut line is fixed too.
    # If the rectangle is cut by the circle but both ends of a line lie on the circle with an arc between them, the arc constraint fixes them.
    return ids
def walk_solids(grp, out, skip=()):
    """(name, shape) of every solid under a plain group (KeepOuts; for the parts use part_solids()), following App::Part / App::Link children with their global placement (as t_checks.py)."""
    for o in grp.Group:
        if o.TypeId == "App::DocumentObjectGroup": walk_solids(o, out, skip)
        elif o.isDerivedFrom("App::Link") or (o.isDerivedFrom("App::Part") and not o.isDerivedFrom("PartDesign::Body")):
            tgt = o.getLinkedObject(True); mem = set(c.Name for c in tgt.Group)
            for ch in tgt.Group:
                if not hasattr(ch, "Shape") or ch.TypeId.startswith(("Sketcher", "App::Origin")) or ch.Name in skip: continue
                if any(u.Name in mem and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common") for u in ch.InList): continue
                s = Part.getShape(o, ch.Name + ".", needSubElement=True, transform=True)
                if not s.isNull() and s.Solids: out.append((ch.Name, s))
        elif (o.TypeId == "PartDesign::Body" or (hasattr(o, "Shape") and not o.isDerivedFrom("PartDesign::Feature"))) and o.Name not in skip:
            if not o.Shape.isNull() and o.Shape.Solids: out.append((o.Name, o.Shape))
# ---- parts by property (ADR 0015): the parts sit in the Subassemblies/Sub_* containers, not in Envelopes/ or Printed/
ENV_SOURCES = ("bought", "hardware", "assumed-envelope")      # everything that is not printed (the old Envelopes/)
_SL = {}      # sub_lib.py, loaded on first use (needs RB_WT: builtin set by cad/scripts/regen.py, or the environment variable)
def part_solids(doc, source=None, subsystem=None):
    """[(name, global shape)] of every solid selected by property (sub_lib.parts filters: source = str or list of PartSource values,
    subsystem = CHS DRV VAC PWR ELE SEN). Same pairs the old walk_solids gave over Envelopes/ and Printed/ (drive-unit children by their own
    name, once per holder). part_solids(doc, source=ENV_SOURCES) = the old Envelopes/, part_solids(doc, source="printed") = the old Printed/."""
    if not _SL: exec(open((getattr(__import__("builtins"), "RB_WT", None) or __import__("os").environ["RB_WT"]) + "/cad/alt-carriers/scripts/sub_lib.py").read(), _SL)
    sel = lambda v, w: w is None or (v in w if isinstance(w, (list, tuple, set, frozenset)) else v == w)
    return [(o.Name, s) for o, top, s in _SL["part_shapes"](doc) if sel(_SL["source_of"](o), source) and sel(o.Subsystem, subsystem)]
print("ca_lib loaded")
