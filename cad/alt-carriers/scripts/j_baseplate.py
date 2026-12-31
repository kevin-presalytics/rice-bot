# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Single-level alt, step j: base plate in four pieces (each fits the 220 x 220 bed), outer wall integrated.
# Load sl_lib.py first (same session). Then run once per piece:
#   python3 tools/fc.py -c "PIECE='RL'; exec(open('/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/j_baseplate.py').read())"
# Pieces: FL / FR = front (x seam..plate_front_x), RL / RR = rear (x -turn_radius..seam); L = +Y, R = -Y.
# Every sketch is fully constrained; positions are Params expressions. Features land on a piece only if they lie on it.
refresh_aliases()
G = "Printed_Chassis"
SIDE = {"L": 1, "R": -1}
SEAM = {"L": "seam_x_sl", "R": "seam_x_base_r"}

def on_piece(x, y, r, front, sgn, seam):
    """True if a circle (x, y, r) lies fully on this piece."""
    s = ev(E(seam)); X, Y = ev(E(str(x))), ev(E(str(y)))
    if sgn * Y < r: return False
    return (X - r >= s) if front else (X + r <= s)

def pts_on(pts, r, front, sgn, seam):
    return [(x, y) for x, y in pts if on_piece(x, y, r, front, sgn, seam)]

def neg(e):
    return "-(%s)" % e

# ---------------------------------------------------------------- point features (x, y expressions)
PILLARS = [("lug_rc * cos(pillar_%d)" % i, "lug_rc * sin(pillar_%d)" % i) for i in range(1, 9)]
POSTS = [("post_f_x", "post_f_y"), ("post_f_x", "-post_f_y"), ("post_rc_x", "post_rc_y"), ("post_rc_x", "-post_rc_y"),
         ("post_pi_x", "post_pi_y"), ("post_rr_x", "post_rr_y")]
M3_CLEAR = [  # screws from below into inserts in parts standing on the plate
    ("-27", "90"), ("-44", "97"), ("-27", "-90"), ("-44", "-97"),                      # ArmBracket_L/R (carried over)
    ("28.1", "84.7"), ("28.1", "95.3"), ("28.1", "-84.7"), ("28.1", "-95.3"),          # BumperGuide_L/R
    ("30.6", "54.6"), ("30.6", "67.4"), ("30.6", "-54.6"), ("30.6", "-67.4"),          # SwitchMount_L/R
    ("26.4", "155.5"), ("37.6", "155.5"), ("26.4", "-155.5"), ("37.6", "-155.5"),      # ToFMount_L/R (screws from the top)
    ("34", "22"), ("34", "-22"),                                                        # NozzleDuct
    ("-49.3", "duct_c_w / 2 + 3"), ("-49.3", "-(duct_c_w / 2 + 3)"),                    # RiserDuct
    ("fan_x + 41", "fan_y + 6"), ("fan_x - 34.6", "fan_y + 20"), ("fan_x + 33", "fan_y - 22"),  # FanBox
    ("estop_x - estop_foot_dx", "estop_panel_y - estop_panel_t - 4"), ("estop_x + estop_foot_dx", "estop_panel_y - estop_panel_t - 4"),      # EStopPanel feet
]
CSK = [(x, "strap_scr_dx") for x in ("strap_y1_x", "strap_y2_x", "strap_y3_x")] + \
      [(x, "-strap_scr_dx") for x in ("strap_y1_x", "strap_y2_x", "strap_y3_x")] + \
      [("seam_x_sl %s strap_scr_dx" % s, y) for s in "+-" for y in ("strap_l1_y", "strap_l2_y")] + \
      [("seam_x_base_r %s strap_scr_dx" % s, y) for s in "+-" for y in ("strap_r1_y", "strap_r2_y")]
CASTER = [("caster_x", "caster_hole_pitch / 2"), ("caster_x", "-caster_hole_pitch / 2")]
NANO = [("nano_org_x", "nano_org_y"), ("nano_org_x + nano_hole_dy", "nano_org_y"),
        ("nano_org_x", "nano_org_y - nano_hole_dx"), ("nano_org_x + nano_hole_dy", "nano_org_y - nano_hole_dx")]
# base cradles: key -> (long axis 'x' or 'y'); box envelope = key_x/_y centre, _L (X) x _W (Y), bottom key_z
CRADLES = {"drive_can": "x", "power_can": "x", "relay": "x", "fuse": "y", "charger": "y"}

