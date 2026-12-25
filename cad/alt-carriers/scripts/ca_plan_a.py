# Carriers variant, step 5: plan the tiled plates (seams, wall pillars, support posts, seam straps) from the current layout. Writes Params + ca_plan.json.
# Needs sl_lib.py, ca_lib.py, ca_items.py loaded first (see run.py: STEP='ca_plan'). Re-run after any layout change.
import json, math, re
exec(open(D + "ca_items.py").read())
R = X("turn_radius"); LIM = 218.0          # bed 220, 1 mm margin each side
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c:
        SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name)
    SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)

# ---- obstacles (xy boxes of anything solid between the plates) for pillars / posts
SKIP_OBS = {"ScanPlane", "CameraView", "BumperZone", "QiMetalFree"}
obs = []
_s = []
_s += part_solids(doc, source=ENV_SOURCES); walk_solids(doc.getObject("KeepOuts"), _s)    # bought parts + keep-outs
for n_, s_ in _s:
    if n_ in SKIP_OBS or n_.startswith(("Antenna", "Seal")): continue
    b = s_.BoundBox
    if b.ZMax > X("plate_top_z") + 0.5 and b.ZMin < X("top_plate_bot") - 0.5 and b.XMin < 60: obs.append((n_, (b.XMin, b.XMax, b.YMin, b.YMax)))
for n in ("RiserDuct", "Bin", "FanBox", "NozzleDuct", "LidarCup", "EStopPanel", "ArmBracket_L", "ArmBracket_R", "SwingArm_L", "SwingArm_R", "SwitchMount_L", "SwitchMount_R", "BumperGuide_L", "BumperGuide_R", "ToFMount_L", "ToFMount_R"):
    o = doc.getObject(n); b = o.Shape.BoundBox; obs.append((n, (b.XMin, b.XMax, b.YMin, b.YMax)))
def hit(p, r, boxes, m=0.0):
    for nm, b in boxes:
        if b[0] - r - m < p[0] < b[1] + r + m and b[2] - r - m < p[1] < b[3] + r + m: return nm
    return None
OBS_ENV = [(n, b) for n, b in obs if n not in ("EStopPanel",)]

bs, ts = base_static(), top_static()
def avoid_boxes(items): return [b for lst in items.values() for b, m in lst if m]
AB, AT = avoid_boxes(bs), avoid_boxes(ts)
M = 3.5
XFRONT = X("plate_front_x")
UNDER = []     # everything that occupies the strap layer under the base plate (z 14.05 .. 20.95): wheels, motors, nozzle duct, caster, keep-outs
_all = []
_all += part_solids(doc, source=ENV_SOURCES); walk_solids(doc.getObject("KeepOuts"), _all)    # bought parts + keep-outs
for n_ in ("NozzleDuct", "SwingArm_L", "SwingArm_R", "ArmBracket_L", "ArmBracket_R", "SwitchMount_L", "SwitchMount_R", "RiserDuct", "FanBox", "ToFMount_L", "ToFMount_R", "BumperGuide_L", "BumperGuide_R"):
    o_ = doc.getObject(n_)
    if o_ is not None: _all.append((n_, o_.Shape))
for n_, s_ in _all:
    if n_.startswith(("Seal", "ScanPlane")): continue
    bb_ = s_.BoundBox
    if bb_.ZMin < 20.95 and bb_.ZMax > 14.05: UNDER.append((bb_.XMin, bb_.XMax, bb_.YMin, bb_.YMax))
print("under-plate boxes", len(UNDER))
CUTS = [rbox("-well_motor_hx", "well_motor_hx", "well_motor_y0", "well_motor_y1"), rbox("-well_motor_hx", "well_motor_hx", "-well_motor_y1", "-well_motor_y0"),
        rbox("-well_wheel_hx", "well_wheel_hx", "well_wheel_y0", "well_wheel_y1"), rbox("-well_wheel_hx", "well_wheel_hx", "-well_wheel_y1", "-well_wheel_y0")] + UNDER
json.dump({"R": R, "XFRONT": XFRONT, "lug_rc": X("lug_rc"), "pil_r": X("pillar_d") / 2, "post_r": X("post_d") / 2, "obs": [b for n, b in OBS_ENV],
           "base": {k: [(b, m) for b, m in v] for k, v in bs.items()}, "top": {k: [(b, m) for b, m in v] for k, v in ts.items()}, "cuts": CUTS,
           "cups": [(X(x), X(y)) for x, y in (("cup_ear_x0", "cup_ear_y"), ("cup_ear_x0", "-cup_ear_y"), ("cup_ear_x1", "cup_ear_y"), ("cup_ear_x1", "-cup_ear_y"))]},
          open(D + "ca_plan_in.json", "w"))
print("exported inputs")
