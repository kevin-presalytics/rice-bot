"""Single-level alternative: design checks (read-only). Headless:
  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/alt-carriers/scripts/t_checks.py
Writes cad/alt-carriers/checks-report.md.

1. Height: every solid except the lidar at or below top_plate_top (= scan plane - scan clearance); lidar top <= toe-kick - clearance.
2. Scan plane: clearance between the highest non-lidar part and the laser plane.
3. Turning circle: max XY radius of every solid <= turn_radius.
4. Mass / CoM / inertia (adapted physics_report.py), wheel share, tip-over margins (support triangle: wheel contacts + caster).
5. Airflow: cross-section of every stage of the vacuum path, sliced from the printed bodies; minimum vs the master's 350 mm^2.
6. Board mounts (validate_mounts equivalent): holed boards -> PT self-tapping pilot holes (st_m25/m2_pilot, fastening rule
   2026-12-02) in the printed posts at the board holes (XY 0.1);
   cradled boards -> fit_clear gap on every side (probe lines at mid wall height).
7. Bed fit: every printed part in its print orientation inside print_x x print_y x print_z.
"""
import math, os
import FreeCAD as App, Part
V = App.Vector
PATH = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/rice-bot-carriers.FCStd"
try:
    doc = App.getDocument("rice_bot_carriers")
except Exception:
    doc = App.openDocument(PATH); doc.recompute()
P = lambda a: float(getattr(doc.Params.get(a), "Value", doc.Params.get(a)))
OUT = []
def rep(s=""):
    print(s); OUT.append(s)
RES = []
def res(name, ok, detail):
    RES.append((name, "PASS" if ok else "FAIL", detail)); print("%-34s %s  %s" % (name, "PASS" if ok else "FAIL", detail))

# ---------------------------------------------------------------- solids
def walk(grp, out):
    for o in grp.Group:
        if o.TypeId == "App::DocumentObjectGroup":
            walk(o, out)
        elif o.isDerivedFrom("App::Link") or (o.isDerivedFrom("App::Part") and not o.isDerivedFrom("PartDesign::Body")):
            tgt = o.getLinkedObject(True); mem = set(c.Name for c in tgt.Group); sfx = "" if tgt is o else " [%s]" % o.Label
            for ch in tgt.Group:
                if not hasattr(ch, "Shape") or ch.TypeId.startswith(("Sketcher", "App::Origin")): continue
                if any(u.Name in mem and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common") for u in ch.InList): continue
                s = Part.getShape(o, ch.Name + ".", needSubElement=True, transform=True)
                if not s.isNull() and s.Solids: out.append((ch.Label + sfx, s))
        elif o.TypeId == "PartDesign::Body" or (hasattr(o, "Shape") and not o.isDerivedFrom("PartDesign::Feature")):
            if not o.Shape.isNull() and o.Shape.Solids: out.append((o.Label, o.Shape))
SOL = []
walk(doc.Envelopes, SOL); walk(doc.Printed, SOL)

# 1-2 height / scan plane
top = P("top_plate_top"); scan = P("lidar_scan_z") if doc.Params.getCellFromAlias("lidar_scan_z") else P("lidar_base_z") + P("lidar_scan_offset")
hi = max(((n, s.BoundBox.ZMax) for n, s in SOL if n != "Lidar_C1"), key=lambda t: t[1])
lid = doc.Lidar_C1.Shape.BoundBox.ZMax
tk = P("toe_kick_height")
res("Height: parts below the scan plane", hi[1] <= top + 1e-6, "highest non-lidar part %s at Z %.2f (top_plate_top %.2f)" % (hi[0], hi[1], top))
res("Height: lidar top under the toe kick", lid <= tk - P("sl_toe_kick_clear") + 1e-6, "lidar top %.2f, toe kick %.1f (clearance %.1f)" % (lid, tk, tk - lid))
res("Scan plane clearance", scan - hi[1] >= 5 - 1e-6, "laser plane Z %.2f, highest other part %.2f -> %.2f mm (>= 5)" % (scan, hi[1], scan - hi[1]))
# 3 turning circle
R = P("turn_radius")
def rmax(s):
    m = 0.0
    for e in s.Edges:
        for p in e.discretize(Number=24) if e.Length > 1e-6 else [e.Vertexes[0].Point]:
            m = max(m, math.hypot(p.x, p.y))
    return m
rr = sorted(((rmax(s), n) for n, s in SOL), reverse=True)
res("Turning circle", rr[0][0] <= R + 1e-3, "max radius %.2f (%s), turn_radius %.1f; next: %s" % (rr[0][0], rr[0][1], R, ", ".join("%s %.1f" % (n, r) for r, n in rr[1:4])))
# 4 physics
exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/physics_report.py").read().replace(
    'doc = App.getDocument("rice_bot_carriers")', ''), globals())
