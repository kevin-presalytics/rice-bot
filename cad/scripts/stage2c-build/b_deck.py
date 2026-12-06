# Stage 2c: upper deck, split lengthwise at deck_seam_y into UpperDeck_Left / UpperDeck_Right (lap joint in the front strip).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
# small Params fixes found while laying out the deck
for a, v, n in [("lidar_leg_dia", "7", "Lidar legs D7 (clear of the Nano front edge and the sensor-node cradle)"), ("lidar_leg_x", "-22", None),
                ("deck_lap_x0", "6", None),
                ("bumper_notch_z", "54", "Top of the bumper centre section under the camera (cone bottom at the front face 59.6)")]:
    c = SH.getCellFromAlias(a); SH.set(c, v)
    if n: SH.set("D" + c[1:], n)
extra = [("drv_L", "15.24", "mm", "DRV8874 carrier X size (Pololu STEP; no mounting holes)"), ("drv_W", "17.78", "mm", "DRV8874 carrier Y size (Pololu STEP)")]
for i, (nm, v, u, n) in enumerate(extra):
    r = 451 + i
    SH.set("A%d" % r, nm); SH.set("B%d" % r, v); SH.setAlias("B%d" % r, nm); SH.set("C%d" % r, u); SH.set("D%d" % r, n); ALIASES.add(nm)
SH.set("A453", "cradle_wall"); SH.set("B453", "1.2"); SH.setAlias("B453", "cradle_wall"); SH.set("C453", "mm"); SH.set("D453", "Cradle lip frame wall (thin: neighbouring boards sit close)"); ALIASES.add("cradle_wall")
SH.set(SH.getCellFromAlias("pil1_x"), "29"); SH.set(SH.getCellFromAlias("pil1_y"), "45")
SH.set("D" + SH.getCellFromAlias("pil1_x")[1:], "Deck pillars: front, by the bumper switches (clear of the base-plate seam boss at (36, seam_y))")
SH.set("F126", "125"); SH.set("E142", "-128"); SH.set("I142", "SN65HVD230 approx; mass PLACEHOLDER; X -127 -> -128 in stage 2c (cradle clears the relay)")
doc.recompute()

grp_u = group("Printed_Upper", "Upper", doc.Printed)
def mir(y): return "-(%s)" % y

PILLARS = {"L": [("pil1_x", "pil1_y"), ("pil2_x", "pil2_y"), ("pil3_x", "pil3_y"), ("pil4l_x", "pil4l_y"), ("pil5l_x", "pil5l_y")],
           "R": [("pil1_x", mir("pil1_y")), ("pil2_x", mir("pil2_y")), ("pil3_x", mir("pil3_y")), ("pil4r_x", "pil4r_y"), ("pil5r_x", "pil5r_y")]}
PI = [("pi_x %s pi_hole_dx / 2" % sg, y) for sg in "-+" for y in ("pi_y + pi_W / 2 - pi_hole_edge", "pi_y + pi_W / 2 - pi_hole_edge - pi_hole_dy")]
NANO = [("nano_x %s nano_hole_dx / 2" % a, "nano_y %s nano_hole_dy / 2" % c) for a in "-+" for c in "-+"]
IMU = [("imu_x - imu_hole_dx / 2", "imu_y"), ("imu_x + imu_hole_dx / 2", "imu_y")]
D36 = [("dcdc50_a_x - d36_hole_d / 2", "dcdc50_a_y - d36_hole_d / 2"), ("dcdc50_a_x - d36_hole_d / 2", "dcdc50_a_y + d36_hole_d / 2"),
       ("dcdc50_a_x + d36_hole_d / 2", "dcdc50_a_y - d36_hole_d / 2")]
RELAY = [("relay_x - (relay_L / 2 - relay_hole_inset)", "relay_y - (relay_W / 2 - relay_hole_inset)"),
         ("relay_x + (relay_L / 2 - relay_hole_inset)", "relay_y + (relay_W / 2 - relay_hole_inset)")]
