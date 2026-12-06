# Stage 2b: Nozzle (inlet slot + bell-mouth + S-bend riser + spigot + bridge flange under the base plate).
# The air passage is a loft through horizontal rectangle sections. Section k sits at a fraction t of the
# S-bend height; its centre follows a smoothstep S(t) from nozzle_x to riser_x. Horizontal section depths are
# the perpendicular depth / cos(slope) for the current geometry (factors baked in; re-check areas if you move
# riser_x or s_top_z a lot).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/b_plate_E.py").read())
import math
grp_p = doc.getObject("Printed")
grp_v = doc.getObject("Printed_Vacuum")
if grp_v is None:
    grp_v = doc.addObject("App::DocumentObjectGroup", "Printed_Vacuum"); grp_v.Label = "Vacuum"; grp_p.addObject(grp_v)
old = doc.getObject("Nozzle")
if old:
    old.removeObjectsFromDocument(); doc.removeObject("Nozzle")

b = body("Nozzle", grp_v, "Printed PETG nozzle: 60 x 5 inlet with bell-mouth at nozzle_gap, S-bend up between the encoders, "
         "spigot into the Duct at joint_z, bridge flange under the base plate (4x M3 low-head from the top into inserts)")

# --- section table: (name, t) ; t < 0 means the sole / flare sections
dX = ev(E("riser_x - nozzle_x")); dZ = ev(E("s_top_z - nozzle_throat_z"))
def S(t): return 3 * t * t - 2 * t ** 3
def secant(t):
    k = 6 * t * (1 - t) * abs(dX) / dZ
    return math.sqrt(1 + k * k)
W = {0: 0.0, 0.15: 0.4, 0.35: 0.9, 0.5: 1.0, 0.65: 1.0, 0.85: 1.0, 1.0: 1.0}
TS = [0, 0.15, 0.35, 0.5, 0.65, 0.85, 1.0]

def inner_sec(t):
    cx = "nozzle_x + (riser_x - nozzle_x) * %.5f" % S(t)
    dp = "(nozzle_slot + (riser_in_d - nozzle_slot) * %.4f)" % min(1.0, t / 0.3)
    dx = "%s * %.4f" % (dp, secant(t))
    hy = "(nozzle_width / 2 + (duct_in_w / 2 - nozzle_width / 2) * %.2f)" % W[t]
    return cx, dx, hy
def outer_sec(t, top=False):
    cx, dx, hy = inner_sec(t)
    if top:   # from t = 0.85 up: outer = duct socket outer, so the joint is flush outside
        return cx, "%s + 2 * (2 * duct_wall + fit_clear)" % dx, "duct_out_w / 2"
    if t == 0.65:
        return cx, "%s + 2 * nozzle_wall_x" % dx, "(%s + duct_wall + duct_out_w / 2) / 2" % hy
    return cx, "%s + 2 * nozzle_wall_x" % dx, "%s + duct_wall" % hy

def sec_sketch(name, plane, cx, dx, hy):
    s = sketch(b, name, plane)
    rect2(s, E("%s - (%s) / 2" % (cx, dx)), E("%s + (%s) / 2" % (cx, dx)), E("-(%s)" % hy), E(hy))
    return s

def loft(name, kind, sks, ruled):
    f = b.newObject("PartDesign::%s" % kind, name)
    f.Profile = sks[0]; f.Sections = sks[1:]; f.Ruled = ruled
    for s in sks: s.Visibility = False
    return f

# datum planes
pS = datum(b, "SoleZ", "XY_Plane", E("nozzle_gap"))
pB = datum(b, "BelowSoleZ", "XY_Plane", E("nozzle_gap - 1"))
pT = [datum(b, "S%02d_Z" % int(round(t * 100)), "XY_Plane", E("nozzle_throat_z + (s_top_z - nozzle_throat_z) * %.2f" % t)) for t in TS]
pM = datum(b, "RiserMidZ", "XY_Plane", E("(s_top_z + joint_z) / 2"))
pJ = datum(b, "JointZ", "XY_Plane", E("joint_z"))
pBot = datum(b, "PlateBottom", "XY_Plane", E("base_z"))
pBr = datum(b, "BridgeBottom", "XY_Plane", E("base_z - bridge_t"))