rows, mt, cg, IT = PHYS
res("Physics properties complete", not missing and not no_phys, "missing %s; solids without Physics %s" % (missing, no_phys))
yw = P("wheel_inner_y") + P("wheel_width") / 2; xc = P("caster_x")
tri = [V(0, yw, 0), V(0, -yw, 0), V(xc, 0, 0)]
def dist_edge(p, a, b):
    d = b - a; t = max(0, min(1, (p - a).dot(d) / d.dot(d))); q = a + d * t
    return math.hypot(p.x - q.x, p.y - q.y)
c2 = V(cg.x, cg.y, 0)
edges = {"front (axle line)": (tri[0], tri[1]), "left (wheel L - caster)": (tri[0], tri[2]), "right (wheel R - caster)": (tri[1], tri[2])}
tip = {k: (dist_edge(c2, a, b), math.degrees(math.atan2(dist_edge(c2, a, b), cg.z))) for k, (a, b) in edges.items()}
inside = cg.x < 0 and cg.x > xc and abs(cg.y) < yw * (cg.x - xc) / (0 - xc)
res("Tip-over (static)", inside and min(v[1] for v in tip.values()) > 20,
    "CoM (%.1f, %.1f, %.1f) inside the support triangle: %s; " % (cg.x, cg.y, cg.z, inside) +
    "; ".join("%s %.1f mm = %.1f deg (%.2f g)" % (k, d, a, d / cg.z) for k, (d, a) in tip.items()))
share = 100 * (1 - cg.x / xc)
res("Wheel load share", 55 <= share <= 85, "%.1f %% on the drive wheels (caster X %.0f)" % (share, xc))

# 5 airflow
def section(shape, normal, pt, minspan=8):
    """Smallest closed section wire around pt in the plane (normal, pt) = the air passage (bodies are hollow)."""
    best = None
    for w in shape.slice(normal, normal.dot(pt)):
        if not w.isClosed(): continue
        try: f = Part.Face(w)
        except Exception: continue
        if f.Area < 1 or not f.isInside(pt, 0.01, True): continue
        if best is None or f.Area < best[0]: best = (f.Area, f.BoundBox)
    return best
def hole_area(shape, normal, pt):
    """Air area = inner wire of the section that contains pt."""
    best = None
    for w in shape.slice(normal, normal.dot(pt)):
        if not w.isClosed(): continue
        f = Part.Face(Part.Wire(w))
        bb = f.BoundBox
        if f.Area < 1 or not (bb.XMin - 1e-6 <= pt.x <= bb.XMax + 1e-6 and bb.YMin - 1e-6 <= pt.y <= bb.YMax + 1e-6 and bb.ZMin - 1e-6 <= pt.z <= bb.ZMax + 1e-6): continue
        if best is None or f.Area < best: best = f.Area
    return best
