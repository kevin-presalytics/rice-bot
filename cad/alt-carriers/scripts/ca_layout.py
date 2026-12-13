# Carriers variant, step 1: R 258 and move every group to the layout-search result (cad/scripts/layout-search/result_carriers_R258.json).
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/ca_layout.py   (idempotent: positions are absolute values below)
import FreeCAD as App, re, json, math
doc = App.getDocument("rice_bot_carriers"); P = doc.Params
W = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/"
res = json.load(open(W + "cad/scripts/layout-search/result_carriers_R258.json"))
st, cen = res["state"], res["centers"]
base = json.load(open("/tmp/claude-1000/s/095044800100/scratchpad/orig_params.json")) if False else None

def getp(a): return float(P.get(a))
def cell(a):
    try: return P.getCellFromAlias(a)
    except Exception: return None
def setp(alias, value, note=None):
    c = cell(alias); assert c, alias
    P.set(c, str(value))
    if note:
        r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        if col == "B": P.set("D" + r, "'" + note)
def addp(name, val, unit, note):
    c = cell(name)
    if c:
        P.set(c, str(val)); r = re.sub("[A-Z]", "", c); P.set("D" + r, "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)

# original (R 218 model) values are kept in this table the first time the script runs, so a re-run does not shift twice
ORIG = {}
doc.recompute()
def orig(a):
    if a in ORIG: return ORIG[a]
    k = "orig_" + a
    c = cell(k)
    if c: ORIG[a] = float(P.get(c)); return ORIG[a]
    v = getp(a)
    addp(k, v, "mm", "R 218 value before the carriers layout (kept so the layout script can re-run)")
    ORIG[a] = v
    return v
def move(alias, d):
    setp(alias, round(orig(alias) + d, 2), "carriers R258 layout: R218 value %s + %s (search result)" % (orig(alias), round(d, 2)))

def T(g, x, y):
    dx, dy, rot, lz = st[g]; cx, cy = cen[g]
    if rot: x, y = cx - (y - cy), cy + (x - cx)
    return x + dx, y + dy
S = lambda g: (round(st[g][0], 2), round(st[g][1], 2))

setp("turn_radius", 258, "CARRIERS R258: smallest radius where the layout search fitted the carriers (ADR 0013, 2026-12-13). R 218 in the single-level model")
# ---- shifts without rotation
for g, items in {
    "train": [("battery_x", 0), ("battery_y", 1)],
    "fandrv": [("fan_driver_x", 0), ("fan_driver_y", 1)],
    "qi": [("qi_coil_x", 0), ("qi_coil_y", 1)],
    "relay": [("relay_x", 0), ("relay_y", 1)],
    "fuse": [("fuse_x", 0), ("fuse_y", 1)],
    "nano": [("nano_org_x", 0), ("nano_org_y", 1), ("dcdc50_b_x", 0), ("dcdc50_b_y", 1), ("nano_grille_x0", 0), ("nano_grille_y0", 1), ("nano_grille_y1", 1)],
    "fan": [("fan_x", 0), ("fan_y", 1), ("fan_outlet_x", 0), ("fan_outlet_y", 1)],
    "estop": [("estop_x", 0), ("estop_face_y", 1), ("estop_panel_y", 1)],
    "bin": [("bin_x0_sl", 0), ("bin_x1_sl", 0), ("bin_y0_sl", 1), ("bin_y1_sl", 1), ("bin_lobe_x0", 0), ("bin_lobe_x1", 0), ("bin_lobe_y1", 1)],
    "caster": [("caster_x", 0), ("caster_ball_x", 0)],
    "charger": [("charger_x", 0), ("charger_y", 1)],
}.items():
    d = S(g)
    for a, ax in items: move(a, d[ax])
# hung boards: board top at hang_z (69.1) like every hanging board (the search used 71.0 = plate underside minus 0.6)
move("charger_z", 69.1 - (orig("charger_z") + 10))
# estop face follows the D outline (formula in Params) -> keep formula-derived value from the new estop_x
setp("estop_face_y", "=sqrt(turn_radius ^ 2 - (abs(estop_x) + estop_head_L / 2) ^ 2)", "carriers R258: head corners stay on the D outline (formula, was 206.114 at R218)")
setp("estop_panel_y", "=estop_face_y - 20", "carriers R258: panel 20 mm inside the head face (R218: face - 20)")
# fan box lobe follows the bin lobe (face to face, 1 mm gap), same relation as R218
setp("fanbox_lobe_x0", "=bin_lobe_x0 + 1", "carriers R258: lobe meets the bin filter window (R218: -139 = bin_lobe_x0 + 1)")
setp("fanbox_lobe_y0", "=bin_y1_sl + 1", "carriers R258: lobe y range follows the bin lobe (R218 100 = bin_y1_sl + 1)")
setp("fanbox_lobe_y1", "=bin_lobe_y1 + 2.5", "carriers R258: lobe y range follows the bin lobe (R218 136.5 = bin_lobe_y1 + 2.5)")
# ---- rotated: boards (Box objects: swap L/W, new centre)
def rot_box(g, key):
    L, Wd = orig(key + "_L"), orig(key + "_W")
    x, y = T(g, orig(key + "_x"), orig(key + "_y"))
    setp(key + "_L", Wd, "carriers R258: turned 90 deg (R218: L %s, W %s)" % (L, Wd)); setp(key + "_W", L)
    setp(key + "_x", round(x, 2)); setp(key + "_y", round(y, 2))
rot_box("qirx", "qi_board")
# CANable (edge on, hung): the board footprint is canable_W (X) x canable_H (Y); turned it is H (X) x W (Y); aliases keep meaning, objects are re-expressed below
cx_, cy_ = T("canable", orig("canable_x"), orig("canable_y"))
setp("canable_x", round(cx_, 2), "carriers R258: turned 90 deg, hung from the top plate"); setp("canable_y", round(cy_, 2))
setp("canable_z", round(orig("canable_z") + (69.1 - (orig("canable_z") + orig("canable_L"))), 2))
# ---- Features (imported solids) in rotated groups: new base = T(old base), rotation += 90 deg about Z
def rot_feature(objname, g, ax, ay, az=None):
    o = doc.getObject(objname)
    x, y = T(g, orig(ax), orig(ay))
    setp(ax, round(x, 2), "carriers R258: origin moved with its group (turned 90 deg)"); setp(ay, round(y, 2))
    if not getattr(o, "_rot_done_" + g, False):
        pass
    return o
for objname, g, ax, ay in (("RaspberryPi4B", "pi", "pi_org_x", "pi_org_y"), ("D36V50F5_A", "dcdcA", "dcdc50_a_x", "dcdc50_a_y"), ("D36V28F5", "dcdcC", "dcdc28_x", "dcdc28_y")):
    rot_feature(objname, g, ax, ay)
    o = doc.getObject(objname)
    r0 = App.Rotation(0, 0, 90)  # +90 deg about Z, applied only once (tracked by the property below)
    if "RotDone" not in o.PropertiesList:
        o.addProperty("App::PropertyBool", "RotDone", "Layout", "Turned 90 deg by ca_layout.py"); o.RotDone = False
    if not o.RotDone:
        o.Placement = App.Placement(o.Placement.Base, r0.multiply(o.Placement.Rotation)); o.RotDone = True
doc.recompute()
print("ok R", getp("turn_radius"), "bin", getp("bin_x0_sl"), getp("bin_y0_sl"))
