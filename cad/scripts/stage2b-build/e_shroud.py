# Stage 2b: FanShroud (sleeve + feet on the stage-2a fan bosses + 3 clamp lips + exhaust tube to the rear arc)
# and the ExhaustGrille placeholder (a piece of the future shell at the outline).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/b_plate_E.py").read())
grp_v = doc.getObject("Printed_Vacuum")
for n in ["FanShroud", "ExhaustGrille"]:
    o = doc.getObject(n)
    if o: o.removeObjectsFromDocument(); doc.removeObject(n)
FAN_BOSSES = [("fan_x + fan_boss_r * cos(fan_boss_ang)", "fan_y + fan_boss_r * sin(fan_boss_ang)"),
              ("fan_x + fan_boss_r * cos(fan_boss_ang)", "fan_y - fan_boss_r * sin(fan_boss_ang)"),
              ("fan_x - fan_boss_r * cos(fan_boss_ang_r)", "fan_y + fan_boss_r * sin(fan_boss_ang_r)"),
              ("fan_x - fan_boss_r * cos(fan_boss_ang_r)", "fan_y - fan_boss_r * sin(fan_boss_ang_r)")]
RIN = "fan_L / 2 + fit_clear"; ROUT = "fan_L / 2 + fit_clear + duct_wall"
b = body("FanShroud", grp_v, "Printed PETG fan shroud: sleeve around the WS7040, 4 feet screwed (M3) to the base-plate fan bosses, "
         "3 clamp lips over the fan rim outside the bin footprint, exhaust tube from the fan outlet to the rear arc")
pS = datum(b, "SleeveBase", "XY_Plane", E("lower_board_z"))
pT = datum(b, "TabBase", "XY_Plane", E("shroud_top"))
pF = datum(b, "FanTop", "XY_Plane", E("fan_z + fan_H"))
pEb = datum(b, "ExhaustBottom", "XY_Plane", E("fan_outlet_z - fit_clear - exhaust_wall"))
pEi = datum(b, "ExhaustInner", "XY_Plane", E("fan_outlet_z - fit_clear"))
pP = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
s = sketch(b, "SleeveSketch", pS)
circle(s, E("fan_x"), E("fan_y"), E("2 * (%s)" % RIN)); circle(s, E("fan_x"), E("fan_y"), E("2 * (%s)" % ROUT))
pad(b, "Sleeve", s, E("shroud_top - lower_board_z"))
s = sketch(b, "FeetSketch", pS)
for x, y in FAN_BOSSES: circle(s, E(x), E(y), E("boss_dia"))
pad(b, "Feet", s, E("foot_t"))
s = sketch(b, "ClampTabSketch", pT)
rect2(s, E("clamp_tab_x - clamp_tab_w / 2"), E("clamp_tab_x + clamp_tab_w / 2"), E("bin_width / 2 + 0.5"), E(ROUT))
rect2(s, E("clamp_tab_x - clamp_tab_w / 2"), E("clamp_tab_x + clamp_tab_w / 2"), E("-(%s)" % ROUT), E("-(bin_width / 2 + 0.5)"))
rect2(s, E("fan_x - (%s)" % ROUT), E("bin_x_front - bin_len - 0.5"), E("-clamp_tab_w / 2"), E("clamp_tab_w / 2"))
pad(b, "ClampTabs", s, E("fan_z + fan_H + clamp_lip_t - shroud_top"))
s = sketch(b, "ExhaustTubeSketch", pEb)
rect2(s, E("-(turn_radius + 5)"), E("fan_x - 5"), E("fan_outlet_y - fan_outlet_W / 2 - fit_clear - exhaust_wall"), E("fan_outlet_y + fan_outlet_W / 2 + fit_clear + exhaust_wall"))
pad(b, "ExhaustTube", s, E("fan_outlet_H + 2 * (fit_clear + exhaust_wall)"))
s = sketch(b, "FanClearanceSketch", pF); circle(s, E("fan_x"), E("fan_y"), E("2 * (%s)" % RIN))
pocket(b, "FanClearance", s, E("fan_z + fan_H - lower_board_z"))
s = sketch(b, "ExhaustPassageSketch", pEi)
rect2(s, E("-(turn_radius + 10)"), E("fan_x + 5"), E("fan_outlet_y - fan_outlet_W / 2 - fit_clear"), E("fan_outlet_y + fan_outlet_W / 2 + fit_clear"))
pocket(b, "ExhaustPassage", s, E("fan_outlet_H + 2 * fit_clear"), reversed=True)
s = sketch(b, "FootScrewHoleSketch", pS)
for x, y in FAN_BOSSES: circle(s, E(x), E(y), E("m3_clear"))
pocket(b, "FootScrewHoles", s, through=True, symmetric=True)
s = sketch(b, "TrayBossClearanceSketch", pP)   # the battery tray's rear insert bosses sit just in front of the sleeve
for y in ("tray_rear_boss_y", "-tray_rear_boss_y"): circle(s, E("tray_rear_boss_x"), E(y), E("boss_dia + 2 * fit_clear"))
pocket(b, "TrayBossClearance", s, E("tray_boss_h + fit_clear"), reversed=True)
s = sketch(b, "OutlineTrimSketch", pP)
circle(s, "0", "0", E("2 * (plate_r - fit_clear)")); circle(s, "0", "0", E("2 * (turn_radius + 50)"))
pocket(b, "OutlineTrim", s, through=True, reversed=True)
doc.recompute(); shroud = b