W_ = P("wall")
st = []
nd = doc.NozzleDuct.Shape; rd = doc.RiserDuct.Shape; bn = doc.Bin.Shape; fb = doc.FanBox.Shape
st.append(("nozzle slot (inlet)", P("nozzle_slot") * P("nozzle_width"), "nozzle_slot x nozzle_width"))
st.append(("nozzle chamber (rising)", (22.4 - 2 * W_) * P("nozzle_width"), "chamber inner 22.4 - 2 wall x nozzle_width (the chamber opens into the duct, no closed slice)"))
st.append(("low duct under the lidar", hole_area(nd, V(1, 0, 0), V(-5, 0, 35)), "slice X -5"))
st.append(("riser (vertical)", hole_area(rd, V(0, 0, 1), V((P("duct_b_x0") + P("duct_a_x0")) / 2, 0, 55)), "slice Z 55"))
st.append(("flat duct over the battery", hole_area(rd, V(1, 0, 0), V(-100, 0, (P("duct_c_bot") + P("top_plate_bot")) / 2)), "slice X -100"))
st.append(("bin inlet window (duct C end)", hole_area(bn, V(1, 0, 0), V(P("bin_x0_sl") - 1.2, (P("bin_y0_sl") + P("bin_wall") + P("duct_c_y1") - P("wall")) / 2, (P("duct_c_bot") + P("top_plate_bot")) / 2)), "slice X just behind the bin front wall (carriers variant: the window is limited to y %.1f..%.1f by the bin front edge and the hung vacuum carrier)" % (P("bin_y0_sl") + P("bin_wall"), P("duct_c_y1") - P("wall"))))
st.append(("filter window (bin lobe wall)", (P("bin_lobe_y1") - 2 * P("bin_wall") - P("bin_y1_sl") - P("bin_wall")) * (P("filter_win_z1") - P("filter_win_z0")), "window rectangle"))
st.append(("fan outlet / exhaust", P("fan_outlet_W") * P("fan_outlet_H"), "WS7040 outlet (fan's own)"))
mins = [(a, n) for n, a, _ in st if a and n not in ("nozzle slot (inlet)", "fan outlet / exhaust")]
amin = min(mins)
Q = 4.0e-3
rep_air = ["| Stage | Area mm² | Velocity at 4 L/s m/s | Method |", "|---|---|---|---|"] + \
          ["| %s | %.0f | %.1f | %s |" % (n, a or 0, Q / ((a or 1) * 1e-6), m) for n, a, m in st]
res("Airflow minimum area", amin[0] >= 350, "min %.0f mm2 at the %s (master 350 mm2); nozzle slot %.0f, fan outlet %.0f" % (amin[0], amin[1], st[0][1], st[-1][1]))
box = lambda x0, x1, y0, y1, z0, z1: Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
outer = box(P("bin_x1_sl"), P("bin_x0_sl"), P("bin_y0_sl"), P("bin_y1_sl"), P("bin_floor_sl"), P("bin_top_sl")).fuse(
    box(P("bin_lobe_x1"), P("bin_lobe_x0"), P("bin_y1_sl") - P("bin_wall"), P("bin_lobe_y1"), P("bin_floor_sl"), P("bin_top_sl")))
binvol = (outer.Volume - bn.Volume) / 1000
res("Bin volume", binvol > 100, "%.0f ml internal (master 154 ml)" % binvol)

# 6 mounts
def vcyl(shape, dmax=4.5):
    out = []
    for f in shape.Faces:
        s = f.Surface
        if s.TypeId == "Part::GeomCylinder" and abs(abs(s.Axis.z) - 1) < 1e-6 and 2 * s.Radius <= dmax:
            out.append((s.Center.x, s.Center.y, 2 * s.Radius, f.BoundBox.ZMin, f.BoundBox.ZMax))
    return out
def board_holes(shape, dmin, dmax):
    return sorted(set((round(x, 2), round(y, 2)) for x, y, d, z0, z1 in vcyl(shape, dmax) if d >= dmin))
