# Step 4c: balloons (ItemNo) on the exploded iso view + the parts list (item + name) on Exploded_Drawing.
# Run after d_exploded_page.py, once ExplodedIso has finished its hidden-line computation.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
import Part
v = doc.ExplodedIso; pg = doc.Exploded_Drawing
assert len(v.getVisibleEdges()) > 0, "ExplodedIso has no geometry yet: wait for the hidden-line computation"
d = App.Vector(v.Direction).normalize()
# major bought parts that get a balloon (object that carries the anchor); all printed parts get one
MAJOR = ["RaspberryPi4B", "JetsonNano", "CANable2", "Lidar_C1", "CameraLens", "SensorNode_ESP32C6", "MotorCan_L", "Wheel_L",
         "Caster", "DRV8874_L", "WS7040_Blower", "WS7040_Driver", "Battery_4S_LFP", "Charger25Click", "QiCoil", "D36V50F5_A",
         "EStop_Head", "Relay_Socket", "FuseBlock", "BumperSwitch_L", "ToF_Cliff_L", "IMU_ICM42688"]
INSIDE = {"CameraLens": "Camera_IMX219", "MotorCan_L": "DriveUnit_L", "Wheel_L": "DriveUnit_L"}
def exploded_shape(n):
    o = doc.getObject(n)
    holder = INSIDE.get(n, n)
    lk = doc.getObject("XA_" + holder); src = doc.getObject(holder)
    s = o.Shape.copy(); s.Placement = o.getGlobalPlacement()
    s.translate(lk.Placement.Base - src.Placement.Base)
    return s
def anchor(s):
    """Front-most point of the shape on the view ray through its box centre (else the vertex nearest that ray)."""
    c = s.BoundBox.Center
    ln = Part.makeLine(c + d * 2000, c - d * 2000)
    try:
        sec = s.section(ln).Vertexes
    except Exception:
        sec = []
    if sec:
        return max((x.Point for x in sec), key=lambda p: p.dot(d))
    best = min(s.Vertexes, key=lambda x: (x.Point - c).cross(d).Length)
    return best.Point
items = [(doc.getObject(n).ItemNo, n) for n in PRINTED] + [(doc.getObject(n).ItemNo, n) for n in MAJOR]
cen = v.getGeometricCenter()
S = v.Scale
pts = []
for item, n in items:
    p = anchor(exploded_shape(n))
    q = v.projectPoint(p - cen)
    pts.append([item, n, q.x, q.y])
# remove old balloons
for o in list(pg.Views):
    if o.TypeId == "TechDraw::DrawViewBalloon": doc.removeObject(o.Name)
# two bubble columns (page mm), leaders sorted by height so they do not cross
xs = [p[2] for p in pts]; xmid = (max(xs) + min(xs)) / 2
left = sorted([p for p in pts if p[2] < xmid], key=lambda p: -p[3])
right = sorted([p for p in pts if p[2] >= xmid], key=lambda p: -p[3])
while abs(len(left) - len(right)) > 1:
    a, b = (left, right) if len(left) > len(right) else (right, left)
    mv = max(a, key=lambda p: -abs(p[2] - xmid)); a.remove(mv); b.append(mv)
    left.sort(key=lambda p: -p[3]); right.sort(key=lambda p: -p[3])
YTOP, YBOT = 282.0, 16.0
def place(col, xpage):
    n = len(col)
    for i, (item, nm, qx, qy) in enumerate(col):
        ypage = YTOP - i * (YTOP - YBOT) / max(n - 1, 1)
        b = doc.addObject("TechDraw::DrawViewBalloon", "Balloon_" + item)
        b.SourceView = v
        pg.addView(b)
        b.Text = item
        b.OriginX, b.OriginY = qx, qy
        b.X, b.Y = (xpage - v.X.Value) / S, (ypage - v.Y.Value) / S
        b.BubbleShape = "Circular"
        b.KinkLength = 2.0
        b.Label = "Balloon_%s_%s" % (item, nm)
place(left, 26.0)
place(right, 262.0)
doc.recompute()
print("balloons", len(pts), "left", len(left), "right", len(right))

# parts list: item + name, two halves side by side (A,B | C,D)
pl = doc.getObject("Exploded_PartsList") or doc.addObject("Spreadsheet::Sheet", "Exploded_PartsList")
pl.clearAll(); pl.Label = "Exploded_PartsList"
rows = [("P%02d" % (i + 1), n) for i, n in enumerate(PRINTED)]
rows += [(it, nm) for it, nm, q, ref, src, objs, u, note in BOUGHT if objs]
rows += [(it, nm) for it, nm, q, ref, src, objs, u, note in HARDWARE]
def sname(it, nm):
    q = {r[0]: r[2] for r in BOUGHT + HARDWARE}.get(it, 1)
    nm = nm if len(nm) <= 38 else nm[:37] + "~"
    return nm + ("  (x%d)" % q if q > 1 else "")
half = (len(rows) + 1) // 2
for c, t in zip("ABCD", ("Item", "Name (qty)", "Item", "Name (qty)")):
    pl.set(c + "1", "'" + t); pl.setStyle(c + "1", "bold")
for i, (it, nm) in enumerate(rows):
    col = ("A", "B") if i < half else ("C", "D")
    r = 2 + (i if i < half else i - half)
    pl.set("%s%d" % (col[0], r), "'" + it); pl.set("%s%d" % (col[1], r), "'" + sname(it, nm))
for c, w in zip("ABCD", (42, 300, 42, 300)): pl.setColumnWidth(c, w)
for r in range(1, half + 2): pl.setRowHeight(str(r), 20)
doc.recompute()
sv = doc.getObject("PartsListView")
if sv is None:
    sv = doc.addObject("TechDraw::DrawViewSpreadsheet", "PartsListView"); pg.addView(sv)
sv.Source = pl
sv.CellStart = "A1"; sv.CellEnd = "D%d" % (half + 1)
sv.TextSize = 12; sv.ScaleType = "Custom"; sv.Scale = 0.2 * 96 / 25.4   # sheet sizes are pixels (96 dpi)
sv.Font = "Sans"
W = (42 + 300) * 2 * 0.2; H = (half + 1) * 20 * 0.2
sv.X, sv.Y = 410 - W / 2 - 1, 285 - H / 2
doc.recompute()
print("parts list rows", len(rows), "size %.0f x %.0f mm" % (W, H))
