"""Single-level alt: drawing content, made HEADLESS (same approach as the master's j_exploded_svg.py: precise hidden-line
projection with TechDraw.projectEx, no live TechDraw part views, no cosmetic vertices). Run:
  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/alt-carriers/scripts/y_drawings.py
Writes page-content SVGs (A3, page millimetres, origin top-left) to cad/alt-carriers/drawings/build/:
  exploded.svg  envelope.svg  bom-1.svg .. bom-N.svg
z_pages.py (GUI) puts each one as a TechDraw Symbol on a page with the A3 template and exports PDF / SVG; PNG via pdftoppm.
Every number on the envelope drawing is measured on the model (bounding boxes, Params) and printed here for the cross-check.
"""
import json, math, os
import FreeCAD as App, Part, TechDraw
V = App.Vector
ROOT = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers"
OUT = ROOT + "/drawings/build"
os.makedirs(OUT, exist_ok=True)
try:
    doc = App.getDocument("rice_bot_carriers")
except Exception:
    doc = App.openDocument(ROOT + "/rice-bot-carriers.FCStd"); doc.recompute()
P = lambda a: float(getattr(doc.Params.get(a), "Value", doc.Params.get(a)))
exec(open(ROOT + "/scripts/bom_items_sl.py").read())
BOM = json.load(open(OUT + "/bom.json"))
PRINTED[:] = [r[1] for r in BOM["rows"] if r[3] == "printed"]
FONT = "osifont, DejaVu Sans, sans-serif"
ONLY = os.environ.get("Y_ONLY", "envelope,exploded,bom").split(",")

