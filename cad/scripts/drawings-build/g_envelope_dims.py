# Step 5b: dimensions, CoM marker and notes on Envelope_Drawing. Run after f_envelope_page.py once the views have their
# geometry, and after physics_report.py in the same session (uses PHYS for the CoM and total mass).
# Every dimension measures between cosmetic vertices placed at model points (bounding boxes of the model objects or
# Params values), so the numbers come from the model; the script prints each value for the cross-check with e3/e4.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
import json, Part
V = App.Vector
P = lambda a: float(getattr(doc.Params.get(a), "Value", doc.Params.get(a)))
pg = doc.Envelope_Drawing
grp = doc.EnvelopeViews
VW = {v.Type: v for v in grp.Views}
FR, TP, SD = VW["Front"], VW["Top"], VW["Left"]      # Left = seen from -Y = the robot's RIGHT side (third angle: placed left)
for v in (FR, TP, SD):
    assert len(v.getVisibleEdges()) > 0, v.Name + " has no geometry yet"
# --- model values -------------------------------------------------------------------------------------------------
base = json.load(open(os.path.join(ROOT, "cad/macros/ricebot_views.json")))["baseline"]
bb = None
def walk(g):
    global bb
    for c in g.Group:
        if c.TypeId == "App::DocumentObjectGroup": walk(c); continue
        if not base.get(c.Name, False): continue
        if c.TypeId in ("App::Part", "App::Link") or (hasattr(c, "Shape") and c.Shape.Solids):
            b = Part.getShape(c).BoundBox
            bb = b if bb is None else bb.united(b)
walk(doc.Printed); walk(doc.Envelopes)
gb = lambda n: (Part.getShape(doc.getObject(n)) if doc.getObject(n).TypeId in ("App::Part", "App::Link") else doc.getObject(n).Shape).BoundBox
wheel = doc.Wheel_L.Shape.copy(); wheel.Placement = doc.Wheel_L.getGlobalPlacement(); wb = wheel.BoundBox
X_FRONT, X_REAR, Y_MIN, Y_MAX, Z_TOP = bb.XMax, bb.XMin, bb.YMin, bb.YMax, bb.ZMax
plate_under = min(gb("BasePlate_Left").ZMin, gb("BasePlate_Right").ZMin)
nozzle_lip = gb("Nozzle").ZMin
caster_x = gb("Caster").Center.x
scan_z = P("lidar_c1_z") + P("lidar_scan_offset")
estop_top = gb("EStop_Head").ZMax
# camera optical centre: front face centre of the lens; tilt from Params
lens = doc.CameraLens; ls = lens.Shape.copy(); ls.Placement = lens.getGlobalPlacement()
cam_c = ls.BoundBox.Center
tilt = P("camera_tilt")
# front section (within toe_kick_depth of the front face): highest point of the visible parts there
fz_x = X_FRONT - P("toe_kick_depth")
fz_top = 0.0
for n in ("Shell_FrontLeft", "Shell_FrontRight", "Bumper_L", "Bumper_R", "BumperSplice", "Camera_IMX219", "CameraBracket", "LidarMount", "Lidar_C1"):
    s = Part.getShape(doc.getObject(n))
    box = Part.makeBox(500, 500, 400, V(fz_x, -250, -10))
    c = s.common(box)
    if c.Volume > 1e-6: fz_top = max(fz_top, c.BoundBox.ZMax)
track = 2 * wb.Center.y
wheel_d = wb.ZLength
mt, cg = PHYS[1], PHYS[2]
VAL = dict(length=X_FRONT - X_REAR, width=Y_MAX - Y_MIN, height=Z_TOP, front_to_axle=X_FRONT, wheelbase=-caster_x, track=track,
           wheel_dia=wheel_d, clearance=plate_under, nozzle_gap=nozzle_lip, nozzle_x=P("nozzle_x"), front_zone_top=fz_top,
           scan_z=scan_z, estop_top=estop_top, cam_z=cam_c.z, cam_x=cam_c.x, tilt=tilt, mass=mt, com=(cg.x, cg.y, cg.z),
           rear_r=-X_REAR)
for k, v in VAL.items(): print("  %-15s %s" % (k, ("%.2f" % v) if isinstance(v, float) else v))

# --- helpers ------------------------------------------------------------------------------------------------------
def nverts(v):
    lo, hi = 0, 1
    while True:
        try: v.getVertexByIndex(hi); lo = hi; hi *= 2
        except Exception: break
    while hi - lo > 1:
        m = (lo + hi) // 2
        try: v.getVertexByIndex(m); lo = m
        except Exception: hi = m
    return hi