# 1. outer: ruled flare part (sole -> throat), then the smooth S part (throat -> joint)
fl = "nozzle_flare"
o_sole = sec_sketch("OuterSoleSketch", pS, "nozzle_x", "nozzle_slot + 2 * %s + 2 * nozzle_wall_x" % fl, "nozzle_width / 2 + %s + duct_wall" % fl)
o_thr = sec_sketch("OuterThroatSketch", pT[0], *outer_sec(0))
loft("OuterBellMouth", "AdditiveLoft", [o_sole, o_thr], True)
osk = [sec_sketch("OuterS%02dSketch" % int(round(t * 100)), pT[i], *outer_sec(t, top=(t >= 0.85))) for i, t in enumerate(TS)]
osk.append(sec_sketch("OuterRiserMidSketch", pM, *outer_sec(1.0, top=True)))
osk.append(sec_sketch("OuterJointSketch", pJ, *outer_sec(1.0, top=True)))
loft("OuterSBend", "AdditiveLoft", osk, False)
# 2. spigot ring on top of the riser (slides into the Duct socket)
s = sketch(b, "SpigotSketch", pJ)
rect2(s, E("riser_x - riser_in_d / 2 - duct_wall"), E("riser_x + riser_in_d / 2 + duct_wall"), E("-(duct_in_w / 2 + duct_wall)"), E("duct_in_w / 2 + duct_wall"))
rect2(s, E("riser_x - riser_in_d / 2"), E("riser_x + riser_in_d / 2"), E("-duct_in_w / 2"), E("duct_in_w / 2"))
pad(b, "Spigot", s, E("spigot_len"))
# 3. bridge flange under the base plate + insert bosses
s = sketch(b, "BridgeSketch", pBot); rect2(s, E("bridge_x0"), E("bridge_x1"), E("-bridge_hw"), E("bridge_hw"))
pad(b, "Bridge", s, E("bridge_t"), reversed=True)
SCR = [("nozzle_screw_xf", "nozzle_screw_y"), ("nozzle_screw_xf", "-nozzle_screw_y"), ("nozzle_screw_xr", "nozzle_screw_y"), ("nozzle_screw_xr", "-nozzle_screw_y")]
s = sketch(b, "BridgeBossSketch", pBr)
for x, y in SCR: circle(s, E(x), E(y), E("boss_dia"))
pad(b, "BridgeBosses", s, E("insert_len + 1 - bridge_t"), reversed=True)
s = sketch(b, "BridgeInsertSketch", pBot)
for x, y in SCR: circle(s, E(x), E(y), E("insert_dia"))
pocket(b, "BridgeInserts", s, E("insert_len"))
# 4. passage: bell-mouth (ruled, starts 1 mm below the sole so it cuts cleanly), then the smooth S, then through the spigot
k = "(nozzle_throat_z - nozzle_gap + 1) / (nozzle_throat_z - nozzle_gap)"
i_bel = sec_sketch("BellMouthSketch", pB, "nozzle_x", "nozzle_slot + 2 * %s * %s" % (fl, k), "nozzle_width / 2 + %s * %s" % (fl, k))
i_thr = sec_sketch("ThroatSketch", pT[0], *inner_sec(0))
loft("BellMouth", "SubtractiveLoft", [i_bel, i_thr], True)
isk = [sec_sketch("PassageS%02dSketch" % int(round(t * 100)), pT[i], *inner_sec(t)) for i, t in enumerate(TS)]
isk.append(sec_sketch("PassageRiserMidSketch", pM, *inner_sec(1.0)))
isk.append(sec_sketch("PassageJointSketch", pJ, *inner_sec(1.0)))
loft("PassageSBend", "SubtractiveLoft", isk, False)
pSt = datum(b, "SpigotTop", "XY_Plane", E("joint_z + spigot_len"))
s = sketch(b, "RiserTopSketch", pSt)
rect2(s, E("riser_x - riser_in_d / 2"), E("riser_x + riser_in_d / 2"), E("-duct_in_w / 2"), E("duct_in_w / 2"))
pocket(b, "RiserTop", s, E("spigot_len + 1"))
s.Visibility = False
doc.recompute()
printed_physics(b)
doc.recompute()
print(b.Name, "valid", b.Shape.isValid(), "solids", len(b.Shape.Solids), "vol cm3 %.1f" % (b.Shape.Volume / 1000), b.Shape.BoundBox, "issues", check_body(b))