# ------------------------------------------------------------------ model shapes
def comps():
    """(name, group label, global shape) for every component under Printed/ and Envelopes/."""
    out = []
    def walk(grp, top):
        for o in grp.Group:
            if o.TypeId == "App::DocumentObjectGroup":
                walk(o, top); continue
            if o.isDerivedFrom("App::Link") or (o.isDerivedFrom("App::Part") and not o.isDerivedFrom("PartDesign::Body")):
                tgt = o.getLinkedObject(True); mem = set(c.Name for c in tgt.Group)
                for ch in tgt.Group:
                    if not hasattr(ch, "Shape") or ch.TypeId.startswith(("Sketcher", "App::Origin")): continue
                    if any(u.Name in mem and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common") for u in ch.InList): continue
                    s = Part.getShape(o, ch.Name + ".", needSubElement=True, transform=True)
                    if not s.isNull() and s.Solids: out.append((ch.Name if tgt is o else ch.Name + "@" + o.Name, o.Name, s))
            elif o.TypeId == "PartDesign::Body" or (hasattr(o, "Shape") and not o.isDerivedFrom("PartDesign::Feature")):
                if not o.Shape.isNull() and o.Shape.Solids: out.append((o.Name, o.Name, o.Shape.copy()))
    walk(doc.Printed, "Printed"); walk(doc.Envelopes, "Envelopes")
    return out
ALL = comps()
SH = {n: s for n, h, s in ALL}

def frame(Z, X):
    Z = V(Z).normalize(); X = V(X).normalize(); Y = Z.cross(X)
    return Z, X, Y

def project(shapes, Z, X):
    """Visible edges of the shapes seen from Z (toward the viewer), screen x = X; returns polylines in (p.X, p.Y) model mm."""
    Z, X, Y = frame(Z, X)
    M = App.Matrix(X.x, X.y, X.z, 0, Y.x, Y.y, Y.z, 0, Z.x, Z.y, Z.z, 0, 0, 0, 0, 1)
    loc = Part.makeCompound(shapes).copy(); loc.transformShape(M)
    res = TechDraw.projectEx(loc, V(0, 0, 1))
    probe = Part.Vertex(V(10, 20, 30)); pr = probe.copy(); pr.transformShape(M)
    pv = TechDraw.projectEx(Part.makeBox(1, 2, 3, pr.Point), V(0, 0, 1))
    pbb = Part.makeCompound(pv[0].Edges).BoundBox
    sx = 1 if abs(pbb.XMin - pr.Point.x) < 1e-3 else -1
    sy = 1 if abs(pbb.YMin - pr.Point.y) < 1e-3 else -1
    paths = []
    for e in res[0].Edges + res[3].Edges:
        try:
            ps = e.discretize(Deflection=0.05) if e.Curve.TypeId != "Part::GeomLine" else [e.Vertexes[0].Point, e.Vertexes[-1].Point]
        except Exception:
            continue
        paths.append([(sx * p.x, sy * p.y) for p in ps])
    return paths

def to2d(p, Z, X):
    Z, X, Y = frame(Z, X)
    return (p.dot(X), p.dot(Y))

# ------------------------------------------------------------------ SVG page helpers (page mm, y down)
class Page:
    def __init__(self): self.el = []
    def paths(self, paths, ox, oy, s, w=0.35, color="#000"):
        d = []
        for q in paths:
            d.append("M" + " L".join("%.2f %.2f" % (ox + s * u, oy - s * v) for u, v in q))
        self.el.append('<path fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" stroke-linejoin="round" d="%s"/>' % (color, w, " ".join(d)))
    def line(self, x1, y1, x2, y2, w=0.18, dash=None, color="#000"):
        self.el.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%.2f"%s/>' % (
            x1, y1, x2, y2, color, w, ' stroke-dasharray="%s"' % dash if dash else ""))
    def text(self, x, y, t, size=3.5, anchor="start", rot=0, bold=False, color="#000"):
        t = str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        tr = ' transform="rotate(%g %.2f %.2f)"' % (rot, x, y) if rot else ""
        self.el.append('<text x="%.2f" y="%.2f" font-family="%s" font-size="%.2f" text-anchor="%s" fill="%s"%s%s>%s</text>' % (
            x, y, FONT, size, anchor, color, ' font-weight="bold"' if bold else "", tr, t))
    def circle(self, x, y, r, w=0.25, fill="none", dash=None):
        self.el.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="#000" stroke-width="%.2f"%s/>' % (
            x, y, r, fill, w, ' stroke-dasharray="%s"' % dash if dash else ""))
    def arc(self, cx, cy, r, a0, a1, w=0.18, dash=None):
        """Arc in page coordinates (y down), angles in degrees measured on the page (counter-clockwise as seen)."""
        p0 = (cx + r * math.cos(math.radians(a0)), cy - r * math.sin(math.radians(a0)))
        p1 = (cx + r * math.cos(math.radians(a1)), cy - r * math.sin(math.radians(a1)))
        large = 1 if (a1 - a0) % 360 > 180 else 0
        self.el.append('<path d="M%.2f %.2f A%.2f %.2f 0 %d 0 %.2f %.2f" fill="none" stroke="#000" stroke-width="%.2f"%s/>' % (
            p0 + (r, r, large) + p1 + (w, ' stroke-dasharray="%s"' % dash if dash else "")))
    def arrow(self, x, y, dx, dy, L=2.8):
        n = math.hypot(dx, dy); ux, uy = dx / n, dy / n; px, py = -uy, ux
        a = (x, y); b = (x - ux * L + px * L * 0.18, y - uy * L + py * L * 0.18); c = (x - ux * L - px * L * 0.18, y - uy * L - py * L * 0.18)
        self.el.append('<path d="M%.2f %.2f L%.2f %.2f L%.2f %.2f Z" fill="#000" stroke="none"/>' % (a + b + c))
    def hdim(self, x1, x2, yref1, yref2, ydim, label, size=3.5):
        """Horizontal dimension between page x1 and x2 (points at y yref1 / yref2), dimension line at ydim."""
        for x, yr in ((x1, yref1), (x2, yref2)):
            self.line(x, yr + (1 if ydim > yr else -1), x, ydim + (1.5 if ydim > yr else -1.5))
        self.line(x1, ydim, x2, ydim); self.arrow(x1, ydim, x1 - x2, 0); self.arrow(x2, ydim, x2 - x1, 0)
        self.text((x1 + x2) / 2, ydim - 1.0, label, size, "middle")
    def vdim(self, y1, y2, xref1, xref2, xdim, label, size=3.5):
        for y, xr in ((y1, xref1), (y2, xref2)):
            self.line(xr + (1 if xdim > xr else -1), y, xdim + (1.5 if xdim > xr else -1.5), y)
        self.line(xdim, y1, xdim, y2); self.arrow(xdim, y1, 0, y1 - y2); self.arrow(xdim, y2, 0, y2 - y1)
        self.text(xdim - 1.0, (y1 + y2) / 2, label, size, "middle", rot=-90)
    def com(self, x, y, r=2.2):
        self.circle(x, y, r, 0.25)
        self.el.append('<path d="M%.2f %.2f A%.2f %.2f 0 0 1 %.2f %.2f L%.2f %.2f Z M%.2f %.2f A%.2f %.2f 0 0 1 %.2f %.2f L%.2f %.2f Z" fill="#000"/>' % (
            x, y - r, r, r, x + r, y, x, y, x, y + r, r, r, x - r, y, x, y))
    def save(self, path):
        open(path, "w").write('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">\n' +
                              "\n".join(self.el) + "\n</svg>\n")

