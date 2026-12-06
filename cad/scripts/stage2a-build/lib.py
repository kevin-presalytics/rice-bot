# Helpers for the stage 2a printed parts. Run first; the names persist in the FreeCAD session.
import FreeCAD as App, Part, Sketcher
V = App.Vector
doc = App.getDocument("rice_bot")
SH = doc.Params

def ev(e):
    """Evaluate an expression string (e.g. 'Params.deck / 2') to a float."""
    if isinstance(e, (int, float)):
        return float(e)
    v = SH.evalExpression(e)
    return float(getattr(v, "Value", v))

def _isnum(e):
    try:
        float(e); return True
    except (TypeError, ValueError):
        return False

def dim(s, ctype, refs, expr, name=None):
    val = ev(expr)
    n = s.addConstraint(Sketcher.Constraint(ctype, *refs, val))
    if not _isnum(expr):
        s.setExpression("Constraints[%d]" % n, expr)
    if name:
        s.renameConstraint(n, name)
    return n

def place(s, gi, pid, x, y):
    """Fix point (gi, pid) at sketch coords given by expressions x, y."""
    if abs(ev(x)) < 1e-9 and _isnum(x):
        s.addConstraint(Sketcher.Constraint("PointOnObject", gi, pid, -2))
    else:
        dim(s, "DistanceX", (-1, 1, gi, pid), x)
    if abs(ev(y)) < 1e-9 and _isnum(y):
        s.addConstraint(Sketcher.Constraint("PointOnObject", gi, pid, -1))
    else:
        dim(s, "DistanceY", (-1, 1, gi, pid), y)

def rect(s, x0, y0, w, h):
    """Axis-aligned rectangle, corner (x0, y0), size w x h (sketch coords, expressions)."""
    X0, Y0, W, H = map(ev, (x0, y0, w, h))
    p = [V(X0, Y0, 0), V(X0 + W, Y0, 0), V(X0 + W, Y0 + H, 0), V(X0, Y0 + H, 0)]
    i = s.GeometryCount
    for k in range(4):
        s.addGeometry(Part.LineSegment(p[k], p[(k + 1) % 4]))
    s.addConstraint([Sketcher.Constraint("Coincident", i + k, 2, i + (k + 1) % 4, 1) for k in range(4)] +
                    [Sketcher.Constraint("Horizontal", i), Sketcher.Constraint("Horizontal", i + 2),
                     Sketcher.Constraint("Vertical", i + 1), Sketcher.Constraint("Vertical", i + 3)])
    place(s, i, 1, x0, y0)
    dim(s, "DistanceX", (i, 1, i, 2), w)
    dim(s, "DistanceY", (i + 1, 1, i + 1, 2), h)
    return i

def rect2(s, xa, xb, ya, yb):
    """Rectangle from X range [xa, xb] and Y range [ya, yb] (expressions)."""
    return rect(s, xa, ya, "(%s) - (%s)" % (xb, xa) if not (_isnum(xa) and _isnum(xb)) else ev(xb) - ev(xa),
                "(%s) - (%s)" % (yb, ya) if not (_isnum(ya) and _isnum(yb)) else ev(yb) - ev(ya))

def circle(s, cx, cy, d):
    i = s.addGeometry(Part.Circle(V(ev(cx), ev(cy), 0), V(0, 0, 1), ev(d) / 2))
    place(s, i, 3, cx, cy)
    dim(s, "Diameter", (i,), d)
    return i

def body(name, group, label2=""):
    b = doc.addObject("PartDesign::Body", name)
    group.addObject(b)
    b.Label2 = label2
    return b

def origin_plane(b, role):
    return [f for f in b.Origin.OriginFeatures if f.Role == role][0]

def datum(b, name, role, offset_expr):
    """Datum plane parallel to an origin plane, offset along its normal.
    XY: normal +Z.  XZ: normal -Y (so offset = -Y).  YZ: normal +X."""
    p = b.newObject("PartDesign::Plane", name)
    p.AttachmentSupport = [(origin_plane(b, role), "")]
    p.MapMode = "FlatFace"
    p.setExpression(".AttachmentOffset.Base.z", offset_expr)
    p.Visibility = False
    return p

def sketch(b, name, plane):
    s = b.newObject("Sketcher::SketchObject", name)
    s.AttachmentSupport = [(plane, "")]
    s.MapMode = "FlatFace"
    s.Visibility = False
    return s

def pad(b, name, sk, length, reversed=False):
    f = b.newObject("PartDesign::Pad", name)
    f.Profile = sk
    f.setExpression("Length", length) if not _isnum(length) else setattr(f, "Length", float(length))
    f.Reversed = reversed
    sk.Visibility = False
    return f

def pocket(b, name, sk, length=None, reversed=False, through=False, symmetric=False):
    f = b.newObject("PartDesign::Pocket", name)
    f.Profile = sk
    if through:
        f.Type = "ThroughAll"
    else:
        f.setExpression("Length", length) if not _isnum(length) else setattr(f, "Length", float(length))
    if symmetric:
        f.SideType = "Symmetric"
    f.Reversed = reversed
    sk.Visibility = False
    return f

def check_body(b):
    bad = []
    for o in b.Group:
        if o.TypeId == "Sketcher::SketchObject":
            o.solve()
            if not o.FullyConstrained:
                bad.append(o.Name + "(not fully constrained)")
        if not o.isValid():
            bad.append(o.Name + "(invalid: %s)" % o.getStatusString())
    return bad

PRINTED_MATERIAL = "PETG, 3 perimeters + 40% infill (effective fill factor Params.print_fill = 0.55)"

def add_physics(o, mass_g=None, source="", material="", density=None, datasheet="", collision="mesh", mass_expr=None, density_expr=None):
    grp = "Physics"
    for prop, typ in [("Mass", "App::PropertyMass"), ("MassSource", "App::PropertyString"), ("Material", "App::PropertyString"),
                      ("Density", "App::PropertyFloat"), ("Datasheet", "App::PropertyString"), ("SimCollision", "App::PropertyEnumeration")]:
        if prop not in o.PropertiesList:
            o.addProperty(typ, prop, grp)
    o.SimCollision = ["mesh", "box", "cylinder", "none"]
    o.SimCollision = collision
    o.MassSource = source; o.Material = material; o.Datasheet = datasheet
    if mass_expr:
        o.setExpression("Mass", mass_expr)
    elif mass_g is not None:
        o.setExpression("Mass", None); o.Mass = "%g g" % mass_g
    if density_expr:
        o.setExpression("Density", density_expr)
    elif density is not None:
        o.setExpression("Density", None); o.Density = density

def printed_physics(o):
    add_physics(o, source="computed: modeled volume x PETG density x fill factor", material=PRINTED_MATERIAL,
                datasheet="PETG 1.27 g/cm3 (design-brief section 6)", collision="mesh",
                mass_expr=".Shape.Volume * Params.petg_density * Params.print_fill / 1000 * 1 g",
                density_expr="Params.petg_density * Params.print_fill")
print("lib loaded")
