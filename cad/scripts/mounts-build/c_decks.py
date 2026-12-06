# Mounting validation, step c: upper-deck mounts.
#  Right deck: D36V50F5_A third hole (+,-) -> (+,+) (the envelope is now the right way up, see b); relay standoffs become
#  drill-to-suit pads with pilot holes (socket not chosen); power-node snap clips rebuilt: the antenna-end clip moves out
#  past the WROOM-1 overhang (devkit_ant_len) and hooks over the antenna tip.
#  Left deck: Nano standoffs -> drill-to-suit pads + pilots (owner measures the board); IMU: plinth + pilots (breakout not
#  chosen); D36V50F5_B on 3 new M2 standoffs (moved from the power shelf).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
def set_expr(sk, geo, key, expr):
    cc = circle_constraints(sk)[geo]
    sk.setExpression("Constraints[%d]" % cc[key][0], E(expr))
R, L = doc.UpperDeck_Right, doc.UpperDeck_Left
# ---- right deck ----
so, ins_d36, ins_rel = feat(R, "BoardStandoffs003").Profile[0], feat(R, "StandoffInserts002").Profile[0], feat(R, "StandoffInserts2").Profile[0]
set_expr(so, 6, "y", "dcdc50_a_y + d36_hole_d / 2"); set_expr(ins_d36, 2, "y", "dcdc50_a_y + d36_hole_d / 2")
for g in (7, 8): set_expr(so, g, "d", "standoff_dia + 2 * mount_tol")
for g in (0, 1): set_expr(ins_rel, g, "d", "relay_insert_hole")
# snap clips: remove and rebuild (same construction as stage3-build/d_tie_slots.py, new clip list)
for lab in ("SnapClipHooks", "SnapClipPosts", "ClipRelief", "AntennaClipHook", "AntennaClipPost"):
    remove_feature(R, lab)
for lab in ("AntHookBottom",):
    o = feat(R, lab)
    if o: R.removeObject(o); doc.removeObject(o.Name)
lip, hk = feat(R, "LipTop"), feat(R, "HookBottom")
# (board, axis, ends): ends "+-" both, "+" only the + end. The power node's -Y end is the antenna end (clip below).
CLIPS = [("power_node", "y", "+"), ("power_can", "x", "+-")]
def end_rects(k, ax, ends, a_in, a_out, half_w):
    out = []
    for sg in ends:
        if ax == "y":
            ya, yb = "%s_y %s (%s)" % (k, sg, a_in), "%s_y %s (%s)" % (k, sg, a_out)
            if sg == "-": ya, yb = yb, ya
            out.append(("%s_x - (%s)" % (k, half_w), "%s_x + (%s)" % (k, half_w), ya, yb))
        else:
            xa, xb = "%s_x %s (%s)" % (k, sg, a_in), "%s_x %s (%s)" % (k, sg, a_out)
            if sg == "-": xa, xb = xb, xa
            out.append((xa, xb, "%s_y - (%s)" % (k, half_w), "%s_y + (%s)" % (k, half_w)))
    return out
def half(k, ax): return "%s_%s / 2" % (k, "W" if ax == "y" else "L")
s = relabel(sketch(R, "ClipReliefSketch", lip), "ClipReliefSketch")
for k, ax, en in CLIPS:
    for r in end_rects(k, ax, en, "%s - cradle_ledge" % half(k, ax), "%s + fit_clear + cradle_wall + 0.5" % half(k, ax), "clip_w / 2 + clip_relief"): rect_r(s, *r)
relabel(pocket(R, "ClipRelief", s, E("cradle_lip + board_standoff")), "ClipRelief")
s = relabel(sketch(R, "SnapClipPostSketch", datum_by_prefix(R, "DeckTop")), "SnapClipPostSketch")
for k, ax, en in CLIPS:
    for r in end_rects(k, ax, en, "%s + fit_clear" % half(k, ax), "%s + fit_clear + cradle_wall" % half(k, ax), "clip_w / 2"): rect_r(s, *r)