# ---------------- ExhaustGrille (placeholder for the future shell) ----------------
b = body("ExhaustGrille", grp_v, "PLACEHOLDER: exhaust grille, a piece of the future shell at the rear arc (wall thick); "
         "will be merged into the top cover / shell")
pG = datum(b, "GrilleBottom", "XY_Plane", E("grille_shell_z0"))
pY = datum(b, "SlotFace", "YZ_Plane", E("-(turn_radius + 10)"))
s = sketch(b, "GrilleArcSketch", pG)
import math
R0, R1 = ev(E("turn_radius - wall")), ev(E("turn_radius"))
y0, y1 = ev(E("grille_shell_y0")), ev(E("grille_shell_y1"))
arcs = []
for R in (R0, R1):
    a0 = math.pi - math.asin(y1 / R); a1 = math.pi - math.asin(y0 / R)
    g = s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a0, a1)); arcs.append(g)
    s.addConstraint(Sketcher.Constraint("Coincident", g, 3, -1, 1))
dim(s, "Radius", (arcs[0],), E("turn_radius - wall")); dim(s, "Radius", (arcs[1],), E("turn_radius"))
lt = s.addGeometry(Part.LineSegment(s.getPoint(arcs[0], 1), s.getPoint(arcs[1], 1)))   # y = y1 side
lb = s.addGeometry(Part.LineSegment(s.getPoint(arcs[0], 2), s.getPoint(arcs[1], 2)))   # y = y0 side
s.addConstraint([Sketcher.Constraint("Coincident", lt, 1, arcs[0], 1), Sketcher.Constraint("Coincident", lt, 2, arcs[1], 1),
                 Sketcher.Constraint("Coincident", lb, 1, arcs[0], 2), Sketcher.Constraint("Coincident", lb, 2, arcs[1], 2),
                 Sketcher.Constraint("Horizontal", lt), Sketcher.Constraint("Horizontal", lb)])
dim(s, "DistanceY", (-1, 1, lt, 1), E("grille_shell_y1")); dim(s, "DistanceY", (-1, 1, lb, 1), E("grille_shell_y0"))
pad(b, "ShellPiece", s, E("grille_shell_z1 - grille_shell_z0"))
s = sketch(b, "GrilleSlotSketch", pY)
for i in range(4):
    z0 = "grille_shell_z0 + 4 + %d * 6" % i
    rect2(s, E("grille_shell_y0 + 4"), E("grille_shell_y1 - 4"), E(z0), E(z0 + " + 3"))
pocket(b, "GrilleSlots", s, through=True, reversed=True)
doc.recompute(); grille = b
for o in (shroud, grille):
    printed_physics(o)
doc.recompute()
for o in (shroud, grille):
    print(o.Name, "valid", o.Shape.isValid(), "solids", len(o.Shape.Solids), "vol cm3 %.1f" % (o.Shape.Volume / 1000), o.Shape.BoundBox, "issues", check_body(o))