MNT = []
def check_holes(board, body, hole_d, insert_d, z_face, holes=None):
    bs = doc.getObject(board).Shape
    hs = holes if holes is not None else board_holes(bs, hole_d[0], hole_d[1])
    cyl = [c for c in vcyl(doc.getObject(body).Shape, 4.5) if abs(c[2] - insert_d) < 0.01]
    bad = []
    for hx, hy in hs:
        m = [c for c in cyl if math.hypot(c[0] - hx, c[1] - hy) <= 0.1]
        if not m: bad.append("no hole of %.2f at (%.1f, %.1f)" % (insert_d, hx, hy)); continue
    # standoff face height: top (base) or bottom (hanging) of the material around the insert = board face
    MNT.append((board, body, len(hs), "posts + PT pilots %.1f" % insert_d if body != "LidarCup" else "clearance %.1f" % insert_d, "OK" if not bad and hs else ("no holes found" if not hs else "; ".join(bad))))
    return not bad and hs
TILES = ("RR", "RC", "RL", "FR", "FC", "FL")
def cyls(prefix): return [c for t_ in TILES for c in vcyl(doc.getObject(prefix + t_).Shape, 4.5)]
def check_holes_u(board, prefix, hole_d, pilot_d, holes=None):
    """like check_holes, but the mount is the union of the six tiles of a plate (prefix BasePlate_ / TopPlate_)"""
    bs = doc.getObject(board).Shape
    hs = holes if holes is not None else board_holes(bs, hole_d[0], hole_d[1])
    cyl = [c for c in cyls(prefix) if abs(c[2] - pilot_d) < 0.01]
    bad = ["no hole of %.2f at (%.1f, %.1f)" % (pilot_d, hx, hy) for hx, hy in hs if not [c for c in cyl if math.hypot(c[0] - hx, c[1] - hy) <= 0.1]]
    MNT.append((board, prefix + "*", len(hs), "posts + PT pilots %.1f" % pilot_d if "Cup" not in prefix else "clearance %.1f" % pilot_d, "OK" if not bad and hs else ("no holes found" if not hs else "; ".join(bad))))
    return not bad and bool(hs)
ok_m = True
ok_m &= check_holes_u("RaspberryPi4B", "TopPlate_", (2.6, 2.8), P("st_m25_pilot"))
nano_h = [(P("nano_org_x") + dx, P("nano_org_y") - dy) for dx in (0, P("nano_hole_dy")) for dy in (0, P("nano_hole_dx"))]
ok_m &= check_holes_u("JetsonNano", "BasePlate_", None, P("st_m25_pilot"), nano_h)
for bd in ("D36V50F5_A", "D36V50F5_B", "D36V28F5"):
    ok_m &= check_holes_u(bd, "TopPlate_", (2.1, 2.3), P("st_m2_pilot"))
cst = [(P("caster_x"), s * P("caster_hole_pitch") / 2) for s in (1, -1)]
ok_m &= check_holes_u("Caster", "BasePlate_", None, P("st_m2_pilot"), cst)
cvh = [(P("cv_x0") + a, P("cv_y0") + b) for a in (2.54, P("cv_L") - 2.54) for b in (2.54, P("cv_W") - 2.54)]
ok_m &= check_holes_u("CarrierVac_Board", "TopPlate_", None, P("st_m2_pilot"), cvh)
stk = [(P("stk_x0") - v, P("stk_y0") + u) for u in (P("stk_lo_L") - 12.7, P("stk_lo_L") - 109.22) for v in (2.54 - P("stk_lo_W") / 2, 83.82 - P("stk_lo_W") / 2)]
ok_m &= check_holes_u("CarrierLower_Board", "BasePlate_", None, P("st_m2_pilot"), stk)
ok_m &= check_holes_u("CanHub", "BasePlate_", None, P("st_m2_pilot"), [(P("hub_x") + s * 16.5, P("hub_y")) for s in (1, -1)])
lh = [(P("lidar_x") + a * P("lidar_hole_sq") / 2, b * P("lidar_hole_sq") / 2) for a in (1, -1) for b in (1, -1)]
ok_m &= bool(check_holes("Lidar_C1", "LidarCup", None, P("lidar_screw_clear") if doc.Params.getCellFromAlias("lidar_screw_clear") else 2.9, None, lh))
# cradles: probe from the board centre outward at mid wall height. The body is the tile whose bounding box holds the board centre.
def gap(body_shape, c, d, half, z):
    e = Part.makeLine(c + d * (half - 0.2), c + d * (half + 6))
    cm = body_shape.common(e)
    if not cm.Edges: return None
    return min((v.Point - c).dot(d) for ed in cm.Edges for v in ed.Vertexes) - half
