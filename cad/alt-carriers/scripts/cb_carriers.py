# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Carriers variant, step 2: perfboard carriers (ADR 0013, scenario S1), CAN hub, riser set, antenna / cable keep-outs.
# Removes the old node boards (Sensor/Drive/Power/Vacuum node + CAN boards + antenna keep-outs).
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/cb_carriers.py
# EVERY SIZE HERE IS ASSUMED (carrier_sizing.py, ADR 0013): see the Params section "Carriers (ASSUMED)".
import FreeCAD as App, re, json, math
doc = App.getDocument("rice_bot_carriers"); P = doc.Params
for f in ("scripts/stage2a-build/lib.py", "scripts/stage2c-build/lib2c.py"):
    exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/" + f).read().replace('App.getDocument("rice_bot")', 'App.getDocument("rice_bot_carriers")'))
V = App.Vector
def cell(a):
    try: return P.getCellFromAlias(a)
    except Exception: return None
def addp(name, val, unit, note):
    c = cell(name)
    if c:
        P.set(c, str(val)); P.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)
res = json.load(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/scripts/layout-search/result_carriers_R258.json"))
# ---------------------------------------------------------------- Params
P.set("A%d" % (max(int(re.sub("[A-Z]", "", u)) for u in P.getUsedCells()) + 2), "'# Carriers (ASSUMED): perfboard carriers, scenario S1 of hardware/wiring/carrier_sizing.py (ADR 0013). Every size below is ASSUMED; verify against the purchased parts")
A = "ASSUMED (carrier_sizing.py / ADR 0013)"
for n, v, u, note in [
    ("stk_lo_L", 111, "mm", "Lower carrier (drive + sensor merged) length along the long axis: " + A),
    ("stk_lo_W", 81, "mm", "Lower carrier width: " + A),
    ("stk_up_L", 87, "mm", "Upper carrier (power) length: " + A),
    ("stk_up_W", 64, "mm", "Upper carrier (power) width: " + A),
    ("cv_L", 69, "mm", "Vacuum carrier length: " + A),
    ("cv_W", 51, "mm", "Vacuum carrier width: " + A),
    ("hub_L", 40, "mm", "CAN hub length: " + A + " (hub size not found; vendor page not read)"),
    ("hub_W", 30, "mm", "CAN hub width: ASSUMED"),
    ("hub_H", 10, "mm", "CAN hub height: ASSUMED"),
    ("hub_pad_h", 5, "mm", "Printed pad under the hub (the search put the hub 5 mm above the plate): ASSUMED"),
    ("cb_socket_h", 8.5, "mm", "Female header height under a module: ASSUMED"),
    ("cb_tail_gap", 2.0, "mm", "Clearance for solder tails / module top to the next board: ASSUMED"),
    ("dk_L", 51.8, "mm", "ESP32-C6-DevKitC-1 length (envelope of the old node boards)"),
    ("dk_W", 25.4, "mm", "DevKit width"), ("dk_H", 12, "mm", "DevKit height incl. USB connector (envelope)"),
    ("sm_L", 22.5, "mm", "ESP32-C6 SuperMini length (envelope)"), ("sm_W", 18, "mm", "SuperMini width"), ("sm_H", 5, "mm", "SuperMini height"),
    ("sn_L", 20, "mm", "SN65HVD230 breakout length (envelope)"), ("sn_W", 15, "mm", "SN65 width"), ("sn_H", 4, "mm", "SN65 height"),
    ("stk_x0", round(res["centers"]["stack"][0] + res["state"]["stack"][0], 2), "mm", "Stack anchor X (world x = stk_x0 - v, v = across the board, 0 at the centre): search result, group turned 90 deg"),
    ("stk_y0", round(res["state"]["stack"][1] - res["centers"]["stack"][0] - 100, 2), "mm", "Stack anchor Y at the -Y end of the lower carrier (world y = stk_y0 + ub, ub = along the long axis from that end)"),
]: addp(n, v, u, note)
addp("stk_z0", "=plate_top_z", "mm", "Lower carrier bottom = base-plate top (a 2 mm pocket under it takes the solder tails)")
addp("stk_riser_h", "=cb_socket_h + dk_H + cb_tail_gap", "mm", "Riser (hex spacer set) between the boards: DevKit on its header + tail gap (derived). 22.5 is not a stock length (use 20 + 2.5 shims)")
addp("stk_up_z", "=stk_z0 + pcb_t + stk_riser_h", "mm", "Upper carrier bottom (derived)")
addp("stk_top", "=stk_up_z + pcb_t + cb_socket_h + dk_H", "mm", "Top of the DevKit on the upper carrier (derived). The search used a 44.2 mm column (top 69.15); the 2 mm tail gap makes it 46.2: still under top_plate_bot")
addp("cv_x0", round(-170 + res["state"]["carvac"][0], 2), "mm", "Vacuum carrier corner X (search box x -170..-101 + shift)")
addp("cv_y0", round(100 + res["state"]["carvac"][1], 2), "mm", "Vacuum carrier corner Y (search box y 100..151 + shift)")
addp("cv_ceiling", "=hang_z", "mm", "Vacuum carrier board top (hangs upside down, parts below): hang_z 69.1 (the search used 71.0)")
addp("hub_x", round(res["state"]["hub"][0] - 40, 2), "mm", "Hub centre X (search: box -60..-20 + shift)")
addp("hub_y", round(res["state"]["hub"][1], 2), "mm", "Hub centre Y")
addp("hub_z", "=plate_top_z + hub_pad_h", "mm", "Hub bottom")
doc.recompute()
print("anchor", P.get("stk_x0"), P.get("stk_y0"))
P.recompute(); doc.recompute()
for c in P.getUsedCells():
    a = P.getAlias(c)
    if a: ALIASES.add(a)

# ---------------------------------------------------------------- remove the old node boards and their keep-outs
OLD = ["SensorNode_ESP32C6", "SensorNode_SN65HVD230", "DriveNode_ESP32C6", "DriveNode_SN65HVD230", "PowerNode_ESP32C6", "PowerNode_SN65HVD230",
       "VacuumNode_ESP32C6mini", "VacuumNode_SN65HVD230", "Antenna_SensorNode", "Antenna_DriveNode", "Antenna_PowerNode"]
for n in OLD:
    o = doc.getObject(n)
    if o: doc.removeObject(n)
env = doc.getObject("Envelopes"); ko = doc.getObject("KeepOuts")
gE = group("Env_Carriers", "Env_Carriers", env); gK = group("KO_Carriers", "KO_Carriers", ko)
for o in list(gE.Group): doc.removeObject(o.Name)
for o in list(gK.Group): doc.removeObject(o.Name)

# ---------------------------------------------------------------- element helpers
COL = dict(board=(0.10, 0.45, 0.20), devkit=(0.10, 0.20, 0.55), hdr=(0.05, 0.05, 0.05), xt=(0.95, 0.80, 0.10), xh=(0.93, 0.90, 0.78),
           gh=(0.75, 0.75, 0.78), term=(0.20, 0.45, 0.85), disc=(0.55, 0.35, 0.15), riser=(0.80, 0.80, 0.85), hub=(0.95, 0.50, 0.10),
           sn=(0.55, 0.15, 0.55), mod=(0.20, 0.55, 0.60))
DS = "hardware/wiring/carrier_sizing.py (ASSUMED size)"
def box(name, grp, frame, a0, a1, b0, b1, zbase, z0, z1, kind, mass, msrc, mat, what, ds=DS, coll="box", keepout=False, upside=False):
    """frame 'stk' (rotated: world x = stk_x0 - b, y = stk_y0 + a), 'cv' (x = cv_x0 + a, y = cv_y0 + b), 'hub' (x = hub_x - hub_L/2 + a ...)."""
    o = doc.addObject("Part::Box", name)
    if frame == "stk":
        o.setExpression(".Placement.Base.x", "Params.stk_x0 - (%s)" % b1); o.setExpression(".Placement.Base.y", "Params.stk_y0 + (%s)" % a0)
        o.setExpression("Length", "%s" % (b1 - b0) + " mm"); o.setExpression("Width", "%s" % (a1 - a0) + " mm")
    else:
        bx, by = ("Params.cv_x0", "Params.cv_y0") if frame == "cv" else ("Params.hub_x - Params.hub_L / 2", "Params.hub_y - Params.hub_W / 2")
        o.setExpression(".Placement.Base.x", "%s + (%s)" % (bx, a0)); o.setExpression(".Placement.Base.y", "%s + (%s)" % (by, b0))
        o.setExpression("Length", "%s mm" % (a1 - a0)); o.setExpression("Width", "%s mm" % (b1 - b0))
    o.setExpression(".Placement.Base.z", "%s + (%s)" % (zbase, z0)); o.setExpression("Height", "%s mm" % (z1 - z0))
    grp.addObject(o); o.recompute()
    o.Label2 = "%s | ASSUMED size and position (ADR 0013 carriers); %s" % (what, ds)
    if not keepout:
        add_physics(o, mass_g=mass, source=msrc, material=mat, datasheet=ds, collision=coll)
        o.Density = mass / (o.Shape.Volume / 1000.0) if o.Shape.Volume > 0 else 0
    vo = o.ViewObject
    if vo:
        vo.ShapeColor = COL.get(kind, (0.5, 0.5, 0.5)); vo.Transparency = 70 if keepout else 0
    return o
def pack(items, start, end, gap=1.5):
    """items: list of (name, length_along, depth, height, kind, mass); returns list of (item, a0, a1)"""
    pos = start; out = []
    for it in items:
        out.append((it, pos, pos + it[1])); pos += it[1] + gap
    assert pos - gap <= end + 1e-6, "edge overflow %.1f > %.1f" % (pos - gap, end)
    return out
CONN = {  # name: (long, depth, height, kind, mass g)  all ASSUMED (carrier_sizing.py)
    "XT30": (10, 10, 15, "xt", 2.0), "XT60": (16, 8, 16, "xt", 5.0), "XH2": (5, 6, 7, "xh", 0.6), "XH3": (7.5, 6, 7, "xh", 0.8), "XH4": (10, 6, 7, "xh", 1.0),
    "XH6": (15, 6, 7, "xh", 1.5), "XH8": (20, 6, 7, "xh", 2.0), "GH4": (6, 5, 4, "gh", 0.3), "SCREW2": (10, 8, 10, "term", 2.0)}
def ci(n): return (n,) + CONN[n]

def carrier(prefix, frame, zbase, L, W, v0, board_note, edges, interior, modules, down=False):
    """One perfboard carrier. Board spans a in [0, L], b in [v0, v0 + W]. down=True: hung board, parts below the board (z negative from zbase)."""
    s = -1 if down else 1
    def zr(h0, h1):   # relative to the board face: for up boards from zbase + pcb_t; for hung boards from zbase - pcb_t downward
        return (zbase_top + s * h0, zbase_top + s * h1)
    objs = []
    zb = zbase
    # board
    zbase_expr = zb
    if down:
        b = box(prefix + "_Board", gE, frame, 0, L, v0, v0 + W, zb, -1.6, 0, "board", 0, "estimate (area x 1.6 mm x 1.85 g/cm3, FR4/perfboard)", "perfboard FR4 1.6 mm", board_note)
    else:
        b = box(prefix + "_Board", gE, frame, 0, L, v0, v0 + W, zb, 0, 1.6, "board", 0, "estimate (area x 1.6 mm x 1.85 g/cm3, FR4/perfboard)", "perfboard FR4 1.6 mm", board_note)
    m = L * W * 1.6 * 1.85e-3; b.Mass = "%g g" % m; b.Density = 1.85
    objs.append(b)
    def put(nm, a0, a1, b0, b1, h0, h1, kind, mass, what, **kw):
        # h0, h1: heights above the board's component face (for hung boards: below)
        if down: z0, z1 = -1.6 - h1, -1.6 - h0
        else: z0, z1 = 1.6 + h0, 1.6 + h1
        o = box(prefix + "_" + nm, gE, frame, a0, a1, b0, b1, zb, z0, z1, kind, mass, "estimate (ASSUMED part, mass typical for the family)", kw.get("mat", "plastic + metal"), what)
        objs.append(o); return o
    # edge connectors: edges = {"-a": [names], "-b": [...], "+b": [...]} packed along each edge
    bm = v0; bM = v0 + W
    def run(side, names):
        if side == "-a": start, end = bm + 14.5, bM - 14.5   # corners stay free for the riser spacers
        else: start, end = 12, L - 7
        items = [ci(n) for n in names]
        for (nm, ln, dp, h, kind, ms), p0, p1 in pack(items, start, end):
            k = "%s%d" % (nm, run.cnt.setdefault(nm, 0) + 1); run.cnt[nm] += 1
            if side == "-a": put(k, 0.5, 0.5 + dp, p0, p1, 0, h, kind, ms, "%s connector on the -a edge" % nm)
            elif side == "-b": put(k, p0, p1, bm + 0.5, bm + 0.5 + dp, 0, h, kind, ms, "%s connector on the -b edge" % nm)
            else: put(k, p0, p1, bM - 0.5 - dp, bM - 0.5, 0, h, kind, ms, "%s connector on the +b edge" % nm)
    run.cnt = {}
    for side, names in edges.items(): run(side, names)
    for nm, (a0, a1, b0, b1, h) in interior.items():
        put(nm, a0, a1, b0, b1, 0, h, "disc", 1.0, "discretes block (R, Q, C), ASSUMED 15 x 10 x 3")
    # modules on female headers
    for nm, (a0, a1, b0, b1, mh, kind, ms, hdr_rows) in modules.items():
        # header strips along the two long sides of the module (2.54 mm wide each)
        for j, (hb0, hb1) in enumerate(hdr_rows):
            put("%s_Header%d" % (nm, j + 1), a0 + 0.5, a1 - 0.5, hb0, hb1, 0, 8.5, "hdr", 0.8, "female header strip under the module (8.5 mm, ASSUMED)")
        put(nm, a0, a1, b0, b1, 8.5, 8.5 + mh, kind, ms, "module on female headers")
    return objs

# ---- lower carrier (drive + sensor merged), parts up from the board; local a = ub (0..111 from the -Y end), b = v (-40.5..40.5)
zlo = "Params.stk_z0"
dk = lambda b0: dict(a0=111 - 51.8, a1=111, b0=b0, b1=b0 + 25.4, mh=12, kind="devkit", ms=8.0)
def mod(a0, a1, b0, b1, mh, kind, ms, hb): return (a0, a1, b0, b1, mh, kind, ms, hb)
low_mod = {
    "DevKit_Drive": mod(111 - 51.8, 111, -27.4, -2.0, 12, "devkit", 8.0, [(-26.9, -24.36), (-4.64, -2.5)]),
    "DevKit_Sensor": mod(111 - 51.8, 111, 2.0, 27.4, 12, "devkit", 8.0, [(2.5, 5.04), (24.36, 26.9)]),
    "SN65_Drive": mod(12, 32, -7.5, 7.5, 4, "sn", 3.0, [(-7.0, -4.46), (4.46, 7.0)]),
    "SN65_Sensor": mod(35, 55, -7.5, 7.5, 4, "sn", 3.0, [(-7.0, -4.46), (4.46, 7.0)]),
}
low = carrier("CarrierLower", "stk", zlo, 111, 81, -40.5, "Lower carrier: drive + sensor nodes merged (S1), 111 x 81 ASSUMED",
              {"-a": ["XT30", "XH8", "XH6"], "-b": ["XH4", "XH4", "XH4", "XH4", "XH2", "XH2", "XH2"], "+b": ["XH6", "XH2", "XH2", "GH4", "GH4"]},
              {"Discretes1": (14, 29, -22, -12, 3), "Discretes2": (14, 29, 12, 22, 3)}, low_mod)
# ---- upper carrier (power), on the riser
zup = "Params.stk_up_z"
up_mod = {
    "DevKit_Power": mod(87 - 51.8, 87, -12.7, 12.7, 12, "devkit", 8.0, [(-12.2, -9.66), (9.66, 12.2)]),
    "SN65_Power": mod(10, 30, -7.5, 7.5, 4, "sn", 3.0, [(-7.0, -4.46), (4.46, 7.0)]),
}
up = carrier("CarrierUpper", "stk", zup, 87, 64, -32, "Upper carrier: power node (S1), 87 x 64 ASSUMED, on the riser above the lower carrier",
             {"-a": ["XT60", "SCREW2"], "-b": ["XH4", "XH4", "XH4", "XH2", "XH2", "XH2"], "+b": ["XH2", "XH2", "XH2", "GH4", "SCREW2"]},
             {"Discretes1": (14, 29, -24, -14, 3), "Discretes2": (14, 29, 14, 24, 3)}, up_mod)
# ---- riser: 4 hex spacers (cylinders) between the boards
for i, (a, b) in enumerate(((3, -30.5), (3, 30.5), (84, -30.5), (84, 30.5))):
    o = doc.addObject("Part::Cylinder", "Riser_%d" % (i + 1)); gE.addObject(o)
    o.setExpression(".Placement.Base.x", "Params.stk_x0 - (%s)" % b); o.setExpression(".Placement.Base.y", "Params.stk_y0 + %s" % a)
    o.setExpression(".Placement.Base.z", "Params.stk_z0 + Params.pcb_t"); o.setExpression("Height", "Params.stk_riser_h"); o.Radius = 2.75
    o.Label2 = "M3 hex spacer (5.5 AF, ASSUMED 22.5 long = 20 + 2.5 shim) between the carriers; screws not modeled | ASSUMED"
    o.recompute()
    add_physics(o, mass_g=1.8, source="estimate (M3 x 22.5 aluminium hex spacer)", material="aluminium", datasheet="generic M3 hex standoff (ASSUMED)", collision="cylinder")
    o.Density = 1.8 / (o.Shape.Volume / 1000.0); o.ViewObject.ShapeColor = COL["riser"]
# ---- vacuum carrier (hung, parts below), board a (x) 0..69, b (y) 0..51
zcv = "Params.cv_ceiling"
vac_mod = {"SuperMini_Vac": mod(35, 57.5, 16, 34, 5, "devkit", 2.0, [(16.5, 19.04), (31.0, 33.5)]),
           "SN65_Vac": mod(40, 60, 36, 49, 4, "sn", 3.0, [(37, 39.5), (45.5, 48)]),
           "INA180_Vac": mod(12, 27, 35, 44.5, 3, "mod", 1.0, [(36, 38.5), (41, 43.5)]),
           "FET_Vac": mod(12, 32, 20, 33.5, 8, "mod", 4.0, [(20.5, 23), (30.5, 33)])}
cvo = carrier("CarrierVac", "cv", zcv, 69, 51, 0, "Vacuum carrier (S1), 69 x 51 ASSUMED, hung from the top plate (parts hang down)",
              {"-a": ["XT30", "XH3"], "-b": ["XH4", "XH2"], "+b": ["GH4"]}, {}, vac_mod, down=True)
# ---- CAN hub (40 x 30 x 10 ASSUMED) with five JST-GH ports on the -Y long edge
hb = box("CanHub", gE, "hub", 0, 40, 0, 30, "Params.hub_z", 0, 10, "hub", 0, "estimate (ASSUMED 20 g: not weighed, vendor page not read)", "PCB + 5 JST-GH ports",
         "Off-the-shelf JST-GH CAN hub (ADR 0013: Holybro 4-port / TBS Lucid 5-port class), size ASSUMED", ds="https://holybro.com (4-port powered CAN hub), https://www.team-blacksheep.com (Lucid DroneCAN splitter): verify size")
hb.Mass = "20 g"; hb.Density = 20 / (hb.Shape.Volume / 1000.0)
for i in range(5):
    box("CanHub_Port%d" % (i + 1), gE, "hub", 3 + i * 7.4, 3 + i * 7.4 + 6, 1, 6, "Params.hub_z", 10, 14, "gh", 0.3, "estimate", "plastic + metal", "JST-GH 4-pin port on the hub (ASSUMED 6 x 5 x 4)")
# ---------------------------------------------------------------- keep-outs
ANT = "DevKit antenna zone (devkit_ant_len x devkit_ant_w), no copper / metal: ASSUMED position at the module end"
def ant(name, frame, zbase, a, b0, z0, z1):
    box(name, gK, frame, a, a + 6.35, b0, b0 + 18, zbase, z0, z1, "disc", 0, "", "", ANT, keepout=True)
ant("Antenna_CarrierLower_Drive", "stk", zlo, 111, -27.4 + 3.7, 1.6 + 8.5 - 0.5, 1.6 + 8.5 + 3)
ant("Antenna_CarrierLower_Sensor", "stk", zlo, 111, 2.0 + 3.7, 1.6 + 8.5 - 0.5, 1.6 + 8.5 + 3)
ant("Antenna_CarrierUpper_Power", "stk", zup, 87, -12.7 + 3.7, 1.6 + 8.5 - 0.5, 1.6 + 8.5 + 3)
ant("Antenna_CarrierVac", "cv", zcv, 57.5, 16 + 2.0, -1.6 - 8.5 - 5 - 3, -1.6 - 8.5 - 5 + 0.5)
for o in gK.Group:
    o.ViewObject.ShapeColor = (0.9, 0.2, 0.2)
doc.recompute()
print("carrier objects:", len(gE.Group), "keepouts:", len(gK.Group))
bad = [o.Name for o in gE.Group + gK.Group if not o.isValid() or o.Shape.isNull()]
print("invalid:", bad)
doc.save()
