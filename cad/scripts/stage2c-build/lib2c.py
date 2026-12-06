# Stage 2c helpers on top of stage2a-build/lib.py (run lib.py first). Names persist in the FreeCAD session.
import re, math
ALIASES = set()
for c in SH.getUsedCells():
    a = SH.getAlias(c)
    if a: ALIASES.add(a)
def E(s):
    """Prefix Params aliases in an expression: 'deck / 2' -> 'Params.deck / 2'."""
    if isinstance(s, (int, float)): return s
    return re.sub(r"(?<![\w.])([A-Za-z_]\w*)(?![\w(])", lambda m: "Params." + m.group(1) if m.group(1) in ALIASES else m.group(1), s)

def group(name, label, parent):
    g_ = doc.getObject(name)
    if g_ is None:
        g_ = doc.addObject("App::DocumentObjectGroup", name); g_.Label = label; parent.addObject(g_)
    return g_

def remove_body(name):
    o = doc.getObject(name)
    if o:
        if hasattr(o, "removeObjectsFromDocument"): o.removeObjectsFromDocument()
        doc.removeObject(name)

def rect_c(s, cx, cy, L, W):
    """Rectangle centred at (cx, cy), size L (sketch x) x W (sketch y); expressions (Params aliases allowed)."""
    return rect(s, E("(%s) - (%s) / 2" % (cx, L)), E("(%s) - (%s) / 2" % (cy, W)), E(L), E(W))

def rect_r(s, xa, xb, ya, yb):
    return rect2(s, E(xa), E(xb), E(ya), E(yb))

def circles(s, pts, d):
    for x, y in pts: circle(s, E(x), E(y), E(d))

def ring_c(s, cx, cy, L, W, t_out, t_in):
    """Two concentric rectangles (a frame): outer = (L + 2 t_out) x (W + 2 t_out), inner = (L - 2 t_in) x (W - 2 t_in)."""
    rect_c(s, cx, cy, "(%s) + 2 * (%s)" % (L, t_out), "(%s) + 2 * (%s)" % (W, t_out))
    rect_c(s, cx, cy, "(%s) - 2 * (%s)" % (L, t_in), "(%s) - 2 * (%s)" % (W, t_in))

def datum_on(b, name, base, offset_expr):
    """Datum plane parallel to another datum plane, offset along its normal."""
    p = b.newObject("PartDesign::Plane", name)
    p.AttachmentSupport = [(base, "")]
    p.MapMode = "FlatFace"
    p.setExpression(".AttachmentOffset.Base.z", offset_expr)
    p.Visibility = False
    return p

def d_outline(s, R_e, xf_e, yseam_e, side):
    """Closed D-piece outline in an XY sketch: arc radius R about the origin, front line X = xf, seam line Y = yseam.
    side 'L' keeps Y >= yseam, 'R' keeps Y <= yseam. Fully constrained."""
    R = ev(E(R_e)); xf = ev(E(xf_e)); ys = ev(E(yseam_e))
    if side == "L":
        a1 = math.acos(xf / R); a2 = math.atan2(ys, -math.sqrt(R * R - ys * ys)) % (2 * math.pi)
        if a2 < a1: a2 += 2 * math.pi
        g0 = s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a1, a2))
        p_end = s.getPoint(g0, 2); p_st = s.getPoint(g0, 1)
        g1 = s.addGeometry(Part.LineSegment(p_end, V(xf, ys, 0)))
        g2 = s.addGeometry(Part.LineSegment(V(xf, ys, 0), p_st))
        hz, vt = g1, g2
    else:
        a1 = math.atan2(ys, -math.sqrt(R * R - ys * ys)) % (2 * math.pi); a2 = 2 * math.pi - math.acos(xf / R)
        g0 = s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a1, a2))
        p_st = s.getPoint(g0, 1); p_end = s.getPoint(g0, 2)
        g1 = s.addGeometry(Part.LineSegment(p_end, V(xf, ys, 0)))
        g2 = s.addGeometry(Part.LineSegment(V(xf, ys, 0), p_st))
        hz, vt = g2, g1
    s.addConstraint([Sketcher.Constraint("Coincident", g0, 3, -1, 1), Sketcher.Constraint("Coincident", g0, 2, g1, 1),
                     Sketcher.Constraint("Coincident", g1, 2, g2, 1), Sketcher.Constraint("Coincident", g2, 2, g0, 1),
                     Sketcher.Constraint("Horizontal", hz), Sketcher.Constraint("Vertical", vt)])
    if abs(ys) < 1e-9 and not isinstance(yseam_e, str) or yseam_e == "0":
        s.addConstraint(Sketcher.Constraint("PointOnObject", hz, 1, -1))
    else:
        dim(s, "DistanceY", (-1, 1, hz, 1), E(yseam_e), "seam_y")
    dim(s, "DistanceX", (-1, 1, vt, 1), E(xf_e), "front_x")
    dim(s, "Radius", (g0,), E(R_e), "radius")
    return g0

def fix_check(b):
    doc.recompute()
    return "%s valid %s solids %d vol %.1f cm3 bb %s issues %s" % (b.Name, b.Shape.isValid(), len(b.Shape.Solids), b.Shape.Volume / 1000, b.Shape.BoundBox, check_body(b))
print("lib2c loaded")

