# Carriers variant: search a free spot for the hung Qi receiver board (it overlapped MotorTravel_L / SwingArmZone_L by 1.4 mm in Z because the hang height is 69.1, not the search's 71.0).
exec(open(D + "ca_items.py").read())
import math
L_, W_ = X("qi_board_L"), X("qi_board_W"); m = 2.4 + 0.6
obs = []
_s = []
_s += part_solids(doc, source=ENV_SOURCES); walk_solids(doc.getObject("KeepOuts"), _s)    # bought parts + keep-outs
for n_, s_ in _s:
    if n_ in ("QiReceiverBoard", "ScanPlane", "CameraView", "BumperZone") or n_.startswith("Seal"): continue
    b = s_.BoundBox
    if b.ZMax > 63.1 and b.ZMin < X("top_plate_bot"): obs.append((n_, (b.XMin, b.XMax, b.YMin, b.YMax)))
for n in ("RiserDuct", "Bin", "FanBox", "NozzleDuct", "LidarCup", "ArmBracket_L", "ArmBracket_R", "SwingArm_L", "SwingArm_R", "BinHatch"):
    o = doc.getObject(n); b = o.Shape.BoundBox
    if b.ZMax > 63.1: obs.append((n, (b.XMin, b.XMax, b.YMin, b.YMax)))
TI = [bb for k, lst in top_static().items() for bb, mm in lst if k != "Hang" or True]
for i in range(1, int(X("n_posts")) + 1): TI.append(cbox("sp_%d_x" % i, "sp_%d_y" % i, "post_d + 6"))
for i in range(1, int(X("n_pillars")) + 1): TI.append(cbox("lug_rc * cos(pillar_%d)" % i, "lug_rc * sin(pillar_%d)" % i, "pillar_d + 6"))
x0, y0 = X("qi_board_x"), X("qi_board_y")
best = None
for dx in range(-260, 261, 4):
    for dy in range(-260, 261, 4):
        cx, cy = x0 + dx, y0 + dy
        r = (cx - L_ / 2 - m, cx + L_ / 2 + m, cy - W_ / 2 - m, cy + W_ / 2 + m)
        if max(math.hypot(a, b) for a in r[:2] for b in r[2:]) > X("shell_in_r") - 6: continue
        if r[1] > X("plate_front_x") - 3 or math.hypot(max(abs(r[2]), abs(r[3])), r[1] if r[1] > 0 else 0) > X("plate_r") - 6: continue
        if any(r[0] < b[1] and r[1] > b[0] and r[2] < b[3] and r[3] > b[2] for n, b in obs): continue
        if any(r[0] < b[1] and r[1] > b[0] and r[2] < b[3] and r[3] > b[2] for b in TI if abs(b[0] - (x0 - L_ / 2 - 2.4)) > 0.5 or abs(b[2] - (y0 - W_ / 2 - 2.4)) > 0.5): continue
        d = math.hypot(dx, dy)
        if best is None or d < best[0]: best = (d, cx, cy)
print("qi board: current", round(x0, 2), round(y0, 2), "best free", best)
