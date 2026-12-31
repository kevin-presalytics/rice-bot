# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Single-level alt, step l: top plate in four pieces (top face = max part height, everything but the lidar below it),
# hanging board mounts on its underside, lidar opening, bin hatch opening with rebate, Nano grille, wheel pockets.
# Load sl_lib.py first. Run once per piece:
#   python3 tools/fc.py -c "PIECE='FL'; exec(open('/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/l_topplate.py').read())"
refresh_aliases()
G = "Printed_Upper"
SIDE = {"L": 1, "R": -1}
SEAM = {"L": "seam_x_top_l", "R": "seam_x_top_r"}
FC = "fit_clear"

def on_piece(x, y, r, front, sgn, seam):
    s = ev(E(seam)); X, Y = ev(E(str(x))), ev(E(str(y)))
    if sgn * Y < r: return False
    return (X - r >= s) if front else (X + r <= s)

def pts_on(pts, r, front, sgn, seam):
    return [(x, y) for x, y in pts if on_piece(x, y, r, front, sgn, seam)]

SCREWS = [("lug_rc * cos(pillar_%d)" % i, "lug_rc * sin(pillar_%d)" % i) for i in range(1, 9)] + \
         [("post_f_x", "post_f_y"), ("post_f_x", "-post_f_y"), ("post_rc_x", "post_rc_y"), ("post_rc_x", "-post_rc_y"),
          ("post_pi_x", "post_pi_y"), ("post_rr_x", "post_rr_y")] + \
         [("cup_ear_x0", "cup_ear_y"), ("cup_ear_x0", "-cup_ear_y"), ("cup_ear_x1", "cup_ear_y"), ("cup_ear_x1", "-cup_ear_y")]
PI = [("pi_org_x - pi_hole_edge", "pi_org_y + pi_hole_edge"), ("pi_org_x - pi_hole_edge - pi_hole_dy", "pi_org_y + pi_hole_edge"),
      ("pi_org_x - pi_hole_edge", "pi_org_y + pi_hole_edge + pi_hole_dx"), ("pi_org_x - pi_hole_edge - pi_hole_dy", "pi_org_y + pi_hole_edge + pi_hole_dx")]
POLOLU = [("%s_x %s d36_hole_d / 2" % (k, sx), "%s_y %s d36_hole_d / 2" % (k, sy)) for k in ("dcdc50_a", "dcdc50_b")
          for sx, sy in (("-", "-"), ("-", "+"), ("+", "-"))] + \
         [("dcdc28_x - d28_hole_dx / 2", "dcdc28_y + d28_hole_dy / 2"), ("dcdc28_x + d28_hole_dx / 2", "dcdc28_y - d28_hole_dy / 2")]
# hanging cradles for boards without holes: name -> (cx, cy, L along X, W along Y, board bottom z, lips on 'x' or 'y' ends)
HANG = {"IMU": ("imu_x", "imu_y", "imu_L", "imu_W", "imu_z", "x"), "INA226": ("ina226_x", "ina226_y", "ina226_L", "ina226_W", "ina226_z", "x"),
        "SensorCAN": ("sensor_can_x", "sensor_can_y", "sensor_can_L", "sensor_can_W", "sensor_can_z", "x"),
        "VacCAN": ("vac_can_x", "vac_can_y", "vac_can_L", "vac_can_W", "vac_can_z", "x"),
        "VacNode": ("vac_node_x", "vac_node_y", "vac_node_L", "vac_node_W", "vac_node_z", "x"),
        "QiBoard": ("qi_board_x", "qi_board_y", "qi_board_L", "qi_board_W", "qi_board_z", "x"),
        "SensorNode": ("sensor_node_x", "sensor_node_y", "sensor_node_L", "sensor_node_W", "sensor_node_z", "y"),
        "FanDriver": ("fan_driver_x", "fan_driver_y", "fan_driver_L", "fan_driver_W", "fan_driver_z", "x"),
        "DRV_L": ("drv_l_x", "drv_l_y", "drv_L", "drv_W", "drv_l_z - drv_pcb_t", "x"),
        "DRV_R": ("drv_r_x", "drv_r_y", "drv_L", "drv_W", "drv_r_z - drv_pcb_t", "x")}