def arc_region(s, R_e, xlo_e, xhi_e, ylo_e):
    """Region above the line Y = ylo, under an arc of radius R about the origin, between X = xlo and X = xhi.
    xlo_e None: the arc comes down to Y = ylo on the left (no left line). Fully constrained."""
    R = ev(E(R_e)); xh = ev(E(xhi_e)); yl = ev(E(ylo_e))
    pr = V(xh, math.sqrt(R * R - xh * xh), 0)
    if xlo_e is None:
        pl = V(-math.sqrt(R * R - yl * yl), yl, 0)
    else:
        xl = ev(E(xlo_e)); pl = V(xl, math.sqrt(R * R - xl * xl), 0)
    a0 = math.atan2(pr.y, pr.x); a1 = math.atan2(pl.y, pl.x)
    if a1 < a0: a1 += 2 * math.pi
    ga = s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a0, a1))
    gr = s.addGeometry(Part.LineSegment(V(xh, yl, 0), pr))                 # right vertical, bottom -> arc start
    cons = [Sketcher.Constraint("Coincident", ga, 3, -1, 1), Sketcher.Constraint("Coincident", gr, 2, ga, 1), Sketcher.Constraint("Vertical", gr)]
    if xlo_e is None:
        gb = s.addGeometry(Part.LineSegment(pl, V(xh, yl, 0)))              # bottom, arc end -> right bottom
        cons += [Sketcher.Constraint("Coincident", ga, 2, gb, 1), Sketcher.Constraint("Coincident", gb, 2, gr, 1), Sketcher.Constraint("Horizontal", gb)]
    else:
        gl = s.addGeometry(Part.LineSegment(pl, V(xl, yl, 0)))              # left vertical, arc end -> bottom
        gb = s.addGeometry(Part.LineSegment(V(xl, yl, 0), V(xh, yl, 0)))
        cons += [Sketcher.Constraint("Coincident", ga, 2, gl, 1), Sketcher.Constraint("Coincident", gl, 2, gb, 1),
                 Sketcher.Constraint("Coincident", gb, 2, gr, 1), Sketcher.Constraint("Vertical", gl), Sketcher.Constraint("Horizontal", gb)]
    s.addConstraint(cons)
    dim(s, "Radius", (ga,), E(R_e))
    dim(s, "DistanceX", (-1, 1, gr, 1), E(xhi_e))
    if xlo_e is not None:
        dim(s, "DistanceX", (-1, 1, gl, 2), E(xlo_e))
    if abs(yl) < 1e-9 and str(ylo_e) == "0":
        s.addConstraint(Sketcher.Constraint("PointOnObject", gb, 1, -1))
    else:
        dim(s, "DistanceY", (-1, 1, gb, 2), E(ylo_e))
    return ga

def mirror_y(src, name, grp):
    remove_body(name)
    m = doc.addObject("Part::Mirroring", name)
    m.Source = src; m.Normal = V(0, 1, 0); m.Base = V(0, 0, 0)
    grp.addObject(m); src.Visibility = True
    m.Label2 = "Mirror of %s about the XZ plane (edit %s)" % (src.Name, src.Name)
    return m

def arc_region2(s, R_e, xlo_e, xhi_e, yb_e, sgn):
    """Like arc_region, for either side. sgn=+1: region Y >= yb under the upper arc; sgn=-1: region Y <= yb above the lower arc.
    xlo_e None: the arc meets the line Y = yb on the left. Fully constrained."""
    R = ev(E(R_e)); xh = ev(E(xhi_e)); yb = ev(E(yb_e))
    pr = V(xh, sgn * math.sqrt(R * R - xh * xh), 0)
    if xlo_e is None:
        pl = V(-math.sqrt(R * R - yb * yb), yb, 0)
    else:
        xl = ev(E(xlo_e)); pl = V(xl, sgn * math.sqrt(R * R - xl * xl), 0)
    A, B = (pr, pl) if sgn > 0 else (pl, pr)          # counter-clockwise start, end
    a0 = math.atan2(A.y, A.x); a1 = math.atan2(B.y, B.x)
    while a1 <= a0: a1 += 2 * math.pi
    ga = s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a0, a1))
    ir, il = (1, 2) if sgn > 0 else (2, 1)            # arc vertex index at the right / left point
    gr = s.addGeometry(Part.LineSegment(V(xh, yb, 0), pr))
    cons = [Sketcher.Constraint("Coincident", ga, 3, -1, 1), Sketcher.Constraint("Coincident", gr, 2, ga, ir), Sketcher.Constraint("Vertical", gr)]
    if xlo_e is None:
        gb = s.addGeometry(Part.LineSegment(pl, V(xh, yb, 0)))
        cons += [Sketcher.Constraint("Coincident", ga, il, gb, 1), Sketcher.Constraint("Coincident", gb, 2, gr, 1), Sketcher.Constraint("Horizontal", gb)]
    else:
        gl = s.addGeometry(Part.LineSegment(pl, V(xl, yb, 0)))
        gb = s.addGeometry(Part.LineSegment(V(xl, yb, 0), V(xh, yb, 0)))
        cons += [Sketcher.Constraint("Coincident", ga, il, gl, 1), Sketcher.Constraint("Coincident", gl, 2, gb, 1),
                 Sketcher.Constraint("Coincident", gb, 2, gr, 1), Sketcher.Constraint("Vertical", gl), Sketcher.Constraint("Horizontal", gb)]
    s.addConstraint(cons)
    dim(s, "Radius", (ga,), E(R_e))
    dim(s, "DistanceX", (-1, 1, gr, 1), E(xhi_e))
    if xlo_e is not None:
        dim(s, "DistanceX", (-1, 1, gl, 2), E(xlo_e))
    if abs(yb) < 1e-9 and str(yb_e) == "0":
        s.addConstraint(Sketcher.Constraint("PointOnObject", gb, 1, -1))
    else:
        dim(s, "DistanceY", (-1, 1, gb, 2), E(yb_e))
    return ga

def lugpt(a):
    return ("lug_rc * cos(%s)" % a, "lug_rc * sin(%s)" % a)