def bbox(names):
    b = None
    for n in names:
        bb = SH[n].BoundBox; b = bb if b is None else b.united(bb)
    return b

# ------------------------------------------------------------------ model values
bb_all = bbox(SH.keys())
R = P("turn_radius")
wheel = SH["Wheel_L"].BoundBox; wheelR = SH["Wheel_L@DriveUnit_R"].BoundBox
track = wheel.Center.y - wheelR.Center.y
plate_under = min(SH[n].BoundBox.ZMin for n in SH if n.startswith("BasePlate"))
strap_under = min(SH[n].BoundBox.ZMin for n in SH if n.startswith("SeamStrap"))
nozzle_lip = SH["NozzleDuct"].BoundBox.ZMin
top_top = max(SH[n].BoundBox.ZMax for n in SH if n.startswith("TopPlate"))
lid_top = SH["Lidar_C1"].BoundBox.ZMax
scan = P("lidar_base_z") + P("lidar_scan_offset")
tk = P("toe_kick_height")
caster_x = P("caster_x")
if "envelope" in ONLY:
    exec(open(ROOT + "/scripts/physics_report.py").read().replace('doc = App.getDocument("rice_bot_carriers")', ''), globals())
    mt, cg = PHYS[1], PHYS[2]
else:
    _v = json.load(open(OUT + "/envelope-values.json")); mt, cg = _v["mass"], V(*_v["com"])
VAL = dict(length=bb_all.XLength, x_front=bb_all.XMax, x_rear=bb_all.XMin, width=bb_all.YLength, height=bb_all.ZMax, top_plate=top_top,
           lidar_top=lid_top, scan=scan, toe_kick=tk, track=track, wheel_d=wheel.ZLength, plate_under=plate_under, strap_under=strap_under,
           nozzle_gap=nozzle_lip, wheelbase=-caster_x, mass=mt, com=(round(cg.x, 1), round(cg.y, 1), round(cg.z, 1)), R=R)
for k, v in VAL.items(): print("  %-12s %s" % (k, ("%.2f" % v) if isinstance(v, float) else v))
json.dump({k: (list(v) if isinstance(v, tuple) else v) for k, v in VAL.items()}, open(OUT + "/envelope-values.json", "w"), indent=1)


