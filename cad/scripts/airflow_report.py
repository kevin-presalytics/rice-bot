# Air-path report (stage 2b): centreline length, minimum cross-section (perpendicular to the flow) and its location,
# velocities at the 3.5-4 L/s design point, and the bin's internal volume. Read-only.
# Run: python3 tools/fc.py cad/scripts/airflow_report.py   (rice-bot.FCStd open)
import FreeCAD as App, Part, math
V = App.Vector
doc = App.getDocument("rice_bot")
g = lambda a: float(doc.Params.get(a))

def passage_wire(shape, normal, pt):
    """Area of the air section (smallest wire spanning > 40 mm in Y that contains pt) cut by the plane (normal, pt)."""
    best = None
    for w in shape.slice(normal, normal.dot(pt)):
        bb = w.BoundBox
        if bb.YLength < 40 or not bb.isInside(pt):
            continue
        try:
            a = Part.Face(w).Area
        except Exception:
            continue
        if best is None or a < best: best = a
    return best

# 1. nozzle centreline from horizontal slices
nz = doc.Nozzle.Shape
pts = []
z = g("nozzle_gap") + 0.05
while z < g("joint_z") + g("spigot_len") - 0.05:
    cand = []
    for w in nz.slice(V(0, 0, 1), z):
        if w.BoundBox.YLength > 40:
            cand.append((Part.Face(w).Area, w))
    if len(cand) >= 2:
        a, w = min(cand, key=lambda c: c[0])
        bb = w.BoundBox
        pts.append(V((bb.XMin + bb.XMax) / 2, 0, z))
    z += 0.5
# 2. duct centreline (analytic: riser, bend about (XC, ZC), run to the outlet face)
xr = g("riser_x"); rb = g("duct_bend_r") + g("riser_in_d") / 2
XC = g("riser_x") - g("riser_in_d") / 2 - g("duct_bend_r"); ZC = g("duct_bottom") + g("duct_wall") - g("duct_bend_r")
zc_run = g("duct_bottom") + g("duct_wall") + g("duct_in_h") / 2
dpts = [V(xr, 0, z) for z in [g("joint_z") + g("spigot_len") + 0.05 + i * 0.5 for i in range(int((ZC - g("joint_z") - g("spigot_len")) / 0.5))]]
dpts += [V(XC + rb * math.cos(math.radians(a)), 0, ZC + rb * math.sin(math.radians(a))) for a in range(0, 91, 3)]
x = XC - 1
while x > g("bin_x_front") + g("gasket_t") + 0.5:
    dpts.append(V(x, 0, zc_run)); x -= 2
def run(shape, P, label):
    L = sum((P[i + 1] - P[i]).Length for i in range(len(P) - 1))
    secs = []
    for i in range(1, len(P) - 1):
        d = P[i + 1] - P[i - 1]
        if d.Length < 1e-6: continue
        d.normalize()
        a = passage_wire(shape, d, P[i])
        if a: secs.append((a, P[i]))
    amin = min(secs, key=lambda s: s[0])
    amax = max(secs, key=lambda s: s[0])
    print("%-7s centreline %.1f mm; perpendicular section min %.0f mm2 at (%.1f, %.1f, %.1f), max %.0f mm2" %
          (label, L, amin[0], amin[1].x, amin[1].y, amin[1].z, amax[0]))
    return L, amin
Ln, mn = run(nz, pts, "Nozzle")
Ld, md = run(doc.Duct.Shape, dpts, "Duct")
# 3. bin: interior air volume and the path from the inlet to the fan
bx1 = g("bin_x_front") - g("bin_wall"); bx0 = g("bin_x_front") - g("bin_len") + g("bin_wall")
hw = g("bin_width") / 2 - g("bin_wall"); z0 = g("bin_bottom") + g("bin_wall"); z1 = g("bin_top") - g("lid_t")
cav = Part.makeBox(bx1 - bx0, 2 * hw, z1 - z0, V(bx0, -hw, z0))
inside = [doc.Bin.Shape, doc.BinLid.Shape, doc.FilterFrame.Shape, doc.FilterSheet.Shape, doc.InletFlap.Shape]
air = cav
for s in inside: air = air.cut(s)
print("Bin: cavity %.0f ml gross, %.0f ml after the lid lip, flap ledge, filter and frame" % (cav.Volume / 1000, air.Volume / 1000))
fill_z = g("bin_top") - g("lid_t") - 10
usable = Part.makeBox(bx1 - bx0, 2 * hw, fill_z - z0, V(bx0, -hw, z0))
for s in inside: usable = usable.cut(s)
print("Bin: debris capacity ~%.0f ml if filled to 10 mm under the lid (Z %.0f)" % (usable.Volume / 1000, fill_z))
L_bin = (V(g("bin_x_front"), 0, zc_run) - V(g("fan_x"), 0, g("bin_bottom"))).Length
Ltot = Ln + Ld + g("gasket_t") + L_bin
print("Path length: nozzle %.0f + duct %.0f + gasket %.1f + bin inlet to fan inlet %.0f = %.0f mm" % (Ln, Ld, g("gasket_t"), L_bin, Ltot))
# 4. velocities at the design point
A = {"inlet throat (nozzle_width x nozzle_slot)": g("nozzle_width") * g("nozzle_slot"),
     "nozzle min section": mn[0], "duct min section": md[0],
     "bin cross-section (Y x Z)": 2 * hw * (z1 - z0),
     "floor grille open area": 4 * g("grille_slot") * 2 * g("grille_hw"),
     "fan inlet (D%.0f, approx)" % g("fan_inlet_dia"): math.pi * g("fan_inlet_dia") ** 2 / 4}
for q in (3.5, 4.0):
    print("Q = %.1f L/s:" % q, "; ".join("%s %.0f mm2 -> %.1f m/s" % (k, a, q * 1e-3 / (a * 1e-6)) for k, a in A.items()))
for q in (3.5, 4.0):
    v = q * 1e-3 / (A["inlet throat (nozzle_width x nozzle_slot)"] * 1e-6)
    print("Q = %.1f L/s: inlet dynamic pressure %.0f Pa" % (q, 0.5 * 1.2 * v * v))
# 5. stage 2c: rear exhaust grille in Shell_RearLeft (slots overlapping the exhaust-tube passage)
py0 = g("fan_outlet_y") - g("fan_outlet_W") / 2 - g("fit_clear"); py1 = g("fan_outlet_y") + g("fan_outlet_W") / 2 + g("fit_clear")
pz0 = g("fan_outlet_z") - g("fit_clear"); pz1 = g("fan_outlet_z") + g("fan_outlet_H") + g("fit_clear")
oy = max(0.0, min(py1, g("exh_slot_y1")) - max(py0, g("exh_slot_y0")))
a_open = 0.0
for i in range(5):
    z0 = g("exh_slot_z0") + i * g("exh_slot_pitch"); z1 = z0 + g("exh_slot_h")
    a_open += oy * max(0.0, min(pz1, z1) - max(pz0, z0))
a_tube = (py1 - py0) * (pz1 - pz0)
for q in (3.5, 4.0):
    v = q * 1e-3 / (a_open * 1e-6)
    print("Q = %.1f L/s: exhaust grille open area over the tube passage %.0f mm2 (passage %.0f mm2, fan outlet %.0f mm2 approx) -> %.1f m/s, dynamic pressure %.0f Pa" %
          (q, a_open, a_tube, g("fan_outlet_W") * g("fan_outlet_H"), v, 0.5 * 1.2 * v * v))