def cradle_on(k, front, sgn, seam):
    cx, cy = ev(E(k + "_x")), ev(E(k + "_y")); L, W = ev(E(k + "_L")), ev(E(k + "_W"))
    m = 0.3 + 1.6 + 0.5
    xs, ys = (cx - L / 2 - m, cx + L / 2 + m), (cy - W / 2 - m, cy + W / 2 + m)
    s = ev(E(seam))
    if sgn * ys[0] < 0 and sgn * ys[1] < 0: return False
    if min(sgn * ys[0], sgn * ys[1]) < 0: raise RuntimeError("cradle %s crosses the y seam" % k)
    if front and xs[0] >= s: return True
    if not front and xs[1] <= s: return True
    if xs[0] < s < xs[1]: raise RuntimeError("cradle %s crosses the x seam" % k)
    return False

def build(piece):
    front = piece[0] == "F"; side = piece[1]; sgn = SIDE[side]; seam = SEAM[side]
    name = "BasePlate_" + piece
    b = new_body(name, G, "Printed PETG base plate, %s %s piece, with the outer wall, wall pillars and top-plate posts "
                 "(inserts at the top), mounts and wells. Split for the 220 x 220 bed; joined by SeamStrap bodies underneath." %
                 ("front" if front else "rear", "left" if sgn > 0 else "right"))
    ys = (lambda a, bb: (a, bb)) if sgn > 0 else (lambda a, bb: (neg(bb), neg(a)))  # Y range on this side
    # plate outline
    if front:
        feat_pad(b, "PlateRear", "base_z", "deck", lambda s: arc_region2(s, "turn_radius", seam, "shell_side_x", "0", sgn))
        feat_pad(b, "PlateFront", "base_z", "deck", lambda s: arc_region2(s, "plate_r", "shell_side_x", "plate_front_x", "0", sgn))
        endA, endB = ("x", seam), ("x", "shell_side_x")
    else:
        feat_pad(b, "Plate", "base_z", "deck", lambda s: arc_region2(s, "turn_radius", None, seam, "0", sgn))
        endA, endB = ("y", "0"), ("x", seam)
    feat_pad(b, "OuterWall", "base_z", "top_plate_bot - base_z", lambda s: ring_sector(s, "shell_in_r", "turn_radius", endA, endB, sgn))
    # pillars and posts (full height, M3 insert at the top for the top-plate screws)
    pil = pts_on(PILLARS, ev(E("pillar_d / 2")), front, sgn, seam); pst = pts_on(POSTS, ev(E("post_d / 2")), front, sgn, seam)
    if pil: feat_pad(b, "WallPillars", "plate_top_z", "top_plate_bot - plate_top_z", circles_at(pil, "pillar_d"))
    if pst: feat_pad(b, "Posts", "plate_top_z", "top_plate_bot - plate_top_z", circles_at(pst, "post_d"))
    if pil + pst: feat_pocket(b, "TopPlateInserts", "top_plate_bot", "insert_len", circles_at(pil + pst, "insert_dia"))
    # integral mounts
    if front and sgn < 0:
        feat_pad(b, "NanoStandoffs", "plate_top_z", "nano_standoff", circles_at(NANO, "m25_standoff_dia"))
        feat_pocket(b, "NanoInserts", "plate_top_z + nano_standoff", "nano_standoff + deck - insert_floor", circles_at(NANO, "m25_insert_dia"))
        # CANable on its long edge: channel walls along X (ends open for the terminal and the USB-C plug) + snap clips
        cy0, cy1 = "canable_y - canable_H / 2 - fit_clear", "canable_y + canable_H / 2 + fit_clear"
        cx0, cx1 = "canable_x - canable_W / 2 + 4", "canable_x + canable_W / 2 - 4"
        feat_pad(b, "CANableChannel", "plate_top_z", "chan_h", rects((cx0, cx1, cy0 + " - cradle_wall", cy0), (cx0, cx1, cy1, cy1 + " + cradle_wall")))
        arms = [("canable_x %s clip_dx - clip_w / 2" % s, "canable_x %s clip_dx + clip_w / 2" % s) for s in "+-"]
        feat_pad(b, "CANableClipArms", "plate_top_z", "canable_L + fit_clear + clip_t",
                 rects(*[(a, c, cy0 + " - cradle_wall", cy0) for a, c in arms] + [(a, c, cy1, cy1 + " + cradle_wall") for a, c in arms]))
        feat_pad(b, "CANableClipLips", "canable_z + canable_L + fit_clear", "clip_t",
                 rects(*[(a, c, cy0, cy0 + " + clip_over") for a, c in arms] + [(a, c, cy1 + " - clip_over", cy1) for a, c in arms]))
        # lidar USB adapter on its 40 x 10 edge: slot walls along Y + 1 mm floor pad + clips
        lx0, lx1 = "lidar_adapter_x - lidar_adapter_L / 2 - fit_clear", "lidar_adapter_x + lidar_adapter_L / 2 + fit_clear"
        ly0, ly1 = "lidar_adapter_y - lidar_adapter_W / 2 + 4", "lidar_adapter_y + lidar_adapter_W / 2 - 4"
        feat_pad(b, "AdapterFloor", "plate_top_z", "lidar_adapter_z - plate_top_z", rects((lx0, lx1, ly0, ly1)))
        feat_pad(b, "AdapterSlot", "plate_top_z", "chan_h", rects((lx0 + " - cradle_wall", lx0, ly0, ly1), (lx1, lx1 + " + cradle_wall", ly0, ly1)))
        # drive + power node ESP32 boards: one double cradle with a 1.2 divider (boards 1.8 apart; same X and size)
        H = "drive_node_z - plate_top_z + cradle_h"
        feat_pad(b, "NodeCradle", "plate_top_z", H, rects(("drive_node_x - drive_node_L / 2 - fit_clear - cradle_wall",
                 "drive_node_x + drive_node_L / 2 + fit_clear + cradle_wall", "power_node_y - power_node_W / 2 - fit_clear - cradle_wall",
                 "drive_node_y + drive_node_W / 2 + fit_clear + cradle_wall")))
        feat_pocket(b, "NodeCradleBays", "plate_top_z + " + H, H, rects(*[("%s_x - %s_L / 2 - fit_clear" % (k, k), "%s_x + %s_L / 2 + fit_clear" % (k, k),
                    "%s_y - %s_W / 2 - fit_clear" % (k, k), "%s_y + %s_W / 2 + fit_clear" % (k, k)) for k in ("drive_node", "power_node")]))
        feat_pad(b, "NodeCradleLedges", "plate_top_z", "drive_node_z - plate_top_z", rects(*[r for k in ("drive_node", "power_node") for r in (
            ("%s_x - %s_L / 2 - fit_clear" % (k, k), "%s_x - %s_L / 2 + ledge_w" % (k, k), "%s_y - %s_W / 2" % (k, k), "%s_y + %s_W / 2" % (k, k)),
            ("%s_x + %s_L / 2 - ledge_w" % (k, k), "%s_x + %s_L / 2 + fit_clear" % (k, k), "%s_y - %s_W / 2" % (k, k), "%s_y + %s_W / 2" % (k, k)))]))
        # battery retention ribs: rear (right half) and right side
        feat_pad(b, "BatteryRibs", "plate_top_z", "batt_rib_h", rects(
            ("battery_x - battery_L / 2 - fit_clear - batt_rib_t", "battery_x - battery_L / 2 - fit_clear", "battery_y - battery_W / 2 + 5", "0"),
            ("battery_x - battery_L / 2 + 5", "battery_x + battery_L / 2 - 5", "battery_y - battery_W / 2 - fit_clear - batt_rib_t", "battery_y - battery_W / 2 - fit_clear")))
    if not front and sgn > 0:
        feat_pad(b, "BatteryRib", "plate_top_z", "batt_rib_h", rects(
            ("battery_x - battery_L / 2 - fit_clear - batt_rib_t", "battery_x - battery_L / 2 - fit_clear", "0", "battery_y + battery_W / 2 - 5")))
    for k, ax in CRADLES.items():
        if not cradle_on(k, front, sgn, seam): continue
        nm = "".join(w.capitalize() for w in k.split("_"))
        z0 = ev(E(k + "_z")) - ev(E("plate_top_z"))
        feat_pad(b, nm + "Cradle", "plate_top_z", "%s_z - plate_top_z + cradle_h" % k,
                 lambda s, k=k: ring_c(s, E(k + "_x"), E(k + "_y"), E(k + "_L"), E(k + "_W"), "fit_clear + cradle_wall", "-fit_clear"))
        if z0 > 0.05:  # ledges under the two ends of the long axis
            if ax == "x":
                led = [("%s_x - %s_L / 2 - fit_clear" % (k, k), "%s_x - %s_L / 2 + ledge_w" % (k, k)),
                       ("%s_x + %s_L / 2 - ledge_w" % (k, k), "%s_x + %s_L / 2 + fit_clear" % (k, k))]
                rr = [(a, c, "%s_y - %s_W / 2" % (k, k), "%s_y + %s_W / 2" % (k, k)) for a, c in led]
            else:
                led = [("%s_y - %s_W / 2 - fit_clear" % (k, k), "%s_y - %s_W / 2 + ledge_w" % (k, k)),
                       ("%s_y + %s_W / 2 - ledge_w" % (k, k), "%s_y + %s_W / 2 + fit_clear" % (k, k))]
                rr = [("%s_x - %s_L / 2" % (k, k), "%s_x + %s_L / 2" % (k, k), a, c) for a, c in led]
            feat_pad(b, nm + "Ledges", "plate_top_z", "%s_z - plate_top_z" % k, rects(*rr))
    # caster: M2 insert bosses (inserts from below)
    cst = pts_on(CASTER, 3, front, sgn, seam)
    if cst:
        feat_pad(b, "CasterBosses", "plate_top_z", "insert_floor", circles_at(cst, "m2_standoff_dia"))
        feat_pocket(b, "CasterInserts", "base_z", "m2_insert_len", circles_at(cst, "caster_insert_dia"), reversed=True)
    # wells, nozzle opening, Qi pocket
    if front:
        feat_pocket(b, "MotorWell", "plate_top_z", None, rects(("-well_motor_hx", "well_motor_hx") + ys("well_motor_y0", "well_motor_y1")), through=True)
        feat_pocket(b, "WheelWell", "plate_top_z", None, rects(("-well_wheel_hx", "well_wheel_hx") + ys("well_wheel_y0", "well_wheel_y1")), through=True)
        feat_pocket(b, "NozzleOpening", "plate_top_z", None, rects(("nozzle_x - 12 - fit_clear", "nozzle_x + 10.4 + fit_clear") +
                    ys("-1", "nozzle_width / 2 + wall + fit_clear")), through=True)
    if not front and sgn > 0:
        feat_pocket(b, "QiCoilPocket", "plate_top_z", "deck - qi_skin", circles_at([("qi_coil_x", "qi_coil_y")], "qi_coil_L + 2 * fit_clear"))
    # screw holes
    m3 = pts_on(M3_CLEAR, 2, front, sgn, seam)
    if m3: feat_pocket(b, "ScrewHoles", "plate_top_z", None, circles_at(m3, "m3_clear"), through=True)
    ck = pts_on(CSK, 3.2, front, sgn, seam)
    if ck:
        feat_pocket(b, "StrapHoles", "plate_top_z", None, circles_at(ck, "m3_clear"), through=True)
        f = feat_pocket(b, "StrapCountersinks", "plate_top_z", "(csk_d - m3_clear) / 2", circles_at(ck, "csk_d"))
        f.TaperAngle = -45
    # wall openings
    if front and sgn > 0:
        feat_pocket(b, "EStopWindow", "top_plate_bot", "top_plate_bot - plate_top_z",
                    rects(("estop_x - estop_head_L / 2 - 1", "estop_x + estop_head_L / 2 + 1", "estop_face_y - estop_head_H", "turn_radius + 2")))
    if not front and sgn > 0:
        pl = datum(b, "ExhaustHole_Plane", "YZ_Plane", E("fan_x"))
        sk = sketch(b, "ExhaustHole_Sketch", pl)
        rect_r(sk, "fan_outlet_y - fan_outlet_W / 2 - fit_clear", "fan_outlet_y + fan_outlet_W / 2 + fit_clear",
               "fan_outlet_z - fit_clear", "fan_outlet_z + fan_outlet_H + fit_clear")
        pocket(b, "ExhaustHole", sk, E("turn_radius"))
    if not front and sgn < 0:
        pl = datum(b, "PortHoles_Plane", "YZ_Plane", E("-(shell_in_r - 25)"))
        sk = sketch(b, "PortHoles_Sketch", pl)
        rect_r(sk, "pwr_sw_y - pwr_sw_w / 2", "pwr_sw_y + pwr_sw_w / 2", "pwr_sw_z - pwr_sw_h / 2", "pwr_sw_z + pwr_sw_h / 2")
        circle(sk, E("chg_y"), E("pwr_sw_z"), E("chg_dia"))
        pocket(b, "PortHoles", sk, E("30"))
    return finish(b)

print(build(PIECE))
doc.save()