relabel(pad(R, "SnapClipPosts", s, E("board_standoff + pcb_t + fit_clear + clip_hook_t")), "SnapClipPosts")
s = relabel(sketch(R, "SnapClipHookSketch", hk), "SnapClipHookSketch")
for k, ax, en in CLIPS:
    for r in end_rects(k, ax, en, "%s + fit_clear - clip_hook" % half(k, ax), "%s + fit_clear" % half(k, ax), "clip_w / 2"): rect_r(s, *r)
relabel(pad(R, "SnapClipHooks", s, E("clip_hook_t")), "SnapClipHooks")
# antenna-end clip: free-standing post beyond the antenna tip, hook over the tip (above the module PCB)
A0 = "power_node_W / 2 + devkit_ant_len + fit_clear"
ahk = relabel(datum(R, "AntHookBottom", "XY_Plane", E("board_z + pcb_t + devkit_ant_t + fit_clear")), "AntHookBottom")
s = relabel(sketch(R, "AntennaClipPostSketch", datum_by_prefix(R, "DeckTop")), "AntennaClipPostSketch")
rect_r(s, "power_node_x - clip_w / 2", "power_node_x + clip_w / 2", "power_node_y - (%s + cradle_wall)" % A0, "power_node_y - (%s)" % A0)
relabel(pad(R, "AntennaClipPost", s, E("board_standoff + pcb_t + devkit_ant_t + fit_clear + clip_hook_t")), "AntennaClipPost")
s = relabel(sketch(R, "AntennaClipHookSketch", ahk), "AntennaClipHookSketch")
rect_r(s, "power_node_x - clip_w / 2", "power_node_x + clip_w / 2", "power_node_y - (%s)" % A0, "power_node_y - (%s - clip_hook)" % A0)
relabel(pad(R, "AntennaClipHook", s, E("clip_hook_t")), "AntennaClipHook")
# ---- left deck ----
so = feat(L, "BoardStandoffs").Profile[0]
for g in (0, 1, 2, 3): set_expr(so, g, "d", "standoff_dia + 2 * mount_tol")
ins_n, ins_i = feat(L, "StandoffInserts0").Profile[0], feat(L, "StandoffInserts1").Profile[0]
for g in (0, 1, 2, 3): set_expr(ins_n, g, "d", "nano_insert_hole")
for g in (0, 1): set_expr(ins_i, g, "d", "imu_insert_hole")
for lab in ("IMUPlinth", "D36V50F5BStandoffs", "D36V50F5BInserts"): remove_feature(L, lab)
top = datum_by_prefix(L, "DeckTop")
# IMU plinth: the breakout outline at standoff height, so the holes can be drilled where the real board needs them
# (or the board stuck down with foam tape). Pads can't grow +-2 in X: the island is 22.4 long between the duct slot and the camera notch.
s = relabel(sketch(L, "IMUPlinthSketch", top), "IMUPlinthSketch")
rect_c(s, "imu_x", "imu_y", "imu_L", "imu_W")
relabel(pad(L, "IMUPlinth", s, E("board_standoff")), "IMUPlinth")
D36B = [("dcdc50_b_x - d36_hole_d / 2", "dcdc50_b_y - d36_hole_d / 2"), ("dcdc50_b_x - d36_hole_d / 2", "dcdc50_b_y + d36_hole_d / 2"),
        ("dcdc50_b_x + d36_hole_d / 2", "dcdc50_b_y + d36_hole_d / 2")]
s = relabel(sketch(L, "D36V50F5BStandoffSketch", top), "D36V50F5BStandoffSketch"); circles(s, D36B, "m2_standoff_dia")
relabel(pad(L, "D36V50F5BStandoffs", s, E("board_standoff")), "D36V50F5BStandoffs")
s = relabel(sketch(L, "D36V50F5BInsertSketch", datum_by_prefix(L, "StandoffTop")), "D36V50F5BInsertSketch"); circles(s, D36B, "m2_insert_dia")
relabel(pocket(L, "D36V50F5BInserts", s, E("board_standoff + deck - insert_floor")), "D36V50F5BInserts")
doc.recompute()
for b in (R, L): print(fix_check(b))
doc.save()