STANDOFFS = {"L": [(NANO, "m25_insert_dia"), (IMU, "m2_insert_dia")], "R": [(PI, "m25_insert_dia"), (D36, "m2_insert_dia"), (RELAY, "insert_dia")]}
CRADLES = {"L": [("sensor_node_x", "sensor_node_y", "sensor_node_L", "sensor_node_W"), ("sensor_can_x", "sensor_can_y", "sensor_can_L", "sensor_can_W"),
                 ("drv_l_x", "drv_l_y", "drv_L", "drv_W"), ("lidar_adapter_x", "lidar_adapter_y", "lidar_adapter_L", "lidar_adapter_W")],
           "R": [("drive_node_x", "drive_node_y", "drive_node_L", "drive_node_W"), ("drive_can_x", "drive_can_y", "drive_can_L", "drive_can_W"),
                 ("drv_r_x", "drv_r_y", "drv_L", "drv_W"), ("power_node_x", "power_node_y", "power_node_L", "power_node_W"),
                 ("power_can_x", "power_can_y", "power_can_L", "power_can_W")]}
CAM_SCREWS = [(x, y) for x in ("cam_scr1_x", "cam_scr2_x") for y in ("cam_scr_y", mir("cam_scr_y"))]
LAP = [("deck_lap_x0", "deck_seam_y")]
PASSES = {"L": [("-60", "140"), ("-20", "70")], "R": [("-60", "-140"), ("-20", "-70"), ("-140", "-42")]}

def inside(pt, side):
    y = ev(E(pt[1])); s_ = ev(E("deck_seam_y")); lw = ev(E("deck_lap_w")) / 2
    return y >= s_ - lw if side == "L" else y <= s_ + lw