def vref(v, p):
    """Cosmetic vertex at model point p. Resolved to its 'VertexN' name at the end (adding cosmetic lines/vertices
    renumbers the list, so all cosmetics are added first and the names are looked up by the stored point)."""
    # makeCosmeticVertex3d stores the projected point without the Y inversion TechDraw uses for its geometry, so the
    # point would show mirrored about the view centre: use the 2D call with the inverted projected point instead
    # (the 2D makeCosmeticVertex call crashed FreeCAD 1.1.3 twice, so the 3D point is mirrored about the view's
    # horizontal axis through the view centre instead: its projection then lands at (x, -y), which displays at (x, y))
    c = v.getGeometricCenter()
    d_ = V(v.Direction).normalize(); xd = V(v.XDirection).normalize(); yd = d_.cross(xd)
    q = v.projectPoint(p - c)
    pm = None
    for s in (1, -1):
        cand = p - yd * (2 * s * (p - c).dot(yd))
        qm = v.projectPoint(cand - c)
        if abs(qm.x - q.x) < 1e-6 and abs(qm.y + q.y) < 1e-6: pm = cand; break
    if pm is None: raise RuntimeError("could not mirror the point for " + v.Name)
    return ("V", v, v.makeCosmeticVertex3d(pm))
def resolve(ref):
    kind, v, tag = ref
    if kind == "V":
        pt = v.getCosmeticVertex(tag).Point
        for i in range(nverts(v) - 1, -1, -1):
            w = v.getVertexByIndex(i).Point
            if (w - pt).Length < 1e-6: return "Vertex%d" % i
    else:
        ce = v.getCosmeticEdge(tag); s, e = ce.Start, ce.End
        def eq(P, Q): return abs(P.x - Q.x) < 1e-4 and (abs(P.y - Q.y) < 1e-4 or abs(P.y + Q.y) < 1e-4)
        for i in range(nedges(v) - 1, -1, -1):
            q = [x.Point for x in v.getEdgeByIndex(i).Vertexes]
            if len(q) == 2 and ((eq(q[0], s) and eq(q[1], e)) or (eq(q[0], e) and eq(q[1], s))): return "Edge%d" % i
    raise RuntimeError("cosmetic %s not found in %s" % (kind, v.Name))
for o in list(pg.Views):
    if o.TypeId in ("TechDraw::DrawViewDimension",) or o.Name.startswith("EnvNote"): doc.removeObject(o.Name)
for v in (FR, TP, SD):
    v.clearCosmeticVertices(); v.clearCosmeticEdges()
doc.recompute()
DIMS = []
SPECS = []
def dim(name, v, typ, p1, p2, tx, ty, fmt="%.1f"):
    """tx, ty: label position, page mm relative to the view centre. Created in finish()."""
    SPECS.append((name, v, typ, [vref(v, p1), vref(v, p2)], tx, ty, fmt))
def finish():
    doc.recompute()
    for name, v, typ, refs, tx, ty, fmt in SPECS:
        d = doc.addObject("TechDraw::DrawViewDimension", name)
        d.Type = typ; d.MeasureType = "Projected"
        d.References2D = [(v, r if isinstance(r, str) else resolve(r)) for r in refs]
        d.FormatSpec = fmt
        pg.addView(d)
        d.X, d.Y = tx, ty
        DIMS.append(d)
S = grp.Scale
def vx(v, p):   # page offset (mm) of a model point from the view centre
    q = v.projectPoint(p - v.getGeometricCenter()); return q.x * S, q.y * S