def tile_of(prefix, bb):
    for t_ in TILES:
        o = doc.getObject(prefix + t_); b = o.Shape.BoundBox
        if b.XMin - 0.5 <= bb.Center.x <= b.XMax + 0.5 and b.YMin - 0.5 <= bb.Center.y <= b.YMax + 0.5: return o
CR = {"Relay_Socket": "BasePlate_", "FuseBlock": "BasePlate_", "IMU_ICM42688": "TopPlate_", "INA226": "TopPlate_", "QiReceiverBoard": "TopPlate_",
      "WS7040_Driver": "TopPlate_", "FET_Fan": "TopPlate_", "INA180_Fan": "TopPlate_", "DRV8874_L": "TopPlate_", "DRV8874_R": "TopPlate_", "Charger25Click": "TopPlate_", "CANable2": "TopPlate_", "LidarUSBAdapter": "BasePlate_"}
fc = P("fit_clear")
for bd, pre in CR.items():
    bb = doc.getObject(bd).Shape.BoundBox; body = tile_of(pre, bb); bs = body.Shape
    hanging = pre.startswith("TopPlate")
    z = bb.ZMax - 0.5 if hanging else bb.ZMin + P("cradle_h") / 2
    if bd == "LidarUSBAdapter": z = P("plate_top_z") + P("chan_h") / 2
    if bd == "CANable2": z = bb.ZMax - 4
    c = V(bb.Center.x, bb.Center.y, z)
    dirs = {"+X": (V(1, 0, 0), bb.XLength / 2), "-X": (V(-1, 0, 0), bb.XLength / 2), "+Y": (V(0, 1, 0), bb.YLength / 2), "-Y": (V(0, -1, 0), bb.YLength / 2)}
    if bd == "CANable2": dirs = {k: v for k, v in dirs.items() if "X" in k}            # rails on the two broad faces, ends open
    if bd == "LidarUSBAdapter": dirs = {k: v for k, v in dirs.items() if "X" in k}
    g = {k: gap(bs, c, d, h, z) for k, (d, h) in dirs.items()}
    bad = [k for k, v in g.items() if v is None or abs(v - fc) > 0.05]
    ok_m &= not bad
    MNT.append((bd, body.Name, len(g), "cradle / rails, probes at Z %.1f" % z, "OK (gaps %s)" % ", ".join("%s %.2f" % (k, v) for k, v in g.items()) if not bad else
                "gaps %s" % ", ".join("%s %s" % (k, "none" if v is None else "%.2f" % v) for k, v in g.items())))
# snap lips at both ends of the long axis of every hole-less hanging board (fastening rule 3)
SNAPS = {"IMU_ICM42688": ("x", -1), "INA226": ("x", -1), "QiReceiverBoard": ("x", -1), "WS7040_Driver": ("x", -1), "FET_Fan": ("x", -1), "INA180_Fan": ("x", -1), "DRV8874_L": ("x", -1), "DRV8874_R": ("x", -1), "Charger25Click": ("y", -1)}
for bd, (ax, up) in SNAPS.items():
    bb = doc.getObject(bd).Shape.BoundBox; bs = tile_of("TopPlate_", bb).Shape; hits = []
    for sgn in (1, -1):
        x = bb.Center.x + (sgn * (bb.XLength / 2 - P("clip_over") / 2) if ax == "x" else 0)
        y = bb.Center.y + (sgn * (bb.YLength / 2 - P("clip_over") / 2) if ax == "y" else 0)
        zb = bb.ZMin if not bd.startswith("DRV") else P("drv_%s_z" % bd[-1].lower()) - P("drv_pcb_t")
        hits.append(bool(bs.common(Part.makeLine(V(x, y, zb - P("clip_t") - 0.5), V(x, y, zb - 0.05))).Edges))
    ok_m &= all(hits)
    MNT.append((bd, "TopPlate_*", 2, "snap retention: lips under both %s ends" % ax.upper(), "OK" if all(hits) else "missing lip %s" % hits))
