# Stage 2a: base plate, split lengthwise at seam_y into BasePlate_Left (Y > seam) and BasePlate_Right.
import re, math
ALIASES = set()
for c in SH.getUsedCells():
    a = SH.getAlias(c)
    if a: ALIASES.add(a)
def E(s):
    """Prefix Params aliases in an expression: 'deck / 2' -> 'Params.deck / 2'."""
    if isinstance(s, (int, float)): return s
    return re.sub(r"(?<![\w.])([A-Za-z_]\w*)(?![\w(])", lambda m: "Params." + m.group(1) if m.group(1) in ALIASES else m.group(1), s)

SH.set("E159", "-116")
SH.set("B178", "-38"); SH.set("D178", "Base plate split line, lengthwise (a front/rear split can't fit 220 x 220); |seam_y| <= print_y - plate_r - lap_w/2")
SH.set("B188", "35"); SH.set("D188", "Front fan-clamp bosses at +-this angle from +X: clear of the lap (|Y| < 30) and the tray bosses")
SH.set("A237", "fan_boss_ang_r"); SH.set("B237", "40"); SH.setAlias("B237", "fan_boss_ang_r"); SH.set("C237", "deg")
SH.set("D237", "Rear fan-clamp bosses at 180 +- this angle: inside the plate arc, clear of the lap")
SH.set("B197", "15"); SH.set("D197", "Rear tray bosses |Y| (clear of the fan bosses and the lap)")
doc.recompute()
ALIASES.add("fan_boss_ang_r")   # fan driver 1 mm back: its bosses clear the battery-tray rear wall

grp_p = doc.getObject("Printed") or doc.addObject("App::DocumentObjectGroup", "Printed")
grp_c = doc.getObject("Printed_Chassis")
if grp_c is None:
    grp_c = doc.addObject("App::DocumentObjectGroup", "Printed_Chassis"); grp_c.Label = "Chassis"; grp_p.addObject(grp_c)

# ---- feature tables (sketch coords on XY datums = global X, Y) ----
def mir(y): return "-(%s)" % y
def sides(y):  # (+y, -y)
    return [y, mir(y)]
SEAM_X = ["plate_front_x - 6", "tray_rear_boss_x - 4", "caster_x"]
TRAY_HOLES = [("tray_rear_boss_x", "tray_rear_boss_y"), ("tray_rear_boss_x", mir("tray_rear_boss_y")),
              ("tray_side_boss_x", "battery_W / 2 + fit_clear + wall + 2"), ("tray_side_boss_x", mir("battery_W / 2 + fit_clear + wall + 2"))]
BRACKET_HOLES = []
for sgn in (1, -1):
    f = (lambda y: y) if sgn > 0 else mir
    BRACKET_HOLES += [("pivot_x", f("tower_y_in + 5")), ("drop_sw_l_x", f("drop_sw_l_y"))]
TOF_HOLES = []
for t, sy in (("tof_l", 1), ("tof_r", -1)):
    TOF_HOLES += [("%s_x - (%s_L / 2 - 4)" % (t, t), "%s_y" % t), ("%s_x + (%s_L / 2 - 4)" % (t, t), "%s_y" % t)]
FAN_BOSSES = [("fan_x + fan_boss_r * cos(fan_boss_ang)", "fan_y + fan_boss_r * sin(fan_boss_ang)"),
              ("fan_x + fan_boss_r * cos(fan_boss_ang)", "fan_y - fan_boss_r * sin(fan_boss_ang)"),
              ("fan_x - fan_boss_r * cos(fan_boss_ang_r)", "fan_y + fan_boss_r * sin(fan_boss_ang_r)"),
              ("fan_x - fan_boss_r * cos(fan_boss_ang_r)", "fan_y - fan_boss_r * sin(fan_boss_ang_r)")]
FUSE_BOSSES = [("fuse_x", "fuse_y - (fuse_W / 2 - fuse_boss_inset)"), ("fuse_x", "fuse_y + (fuse_W / 2 - fuse_boss_inset)")]
DRV_BOSSES = [("fan_driver_x %s (fan_driver_L / 2 - driver_hole_inset)" % a, "fan_driver_y %s (fan_driver_W / 2 - driver_hole_inset)" % b)
              for a in "-+" for b in "-+"]
MOUNT_BOSSES = FUSE_BOSSES + DRV_BOSSES + FAN_BOSSES

def yin(y, side):  # is point Y inside this piece?
    v = ev(E(y))
    return v > ev(E("seam_y")) if side == "L" else v < ev(E("seam_y"))

def circles_sketch(b, name, plane, pts, d):
    s = sketch(b, name, plane)
    for x, y in pts:
        circle(s, E(x), E(y), E(d))
    return s

def through_rect(b, name, plane, xa, xb, ya, yb):
    s = sketch(b, name, plane)
    rect2(s, E(xa), E(xb), E(ya), E(yb))
    return pocket(b, name.replace("Sketch", ""), s, through=True)