# ------------------------------------------------------------------ envelope drawing (A3 frame inside x 20..414, y 10..287;
# title block x >= 230, y >= 238)
def envelope():
    EXT = [n for n in SH if n.startswith(("TopPlate", "BasePlate", "Bumper_", "BumperSplice", "BinHatch", "SeamStrap", "SwingArm", "ToF")) or n in (
        "Lidar_C1", "LidarCup", "NozzleDuct", "Caster", "EStop_Head", "CameraLens", "CameraBoard") or n.split("@")[0] in (
        "Wheel_L", "Hub_L", "MotorCan_L", "Gearbox_L", "Encoder_L", "Shaft_L")]
    ext = [SH[n] for n in EXT]
    pg = Page(); S = 0.4
    VT = ((0, 0, 1), (0, 1, 0)); VF = ((1, 0, 0), (0, 1, 0)); VS = ((0, -1, 0), (1, 0, 0)); VI = ((1, -1, 1), (1, 1, 0))
    # top view (third angle: above the front view, robot front facing down); page x = TX + S*y, page y = TY + S*x
    TX = 300.0; TY = 22 + S * (-bb_all.XMin)
    pg.paths(project(ext, *VT), TX, TY, S)
    pt = lambda x, y: (TX + S * y, TY + S * x)
    FY = 192.0; pf = lambda y, z: (TX + S * y, FY - S * z)
    pg.paths(project(ext, *VF), TX, FY, S)
    SX = 134.0; ps = lambda x, z: (SX + S * x, FY - S * z)
    pg.paths(project(ext, *VS), SX, FY, S)
    pg.paths(project(ext, *VI), 100, 78, 0.2, 0.25)
    pg.text(100, 112, "ISO (scale 1 : 5)", 3.5, "middle")
    pg.text(TX - S * R + 2, 30, "TOP", 3.5)
    pg.text(TX, FY + 26, "FRONT (robot front, seen from +X)", 3.5, "middle")
    pg.text(SX - 20, FY + 26, "RIGHT SIDE (robot right, seen from -Y)", 3.5, "middle")
    # turning circle: arc over the rear and past both front corners (page angle = polar angle - 90)
    cx, cy = pt(0, 0)
    pg.arc(cx, cy, S * R, -22, 202, 0.2, dash="6 1.5 1 1.5")
    th = math.radians(235); ex, ey = pt(R * math.cos(th), R * math.sin(th))
    pg.line(cx, cy, ex, ey, 0.18); pg.arrow(ex, ey, ex - cx, ey - cy)
    pg.text(ex - 2, ey - 3.5, "R%.0f" % R, 3.2, "end"); pg.text(ex - 2, ey + 0.5, "turning circle", 2.8, "end")
    # overall width above, length at the right
    y0, y1 = pt(0, bb_all.YMin)[0], pt(0, bb_all.YMax)[0]
    pg.hdim(y0, y1, pt(-60, 0)[1], pt(-60, 0)[1], 16, "%.1f" % bb_all.YLength)
    xa, xb = pt(bb_all.XMax, 0)[1], pt(bb_all.XMin, 0)[1]
    pg.vdim(xa, xb, y1, TX, y1 + 8, "%.1f" % bb_all.XLength)
    pg.com(*pt(cg.x, cg.y)); qx, qy = pt(cg.x, cg.y); pg.text(qx + 4, qy - 3, "CoM (%.1f, %.1f, %.1f)" % (cg.x, cg.y, cg.z), 2.8)
    pg.com(*ps(cg.x, cg.z))
    fx, fy = pt(bb_all.XMax, 0); pg.line(fx + 30, fy + 3, fx + 30, fy + 11, 0.25); pg.arrow(fx + 30, fy + 12, 0, 1); pg.text(fx + 33, fy + 10, "+X (front)", 3)
    # front view
    lidb = SH["Lidar_C1"].BoundBox
    ref = TX + S * bb_all.YMax
    pg.vdim(FY, FY - S * top_top, ref, ref, ref + 8, "%.1f" % top_top)
    pg.vdim(FY, FY - S * lid_top, ref, TX + S * lidb.YMax, ref + 16, "%.1f" % lid_top)
    for z, dash, lab in ((scan, "3 1.5", "laser scan plane Z %.1f" % scan), (tk, "8 1.5 1 1.5", "toe kick %.1f (4 in): lidar clearance %.1f" % (tk, tk - lid_top))):
        pg.line(TX - S * R - 6, FY - S * z, ref + 18, FY - S * z, 0.2, dash=dash); pg.text(TX - S * R - 6, FY - S * z - 1, lab, 2.6)
        pg.line(SX + S * bb_all.XMin - 4, FY - S * z, SX + S * bb_all.XMax + 4, FY - S * z, 0.2, dash=dash)
    pg.line(TX - S * R - 10, FY, ref + 18, FY, 0.25, dash="4 2")
    w0, w1 = pf(wheelR.Center.y, 0)[0], pf(wheel.Center.y, 0)[0]
    pg.hdim(w0, w1, FY, FY, FY + 12, "%.1f track" % track)
    pg.hdim(TX + S * bb_all.YMin, TX + S * bb_all.YMax, FY - S * 40, FY - S * 40, FY + 20, "%.1f" % bb_all.YLength)
    # side view
    pg.line(SX + S * bb_all.XMin - 4, FY, SX + S * bb_all.XMax + 4, FY, 0.25, dash="4 2")
    ax_ = ps(0, 0)[0]; cx_ = ps(caster_x, 0)[0]
    pg.hdim(cx_, ax_, FY, FY, FY + 12, "%.0f" % -caster_x)
    pg.hdim(ax_, ps(bb_all.XMax, 0)[0], FY - S * 20, FY - S * 20, FY + 12, "%.0f" % bb_all.XMax)
    pg.hdim(ps(bb_all.XMin, 0)[0], cx_, FY - S * 20, FY, FY + 12, "%.0f" % (caster_x - bb_all.XMin))
    lx = SX + S * bb_all.XMin
    pg.vdim(FY, FY - S * plate_under, lx, lx, lx - 5, "%.1f" % plate_under, 3)
    pg.vdim(FY, FY - S * top_top, lx, lx, lx - 11, "%.1f" % top_top, 3)
    pg.vdim(FY, FY - S * lid_top, lx, ps(lidb.XMin, 0)[0], lx - 17, "%.1f" % lid_top, 3)
    pg.text(SX + S * bb_all.XMax + 2, FY - 1.2, "nozzle lip %.1f" % nozzle_lip, 2.4)
    N = ["NOTES",
         ("1. Dimensions in mm, third-angle projection, scale 1 : 2.5 (iso 1 : 5). Frame: ROS base_footprint (origin on the floor", 0),
         ("under the axle midpoint; +X forward, +Y left, +Z up). Every value is measured on the model (y_drawings.py prints them).", 1),
         ("2. Carriers layout (R 258, width 516): body %.1f x %.1f, inside the R%.0f turning circle about the axle midpoint (front flat at X %.0f)." % (bb_all.XLength, bb_all.YLength, R, bb_all.XMax), 0),
         ("3. Height %.1f (lidar top). Everything else <= %.1f (top plate), %.1f below the laser plane Z %.1f." % (lid_top, top_top, scan - top_top, scan), 0),
         ("4. Toe kick %.1f high x 101.6 deep (4 in): the whole robot fits under it, lidar %.1f below." % (tk, tk - lid_top), 0),
         ("5. Mass %.0f g (physics_report); CoM (%.1f, %.1f, %.1f) marked; %.0f %% of the weight on the drive wheels." % (mt, cg.x, cg.y, cg.z, 100 * (1 - cg.x / caster_x)), 0),
         ("6. Ground clearance %.2f under the base plate, %.2f under the seam straps; nozzle lip %.1f. Wheel %.0f ASSUMED." % (plate_under, strap_under, nozzle_lip, wheel.ZLength), 0),
         ("7. Views show the exterior parts (top plate on); see the exploded drawing RB-SL-DRW-001 for the inside.", 0)]
    for i, t in enumerate(N):
        if i == 0: pg.text(24, 228, t, 3.4, bold=True)
        else: pg.text(24 + 4 * t[1], 228 + i * 5.6, t[0], 3.0)
    pg.save(OUT + "/envelope.svg"); print("envelope.svg written")

