# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Carriers variant, step 8: top plate as 6 tiles (Params tp_*). Run once per tile: STEP='ca_top'; PIECE='FC'.
PRE = "tp"; G = "Printed_Upper"
exec(open(D + "ca_items.py").read()) if "base_static" not in globals() else None
exec(open(D + "ca_tiles.py").read())
FC_ = "fit_clear"
SCREW_PTS = lambda: PILLARS() + POSTS() + [("cup_ear_x0", "cup_ear_y"), ("cup_ear_x0", "-cup_ear_y"), ("cup_ear_x1", "cup_ear_y"), ("cup_ear_x1", "-cup_ear_y")]
NOLIP = ()
RIBH = {"IMU": "imu_H", "INA226": "ina226_H", "QiBoard": "qi_board_H", "FanDriver": "fan_driver_H", "Charger": "charger_H", "FanFET": "fanfet_H", "INA180": "ina180_H", "DRV_L": "drv_pcb_t", "DRV_R": "drv_pcb_t"}
def build(piece):
    t = tile_exprs(piece); xa, xb, ya, yb = t; a = tnum(t)
    b = new_body("TopPlate_" + piece, G, "Printed PETG top plate tile %s (R 258 variant): top face = highest part below the lidar scan plane; hanging boards and carriers on its underside; "
                 "screwed (counterbored M3) to the wall pillars / posts / lidar cup ears. Six tiles, each fits the 220 x 220 bed." % piece)
    feat_pad(b, "PlateRear", "top_plate_bot", "top_plate_t", lambda s: clip_rect(s, xa, "shell_side_x" if a[1] > 6 else xb, ya, yb, "turn_radius"))
    if a[1] > 6: feat_pad(b, "PlateFront", "top_plate_bot", "top_plate_t", lambda s: clip_rect(s, "shell_side_x" if a[0] < 6 else xa, xb, ya, yb, "plate_r"))
    sc = pts_on(t, SCREW_PTS(), 4)
    if sc:
        feat_pocket(b, "ScrewHoles", "top_plate_top", None, circles_at(sc, "m3_clear"), through=True)
        feat_pocket(b, "ScrewCounterbores", "top_plate_top", "cbore_depth", circles_at(sc, "cbore_d"))
    # openings
    h = "lidar_cup_r - wall"
    lo = ("lidar_x - (%s)" % h, "lidar_x + (%s)" % h, "-(%s)" % h, h)
    if cut_overlap(t, lo): feat_pocket(b, "LidarOpening", "top_plate_top", None, rects(lo), through=True)
    for nm, y0, y1 in (("WheelPocketL", "wheel_inner_y - 2", "wheel_inner_y + wheel_width + 2"), ("WheelPocketR", "-(wheel_inner_y + wheel_width + 2)", "-(wheel_inner_y - 2)")):
        r4 = ("-(wheel_dia / 2 + wheel_top_clear)", "wheel_dia / 2 + wheel_top_clear", y0, y1)
        if cut_overlap(t, r4): feat_pocket(b, nm, "top_plate_bot", "wheel_dia + susp_travel + wheel_top_clear - top_plate_bot", rects(r4), reversed=True)
    hm = lambda m: ("bin_x1_sl - " + m, "bin_x0_sl + " + m, "bin_y0_sl - " + m, "bin_y1_sl + " + m)
    hl = lambda m: ("bin_lobe_x1 - " + m, "bin_lobe_x0 + " + m, "bin_y1_sl", "bin_lobe_y1 + " + m)
    for tag, f in (("", hm), ("Lobe", hl)):
        if cut_overlap(t, f("hatch_lip")):
            feat_pocket(b, "HatchRebate" + tag, "top_plate_top", "hatch_t", rects(f("hatch_lip")))
            feat_pocket(b, "HatchOpening" + tag, "top_plate_top", None, rects(f(FC_)), through=True)
    gr = [("nano_grille_x0 + %d * (grille_slot + grille_rib)" % i, "nano_grille_x0 + %d * (grille_slot + grille_rib) + grille_slot" % i, "nano_grille_y0", "nano_grille_y1") for i in range(4)]
    if all(cut_overlap(t, g) for g in gr): feat_pocket(b, "NanoGrille", "top_plate_top", None, rects(*gr), through=True)
    # relief in the plate underside over the power DevKit (its top is 0.55 mm above the plate underside with the 3 mm underside clearance)
    rl = ("stk_rel_xa", "stk_rel_xb", "stk_rel_ya", "stk_rel_yb")
    if cut_overlap(t, rl): feat_pocket(b, "StackRelief", "top_plate_bot", "stk_rel_d", rects(rl), reversed=True)
    # hanging mounts
    pi = pts_on(t, PI_ROT_UP, 3.4)
    if pi:
        feat_pad(b, "PiStandoffs", "top_plate_bot", "pi_hang_standoff", circles_at(pi, "m25_standoff_dia"), reversed=True)
        feat_pocket(b, "PiPilots", "top_plate_bot - pi_hang_standoff", "st_m25_hole", circles_at(pi, "st_m25_pilot"), reversed=True)
    po = pts_on(t, POLOLU_ROT + CV_HOLES, 2.9)
    if po:
        feat_pad(b, "HangStandoffs", "top_plate_bot", "hang_standoff", circles_at(po, "m2_standoff_dia"), reversed=True)
        feat_pocket(b, "HangPilots", "top_plate_bot - hang_standoff", "st_m2_hole", circles_at(po, "st_m2_pilot"), reversed=True)
    for nm, (cx, cy, L, W, zb, ax) in HANG.items():
        m = 0.3 + 1.6 + 0.5; Xc, Yc, Lv, Wv = (ev(E(v)) for v in (cx, cy, L, W))
        r4 = (Xc - Lv / 2 - m, Xc + Lv / 2 + m, Yc - Wv / 2 - m, Yc + Wv / 2 + m)
        if not rect_in(t, tuple(repr(v) for v in r4)): continue
        feat_pad(b, nm + "Cradle", "top_plate_bot", "top_plate_bot - (%s) + clip_t" % zb,
                 lambda s, a_=(cx, cy, L, W): ring_c(s, E(a_[0]), E(a_[1]), E(a_[2]), E(a_[3]), "fit_clear + cradle_wall", "-fit_clear"), reversed=True)
        if ax == "x":
            ends = [("%s - %s / 2 - fit_clear" % (cx, L), "%s - %s / 2 + E" % (cx, L)), ("%s + %s / 2 - E" % (cx, L), "%s + %s / 2 + fit_clear" % (cx, L))]
            ins = lambda e: (e[0], e[1], "%s - %s / 2" % (cy, W), "%s + %s / 2" % (cy, W))
        else:
            ends = [("%s - %s / 2 - fit_clear" % (cy, W), "%s - %s / 2 + E" % (cy, W)), ("%s + %s / 2 - E" % (cy, W), "%s + %s / 2 + fit_clear" % (cy, W))]
            ins = lambda e: ("%s - %s / 2" % (cx, L), "%s + %s / 2" % (cx, L), e[0], e[1])
        feat_pad(b, nm + "Lips", "(%s) - clip_t" % zb, "clip_t", rects(*[ins((p.replace(" E", " clip_over"), q.replace(" E", " clip_over"))) for p, q in ends]))
        feat_pad(b, nm + "Ribs", "top_plate_bot", "top_plate_bot - (%s) - (%s)" % (zb, RIBH[nm]), rects(*[ins((p.replace(" E", " ledge_w"), q.replace(" E", " ledge_w"))) for p, q in ends]), reversed=True)
    # CANable on its long edge: two rails along Y hanging from the plate, with snap lips under the lower edge (ends open for the terminal and the USB-C plug)
    cr = ("canable_x - canable_H / 2 - fit_clear - cradle_wall", "canable_x + canable_H / 2 + fit_clear + cradle_wall", "canable_y - canable_W / 2", "canable_y + canable_W / 2")
    if rect_in(t, cr):
        cx0, cx1 = "canable_x - canable_H / 2 - fit_clear", "canable_x + canable_H / 2 + fit_clear"
        cy0, cy1 = "canable_y - canable_W / 2 + 4", "canable_y + canable_W / 2 - 4"
        feat_pad(b, "CANableRails", "top_plate_bot", "top_plate_bot - canable_z + clip_t", rects((cx0 + " - cradle_wall", cx0, cy0, cy1), (cx1, cx1 + " + cradle_wall", cy0, cy1)), reversed=True)
        arms = [("canable_y %s clip_dx - clip_w / 2" % s_, "canable_y %s clip_dx + clip_w / 2" % s_) for s_ in "+-"]
        feat_pad(b, "CANableLips", "canable_z - clip_t", "clip_t", rects(*[(cx0, cx0 + " + clip_over", p, q) for p, q in arms] + [(cx1 + " - clip_over", cx1, p, q) for p, q in arms]))
    return finish(b)

PI_ROT_UP = PI_ROT
print(build(PIECE))
doc.save()