# --- top view (robot front toward the bottom of the sheet, +Y to the right) ---------------------------------------
dim("Dim_Length", TP, "DistanceY", V(X_FRONT, Y_MIN, 0), V(X_REAR, Y_MIN, 0), -(VAL["width"] / 2 * S + 12), 0)
dim("Dim_Width", TP, "DistanceX", V(X_REAR, Y_MIN, 0), V(X_REAR, Y_MAX, 0), 0, VAL["length"] / 2 * S + 6)
# --- front view (from +X: robot left on the right of the sheet) ---------------------------------------------------
fx = VAL["width"] / 2 * S
dim("Dim_Height", FR, "DistanceY", V(0, Y_MAX, 0), V(0, Y_MAX, Z_TOP), fx + 8, 0)
dim("Dim_ScanPlane", FR, "DistanceY", V(0, Y_MAX, 0), V(0, Y_MAX, scan_z), fx + 17, 0)
dim("Dim_EStopTop", FR, "DistanceY", V(0, P("estop_y"), 0), V(0, P("estop_y"), estop_top), fx + 26, 0)
dim("Dim_Track", FR, "DistanceX", V(0, -track / 2, 0), V(0, track / 2, 0), 0, -(Z_TOP / 2 * S + 9))
WHEEL_DIM = True   # added after the side-view edges are known (see below)
# --- side view (robot right side, robot front to the right of the sheet) -------------------------------------------
sx = VAL["length"] / 2 * S; sz = Z_TOP / 2 * S
dim("Dim_FrontToAxle", SD, "DistanceX", V(0, Y_MIN, 0), V(X_FRONT, Y_MIN, 0), vx(SD, V(X_FRONT / 2, 0, 0))[0], -(sz + 8))
dim("Dim_NozzleX", SD, "DistanceX", V(0, Y_MIN, 0), V(VAL["nozzle_x"], Y_MIN, nozzle_lip), vx(SD, V(VAL["nozzle_x"] / 2, 0, 0))[0], -(sz + 17.5))
dim("Dim_Wheelbase", SD, "DistanceX", V(caster_x, Y_MIN, 0), V(0, Y_MIN, 0), vx(SD, V(caster_x / 2, 0, 0))[0], -(sz + 8))
xr_, xf_ = vx(SD, V(X_REAR, 0, 0))[0], vx(SD, V(X_FRONT, 0, 0))[0]   # page x of the rear / front faces in the side view
dim("Dim_Clearance", SD, "DistanceY", V(X_REAR + 40, Y_MIN, 0), V(X_REAR + 40, Y_MIN, plate_under), xr_ - 7, -sz + plate_under * S / 2)
dim("Dim_NozzleGap", SD, "DistanceY", V(VAL["nozzle_x"], Y_MIN, 0), V(VAL["nozzle_x"], Y_MIN, nozzle_lip), xf_ + 8, -sz - 4)
dim("Dim_FrontZone", SD, "DistanceY", V(X_FRONT, Y_MIN, 0), V(X_FRONT, Y_MIN, fz_top), xf_ + 12, 8)
dim("Dim_CameraZ", SD, "DistanceY", V(cam_c.x, Y_MIN, 0), V(cam_c.x, Y_MIN, cam_c.z), xf_ + 22, -6)
# rear arc radius: the shell's outer arc in the top view
def nedges(v):
    i = 0
    while True:
        try: v.getEdgeByIndex(i); i += 1
        except Exception: return i
def find_edge(v, test, rng=None):
    n = nedges(v)
    for i in (rng(n) if rng else range(n)):
        e = v.getEdgeByIndex(i)
        if test(e): return "Edge%d" % i
    return None
arc = find_edge(TP, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - VAL["rear_r"]) < 0.3)
if arc:
    SPECS.append(("Dim_RearRadius", TP, "Radius", [arc], -(VAL["width"] / 2 * S) + 8, VAL["length"] / 2 * S - 10, "R%.1f"))
else:
    print("WARNING rear arc edge not found")
wq = vx(SD, V(0, 0, wheel_d / 2))
wedge = find_edge(SD, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - wheel_d / 2) < 0.2)
if wedge:
    SPECS.append(("Dim_WheelDia", SD, "Diameter", [wedge], wq[0] - 52, wq[1] + 22, "Ø%.1f"))
else:
    dim("Dim_WheelDia", SD, "DistanceY", V(0, Y_MIN, 0), V(0, Y_MIN, wheel_d), wq[0] - 20, wq[1], "Ø%.1f")
# camera tilt: cosmetic horizontal line and optical axis in the side view, angle dimension between them
import math
def cline(v, p1, p2):
    return ("E", v, v.makeCosmeticLine3D(p1, p2))