# ------------------------------------------------------------------ exploded assembly
HANG = {"RaspberryPi4B", "DRV8874_L", "DRV8874_R", "D36V50F5_A", "D36V50F5_B", "D36V28F5", "IMU_ICM42688", "INA226", "FET_Fan", "INA180_Fan", "SensorNode_ESP32C6",
        "SensorNode_SN65HVD230", "VacuumNode_ESP32C6mini", "VacuumNode_SN65HVD230", "QiReceiverBoard", "WS7040_Driver"}
BASE = {"ArmBracket_L", "ArmBracket_R", "ToFMount_L", "ToFMount_R", "ToF_Cliff_L", "ToF_Cliff_R", "SwitchMount_L", "SwitchMount_R",
        "BumperSwitch_L", "BumperSwitch_R", "BumperSwitchLever_L", "BumperSwitchLever_R", "BumperGuide_L", "BumperGuide_R", "Caster"}
DRV = {"SwingArm_L": 1, "Spring_L": 1, "WheelDropSwitch_L": 1, "SwingArm_R": -1, "Spring_R": -1, "WheelDropSwitch_R": -1}
BUMP = {"Bumper_L", "Bumper_R", "BumperSplice", "BumperSpring_L", "BumperSpring_R"}
TOP_DY, TOP_DZ = 400.0, 330.0
FLIP = App.Matrix(1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 150, 0, 0, 0, 1)   # 180 deg about X through Z 75: underside up
def place(n, holder, s):
    t = None
    if holder == "DriveUnit_L": t = V(0, 110, 0)
    elif holder == "DriveUnit_R": t = V(0, -110, 0)
    elif n in DRV: t = V(0, 110 * DRV[n], 70)
    elif n in ("EStop_Body", "EStop_Head", "EStopPanel"): t = V(0, 90, 60)
    elif n == "Caster": t = V(-120, 0, -40)
    elif n == "FilterSheet": t = V(0, 120, 60)
    elif n in ("ToFMount_R", "ToF_Cliff_R"): t = V(0, 0, -50)
    elif n in ("RiserDuct", "FanBox", "Bin"): t = V(0, 0, 170)
    elif n.startswith(("CarrierLower", "CarrierUpper", "Riser_", "CanHub")): t = V(0, 0, 90)
    elif n in BUMP: t = V(120, 0, 0)
    elif n.startswith("SeamStrap"): t = V(-330, 0, -60)
    elif n == "Lidar_C1": t = V(0, 0, 190)
    elif n in ("LidarCup", "CameraBoard", "CameraLens") or holder == "Camera_IMX219": t = V(0, 0, 110)
    elif n.startswith(("TopPlate", "BinHatch", "CarrierVac")) or n in HANG:
        s = s.copy(); s.transformShape(FLIP); t = V(0, TOP_DY, TOP_DZ)
    elif n.startswith("BasePlate") or n in BASE: t = V(0, 0, 0)
    else: t = V(0, 0, 60)
    s = s.copy(); s.translate(t); return s

