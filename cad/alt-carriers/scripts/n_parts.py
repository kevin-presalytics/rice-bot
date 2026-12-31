# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Single-level alt, step n: lidar cup (with the camera mount on its front wall), bin hatch, e-stop panel, seam straps.
# Load sl_lib.py first; run with PART = 'cup' | 'hatch' | 'estop' | 'straps'.
refresh_aliases()

def cup():
    b = new_body("LidarCup", "Printed_Upper", "Printed PETG lidar cup: C1 base on its floor (4 x M2.5 x 5 from below, counterbored), walls up to the "
                 "top plate, 4 ears with M3 inserts (top-plate screws). Camera mount on the front wall: tilted back plate + 4 M2 bosses "
                 "(IMX219 hole pattern 21 x 12.5 APPROX)")
    feat_pad(b, "Floor", "lidar_cup_bot", "lidar_cup_floor_t", lambda s: rect_c(s, E("lidar_x"), "0", E("2 * lidar_cup_r"), E("2 * lidar_cup_r")))
    feat_pad(b, "Walls", "lidar_cup_bot + lidar_cup_floor_t", "top_plate_bot - lidar_cup_bot - lidar_cup_floor_t",
             lambda s: ring_c(s, E("lidar_x"), "0", E("2 * lidar_cup_r"), E("2 * lidar_cup_r"), "0", E("wall")))
    EARS = [("cup_ear_x0", "cup_ear_y"), ("cup_ear_x0", "-cup_ear_y"), ("cup_ear_x1", "cup_ear_y"), ("cup_ear_x1", "-cup_ear_y")]
    feat_pad(b, "EarWebs", "top_plate_bot", "insert_len + insert_floor", rects(
        *[(x + " - boss_dia / 2", x + " + boss_dia / 2", "lidar_cup_r - 1", "cup_ear_y") for x in ("cup_ear_x0", "cup_ear_x1")],
        *[(x + " - boss_dia / 2", x + " + boss_dia / 2", "-cup_ear_y", "-(lidar_cup_r - 1)") for x in ("cup_ear_x0", "cup_ear_x1")]), reversed=True)
    feat_pad(b, "Ears", "top_plate_bot", "insert_len + insert_floor", circles_at(EARS, "boss_dia"), reversed=True)
    feat_pocket(b, "EarInserts", "top_plate_bot", "insert_len", circles_at(EARS, "insert_dia"))
    LH = [("lidar_x %s lidar_hole_sq / 2" % a, "%slidar_hole_sq / 2" % c) for a in "+-" for c in ("", "-")]
    feat_pocket(b, "LidarScrewHoles", "lidar_cup_bot", None, circles_at(LH, "lidar_screw_clear"), reversed=True, through=True)
    feat_pocket(b, "LidarScrewCounterbores", "lidar_cup_bot", "m25_cbore_depth", circles_at(LH, "m25_cbore_d"), reversed=True)
    feat_pocket(b, "CableNotch", "lidar_cup_bot + lidar_cup_floor_t + cup_cable_h", "cup_cable_h",
                rects(("lidar_x - cup_cable_w / 2", "lidar_x + cup_cable_w / 2", "-lidar_cup_r - 1", "-(lidar_cup_r - wall - 1)")))
    # camera mount (as the master CameraBracket back plate, here grown out of the cup's front wall)
    yz = origin_plane(b, "YZ_Plane")
    cp = b.newObject("PartDesign::Plane", "CameraPlane")
    cp.AttachmentSupport = [(yz, "")]; cp.MapMode = "FlatFace"
    cp.AttachmentOffset = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), 10))
    cp.setExpression(".AttachmentOffset.Base.x", E("cam_y")); cp.setExpression(".AttachmentOffset.Base.y", E("cam_z"))
    cp.setExpression(".AttachmentOffset.Base.z", E("cam_x")); cp.setExpression(".AttachmentOffset.Rotation.Angle", E("camera_tilt"))
    cp.Visibility = False
    bf = datum_on(b, "CamBackPlane", cp, E("-(cam_board_t / 2 + cam_standoff)"))
    s = sketch(b, "CamBackPlateSketch", bf); rect_r(s, "-cam_plate_hw", "cam_plate_hw", "cam_plate_z0", "cam_plate_z1")
    pad(b, "CamBackPlate", s, E("cam_plate_t + 1.5"), reversed=True)
    HOLES = [("%scam_hole_w / 2" % a, "%scam_hole_h / 2" % c) for a in ("", "-") for c in ("", "-")]
    s = sketch(b, "CamStandoffSketch", bf); circles(s, HOLES, "cam_boss_dia")
    pad(b, "CamStandoffs", s, E("cam_standoff"))
    s = sketch(b, "CamScrewSketch", bf); circles(s, HOLES, "m2_tap_dia")
    pocket(b, "CamScrewHoles", s, through=True, symmetric=True)
    feat_pocket(b, "CavityClear", "top_plate_bot", "top_plate_bot - lidar_cup_bot - lidar_cup_floor_t",
                lambda s: rect_c(s, E("lidar_x"), "0", E("2 * (lidar_cup_r - wall)"), E("2 * (lidar_cup_r - wall)")))
    return finish(b)