def build_deck(side):
    name = "UpperDeck_Left" if side == "L" else "UpperDeck_Right"
    remove_body(name)
    b = body(name, grp_u, "Printed PETG upper deck, %s piece of the lengthwise split at deck_seam_y; sits on printed pillars of the base plates "
             "(stage 2c: the pillars are on the base plates; low-head M3 from the deck top), board standoffs with inserts, cradles for hole-less boards" % ("left" if side == "L" else "right"))
    bot = datum(b, "DeckBottom", "XY_Plane", E("deck_bottom"))
    top = datum(b, "DeckTop", "XY_Plane", E("upper_deck_top"))
    ptop = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
    stop_ = datum(b, "StandoffTop", "XY_Plane", E("board_z"))
    s = sketch(b, "OutlineSketch", bot)
    if side == "L":
        d_outline(s, "deck_r", "deck_front_x", "deck_seam_y - deck_lap_w / 2", "L")
    else:
        d_outline(s, "deck_r", "deck_front_x", "deck_seam_y + deck_lap_w / 2 - fit_clear", "R")
    pad(b, "DeckBlank", s, E("deck"))
    big = ("-(deck_r + 5)", "deck_front_x + 5")
    if side == "L":
        s = sketch(b, "LapStepSketch", top); rect_r(s, big[0], big[1], "deck_seam_y - deck_lap_w / 2 - 1", "deck_seam_y + deck_lap_w / 2")
        pocket(b, "LapStep", s, E("deck / 2"))
    else:
        s = sketch(b, "LapStepSketch", bot); rect_r(s, big[0], big[1], "deck_seam_y - deck_lap_w / 2 - fit_clear", "deck_seam_y + deck_lap_w / 2 + 1")
        pocket(b, "LapStep", s, E("deck / 2"), reversed=True)
    # openings
    s = sketch(b, "DuctBinSlotSketch", top); rect_r(s, big[0], "deck_slot_x1", "-deck_slot_hw", "deck_slot_hw")
    pocket(b, "DuctBinSlot", s, through=True)
    if side == "L":
        s = sketch(b, "SeamTrimSketch", top); rect_r(s, big[0], "deck_slot_x1", "-(deck_r + 5)", "0")
        pocket(b, "SeamTrim", s, through=True)
    sg = "" if side == "L" else "-"
    ya, yb = "deck_slot_hw - 1", "fan_L / 2 + fit_clear + duct_wall + clamp_clear"
    s = sketch(b, "ClampTabClearanceSketch", top)
    rect_r(s, "clamp_tab_x - clamp_tab_w / 2 - clamp_clear", "clamp_tab_x + clamp_tab_w / 2 + clamp_clear", *( (ya, yb) if side == "L" else (mir(yb), mir(ya)) ))
    pocket(b, "ClampTabClearance", s, through=True)
    w0, w1 = "wheel_inner_y - wheel_well_clear", "deck_r + 5"
    s = sketch(b, "WheelNotchSketch", top)
    rect_r(s, "-(wheel_dia / 2 + wheel_well_clear)", big[1], *((w0, w1) if side == "L" else (mir(w1), mir(w0))))
    pocket(b, "WheelNotch", s, through=True)
    if side == "L":
        s = sketch(b, "EStopHoleSketch", top); circles(s, [("estop_x", "estop_y")], "estop_hole_dia")
        pocket(b, "EStopHole", s, through=True)
        s = sketch(b, "CameraNotchSketch", top); rect_r(s, "cam_notch_x0", big[1], "-cam_notch_hw", "cam_notch_hw")
        pocket(b, "CameraNotch", s, through=True)
    s = sketch(b, "CablePassSketch", top)
    for x, y in PASSES[side]: rect_c(s, x, y, "cable_pass_w", "cable_pass_l")
    pocket(b, "CablePasses", s, through=True)
    # board standoffs + inserts
    s = sketch(b, "StandoffSketch", top)
    circles(s, [p for pts, d in STANDOFFS[side] for p in pts], "standoff_dia")
    pad(b, "BoardStandoffs", s, E("board_standoff"))
    for i, (pts, d) in enumerate(STANDOFFS[side]):
        s = sketch(b, "StandoffInsertSketch%d" % i, stop_); circles(s, pts, d)
        pocket(b, "StandoffInserts%d" % i, s, E("board_standoff + deck - 1"))
    # cradles for boards without mounting holes: ledge frame (board rests at board_z) + lip frame
    s = sketch(b, "CradleLedgeSketch", top)
    for cx, cy, L, W in CRADLES[side]: ring_c(s, cx, cy, L, W, "fit_clear + cradle_wall", "cradle_ledge")
    pad(b, "CradleLedges", s, E("board_standoff"))
    s = sketch(b, "CradleLipSketch", stop_)
    for cx, cy, L, W in CRADLES[side]: ring_c(s, cx, cy, L, W, "fit_clear + cradle_wall", "-fit_clear")
    pad(b, "CradleLips", s, E("cradle_lip"))
    # insert bosses on the deck top: lidar-mount leg (each piece) and the lap screws (right piece's top ledge)
    leg = [("lidar_leg_x", "lidar_leg_y" if side == "L" else mir("lidar_leg_y"))]
    s = sketch(b, "LegBossSketch", top); circles(s, leg, "boss_dia")
    pad(b, "LidarLegBosses", s, E("deck_boss_h"))
    btop = datum(b, "BossTop", "XY_Plane", E("upper_deck_top + deck_boss_h"))
    s = sketch(b, "LegInsertSketch", btop); circles(s, leg, "insert_dia")
    pocket(b, "LidarLegInserts", s, E("insert_len"))
    if side == "R":
        s = sketch(b, "LapBossSketch", top); circles(s, LAP, "boss_dia")
        pad(b, "LapBosses", s, E("insert_len + 1 - deck / 2"))
        ltop = datum(b, "LapBossTop", "XY_Plane", E("upper_deck_top + insert_len + 1 - deck / 2"))
        s = sketch(b, "LapInsertSketch", ltop); circles(s, LAP, "insert_dia")
        pocket(b, "LapInserts", s, E("insert_len"))
    # screw clearance holes: camera bracket feet (inserts in the bracket), lap screws (left piece: from below)
    holes = [p for p in CAM_SCREWS if inside(p, side)] + (LAP if side == "L" else [])
    # stage 2c shell: front-cover posts and deck lugs (inserts in the shell, screws from below the deck)
    POSTS = [("post1_x", "post1_y"), ("post2_x", "post2_y"), ("post1_x", mir("post1_y")), ("post2_x", mir("post2_y"))]
    holes += [p for p in POSTS if inside(p, side)]
    holes += [lugpt(a) for a in (("lugd_1", "lugd_2") if side == "L" else ("lugd_3", "lugd_4"))]
    s = sketch(b, "ScrewHoleSketch", top); circles(s, holes, "m3_clear")
    pocket(b, "ScrewHoles", s, through=True)
    # the pillars are on the base plates (inserts in their tops): low-head M3 from the deck top, counterbored flush
    s = sketch(b, "PillarScrewHoleSketch", top); circles(s, PILLARS[side], "m3_clear")
    pocket(b, "PillarScrewHoles", s, through=True)
    s = sketch(b, "PillarScrewHeadSketch", top); circles(s, PILLARS[side], "gb_head_dia")
    pocket(b, "PillarScrewCounterbores", s, E("gb_head_depth"))
    doc.recompute()
    return b

for sd in ("L", "R"):
    b = build_deck(sd)
    printed_physics(b)
    print(fix_check(b))