# boards over the motor travel keep-out (top 64.5): a locating frame that stops frame_short above the board bottom, no lips;
# the board is held against the ribs with double-sided foam tape (VHB)
NOLIP = ("VacCAN", "SensorCAN")

def hang_on(cx, cy, L, W, front, sgn, seam):
    X, Y, l, w = (ev(E(v)) for v in (cx, cy, L, W)); m = 0.3 + 1.6 + 0.5; s = ev(E(seam))
    if sgn * Y < 0: return False
    if sgn * Y - w / 2 - m < 0: raise RuntimeError("hanging cradle crosses the y seam at %s" % cx)
    if X - l / 2 - m >= s: return front
    if X + l / 2 + m <= s: return not front
    raise RuntimeError("hanging cradle crosses the x seam at %s" % cx)

def build(piece):
    front = piece[0] == "F"; side = piece[1]; sgn = SIDE[side]; seam = SEAM[side]
    b = new_body("TopPlate_" + piece, G, "Printed PETG top plate, %s %s piece: top face = highest part below the lidar scan plane; "
                 "hanging boards on its underside; screwed (counterbored M3) to the wall pillars / posts / lidar cup ears" %
                 ("front" if front else "rear", "left" if sgn > 0 else "right"))
    ys = (lambda a, c: (a, c)) if sgn > 0 else (lambda a, c: ("-(%s)" % c, "-(%s)" % a))
    if front:
        feat_pad(b, "PlateRear", "top_plate_bot", "top_plate_t", lambda s: arc_region2(s, "turn_radius", seam, "shell_side_x", "0", sgn))
        feat_pad(b, "PlateFront", "top_plate_bot", "top_plate_t", lambda s: arc_region2(s, "plate_r", "shell_side_x", "plate_front_x", "0", sgn))
    else:
        feat_pad(b, "Plate", "top_plate_bot", "top_plate_t", lambda s: arc_region2(s, "turn_radius", None, seam, "0", sgn))
    # screws to the supports: counterbored from the top
    sc = pts_on(SCREWS, 4, front, sgn, seam)
    if sc:
        feat_pocket(b, "ScrewHoles", "top_plate_top", None, circles_at(sc, "m3_clear"), through=True)
        feat_pocket(b, "ScrewCounterbores", "top_plate_top", "cbore_depth", circles_at(sc, "cbore_d"))
    # openings
    if front:
        h = "lidar_cup_r - wall"
        feat_pocket(b, "LidarOpening", "top_plate_top", None, rects(("lidar_x - (%s)" % h, "lidar_x + (%s)" % h) + ys("-1", h)), through=True)
        feat_pocket(b, "WheelPocket", "top_plate_bot", "wheel_dia + susp_travel + wheel_top_clear - top_plate_bot",
                    rects(("-(wheel_dia / 2 + wheel_top_clear)", "wheel_dia / 2 + wheel_top_clear") + ys("wheel_inner_y - 2", "wheel_inner_y + wheel_width + 2")),
                    reversed=True)
    xs = ev(E(seam))
    if (not front and ev(E("bin_x1_sl")) < xs) or (front and ev(E("bin_x0_sl + hatch_lip")) > xs):
        ym = ("-1", "bin_y1_sl + %s") if sgn > 0 else ("bin_y0_sl - %s", "1")
        main = lambda m: ("bin_x1_sl - " + m, "bin_x0_sl + " + m, ym[0] % m if "%" in ym[0] else ym[0], ym[1] % m if "%" in ym[1] else ym[1])
        feat_pocket(b, "HatchRebate", "top_plate_top", "hatch_t", rects(main("hatch_lip")))
        feat_pocket(b, "HatchOpening", "top_plate_top", None, rects(main("fit_clear")), through=True)
        if sgn > 0:
            feat_pocket(b, "HatchRebateLobe", "top_plate_top", "hatch_t", rects(("bin_lobe_x1 - hatch_lip", "bin_lobe_x0 + hatch_lip", "bin_y1_sl", "bin_lobe_y1 + hatch_lip")))
            feat_pocket(b, "HatchOpeningLobe", "top_plate_top", None, rects(("bin_lobe_x1 - fit_clear", "bin_lobe_x0 + fit_clear", "bin_y1_sl", "bin_lobe_y1 + fit_clear")), through=True)
    if front and sgn < 0:
        feat_pocket(b, "NanoGrille", "top_plate_top", None, rects(*[("nano_grille_x0 + %d * (grille_slot + grille_rib)" % i,
                    "nano_grille_x0 + %d * (grille_slot + grille_rib) + grille_slot" % i, "nano_grille_y0", "nano_grille_y1") for i in range(4)]), through=True)
    # hanging mounts
    pi = pts_on(PI, 3.4, front, sgn, seam)
    if pi:
        feat_pad(b, "PiStandoffs", "top_plate_bot", "pi_hang_standoff", circles_at(pi, "m25_standoff_dia"), reversed=True)
        feat_pocket(b, "PiInserts", "top_plate_bot - pi_hang_standoff", "pi_hang_standoff + top_plate_t - insert_floor",
                    circles_at(pi, "m25_insert_dia"), reversed=True)
    po = pts_on(POLOLU, 2.9, front, sgn, seam)
    if po:
        feat_pad(b, "PololuStandoffs", "top_plate_bot", "hang_standoff", circles_at(po, "m2_standoff_dia"), reversed=True)
        feat_pocket(b, "PololuInserts", "top_plate_bot - hang_standoff", "m2_insert_len", circles_at(po, "m2_insert_dia"), reversed=True)
    for nm, (cx, cy, L, W, zb, ax) in HANG.items():
        if not hang_on(cx, cy, L, W, front, sgn, seam): continue
        nolip = nm in NOLIP
        feat_pad(b, nm + ("Frame" if nolip else "Cradle"), "top_plate_bot", "top_plate_bot - (%s) %s" % (zb, "- frame_short" if nolip else "+ clip_t"),
                 lambda s, a=(cx, cy, L, W): ring_c(s, E(a[0]), E(a[1]), E(a[2]), E(a[3]), "fit_clear + cradle_wall", "-fit_clear"), reversed=True)
        if ax == "x":
            ends = [("%s - %s / 2 - fit_clear" % (cx, L), "%s - %s / 2 + E" % (cx, L)), ("%s + %s / 2 - E" % (cx, L), "%s + %s / 2 + fit_clear" % (cx, L))]
            ins = lambda e: (e[0], e[1], "%s - %s / 2" % (cy, W), "%s + %s / 2" % (cy, W))
        else:
            ends = [("%s - %s / 2 - fit_clear" % (cy, W), "%s - %s / 2 + E" % (cy, W)), ("%s + %s / 2 - E" % (cy, W), "%s + %s / 2 + fit_clear" % (cy, W))]
            ins = lambda e: ("%s - %s / 2" % (cx, L), "%s + %s / 2" % (cx, L), e[0], e[1])
        if not nolip: feat_pad(b, nm + "Lips", "(%s) - clip_t" % zb, "clip_t", rects(*[ins((a.replace(" E", " clip_over"), c.replace(" E", " clip_over"))) for a, c in ends]))
        feat_pad(b, nm + "Ribs", "top_plate_bot", "top_plate_bot - (%s) - (%s)" % (zb, "%s_H" % cx[:-2] if not nm.startswith("DRV") else "drv_pcb_t"),
                 rects(*[ins((a.replace(" E", " ledge_w"), c.replace(" E", " ledge_w"))) for a, c in ends]), reversed=True)
    return finish(b)

print(build(PIECE))
doc.save()