def hatch():
    b = new_body("BinHatch", "Printed_Upper", "Printed PETG bin hatch: sits flush in the top-plate rebate; seal rim down onto the bin rim (1.5 foam gasket). "
                 "Lift it out by the finger recess, then lift the bin out upward")
    z0 = "top_plate_top - hatch_t"; m = "hatch_lip - fit_clear"
    feat_pad(b, "HatchMain", z0, "hatch_t", rects(("bin_x1_sl - (%s)" % m, "bin_x0_sl + (%s)" % m, "bin_y0_sl - (%s)" % m, "bin_y1_sl + (%s)" % m)))
    feat_pad(b, "HatchLobe", z0, "hatch_t", rects(("bin_lobe_x1 - (%s)" % m, "bin_lobe_x0 + (%s)" % m, "bin_y1_sl", "bin_lobe_y1 + (%s)" % m)))
    rim = "top_plate_top - hatch_t - bin_top_sl - gasket_t"
    feat_pad(b, "RimMain", z0, rim, rects(("bin_x1_sl", "bin_x0_sl", "bin_y0_sl", "bin_y1_sl")), reversed=True)
    feat_pad(b, "RimLobe", z0, rim, rects(("bin_lobe_x1", "bin_lobe_x0", "bin_y1_sl - bin_wall", "bin_lobe_y1")), reversed=True)
    feat_pocket(b, "RimHollowMain", "bin_top_sl + gasket_t", rim, rects(("bin_x1_sl + bin_wall", "bin_x0_sl - bin_wall", "bin_y0_sl + bin_wall", "bin_y1_sl - bin_wall")), reversed=True)
    feat_pocket(b, "RimHollowLobe", "bin_top_sl + gasket_t", rim,
                rects(("bin_lobe_x1 + bin_wall", "bin_lobe_x0 - bin_wall", "bin_y1_sl - bin_wall - 1", "bin_lobe_y1 - bin_wall")), reversed=True)
    feat_pocket(b, "FingerRecess", "top_plate_top", "hatch_t / 2", circles_at([("bin_x1_sl + 14", "bin_y0_sl + 20")], "finger_d"))
    return finish(b)

def estop():
    b = new_body("EStopPanel", "Printed_Power", "Printed PETG e-stop panel: 22 mm e-stop through the 22.3 hole, head recessed in the left-wall window; "
                 "two feet with M3 thread-forming pilots (PT screws from below the base plate)")
    pl = datum(b, "PanelFront", "XZ_Plane", E("-estop_panel_y"))
    s = sketch(b, "PanelSketch", pl)
    rect_r(s, "estop_x - estop_head_L / 2 - 2", "estop_x + estop_head_L / 2 + 2", "plate_top_z", "top_plate_bot - 0.5")
    pad(b, "Panel", s, E("estop_panel_t"))
    s = sketch(b, "HoleSketch", pl); circle(s, E("estop_x"), E("estop_axis_z"), E("estop_hole"))
    pocket(b, "MountHole", s, through=True, symmetric=True)
    FEET = [("estop_x - estop_foot_dx", "estop_panel_y - estop_panel_t - 4"), ("estop_x + estop_foot_dx", "estop_panel_y - estop_panel_t - 4")]
    feat_pad(b, "Feet", "plate_top_z", "insert_len + insert_floor", rects(
        *[(x + " - boss_dia / 2", x + " + boss_dia / 2", "estop_panel_y - estop_panel_t - 8", "estop_panel_y - estop_panel_t + 0.5") for x, _ in FEET]))
    feat_pocket(b, "FootPilots", "plate_top_z", "st_m3_hole", circles_at(FEET, "st_m3_pilot"), reversed=True)   # PT screws M3 x 10 from below (fastening rule)
    return finish(b)

def strap(name, along_x, cx, cy, pts):
    b = new_body(name, "Printed_Chassis", "Printed PETG seam strap under the base plate: 2 M3 inserts from the top, flush countersunk M3 x 8 "
                 "from the top of the base plate (floor clearance 14.05 under it)")
    if along_x:
        r = ("%s - strap_half_l" % cx, "%s + strap_half_l" % cx, "%s - strap_w / 2" % cy, "%s + strap_w / 2" % cy)
    else:
        r = ("%s - strap_w / 2" % cx, "%s + strap_w / 2" % cx, "%s - strap_half_l" % cy, "%s + strap_half_l" % cy)
    feat_pad(b, "Strap", "base_z", "strap_t_sl", rects(r), reversed=True)
    feat_pocket(b, "Inserts", "base_z", "insert_len", circles_at(pts, "insert_dia"))
    return finish(b)

def straps():
    out = []
    for i, x in enumerate(("strap_y1_x", "strap_y2_x", "strap_y3_x")):
        out.append(strap("SeamStrap_Y%d" % (i + 1), False, x, "0", [(x, "strap_scr_dx"), (x, "-strap_scr_dx")]))
    for i, y in enumerate(("strap_l1_y", "strap_l2_y")):
        out.append(strap("SeamStrap_L%d" % (i + 1), True, "seam_x_sl", y, [("seam_x_sl - strap_scr_dx", y), ("seam_x_sl + strap_scr_dx", y)]))
    for i, y in enumerate(("strap_r1_y", "strap_r2_y")):
        out.append(strap("SeamStrap_R%d" % (i + 1), True, "seam_x_base_r", y, [("seam_x_base_r - strap_scr_dx", y), ("seam_x_base_r + strap_scr_dx", y)]))
    return out

if doc.getObject("Printed_Power") is None:
    g = doc.addObject("App::DocumentObjectGroup", "Printed_Power"); doc.Printed.addObject(g)
print({"cup": cup, "hatch": hatch, "estop": estop, "straps": straps}[PART]())
doc.save()
