"""Step 4b (replaces the live TechDraw part view): hidden-line projection of Exploded_Assembly, run HEADLESS.

  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/scripts/drawings-build/j_exploded_svg.py

Why: TechDraw's live view of the whole exploded assembly (83 parts, ~9600 visible edges) took 20-40 min of GUI time
per redraw (face finding + scene building), and every export triggers a redraw. The same precise hidden-line removal
(TechDraw.projectEx) takes ~45 s headless. This script writes
  cad/out/rice-bot/build/exploded-iso.svg   linework, model mm, centred on the box centre (y up -> SVG y down)
  cad/out/rice-bot/build/exploded-anchors.json   balloon anchor points in the same 2D frame (item, object, x, y)
k_exploded_symbol.py then puts the SVG on Exploded_Drawing as a TechDraw Symbol view and adds the balloons.
View: direction (1,-1,1), x direction (1,1,0) (as a TechDraw isometric of the robot from front-right-top).
"""
import json, math, os
import FreeCAD as App, Part, TechDraw
V = App.Vector
ROOT = "/home/kevin/projects/rice-bot"
doc = App.openDocument(os.environ.get("RB_DOC", os.path.join(ROOT, "cad/rice-bot.FCStd")))
exec(open(os.path.join(ROOT, "cad/scripts/drawings-build/bom_items.py")).read())
Z = V(1, -1, 1).normalize(); X = V(1, 1, 0).normalize(); Y = Z.cross(X)
M = App.Matrix(X.x, X.y, X.z, 0, Y.x, Y.y, Y.z, 0, Z.x, Z.y, Z.z, 0, 0, 0, 0, 1)
to2d = lambda p: (p.dot(X), p.dot(Y))
top = [g for g in doc.Objects if g.Label == "Exploded_Assembly"][0]
links = [l for s in top.Group for l in s.Group]
comp = Part.makeCompound([Part.getShape(l) for l in links])
loc = comp.copy(); loc.transformShape(M)
# check the projector's 2D frame on a probe point
probe = Part.Vertex(V(10, 20, 30)); pr = probe.copy(); pr.transformShape(M)
res = TechDraw.projectEx(loc, V(0, 0, 1))
edges = res[0].Edges + res[3].Edges
pv = TechDraw.projectEx(Part.makeBox(1, 2, 3, pr.Point), V(0, 0, 1))
pbb = Part.makeCompound(pv[0].Edges).BoundBox
sx = 1 if abs(pbb.XMin - pr.Point.x) < 1e-3 else -1
sy = 1 if abs(pbb.YMin - pr.Point.y) < 1e-3 else -1
print("projector frame sign", sx, sy, "edges", len(edges))
pts_all = []
paths = []
for e in edges:
    try:
        ps = e.discretize(Deflection=0.05) if e.Curve.TypeId != "Part::GeomLine" else [e.Vertexes[0].Point, e.Vertexes[-1].Point]
    except Exception:
        continue
    q = [(sx * p.x, sy * p.y) for p in ps]
    paths.append(q); pts_all += q
xs = [p[0] for p in pts_all]; ys = [p[1] for p in pts_all]
cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
W, H = max(xs) - min(xs), max(ys) - min(ys)
lw = 0.35 / 0.4    # 0.35 mm on paper at scale 0.4
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.2fmm" height="%.2fmm" viewBox="%.3f %.3f %.3f %.3f">' % (W, H, -W / 2, -H / 2, W, H),
       '<g fill="none" stroke="#000000" stroke-width="%.3f" stroke-linecap="round" stroke-linejoin="round">' % lw]
for q in paths:
    out.append('<path d="M%s"/>' % " L".join("%.3f %.3f" % (x - cx, -(y - cy)) for x, y in q))
out.append("</g></svg>")
os.makedirs(os.path.join(ROOT, "cad/out/rice-bot/build"), exist_ok=True)
open(os.path.join(ROOT, "cad/out/rice-bot/build/exploded-iso.svg"), "w").write("\n".join(out))
# balloon anchors: front-most point of each part on the view ray through its box centre
MAJOR = ["RaspberryPi4B", "JetsonNano", "CANable2", "Lidar_C1", "CameraLens", "SensorNode_ESP32C6", "MotorCan_L", "Wheel_L",
         "Caster", "DRV8874_L", "WS7040_Blower", "WS7040_Driver", "Battery_4S_LFP", "Charger25Click", "QiCoil", "D36V50F5_A",
         "EStop_Head", "Relay_Socket", "FuseBlock", "BumperSwitch_L", "ToF_Cliff_L", "IMU_ICM42688"]
INSIDE = {"CameraLens": "Camera_IMX219", "MotorCan_L": "DriveUnit_L", "Wheel_L": "DriveUnit_L"}
def exploded_shape(n):
    o = doc.getObject(n); holder = INSIDE.get(n, n)
    lk = doc.getObject("XA_" + holder); src = doc.getObject(holder)
    s = o.Shape.copy(); s.Placement = o.getGlobalPlacement()
    s.translate(lk.Placement.Base - src.Placement.Base)
    return s
def anchor(s):
    c = s.BoundBox.Center
    try:
        sec = s.section(Part.makeLine(c + Z * 2000, c - Z * 2000)).Vertexes
    except Exception:
        sec = []
    if sec: return max((x.Point for x in sec), key=lambda p: p.dot(Z))
    return min(s.Vertexes, key=lambda x: (x.Point - c).cross(Z).Length).Point
anchors = []
for item, n in [("P%02d" % (i + 1), n) for i, n in enumerate(PRINTED)] + [(None, n) for n in MAJOR]:
    o = doc.getObject(n)
    it = item or o.ItemNo
    es = exploded_shape(n)
    if n == "JetsonNano":   # 2026-12-01: was the 691-solid vendor model (anchor on the heatsink); now a 1-solid envelope (no-op)
        es = max(es.Solids, key=lambda q: q.Volume)
    x, y = to2d(anchor(es))
    anchors.append((it, n, x - cx, y - cy))
json.dump({"width": W, "height": H, "anchors": anchors}, open(os.path.join(ROOT, "cad/out/rice-bot/build/exploded-anchors.json"), "w"), indent=1)
print("wrote svg %.0f x %.0f mm (model), %d paths, %d anchors" % (W, H, len(paths), len(anchors)))
