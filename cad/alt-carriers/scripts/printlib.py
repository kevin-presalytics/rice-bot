# ADAPTED COPY of cad/scripts/printlib.py for the single-level alternative (document rice_bot_carriers); the master script is unchanged.
# Shared helpers for validate_parts.py and the exporters: printed-part list, print-frame shapes, overhang and wall thickness.
# exec(open(".../printlib.py").read()) inside FreeCAD.
import FreeCAD as App, Part, Mesh, MeshPart, math
V = App.Vector
import builtins as _rb_b, os as _rb_o
_RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]    # worktree root, set by cad/scripts/regen.py
try:
    doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
except Exception:  # headless run: open the saved file of THIS worktree
    doc = App.openDocument(_RB_WT + "/cad/alt-carriers/rice-bot-carriers.FCStd")
gP = lambda a: float(doc.Params.get(a))
_sl = {}; exec(open(_RB_WT + "/cad/alt-carriers/scripts/sub_lib.py").read(), _sl)   # parts() helper, in its own namespace (nothing leaks into the caller)

def printed_parts():
    """Every printed part (Body or Part::Mirroring), in the order of part-order.json: the objects with PartSource = printed (sub_lib.parts)."""
    return _sl["parts"](doc, source="printed")

def source_body(o):
    """The Body that holds the sketches of a part (a mirror's source; a Body on a mirror base also has its own)."""
    if o.TypeId == "Part::Mirroring": return [o.Source]
    if o.TypeId == "PartDesign::Body" and o.BaseFeature is not None and o.BaseFeature.TypeId == "Part::Mirroring":
        return [o, o.BaseFeature.Source]
    return [o]

def gshape(o):
    s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); return s

def print_shape(o, rot=None):
    """Global shape rotated into the print orientation (PrintRotation property unless rot given), on Z = 0, centred in XY."""
    s = gshape(o)
    r = rot if rot is not None else o.PrintRotation
    s.rotate(V(0, 0, 0), r.Axis, math.degrees(r.Angle))
    b = s.BoundBox
    s.translate(V(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin))
    return s

def mesh_of(s, lin=0.1, ang=0.3):
    return MeshPart.meshFromShape(Shape=s, LinearDeflection=lin, AngularDeflection=ang, Relative=False)

def overhang(m, crit=45.0):
    """Down-facing area steeper than crit from vertical (n_z < -cos(crit)), not on the bed: (total, horizontal part) in mm2.
    'Horizontal' (n_z < -0.985, within 10 deg) = ceilings and bridges; the rest are sloped overhangs."""
    c = -math.cos(math.radians(crit)); zmin = m.BoundBox.ZMin
    tot = hor = 0.0
    for f in m.Facets:
        n = f.Normal
        if n.z < c and min(p[2] for p in f.Points) > zmin + 0.05:
            tot += f.Area
            if n.z < -0.985: hor += f.Area
    return tot, hor

def ray_hits(m, p, d):
    """[(distance, facet index)] of facets hit by the ray p + t d, t > 0.01, sorted (Mesh.foraminate returns the whole line)."""
    out = []
    for k, h in m.foraminate((p.x, p.y, p.z), (d.x, d.y, d.z)).items():
        t = (V(*h) - p).dot(d)
        if t > 0.01: out.append((t, k))
    return sorted(out)

def face_samples(shape, nmax=3000, nmin_face=3):
    """Points on the BRep faces, about uniform by area (at least nmin_face per face): [(point, outward normal, area share)]."""
    fs = shape.Faces; A = sum(f.Area for f in fs)
    out = []
    for f in fs:
        n = max(nmin_face, int(round(nmax * f.Area / A)))
        k = max(1, int(math.ceil(math.sqrt(n * 2))))
        u0, u1, v0, v1 = f.ParameterRange
        pts = []
        for i in range(k):
            for j in range(k):
                u = u0 + (i + 0.5) * (u1 - u0) / k; v = v0 + (j + 0.5) * (v1 - v0) / k
                if f.isPartOfDomain(u, v): pts.append((u, v))
        if len(pts) > n: pts = pts[::max(1, len(pts) // n)]
        for u, v in pts:
            nr = f.normalAt(u, v)
            out.append((f.valueAt(u, v), nr, f.Area / max(1, len(pts))))
    return out

def wall_thickness(shape, m=None, limit=1.2, nmax=3000):
    """Ray casting (method in validate_parts.py): from points sampled on the BRep faces (face_samples), a ray along the inward
    normal to the first mesh facet facing the other way (normal dot < -0.9) = the opposite wall.
    Returns (min thickness, area thinner than limit, [(t, point, normal)] thin samples, number of samples)."""
    if m is None: m = mesh_of(shape, 0.05, 0.2)
    fs = list(m.Facets)
    tmin, thin_area, thin, n = 1e9, 0.0, [], 0
    for p, nrm, a in face_samples(shape, nmax):
        n += 1
        for t, k in ray_hits(m, p, -nrm):
            if V(*fs[k].Normal).dot(nrm) < -0.9:          # first opposite wall (within ~25 deg of anti-parallel)
                tmin = min(tmin, t)
                if t < limit - 0.01: thin_area += a; thin.append((t, p, nrm))
                break
    return tmin, thin_area, thin, n

def fit_rotation(s, base):
    """Z angle (0..178, step 2) that fits the bed with the smallest footprint, for shape s already in base orientation."""
    PX, PY, PZ = gP("print_x"), gP("print_y"), gP("print_z")
    best = None
    for a in range(0, 180, 2):
        u = s.copy(); u.rotate(V(0, 0, 0), V(0, 0, 1), a); b = u.BoundBox
        ok = b.XLength <= PX and b.YLength <= PY and b.ZLength <= PZ
        sc = (0 if ok else 1, a != 0, b.XLength * b.YLength)
        if best is None or sc < best[0]: best = (sc, a, ok, (b.XLength, b.YLength, b.ZLength))
    return best[1], best[2], best[3]
print("printlib loaded")
