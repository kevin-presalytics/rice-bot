# Stage 3 A2: trim the base plates' front corners with an arc of radius bumper_trim_r about (-bumper_travel, 0), i.e. the plate
# edge moved back by the bumper travel, so the bumper's corner arcs can come down to bumper_bottom and still clear the plate at
# full travel. The bumper's CornerRelief pocket is suppressed (kept in the tree, so it can be switched back on).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
def trim_sketch(s, sgn):
    """Region outside the circle (centre (-bumper_travel, 0), radius bumper_trim_r) between X = -bumper_travel and
    X = plate_front_x + 5, up to |Y| = turn_radius + 10 (sgn +1 left, -1 right). Fully constrained."""
    tr, R = ev(E("bumper_travel")), ev(E("bumper_trim_r"))
    xa, xb, yt = -tr, ev(E("plate_front_x + 5")), sgn * ev(E("turn_radius + 10"))
    ya, yb = sgn * math.sqrt(R * R - (xa + tr) ** 2), sgn * math.sqrt(R * R - (xb + tr) ** 2)
    c = V(-tr, 0, 0)
    a_a, a_b = math.atan2(ya, xa + tr), math.atan2(yb, xb + tr)
    lo, hi = (a_b, a_a) if sgn > 0 else (a_a, a_b)
    ga = s.addGeometry(Part.ArcOfCircle(Part.Circle(c, V(0, 0, 1), R), lo, hi))
    ia, ib = (2, 1) if sgn > 0 else (1, 2)          # arc vertex at X = xa / X = xb
    g1 = s.addGeometry(Part.LineSegment(V(xa, ya, 0), V(xa, yt, 0)))
    g2 = s.addGeometry(Part.LineSegment(V(xa, yt, 0), V(xb, yt, 0)))
    g3 = s.addGeometry(Part.LineSegment(V(xb, yt, 0), V(xb, yb, 0)))
    s.addConstraint([Sketcher.Constraint("Coincident", ga, ia, g1, 1), Sketcher.Constraint("Coincident", g1, 2, g2, 1),
                     Sketcher.Constraint("Coincident", g2, 2, g3, 1), Sketcher.Constraint("Coincident", g3, 2, ga, ib),
                     Sketcher.Constraint("Vertical", g1), Sketcher.Constraint("Horizontal", g2), Sketcher.Constraint("Vertical", g3),
                     Sketcher.Constraint("PointOnObject", ga, 3, -1)])
    dim(s, "DistanceX", (ga, 3, -1, 1), E("bumper_travel"))           # centre at X = -bumper_travel
    dim(s, "Radius", (ga,), E("bumper_trim_r"))
    dim(s, "DistanceX", (-1, 1, g1, 1), E("-bumper_travel"))
    dim(s, "DistanceX", (-1, 1, g3, 1), E("plate_front_x + 5"))
    dim(s, "DistanceY", (-1, 1, g2, 1), E("%s(turn_radius + 10)" % ("" if sgn > 0 else "-")))
for bd, sg in ((doc.BasePlate_Left, 1), (doc.BasePlate_Right, -1)):
    for o in [o for o in bd.Group if o.Label.startswith("FrontCornerTrim")]:
        bd.removeObject(o); doc.removeObject(o.Name)
    s = relabel(sketch(bd, "FrontCornerTrimSketch", datum_by_prefix(bd, "PlateTop")), "FrontCornerTrimSketch")
    trim_sketch(s, sg)
    relabel(pocket(bd, "FrontCornerTrim", s, through=True), "FrontCornerTrim")
cr = feat(doc.Bumper_L, "CornerRelief")
cr.Suppressed = True
doc.recompute()
for o in (doc.BasePlate_Left, doc.BasePlate_Right, doc.Bumper_L, doc.Bumper_R):
    print(o.Name, o.Shape.isValid(), len(o.Shape.Solids), "vol %.2f" % (o.Shape.Volume / 1000), o.Shape.BoundBox, check_body(o) if o.TypeId == "PartDesign::Body" else "")
# clearance plate vs bumper at full travel
for pl, bm in ((doc.BasePlate_Left, doc.Bumper_L), (doc.BasePlate_Right, doc.Bumper_R)):
    m = bm.Shape.copy(); m.translate(V(-ev(E("bumper_travel")), 0, 0))
    print(pl.Name, "gap to bumper at full travel %.2f, at rest %.2f" % (pl.Shape.distToShape(m)[0], pl.Shape.distToShape(bm.Shape)[0]))
doc.save()