L = -45.0   # tilt lines drawn backward from the lens (same angle), so the arc sits in the free face area, clear of the dims
h_ref = cline(SD, cam_c, cam_c + V(L, 0, 0))
ax_ref = cline(SD, cam_c, cam_c + V(L * math.cos(math.radians(tilt)), 0, -L * math.sin(math.radians(tilt))))
cx_, cy_ = vx(SD, cam_c + V(L, 0, -L * math.sin(math.radians(tilt)) / 2))
SPECS.append(("Dim_CameraTilt", SD, "Angle", [h_ref, ax_ref], cx_ - 4, cy_ + 2, "%.0f°"))
# floor lines and the CoM marker
ext = 15
cline(SD, V(X_REAR - ext, 0, 0), V(X_FRONT + ext, 0, 0))
cline(FR, V(0, Y_MIN - ext, 0), V(0, Y_MAX + ext, 0))
com = V(*VAL["com"])
for v in (TP, SD, FR):
    v.makeCosmeticCircle3d(com, 6.0)
    for a_, b_ in ((V(-9, 0, 0), V(9, 0, 0)), (V(0, -9, 0), V(0, 9, 0)), (V(0, 0, -9), V(0, 0, 9))):
        try: v.makeCosmeticLine3D(com + a_, com + b_)
        except Exception: pass
def note(name, lines, x, y, size=3.0):
    a = doc.addObject("TechDraw::DrawViewAnnotation", name); a.Text = lines; a.TextSize = size
    pg.addView(a); a.X, a.Y = x, y
    return a
gx, gy = grp.X.Value, grp.Y.Value
def page_of(v): return gx + v.X.Value, gy + v.Y.Value
fx_, fy_ = page_of(FR); tx_, ty_ = page_of(TP); sx_, sy_ = page_of(SD)
note("EnvNoteLabelFront", ["FRONT (robot front, seen from +X)"], fx_, fy_ - Z_TOP / 2 * S - 22, 3.5)
note("EnvNoteLabelTop", ["TOP"], tx_ + VAL["width"] / 2 * S + 14, ty_ + VAL["length"] / 2 * S - 4, 3.5)
note("EnvNoteLabelSide", ["RIGHT SIDE (robot right, seen from -Y)"], sx_, sy_ + Z_TOP / 2 * S + 12, 3.5)
note("EnvNoteLabelIso", ["ISO (scale 1 : 5)"], doc.EnvelopeIso.X.Value, doc.EnvelopeIso.Y.Value - 38, 3.5)
cq = vx(TP, com)
note("EnvNoteCoM", ["CoM (%.1f, %.1f, %.1f)" % VAL["com"]], tx_ + cq[0] - 44, ty_ + cq[1] + 9, 2.8)
# +X arrow in the top view (robot front toward the front view)
for a_, b_ in ((V(X_FRONT + 8, 0, 0), V(X_FRONT + 40, 0, 0)), (V(X_FRONT + 40, 0, 0), V(X_FRONT + 32, 4, 0)), (V(X_FRONT + 40, 0, 0), V(X_FRONT + 32, -4, 0))):
    TP.makeCosmeticLine3D(a_, b_)
aq = vx(TP, V(X_FRONT + 30, 0, 0))
note("EnvNoteFrontArrow", ["+X (front)"], tx_ + aq[0] + 16, ty_ + aq[1], 3.0)
note("EnvNotes", ["NOTES",
    "1. Dimensions in mm. Third-angle projection. Frame: ROS base_footprint (origin on the floor under the",
    "   axle midpoint; +X forward, +Y left, +Z up). Values measured on the model (cosmetic points at model positions).",
    "2. Total mass %.0f g (physics_report, %d components); CoM (%.1f, %.1f, %.1f) mm, marked with a circle." % ((mt, len(PHYS[0])) + VAL["com"]),
    "3. Every printed part fits the 220 x 220 x 250 print bed (validate_parts).",
    "4. Toe-kick %.0f high x %.0f deep is ASSUMED (toe_kick_height, toe_kick_depth): measure the cabinets." % (P("toe_kick_height"), P("toe_kick_depth")),
    "   Front-zone limit front_zone_max_z %.0f within %.0f of the front face; actual %.1f." % (P("front_zone_max_z"), P("toe_kick_depth"), fz_top),
    "5. Lidar scan plane Z %.1f (C1 base + %.1f); e-stop top %.1f. Camera tilt %.0f deg down, optical centre Z %.1f." % (scan_z, P("lidar_scan_offset"), estop_top, tilt, cam_c.z),
    "6. Wheel %.0f mm ASSUMED (product not chosen). Views show the exterior parts only (shell on)." % wheel_d], 118, 37.5, 2.7)
finish()
doc.recompute()
print("dimensions:", [(d.Name, round(d.getRawValue(), 2) if hasattr(d, "getRawValue") else None) for d in DIMS])
