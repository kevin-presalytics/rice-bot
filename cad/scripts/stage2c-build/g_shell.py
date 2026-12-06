# Stage 2c: top shell / cover in 4 printable pieces (front-left, front-right = mirror, rear-left, rear-right).
# Front cover: top skin at front_zone_max_z over the front zone + side walls behind the bumper; it hoods the bumper.
# Rear covers: walls down to the base plate, top at shell_top_z, riser at shell_step_x, openings, e-stop well, grilles.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
grp_s = group("Printed_Shell", "Shell", doc.Printed)
FZ = "front_zone_max_z"; RIN = "turn_radius - wall"
def common_datums(b):
    return dict(bot=datum(b, "ShellBottom", "XY_Plane", E("base_z")), ptop=datum(b, "PlateTop", "XY_Plane", E("plate_top_z")),
                dtop=datum(b, "DeckTop", "XY_Plane", E("upper_deck_top")))
def lugs(b, d, plate_angles, deck_angles):
    for nm, pl, angs in (("PlateLug", d["ptop"], plate_angles), ("DeckLug", d["dtop"], deck_angles)):
        if not angs: continue
        s = sketch(b, nm + "Sketch", pl); circles(s, [lugpt(a) for a in angs], "lug_w")
        pad(b, nm + "s", s, E("lug_t"))
        s = sketch(b, nm + "InsertSketch", pl); circles(s, [lugpt(a) for a in angs], "insert_dia")
        pocket(b, nm + "Inserts", s, E("insert_len"), reversed=True)

# ---------------- front-left cover ----------------
remove_body("Shell_FrontRight"); remove_body("Shell_FrontLeft")
b = body("Shell_FrontLeft", grp_s, "Printed PETG front cover, left half (right = mirror): top skin at front_zone_max_z over the front zone, "
         "hooding the bumper; side wall from the step to behind the bumper arc; 1 base-plate lug, 2 posts screwed to the deck")
d = common_datums(b)
pin = datum(b, "SkinUnderside", "XY_Plane", E("%s - wall" % FZ))
s = sketch(b, "CoverOutlineSketch", d["bot"]); arc_region2(s, "turn_radius", "shell_step_x", "front_offset", "0", 1)
pad(b, "CoverBlank", s, E("%s - base_z" % FZ))
s = sketch(b, "HollowSketch", d["bot"]); arc_region2(s, RIN, "shell_step_x - 1", "front_offset + 1", "-1", 1)
pocket(b, "Hollow", s, E("%s - wall - base_z" % FZ), reversed=True)
s = sketch(b, "BumperOpeningSketch", d["bot"]); arc_region2(s, "turn_radius + 1", "shell_side_x", "front_offset + 1", "-1", 1)
pocket(b, "BumperOpening", s, E("%s - wall - base_z" % FZ), reversed=True)
lugs(b, d, ["lugp_1"], [])
POSTS = [("post1_x", "post1_y"), ("post2_x", "post2_y")]
s = sketch(b, "PostSketch", pin); circles(s, POSTS, "post_dia")
pad(b, "Posts", s, E("%s - wall - upper_deck_top" % FZ), reversed=True)
s = sketch(b, "PostInsertSketch", d["dtop"]); circles(s, POSTS, "insert_dia")
pocket(b, "PostInserts", s, E("insert_len"), reversed=True)
doc.recompute(); fl = b
fr = mirror_y(fl, "Shell_FrontRight", grp_s)