def exploded():
    EXS = {n: place(n.split("@")[0], h, s) for n, h, s in ALL}
    VZ, VX = (1, -1, 1), (1, 1, 0)
    xp = project(list(EXS.values()), VZ, VX)
    us = [u for q in xp for u, v in q]; vs = [v for q in xp for u, v in q]
    cu, cv = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2; W_, H_ = max(us) - min(us), max(vs) - min(vs)
    AX0, AX1, AY0, AY1 = 42.0, 248.0, 16.0, 234.0          # view area between the balloon columns
    lim = min((AX1 - AX0) / W_, (AY1 - AY0) / H_)
    SE = [k for k in (0.15, 0.18, 0.2, 0.22, 0.25, 0.28, 0.3, 0.33, 0.35, 0.4) if k <= lim][-1]
    EX0, EY0 = (AX0 + AX1) / 2, (AY0 + AY1) / 2
    pe = Page(); pe.paths(xp, EX0 - SE * cu, EY0 + SE * cv, SE, 0.25)
    Zv = frame(VZ, VX)[0]
    proj2 = lambda p: (EX0 + SE * (to2d(p, VZ, VX)[0] - cu), EY0 - SE * (to2d(p, VZ, VX)[1] - cv))
    def anchor(s):
        c = s.BoundBox.Center
        try: sec = s.section(Part.makeLine(c + Zv * 3000, c - Zv * 3000)).Vertexes
        except Exception: sec = []
        if sec: return max((x.Point for x in sec), key=lambda p: p.dot(Zv))
        return min(s.Vertexes, key=lambda x: (x.Point - c).cross(Zv).Length).Point
    def occluded(p, me):
        """True if another (exploded) shape lies between the point and the viewer."""
        a = p + Zv * 0.4; ray = Part.makeLine(a, p + Zv * 3000)
        for n2, s2 in EXS.items():
            if n2 == me or not s2.BoundBox.intersect(a, Zv): continue
            if s2.distToShape(ray)[0] < 1e-3: return True
        return False
    def visible_anchor(n):
        s = EXS[n]; cands = [anchor(s)]
        fs = sorted([f for f in s.Faces if f.Area > 4], key=lambda f: -f.Area)[:40]
        for f in fs:
            try:
                u0, u1, v0, v1 = f.ParameterRange
                for i in range(5):
                    for j in range(5):
                        u = u0 + (u1 - u0) * (i + 0.5) / 5; v = v0 + (v1 - v0) * (j + 0.5) / 5
                        q = f.valueAt(u, v)
                        if f.isInside(q, 0.01, True) and f.normalAt(u, v).dot(Zv) > 0.05: cands.append(q)
            except Exception: pass
        cands = cands[:1] + sorted(cands[1:], key=lambda q: (q - s.BoundBox.Center).Length)[:400]
        for c in cands:
            if not occluded(c, n): return c, True
        return cands[0], False
    MAJOR = [("B01", "RaspberryPi4B"), ("B02", "JetsonNano"), ("B03", "CANable2"), ("B04", "Lidar_C1"), ("B05", "LidarUSBAdapter"), ("B06", "CameraLens"),
             ("B07", "IMU_ICM42688"), ("B08", "ToF_Cliff_L"), ("B09", "BumperSwitch_L"), ("B10", "CarrierLower_Board"), ("B11", "CarrierVac_Board"),
             ("B12", "CanHub"), ("B13", "MotorCan_L"), ("B15", "Wheel_L@DriveUnit_R"), ("B16", "Caster"), ("B17", "DRV8874_L"),
             ("B18", "WS7040_Blower"), ("B19", "WS7040_Driver"), ("B20", "FilterSheet"), ("B21", "Battery_4S_LFP"), ("B22", "Charger25Click"),
             ("B23", "QiReceiverBoard"), ("B24", "INA226"), ("B25", "D36V50F5_A"), ("B26", "D36V28F5"), ("B27", "EStop_Head"), ("B28", "Relay_Socket"), ("B29", "FuseBlock")]
    items = [("P%02d" % (i + 1), n) for i, n in enumerate(PRINTED)] + MAJOR
    pts = []
    hidden = []
    for it, n in items:
        p, ok = visible_anchor(n)
        if not ok: hidden.append(it + " " + n)
        x, y = proj2(p); pts.append([it, n, x, y])
    print("balloon anchors not visible (point at the covering part):", hidden)
    xmid = EX0
    left = [p for p in pts if p[2] < xmid]; right = [p for p in pts if p[2] >= xmid]
    while abs(len(left) - len(right)) > 1:
        a, b = (left, right) if len(left) > len(right) else (right, left)
        mv = min(a, key=lambda p: abs(p[2] - xmid)); a.remove(mv); b.append(mv)
    left.sort(key=lambda p: p[3]); right.sort(key=lambda p: p[3])
    def column(col, xb, side):
        n = len(col); y0, y1 = 18.0, 232.0
        for i, (it, nm, ax, ay) in enumerate(col):
            yb = y0 + i * (y1 - y0) / max(n - 1, 1)
            kx = xb - side * 4.2
            pe.line(kx, yb, ax, ay, 0.18); pe.arrow(ax, ay, ax - kx, ay - yb, 2.2)
            pe.circle(xb, yb, 4.2, 0.3, fill="#fff"); pe.text(xb, yb + 1.1, it, 3.0, "middle")
    column(left, 29, 1); column(right, 259, -1)
    pe.text(24, 272, "Exploded isometric, scale 1 : %g. Top plate with its hanging boards shown FLIPPED (underside up), moved up and to the right." % round(1 / SE, 2), 2.6)
    pe.text(24, 276.5, "Lidar cup, camera, lidar raised; inner parts +60, riser/fan box/bin +170; straps moved behind; caster rearward; e-stop, filter out left.", 2.6)
    pe.text(24, 281, "Balloons: every printed part (P) and the main bought parts (B). Hardware (H) and small items: table and BOM sheets.", 2.6)
    # two-column item table, all BOM rows
    rows = [(r[0], r[1], r[2]) for r in BOM["rows"]]
    half = (len(rows) + 1) // 2
    X0, CW, YT, RH = 268.0, 71.0, 14.0, 3.4
    for c in range(2):
        xc = X0 + c * CW
        pe.line(xc, YT, xc + CW, YT, 0.3); pe.text(xc + 1, YT + 3.1, "Item", 2.3, bold=True); pe.text(xc + 9, YT + 3.1, "Name (qty)", 2.3, bold=True)
        chunk = rows[c * half:(c + 1) * half]
        for i, (it, nm, q) in enumerate(chunk):
            y = YT + RH * (i + 1)
            pe.line(xc, y, xc + CW, y, 0.1 if i else 0.3)
            t = nm + (" (x%d)" % q if q > 1 else "")
            if len(t) > 55: t = t[:54] + "~"
            pe.text(xc + 1, y + 2.5, it, 1.8); pe.text(xc + 9, y + 2.5, t, 1.8)
        yb = YT + RH * (len(chunk) + 1)
        pe.line(xc, yb, xc + CW, yb, 0.3)
        for xx in (xc, xc + 8, xc + CW): pe.line(xx, YT, xx, yb, 0.18)
    print("item table rows", len(rows), "bottom y %.1f" % (YT + RH * (half + 1)))
    pe.save(OUT + "/exploded.svg"); print("exploded.svg written, scale", SE, "balloons", len(pts))
    json.dump({"scale": SE, "balloons": pts}, open(OUT + "/exploded-balloons.json", "w"), indent=0)

