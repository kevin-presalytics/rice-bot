# Lidar mount: rough stiffness estimate (beam theory, no FEA). Read-only.
# Load: the C1 (lidar_c1_m) at 2 g vertical, applied at the lidar centre (lidar_x). Support: the 2 legs at lidar_leg_x.
# Compliances added in series (all with E = Params.petg_E, nu 0.38):
#   1. plate + ribs as a cantilever from the web to the load (section sliced at mid-span),
#   2. torsion of the foot arms between the web edge and the leg axis (pitch moment shared by the 2 arms),
#   3. bending of the legs / leg gussets between the deck bosses and the foot (pitch moment shared by the 2 legs).
# Not included: the deck and its bosses, screw-joint compliance, the lidar's own base. Criterion: deflection at the lidar centre <= 0.2 mm.
import FreeCAD as App, Part, math
V = App.Vector
doc = App.getDocument("rice_bot"); g = lambda a: float(doc.Params.get(a))
S = doc.LidarMount.Shape
E_ = g("petg_E"); G_ = E_ / (2 * 1.38)
F = g("lidar_c1_m") / 1000 * 2 * 9.81
xl, xleg = g("lidar_x"), g("lidar_leg_x")
xweb = g("lidar_web_x0")
arm = xleg - xl; M = F * arm
def section(normal, d):
    """Planar section faces (holes subtracted) of the mount at plane normal . p = d."""
    ws = S.slice(normal, d)
    return Part.makeFace(ws, "Part::FaceMakerBullseye").Faces if ws else []
# 1. beam: section at mid-span between the web and the load, I about the horizontal axis (Y) through the centroid
xs = (xweb + xl) / 2
fs = section(V(1, 0, 0), xs)
A = sum(f.Area for f in fs)
zc = sum(f.CenterOfMass.z * f.Area for f in fs) / A
Ib = sum(f.MatrixOfInertia.A22 + f.Area * (f.CenterOfMass.z - zc) ** 2 for f in fs)
# a face's MatrixOfInertia is about its own centroid; A22 = integral of (x^2 + z^2), x = 0 in this plane
a = xweb - xl
d1 = F * a ** 3 / (3 * E_ * Ib)
# 2. arm torsion: section of one arm at |Y| between the web edge and the leg
ye = g("lidar_size") / 2; yleg = g("lidar_leg_y")
def J_rect(p, q):
    a_, b_ = max(p, q), min(p, q)
    return a_ * b_ ** 3 * (1 / 3 - 0.21 * (b_ / a_) * (1 - b_ ** 4 / (12 * a_ ** 4)))
# integrate the twist along one arm in N steps; each section's J is taken from its bounding rectangle (X x Z).
# Estimate: from the web edge (|Y| = lidar_size / 2) to the edge of the clamped leg footprint (the screw head and boss clamp
# the leg). Upper bound: on to the leg axis, through the screw hole and counterbore.
def twist(y0, y1, N=12):
    th, Js = 0.0, []
    for i in range(N):
        y = y0 + (i + 0.5) * (y1 - y0) / N
        J = sum(J_rect(f.BoundBox.XLength, f.BoundBox.ZLength) for f in section(V(0, 1, 0), y))
        Js.append(J); th += (M / 2) * ((y1 - y0) / N) / (G_ * J)
    return th, Js
Lt = yleg - g("lidar_leg_dia") / 2 - ye; N = 12
th2, Js = twist(ye, ye + Lt)
th2_ub, _ = twist(ye, yleg)
# 3. legs: horizontal section between the boss top and the foot, I about Y through each leg's centroid (sum of both)
zleg = (g("upper_deck_top") + g("deck_boss_h") + g("lidar_foot_z0")) / 2
fs3 = [f for f in section(V(0, 0, 1), zleg)]
Il = sum(f.MatrixOfInertia.A22 for f in fs3)       # integral (x - xc)^2 dA per face (z = 0 in this plane)
hl = g("lidar_foot_z0") - g("upper_deck_top") - g("deck_boss_h")
th3 = M * hl / (E_ * Il)
d2, d3 = th2 * arm, th3 * arm
tot = d1 + d2 + d3
print("lidar %.0f g at 2 g: F = %.2f N at X %.1f; legs at X %.1f (arm %.1f mm), pitch moment %.1f N mm; E %.0f MPa, G %.0f MPa" % (g("lidar_c1_m"), F, xl, xleg, arm, M, E_, G_))
print("  1. plate + ribs cantilever %.1f mm, I %.0f mm4 (section at X %.1f, %d faces, %.0f mm2): %.4f mm" % (a, Ib, xs, len(fs), A, d1))
print("  2. arm torsion: J %.0f..%.0f mm4 along each arm (%d slices), length %.1f: rotation %.2e rad -> %.4f mm" % (min(Js), max(Js), N, Lt, th2, d2))
print("  3. leg bending: I %.0f mm4 (both legs, %d sections at Z %.1f), height %.2f: rotation %.2e rad -> %.4f mm" % (Il, len(fs3), zleg, hl, th3, d3))
print("     (upper bound, twisting on to the leg axis through the screw hole: %.4f mm)" % (th2_ub * arm))
print("  TOTAL deflection at the lidar centre %.3f mm (limit 0.2) -> %s" % (tot, "PASS" if tot <= 0.2 else "FAIL: add ribs/gussets"))
print("  upper bound %.3f mm" % (d1 + th2_ub * arm + d3))
print("  at the plate rear end (X %.1f): %.3f mm" % (xl - g("lidar_size") / 2, d1 * 1.0 + (th2 + th3) * (xleg - xl + g("lidar_size") / 2)))
LIDAR_DEFL = tot