# ---------------- rear covers ----------------
def rear(side):
    sgn = 1 if side == "L" else -1
    name = "Shell_RearLeft" if side == "L" else "Shell_RearRight"
    remove_body(name)
    b = body(name, grp_s, "Printed PETG rear cover, %s half: walls down to the base plate, top at shell_top_z, riser at shell_step_x; "
             "openings for the lidar, bin lid%s; base-plate and deck lugs" % ("left" if side == "L" else "right",
             ", e-stop well, Nano window and intake grille, exhaust grille; alignment tongue under the right half" if side == "L" else ", power switch and charge port"))
    d = common_datums(b)
    ptopi = datum(b, "TopUnderside", "XY_Plane", E("shell_top_z - wall"))
    ptop = datum(b, "TopSurface", "XY_Plane", E("shell_top_z"))
    yb_out, yb_in = "0", ("-1" if sgn > 0 else "1")
    s = sketch(b, "CoverOutlineSketch", d["bot"]); arc_region2(s, "turn_radius", None, "shell_step_x", yb_out, sgn)
    pad(b, "CoverBlank", s, E("shell_top_z - base_z"))
    s = sketch(b, "HollowSketch", d["bot"]); arc_region2(s, RIN, None, "shell_step_x - wall", yb_in, sgn)
    pocket(b, "Hollow", s, E("shell_top_z - wall - base_z"), reversed=True)
    s = sketch(b, "StepHollowSketch", d["bot"]); arc_region2(s, RIN, "shell_step_x - wall - 1", "shell_step_x + 1", yb_in, sgn)
    pocket(b, "StepHollow", s, E("%s - wall - base_z" % FZ), reversed=True)
    if side == "L":   # e-stop tower before the openings
        pe = datum(b, "EStopPanelBottom", "XY_Plane", E("estop_panel_z - wall"))
        s = sketch(b, "EStopTowerSketch", pe); circles(s, [("estop_x", "estop_y")], "estop_well_dia + 2 * wall")
        pad(b, "EStopTower", s, E("shell_top_z - estop_panel_z + wall"))
        s = sketch(b, "EStopWellSketch", ptop); circles(s, [("estop_x", "estop_y")], "estop_well_dia")
        pocket(b, "EStopWell", s, E("shell_top_z - estop_panel_z"))
        s = sketch(b, "EStopHoleSketch", ptop); circles(s, [("estop_x", "estop_y")], "estop_hole")
        rect_r(s, "estop_x + estop_hole / 2 - 1", "estop_x + estop_hole / 2 + estop_key_d", "estop_y - estop_key_w / 2", "estop_y + estop_key_w / 2")
        pocket(b, "EStopHole", s, through=True)
    s = sketch(b, "LidarOpeningSketch", ptop); rect_r(s, "lidar_x - lidar_open_hw", "shell_step_x + 1", "-lidar_open_hw", "lidar_open_hw")
    pocket(b, "LidarOpening", s, through=True)
    s = sketch(b, "BinOpeningSketch", ptop)
    rect_r(s, "bin_x_front - bin_len - bin_open_clear", "bin_x_front + bin_open_clear", "-(bin_width / 2 + bin_open_clear)", "bin_width / 2 + bin_open_clear")
    pocket(b, "BinOpening", s, through=True)
    if side == "L":
        pw = datum(b, "RiserFace", "YZ_Plane", E("shell_step_x"))
        s = sketch(b, "NanoWindowSketch", pw)
        rect_r(s, "nano_y - nano_W / 2", "nano_y + nano_W / 2", "%s - wall" % FZ, "shell_top_z - wall")
        pocket(b, "NanoWindow", s, E("wall + 1"))
        s = sketch(b, "NanoIntakeSketch", ptop)
        for i in range(5):
            rect_c(s, "nano_x", "nano_y + (%d) * nano_slot_pitch" % (i - 2), "nano_air_size", "nano_slot_w")
        pocket(b, "NanoIntakeGrille", s, through=True)
        pg = datum(b, "GrilleRef", "YZ_Plane", E("-(turn_radius + 10)"))
        s = sketch(b, "ExhaustGrilleSketch", pg)
        for i in range(5):
            rect_r(s, "exh_slot_y0", "exh_slot_y1", "exh_slot_z0 + %d * exh_slot_pitch" % i, "exh_slot_z0 + %d * exh_slot_pitch + exh_slot_h" % i)
        pocket(b, "ExhaustGrille", s, through=True, reversed=True)
        pt = datum(b, "TongueBottom", "XY_Plane", E("shell_top_z - wall - tongue_t"))
        s = sketch(b, "SeamTongueSketch", pt)
        rect_r(s, "bin_x_front + bin_open_clear", "lidar_x - lidar_open_hw", "-tongue_w", "0.5")
        rect_r(s, "-(turn_radius - wall - 0.6)", "bin_x_front - bin_len - bin_open_clear - 0.5", "-tongue_w", "0.5")
        pad(b, "SeamTongues", s, E("tongue_t"))
        lugs(b, d, ["lugp_2", "lugp_3", "lugp_4"], ["lugd_1", "lugd_2"])
    else:
        pg = datum(b, "PortRef", "YZ_Plane", E("-(turn_radius + 10)"))
        s = sketch(b, "PowerPortSketch", pg)
        rect_c(s, "pwr_sw_y", "pwr_sw_z", "pwr_sw_w", "pwr_sw_h")
        circles(s, [("chg_y", "pwr_sw_z")], "chg_dia")
        pocket(b, "PowerSwitchChargePort", s, through=True, reversed=True)
        lugs(b, d, ["lugp_5", "lugp_6", "lugp_7"], ["lugd_3", "lugd_4"])
    doc.recompute()
    return b
rl = rear("L"); rr = rear("R")
for o in (fl, fr, rl, rr): printed_physics(o)
doc.recompute()
for o in (fl, rl, rr): print(fix_check(o))
print(fr.Name, fr.Shape.isValid(), fr.Shape.BoundBox)
