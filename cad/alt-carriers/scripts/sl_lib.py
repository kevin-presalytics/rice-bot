# Helpers for the single-level printed parts. Loads the master's sketch helpers (stage2a lib.py + stage2c lib2c.py)
# with the document swapped to rice_bot_carriers, then adds ring sectors, insert pockets and posts.
# Run first in the FreeCAD session: python3 tools/fc.py cad/alt-carriers/scripts/sl_lib.py
import FreeCAD as App, Part, Sketcher, math, re
ROOT = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/"
for f in ("scripts/stage2a-build/lib.py", "scripts/stage2c-build/lib2c.py"):
    src = open(ROOT + f).read().replace('App.getDocument("rice_bot")', 'App.getDocument("rice_bot_carriers")')
    exec(src, globals())
V = App.Vector

def refresh_aliases():
    ALIASES.clear()
    for c in SH.getUsedCells():
        a = SH.getAlias(c)
        if a: ALIASES.add(a)

def P(a):
    return float(SH.get(a))

def ring_sector(s, Rin_e, Rout_e, endA, endB, sgn):
    """Region between two arcs about the origin (radii Rin < Rout), on the side sgn (+1: Y >= 0 half, -1: Y <= 0),
    closed by two end lines. Each end is ('x', expr) = vertical line X = expr, or ('y', expr) = horizontal line Y = expr.
    endA is the end with the larger polar angle for sgn +1 (rear end), endB the other one. Fully constrained."""
    Ri, Ro = ev(E(Rin_e)), ev(E(Rout_e))
    def pt(end, R):
        k, e = end; c = ev(E(e))
        if k == "x": return V(c, sgn * math.sqrt(R * R - c * c), 0)
        return V(-math.sqrt(R * R - c * c), c, 0)
    A_o, A_i, B_o, B_i = pt(endA, Ro), pt(endA, Ri), pt(endB, Ro), pt(endB, Ri)
    def arc(R, p_b, p_a):
        a0, a1 = math.atan2(p_b.y, p_b.x), math.atan2(p_a.y, p_a.x)
        if sgn < 0: a0, a1 = a1, a0
        while a1 <= a0: a1 += 2 * math.pi
        return s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a0, a1))
    go = arc(Ro, B_o, A_o); gi = arc(Ri, B_i, A_i)
    # arc vertex ids: 1 = start (smaller angle), 2 = end
    iA, iB = (2, 1) if sgn > 0 else (1, 2)
    la = s.addGeometry(Part.LineSegment(A_o, A_i)); lb = s.addGeometry(Part.LineSegment(B_o, B_i))
    cons = [Sketcher.Constraint("Coincident", go, 3, -1, 1), Sketcher.Constraint("Coincident", gi, 3, -1, 1),
            Sketcher.Constraint("Coincident", la, 1, go, iA), Sketcher.Constraint("Coincident", la, 2, gi, iA),
            Sketcher.Constraint("Coincident", lb, 1, go, iB), Sketcher.Constraint("Coincident", lb, 2, gi, iB)]
    s.addConstraint(cons)
    dim(s, "Radius", (go,), E(Rout_e)); dim(s, "Radius", (gi,), E(Rin_e))
    for ln, end in ((la, endA), (lb, endB)):
        k, e = end
        if k == "x":
            s.addConstraint(Sketcher.Constraint("Vertical", ln)); dim(s, "DistanceX", (-1, 1, ln, 1), E(e))
        else:
            s.addConstraint(Sketcher.Constraint("Horizontal", ln))
            if abs(ev(E(e))) < 1e-9: s.addConstraint(Sketcher.Constraint("PointOnObject", ln, 1, -1))
            else: dim(s, "DistanceY", (-1, 1, ln, 1), E(e))
    return go

def xy_datum(b, name, z_expr):
    return datum(b, name, "XY_Plane", E(z_expr))

def feat_pad(b, name, z0, height, builder, reversed=False):
    """Sketch on a datum at Z = z0 (expression), fill with builder(sketch), pad 'height' (expression) up (or down)."""
    pl = xy_datum(b, name + "_Plane", z0)
    sk = sketch(b, name + "_Sketch", pl)
    builder(sk)
    return pad(b, name, sk, E(height), reversed)

def feat_pocket(b, name, z0, depth, builder, reversed=False, through=False):
    """Pocket cut from the datum at Z = z0: default direction is -Z (into material below); reversed cuts +Z."""
    pl = xy_datum(b, name + "_Plane", z0)
    sk = sketch(b, name + "_Sketch", pl)
    builder(sk)
    return pocket(b, name, sk, E(depth) if depth is not None else None, reversed, through)

def circles_at(pts, d):
    return lambda s: [circle(s, E(str(x)), E(str(y)), E(str(d))) for x, y in pts]

def rects(*rs):
    """rects((xa, xb, ya, yb), ...) builder."""
    return lambda s: [rect_r(s, *map(str, r)) for r in rs]

def finish(b, grp=None, label2=None, printed=True):
    if label2: b.Label2 = label2
    if grp: doc.getObject(grp).addObject(b)
    doc.recompute()
    if printed: printed_physics(b)
    doc.recompute()
    issues = check_body(b)
    s = b.Shape
    print("%-22s valid %s solids %d vol %7.1f cm3 bb x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f %s" % (
        b.Name, s.isValid(), len(s.Solids), s.Volume / 1000, s.BoundBox.XMin, s.BoundBox.XMax, s.BoundBox.YMin,
        s.BoundBox.YMax, s.BoundBox.ZMin, s.BoundBox.ZMax, issues))
    return issues

def new_body(name, grp, label2=""):
    remove_body(name)
    b = doc.addObject("PartDesign::Body", name)
    doc.getObject(grp).addObject(b)
    b.Label2 = label2
    return b
print("sl_lib loaded", doc.Name)