def build_plate(side):
    name = "BasePlate_Left" if side == "L" else "BasePlate_Right"
    b = body(name, grp_c, "Printed PETG base plate, %s piece of the lengthwise split at seam_y" % ("left (main)" if side == "L" else "right"))
    bot = datum(b, "PlateBottom", "XY_Plane", E("base_z"))
    top = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
    # outline
    s = sketch(b, "OutlineSketch", bot)
    R = ev(E("plate_r")); xf = ev(E("plate_front_x"))
    if side == "L":
        ys_e = "seam_y - lap_w / 2"; ys = ev(E(ys_e))
        a1 = math.acos(xf / R); a2 = math.atan2(ys, -math.sqrt(R * R - ys * ys)) + 2 * math.pi
        g0 = s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a1, a2))
        p_end = s.getPoint(g0, 2); p_st = s.getPoint(g0, 1)
        g1 = s.addGeometry(Part.LineSegment(p_end, V(xf, ys, 0)))          # seam line
        g2 = s.addGeometry(Part.LineSegment(V(xf, ys, 0), p_st))           # front line
        s.addConstraint([Sketcher.Constraint("Coincident", g0, 3, -1, 1), Sketcher.Constraint("Coincident", g0, 2, g1, 1),
                         Sketcher.Constraint("Coincident", g1, 2, g2, 1), Sketcher.Constraint("Coincident", g2, 2, g0, 1),
                         Sketcher.Constraint("Horizontal", g1), Sketcher.Constraint("Vertical", g2)])
        dim(s, "DistanceY", (-1, 1, g1, 1), E(ys_e), "seam_edge_y")
        dim(s, "DistanceX", (-1, 1, g2, 1), E("plate_front_x"), "front_x")
    else:
        yh_e = "seam_y + lap_w / 2 - fit_clear"; yh = ev(E(yh_e))
        a1 = math.atan2(yh, -math.sqrt(R * R - yh * yh)) + 2 * math.pi; a2 = 2 * math.pi - math.acos(xf / R)
        g0 = s.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), a1, a2))
        p_st = s.getPoint(g0, 1); p_end = s.getPoint(g0, 2)
        g1 = s.addGeometry(Part.LineSegment(p_end, V(xf, yh, 0)))          # front line
        g2 = s.addGeometry(Part.LineSegment(V(xf, yh, 0), p_st))           # seam line
        s.addConstraint([Sketcher.Constraint("Coincident", g0, 3, -1, 1), Sketcher.Constraint("Coincident", g0, 2, g1, 1),
                         Sketcher.Constraint("Coincident", g1, 2, g2, 1), Sketcher.Constraint("Coincident", g2, 2, g0, 1),
                         Sketcher.Constraint("Vertical", g1), Sketcher.Constraint("Horizontal", g2)])
        dim(s, "DistanceX", (-1, 1, g1, 1), E("plate_front_x"), "front_x")
        dim(s, "DistanceY", (-1, 1, g2, 1), E(yh_e), "seam_edge_y")
    dim(s, "Radius", (g0,), E("plate_r"), "plate_r")
    pad(b, "PlateBlank", s, E("deck"))
    # lap joint: left keeps the bottom half of the overlap, right keeps the top half
    big_x = ("-plate_r - 5", "plate_front_x + 5")
    if side == "L":
        s = sketch(b, "LapStepSketch", top); rect2(s, E(big_x[0]), E(big_x[1]), E("seam_y - lap_w / 2 - 1"), E("seam_y + lap_w / 2"))
        pocket(b, "LapStep", s, E("deck / 2"))
    else:
        s = sketch(b, "LapStepSketch", bot); rect2(s, E(big_x[0]), E(big_x[1]), E("seam_y - lap_w / 2 - fit_clear"), E("seam_y + lap_w / 2 + 1"))
        pocket(b, "LapStep", s, E("deck / 2"), reversed=True)
    # openings
    sg = "" if side == "L" else "-"
    if True:   # the nozzle opening crosses the lap, so both pieces get it
        through_rect(b, "NozzleOpeningSketch", top, "nozzle_x - nozzle_zone_len / 2 - fit_clear", "nozzle_x + nozzle_zone_len / 2 + fit_clear",
                     "-(nozzle_width / 2 + wall + fit_clear)", "nozzle_width / 2 + wall + fit_clear")
    if side == "L":
        through_rect(b, "DuctRiserOpeningSketch", top, "battery_x + battery_L / 2", "nozzle_x - nozzle_zone_len / 2 + 1",
                     "-(duct_width / 2 + fit_clear)", "duct_width / 2 + fit_clear")
    for sd in ("L", "R"):
        y0, y1 = "motor_inner_y - motor_well_clear", "wheel_inner_y - wheel_well_clear"
        ya, yb = (y0, y1) if sd == "L" else (mir(y1), mir(y0))
        if (side == "L") == (sd == "L") or sd == "R":   # right motor well crosses the seam: in both pieces
            if not (side == "R" and sd == "L"):
                through_rect(b, "MotorWell%sSketch" % sd, top, "-(gearbox_dia / 2 + motor_well_clear)", "gearbox_dia / 2 + motor_well_clear", ya, yb)
        w0, w1 = "wheel_inner_y - wheel_well_clear", "wheel_inner_y + wheel_width + wheel_well_clear"
        wa, wb = (w0, w1) if sd == "L" else (mir(w1), mir(w0))
        if (sd == side):
            through_rect(b, "WheelWell%sSketch" % sd, top, "-(wheel_dia / 2 + wheel_well_clear)", "wheel_dia / 2 + wheel_well_clear", wa, wb)
    # ToF cable pass-throughs
    t = "tof_l" if side == "L" else "tof_r"
    through_rect(b, "ToFCableSlotSketch", top, "%s_x - cable_slot_w / 2" % t, "%s_x + cable_slot_w / 2" % t,
                 "%s_y - cable_slot_l / 2" % t, "%s_y + cable_slot_l / 2" % t)
    # caster: M2 inserts from the top (the blower sits above, so no nuts or bosses)
    if side == "L":
        s = circles_sketch(b, "CasterInsertSketch", top, [("caster_x - caster_hole_pitch / 2", "0"), ("caster_x + caster_hole_pitch / 2", "0")], "caster_insert_dia")
        pocket(b, "CasterInsertHoles", s, through=True)
    # screw clearance holes (screws from below into inserts in the tray / brackets / ToF mounts; from above for ToF)
    holes = [p for p in TRAY_HOLES + BRACKET_HOLES + TOF_HOLES if yin(p[1], side)]
    if side == "L":
        holes += [(x, "seam_y") for x in SEAM_X]
    s = circles_sketch(b, "ScrewHoleSketch", top, holes, "m3_clear")
    pocket(b, "ScrewHoles", s, through=True)
    # bosses
    if side == "L":
        s = circles_sketch(b, "MountBossSketch", top, [p for p in MOUNT_BOSSES if yin(p[1], "L")], "boss_dia")
        pad(b, "MountBosses", s, E("board_standoff"))
        btop = datum(b, "BossTop", "XY_Plane", E("lower_board_z"))
        s = circles_sketch(b, "MountInsertSketch", btop, [p for p in MOUNT_BOSSES if yin(p[1], "L")], "insert_dia")
        pocket(b, "MountInserts", s, E("insert_len"))
        # lightening: through-windows under the boards on standoffs, and a top recess under the battery
        s = sketch(b, "LighteningWindowSketch", top)
        rect2(s, E("fuse_x - fuse_L / 2 + 5"), E("fuse_x + fuse_L / 2 - 5"), E("fuse_y - fuse_W / 2 + 12"), E("fuse_y + fuse_W / 2 - 12"))
        rect2(s, E("fan_driver_x - fan_driver_L / 2 + 10"), E("fan_driver_x + fan_driver_L / 2 - 10"), E("fan_driver_y - fan_driver_W / 2 + 10"), E("fan_driver_y + fan_driver_W / 2 - 10"))
        pocket(b, "LighteningWindows", s, through=True)
        s = sketch(b, "BatteryRecessSketch", top)
        rect2(s, E("battery_x - battery_L / 2 + 4"), E("battery_x + battery_L / 2 - 4"), E("seam_y + lap_w / 2 + 4"), E("battery_y + battery_W / 2 - 4"))
        pocket(b, "BatteryRecess", s, E("deck / 2"))
    else:
        s = circles_sketch(b, "SeamBossSketch", top, [(x, "seam_y") for x in SEAM_X], "boss_dia")
        pad(b, "SeamBosses", s, E("seam_boss_h"))
        stop_ = datum(b, "SeamBossTop", "XY_Plane", E("plate_top_z + seam_boss_h"))
        s = circles_sketch(b, "SeamInsertSketch", stop_, [(x, "seam_y") for x in SEAM_X], "insert_dia")
        pocket(b, "SeamInserts", s, E("insert_len"))
        # Qi coil: pocket from the top leaving a qi_skin floor
        s = circles_sketch(b, "QiPocketSketch", top, [("qi_coil_x", "qi_coil_y")], "qi_coil_L + 2 * fit_clear")
        pocket(b, "QiCoilPocket", s, E("deck - qi_skin"))
    doc.recompute()
    return b

for sd in ("L", "R"):
    old = doc.getObject("BasePlate_Left" if sd == "L" else "BasePlate_Right")
    if old: 
        old.removeObjectsFromDocument(); doc.removeObject(old.Name)
    b = build_plate(sd)
    printed_physics(b)
    doc.recompute()
    print(b.Name, "valid", b.Shape.isValid(), "solids", len(b.Shape.Solids), "vol cm3 %.1f" % (b.Shape.Volume / 1000), "bbox", b.Shape.BoundBox, "issues", check_body(b))
