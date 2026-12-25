# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Carriers variant, step 6: base plate as 6 tiles (R 258 does not fit the 220 x 220 bed in 4 pieces). Tiles from Params bp_*; run once per tile:
#   STEP='ca_base'; PIECE='FC'  (first letter R rear / F front column, second letter R right / C centre / L left row)
PRE = "bp"; G = "Printed_Chassis"
exec(open(D + "ca_items.py").read()) if "base_static" not in globals() else None
exec(open(D + "ca_tiles.py").read())
def build(piece):
    t = tile_exprs(piece); xa, xb, ya, yb = t
    name = "BasePlate_" + piece
    b = new_body(name, G, "Printed PETG base plate tile %s (%s column, %s row), R 258 variant: deck, outer wall, wall pillars and top-plate posts "
                 "(inserts at the top), mounts, wells. Six tiles, each fits the 220 x 220 bed; joined by SeamStrap bodies underneath." %
                 (piece, "rear" if piece[0] == "R" else "front", {"R": "right", "C": "centre", "L": "left"}[piece[1]]))
    a = tnum(t)
    feat_pad(b, "PlateRear", "base_z", "deck", lambda s: clip_rect(s, xa, "shell_side_x" if a[1] > 6 else xb, ya, yb, "turn_radius"))
    if a[1] > 6: feat_pad(b, "PlateFront", "base_z", "deck", lambda s: clip_rect(s, "shell_side_x" if a[0] < 6 else xa, xb, ya, yb, "plate_r"))
    if has_wall(t):
        xe = "shell_side_x" if a[1] > 6 else xb
        feat_pad(b, "OuterWall", "base_z", "top_plate_bot - base_z", lambda s: clip_rect(s, xa, xe, ya, yb, "turn_radius"))
        feat_pocket(b, "WallInterior", "top_plate_bot", "top_plate_bot - plate_top_z", lambda s: clip_rect(s, xa, xe, ya, yb, "shell_in_r"))
    pil = pts_on(t, PILLARS(), ev(E("pillar_d / 2"))); pst = pts_on(t, POSTS(), ev(E("post_d / 2")))
    if pil: feat_pad(b, "WallPillars", "plate_top_z", "top_plate_bot - plate_top_z", circles_at(pil, "pillar_d"))
    if pst: feat_pad(b, "Posts", "plate_top_z", "top_plate_bot - plate_top_z", circles_at(pst, "post_d"))
    if pil + pst: feat_pocket(b, "TopPlateInserts", "top_plate_bot", "insert_len", circles_at(pil + pst, "insert_dia"))
    nano = pts_on(t, NANO, 3.0)
    if nano:
        feat_pad(b, "NanoStandoffs", "plate_top_z", "nano_standoff", circles_at(nano, "m25_standoff_dia"))
        feat_pocket(b, "NanoPilots", "plate_top_z + nano_standoff", "st_m25_hole", circles_at(nano, "st_m25_pilot"))
    # lidar USB adapter on its 40 x 10 edge
    lx0, lx1 = "lidar_adapter_x - lidar_adapter_L / 2 - fit_clear", "lidar_adapter_x + lidar_adapter_L / 2 + fit_clear"
    ly0, ly1 = "lidar_adapter_y - lidar_adapter_W / 2 + 4", "lidar_adapter_y + lidar_adapter_W / 2 - 4"
    if rect_in(t, (lx0 + " - cradle_wall", lx1 + " + cradle_wall", ly0, ly1)):
        feat_pad(b, "AdapterFloor", "plate_top_z", "lidar_adapter_z - plate_top_z", rects((lx0, lx1, ly0, ly1)))
        feat_pad(b, "AdapterSlot", "plate_top_z", "chan_h", rects((lx0 + " - cradle_wall", lx0, ly0, ly1), (lx1, lx1 + " + cradle_wall", ly0, ly1)))
    # battery retention ribs (rear, right side, and the new left-side stub)
    BR = [("battery_x - battery_L / 2 - fit_clear - batt_rib_t", "battery_x - battery_L / 2 - fit_clear", "battery_y - battery_W / 2 + 5", "battery_y + battery_W / 2 - 5"),
          ("battery_x - battery_L / 2 + 5", "battery_x + battery_L / 2 - 5", "battery_y - battery_W / 2 - fit_clear - batt_rib_t", "battery_y - battery_W / 2 - fit_clear"),
          ("-85", "-65", "battery_y + battery_W / 2 + fit_clear", "battery_y + battery_W / 2 + fit_clear + batt_rib_t")]
    br = [r for r in BR if rect_in(t, r)]
    if br: feat_pad(b, "BatteryRibs", "plate_top_z", "batt_rib_h", rects(*br))
    for k, ax in CRADLES.items():
        cb = cradle_box(k)
        if not rect_in(t, tuple(repr(v) for v in cb)): continue
        nm = "".join(w.capitalize() for w in k.split("_"))
        z0 = ev(E(k + "_z")) - ev(E("plate_top_z"))
        feat_pad(b, nm + "Cradle", "plate_top_z", "%s_z - plate_top_z + cradle_h" % k,
                 lambda s, k=k: ring_c(s, E(k + "_x"), E(k + "_y"), E(k + "_L"), E(k + "_W"), "fit_clear + cradle_wall", "-fit_clear"))
        if z0 > 0.05:
            if ax == "x":
                led = [("%s_x - %s_L / 2 - fit_clear" % (k, k), "%s_x - %s_L / 2 + ledge_w" % (k, k)), ("%s_x + %s_L / 2 - ledge_w" % (k, k), "%s_x + %s_L / 2 + fit_clear" % (k, k))]
                rr = [(p, q, "%s_y - %s_W / 2" % (k, k), "%s_y + %s_W / 2" % (k, k)) for p, q in led]
            else:
                led = [("%s_y - %s_W / 2 - fit_clear" % (k, k), "%s_y - %s_W / 2 + ledge_w" % (k, k)), ("%s_y + %s_W / 2 - ledge_w" % (k, k), "%s_y + %s_W / 2 + fit_clear" % (k, k))]
                rr = [("%s_x - %s_L / 2" % (k, k), "%s_x + %s_L / 2" % (k, k), p, q) for p, q in led]
            feat_pad(b, nm + "Ledges", "plate_top_z", "%s_z - plate_top_z" % k, rects(*rr))
    sp = ("stk_x0 - stk_lo_W / 2", "stk_x0 + stk_lo_W / 2", "stk_y0", "stk_y0 + stk_lo_L")
    # wells, nozzle opening, Qi pocket, stack pocket (cuts may span tiles)
    def cut(nm, r4, **kw):
        if cut_overlap(t, r4): feat_pocket(b, nm, "plate_top_z", None, rects(r4), through=True)
    cut("MotorWellL", ("-well_motor_hx", "well_motor_hx", "well_motor_y0", "well_motor_y1")); cut("MotorWellR", ("-well_motor_hx", "well_motor_hx", "-well_motor_y1", "-well_motor_y0"))
    cut("WheelWellL", ("-well_wheel_hx", "well_wheel_hx", "well_wheel_y0", "well_wheel_y1")); cut("WheelWellR", ("-well_wheel_hx", "well_wheel_hx", "-well_wheel_y1", "-well_wheel_y0"))
    cut("NozzleOpening", ("nozzle_x - 12 - fit_clear", "nozzle_x + 10.4 + fit_clear", "-(nozzle_width / 2 + wall + fit_clear)", "nozzle_width / 2 + wall + fit_clear"))
    qc = ("qi_coil_x - qi_coil_L / 2 - fit_clear", "qi_coil_x + qi_coil_L / 2 + fit_clear", "qi_coil_y - qi_coil_L / 2 - fit_clear", "qi_coil_y + qi_coil_L / 2 + fit_clear")
    if cut_overlap(t, qc): feat_pocket(b, "QiCoilPocket", "plate_top_z", "deck - qi_skin", circles_at([("qi_coil_x", "qi_coil_y")], "qi_coil_L + 2 * fit_clear"))
    if cut_overlap(t, sp): feat_pocket(b, "StackPocket", "plate_top_z", "cb_tail_gap", rects(sp))
    # inside the stack pocket the caster inserts and the board screws keep full-height islands (no boss: the board sits on the deck)
    cst = pts_on(t, CASTER, 3)
    if cst:
        if cut_overlap(t, sp): feat_pad(b, "CasterIslands", "plate_top_z - cb_tail_gap", "cb_tail_gap", circles_at(cst, "m2_standoff_dia"))
        else: feat_pad(b, "CasterBosses", "plate_top_z", "insert_floor", circles_at(cst, "m2_standoff_dia"))
        feat_pocket(b, "CasterPilots", "base_z", "st_m2_hole", circles_at(cst, "st_m2_pilot"), reversed=True)   # PT screws from below (fastening rule: not an often-opened joint)
    sb = pts_on(t, STK, 4.0)
    if sb:
        feat_pad(b, "StackIslands", "plate_top_z - cb_tail_gap", "cb_tail_gap", circles_at(sb, 8))
        feat_pocket(b, "StackPilots", "plate_top_z", None, circles_at(sb, "st_m2_pilot"), through=True)
    hp = pts_on(t, HUBP, ev(E("m2_standoff_dia / 2")))
    if hp:
        feat_pad(b, "HubPosts", "plate_top_z", "hub_pad_h", circles_at(hp, "m2_standoff_dia"))
        feat_pocket(b, "HubPilots", "plate_top_z + hub_pad_h", "st_m2_hole", circles_at(hp, "st_m2_pilot"))
    m3 = pts_on(t, M3_CLEAR, 2)
    if m3: feat_pocket(b, "ScrewHoles", "plate_top_z", None, circles_at(m3, "m3_clear"), through=True)
    ck = pts_on(t, strap_pts(), 3.2)
    if ck:
        feat_pocket(b, "StrapHoles", "plate_top_z", None, circles_at(ck, "m3_clear"), through=True)
        f = feat_pocket(b, "StrapCountersinks", "plate_top_z", "(csk_d - m3_clear) / 2", circles_at(ck, "csk_d")); f.TaperAngle = -45
    # wall openings
    ew = ("estop_x - estop_head_L / 2 - 1", "estop_x + estop_head_L / 2 + 1", "estop_face_y - estop_head_H", "turn_radius + 2")
    if cut_overlap(t, ew): feat_pocket(b, "EStopWindow", "top_plate_bot", "top_plate_bot - plate_top_z", rects(ew))
    eh = ("-(turn_radius + 5)", "fan_x", "fan_outlet_y - fan_outlet_W / 2 - fit_clear", "fan_outlet_y + fan_outlet_W / 2 + fit_clear")
    if cut_overlap(t, eh):
        pl = datum(b, "ExhaustHole_Plane", "YZ_Plane", E("fan_x")); sk = sketch(b, "ExhaustHole_Sketch", pl)
        rect_r(sk, "fan_outlet_y - fan_outlet_W / 2 - fit_clear", "fan_outlet_y + fan_outlet_W / 2 + fit_clear", "fan_outlet_z - fit_clear", "fan_outlet_z + fan_outlet_H + fit_clear")
        pocket(b, "ExhaustHole", sk, E("turn_radius"))
    for nm, yc, kind in (("PwrSwitchHole", "pwr_sw_y", "r"), ("ChargeJackHole", "chg_y", "c")):
        hw = "pwr_sw_w / 2" if kind == "r" else "chg_dia / 2"
        pr = ("-(turn_radius + 5)", "-sqrt(shell_in_r ^ 2 - (%s) ^ 2) + 20" % yc, "%s - %s" % (yc, hw), "%s + %s" % (yc, hw))
        if cut_overlap(t, pr):
            pl = datum(b, nm + "_Plane", "YZ_Plane", E("-sqrt(shell_in_r ^ 2 - (%s) ^ 2) + 20" % yc)); sk = sketch(b, nm + "_Sketch", pl)
            if kind == "r": rect_r(sk, "pwr_sw_y - pwr_sw_w / 2", "pwr_sw_y + pwr_sw_w / 2", "pwr_sw_z - pwr_sw_h / 2", "pwr_sw_z + pwr_sw_h / 2")
            else: circle(sk, E("chg_y"), E("pwr_sw_z"), E("chg_dia"))
            pocket(b, nm, sk, E("40"))
    return finish(b)

print(build(PIECE))
doc.save()