# ------------------------------------------------------------------ BOM sheets (inside the frame, above the title block)
def bom_sheets():
    R_ = BOM["rows"]
    COLS = [("Item", 0, 11), ("Part", 1, 60), ("Qty", 2, 8), ("Kind", 3, 15), ("Source / supplier part", 4, 84), ("Mass ea g", 5, 15),
            ("Mass tot g", 6, 16), ("Material", 7, 44), ("Notes", 9, 135)]
    PER, rh, y0 = 34, 6.0, 20.0
    pages = [R_[i:i + PER] for i in range(0, len(R_), PER)]
    for k, chunk in enumerate(pages):
        pb = Page(); xs = [22.0]
        pb.text(22, 17.0, "BILL OF MATERIALS - Rice-Bot carriers variant R 258 / 516 mm width (sheet %d / %d). Masses from the model's Physics properties." % (k + 1, len(pages)), 3.0, bold=True)
        for _, _, w in COLS: xs.append(xs[-1] + w)
        for j, (h, _, w) in enumerate(COLS): pb.text(xs[j] + 1, y0 + 4.2, h, 2.6, bold=True)
        pb.line(xs[0], y0, xs[-1], y0, 0.35); pb.line(xs[0], y0 + rh, xs[-1], y0 + rh, 0.35)
        for i, r in enumerate(chunk):
            yy = y0 + rh * (i + 1)
            for j, (h, ci, w) in enumerate(COLS):
                t = r[ci]; t = ("%.1f" % t if t else "-") if ci in (5, 6) else str(t)
                mx = int(w / 1.3)
                if len(t) > mx: t = t[:mx - 1] + "~"
                rgt = ci in (2, 5, 6)
                pb.text(xs[j] + (w - 1 if rgt else 1), yy + 4.1, t, 2.3, "end" if rgt else "start")
            pb.line(xs[0], yy + rh, xs[-1], yy + rh, 0.1)
        yl = y0 + rh * (len(chunk) + 1)
        for xx in xs: pb.line(xx, y0, xx, yl, 0.18)
        if k == len(pages) - 1:
            pb.text(22, yl + 6, "Modeled mass total %.0f g. Items with mass '-' are not modeled. Printed: PETG, 3 perimeters + 40 %% infill." % BOM["total"], 2.8)
        pb.save(OUT + "/bom-%d.svg" % (k + 1))
        print("bom page", k + 1, "bottom y %.1f" % yl)
    print("bom pages", len(pages))

if "envelope" in ONLY: envelope()
if "exploded" in ONLY: exploded()
if "bom" in ONLY: bom_sheets()