for bd in ("Relay_Socket", "FuseBlock"):
    MNT.append((bd, "BasePlate_*", 0, "locating cradle", "product not chosen: use its own screw holes (PT pilots) when chosen"))
res("Board mounts", ok_m, "%d boards checked (holes: XY 0.1; cradles: fit_clear %.2f +-0.05)" % (len(MNT), fc))

# 7 bed fit (print orientation recorded by s_print_props.py)
pp = []
def pwalk(g):
    for c in g.Group:
        if c.TypeId == "App::DocumentObjectGroup": pwalk(c)
        elif c.TypeId in ("PartDesign::Body", "Part::Mirroring"): pp.append(c)
pwalk(doc.Printed)
bed = []
for o in pp:
    s = o.Shape.copy(); r = o.PrintRotation; s.rotate(V(0, 0, 0), r.Axis, math.degrees(r.Angle)); b = s.BoundBox
    bed.append((o.Name, b.XLength, b.YLength, b.ZLength, b.XLength <= P("print_x") + 1e-6 and b.YLength <= P("print_y") + 1e-6 and b.ZLength <= P("print_z") + 1e-6))
res("Printed parts fit the bed", all(r[4] for r in bed), "%d parts; largest %s" % (len(bed), max(bed, key=lambda r: r[1] * r[2])[:3]))

# ---------------------------------------------------------------- report
L = ["# Carriers variant (R 258) design checks", "", "Generated by `cad/alt-carriers/scripts/t_checks.py` on `rice-bot-carriers.FCStd` (read-only).", "",
     "| Check | Result | Detail |", "|---|---|---|"] + ["| %s | %s | %s |" % r for r in RES]
L += ["", "## Mass and centre of mass", "", "Total **%.0f g**, CoM (%.1f, %.1f, %.1f) mm; inertia about the CoM (kg m²): Ixx %.4g, Iyy %.4g, Izz %.4g." % (
    mt, cg.x, cg.y, cg.z, IT[0][0] * 1e-9, IT[1][1] * 1e-9, IT[2][2] * 1e-9), "",
      "| Component | Mass g | Volume cm³ | Density g/cm³ | CoM x | CoM y | CoM z | Source | Collision |", "|---|---|---|---|---|---|---|---|---|"]
L += ["| %s | %.1f | %.1f | %.3f | %.1f | %.1f | %.1f | %s | %s |" % (n, m, v, rho, c.x, c.y, c.z, src, sc) for n, m, v, rho, c, I, src, sc in sorted(rows, key=lambda r: -r[1])]
L += ["", "## Air path", ""] + rep_air + ["", "Bin internal volume: %.0f ml." % binvol, "", "## Board mounts", "",
      "| Board | Mount body | Points / sides | Type | Result |", "|---|---|---|---|---|"] + ["| %s | %s | %s | %s | %s |" % m for m in MNT]
L += ["", "## Bed fit (print orientation)", "", "| Part | X | Y | Z | Fits 220 x 220 |", "|---|---|---|---|---|"] + \
     ["| %s | %.1f | %.1f | %.1f | %s |" % (n, x, y, z, "yes" if ok else "NO") for n, x, y, z, ok in bed]
import os as _os
_n = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/checks_notes.txt"
open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/checks-report.md", "w").write("\n".join(L) + "\n" + (open(_n).read() if _os.path.exists(_n) else ""))
print("report written")
CHK = dict(mt=mt, cg=cg, amin=amin, binvol=binvol, rr=rr, hi=hi, lid=lid, tip=tip, share=share)
