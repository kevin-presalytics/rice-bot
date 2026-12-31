# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Carriers variant, perfboard update: rebuild the carrier envelopes from the hole-level layouts (cad/alt-carriers/carriers_layout.json,
# boards A lower 111.8 x 86.4, B upper 101.6 x 76.2, C vacuum 86.4 x 55.9). Replaces cb_carriers.py's carriers (the hub stays).
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/cb2_perfboard.py     (backup first; idempotent)
# Frames (see README): 'stk' world x = stk_x0 - b, y = stk_y0 + a  (a along the long axis, b across, 0 = centre line);
#   JSON (x right, y down, component side up)  ->  a = L_A - (x + ox), b = (y + oy) - W_A / 2   (a 180 deg turn of the picture: antenna end at +a)
#   'cv'  hung board, parts below: JSON viewed from below; CV_ROT180 turns it so the parts side faces +Y (a = L - x, b = W - y)
# EVERY SIZE / HEIGHT here is ASSUMED (JSON heights are ASSUMED by the carrier design; mating-plug and USB keep-outs are ASSUMED).
import FreeCAD as App, re, json, math
doc = App.getDocument("rice_bot_carriers"); P = doc.Params
for f in ("scripts/stage2a-build/lib.py", "scripts/stage2c-build/lib2c.py"):
    exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/" + f).read().replace('App.getDocument("rice_bot")', 'App.getDocument("rice_bot_carriers")'))
V = App.Vector
W_ = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/"
J = json.load(open(W_ + "cad/alt-carriers/carriers_layout.json"))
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
A_ = "ASSUMED (perfboard layouts A/B/C, carriers_layout.json)"
# ---- positions / sizes (the layout-search placement of the stack, see README: other groups keep their R 258 positions)
STK_X0, STK_Y0 = CFG["stk_x0"], CFG["stk_y0"]
for n, v, u, note in [
    ("stk_lo_L", J["A"]["size_x"], "mm", "Carrier A (lower: drive + sensor DevKits) length along the long axis: " + A_),
    ("stk_lo_W", J["A"]["size_y"], "mm", "Carrier A width: " + A_),
    ("stk_up_L", J["B"]["size_x"], "mm", "Carrier B (upper: power DevKit) length: " + A_),
    ("stk_up_W", J["B"]["size_y"], "mm", "Carrier B width: " + A_),
    ("stk_up_ox", CFG["ox"], "mm", "B offset along A's JSON x (grid multiple of 2.54): antenna ends aligned"),
    ("stk_up_oy", CFG["oy"], "mm", "B offset along A's JSON y (grid multiple of 2.54): keeps the 4 risers on free A grid holes"),
    ("cv_L", J["C"]["size_x"], "mm", "Vacuum carrier C length: " + A_),
    ("cv_W", J["C"]["size_y"], "mm", "Vacuum carrier C width: " + A_),
    ("cb_tail_gap", 3.0, "mm", "Underside clearance for solder tails and wires (A: pocket in the base plate; B: gap above the tallest part of A): >= 3 per the carrier design"),
    ("stk_x0", STK_X0, "mm", "Stack centre-line X (world x = stk_x0 - b): moved +2.5 mm against the R 258 value -193.87 so the wider board (86.4) keeps 2.8 mm to the wall (shell_in_r)"),
    ("stk_y0", STK_Y0, "mm", "Stack Y at the -Y end of carrier A (world y = stk_y0 + a)"),
    ("cv_x0", CFG["cv_x0"], "mm", "Vacuum carrier C corner X (board spans cv_x0 .. cv_x0 + cv_L)"),
    ("cv_y0", CFG["cv_y0"], "mm", "Vacuum carrier C corner Y (board spans cv_y0 .. cv_y0 + cv_W)"),
]: addp(n, v, u, note)
doc.recompute(); P.recompute(); doc.recompute()
for c in P.getUsedCells():
    a = P.getAlias(c)
    if a: ALIASES.add(a)
LA, WA = J["A"]["size_x"], J["A"]["size_y"]
OX, OY = CFG["ox"], CFG["oy"]
CV_ROT180 = CFG["cv_rot180"]
LC, WC = J["C"]["size_x"], J["C"]["size_y"]
# ---- clear the old carrier objects (keep the hub and the Pi USB-C keep-out)
env = doc.getObject("Envelopes"); ko = doc.getObject("KeepOuts")
gE = group("Env_Carriers", "Env_Carriers", env); gK = group("KO_Carriers", "KO_Carriers", ko)
for o in list(gE.Group):
    if not o.Name.startswith("CanHub"): doc.removeObject(o.Name)
for o in list(gK.Group):
    if o.Name != "PiUSBC_PowerCable": doc.removeObject(o.Name)
COL = dict(board=(0.10, 0.45, 0.20), devkit=(0.10, 0.20, 0.55), hdr=(0.05, 0.05, 0.05), gh=(0.75, 0.75, 0.78), xh=(0.93, 0.90, 0.78),
           disc=(0.55, 0.35, 0.15), riser=(0.80, 0.80, 0.85), sn=(0.55, 0.15, 0.55), mod=(0.20, 0.55, 0.60))
DS = "hardware/wiring/perfboard (carriers_layout.json, ASSUMED heights)"
def box(name, grp, frame, a0, a1, b0, b1, zbase, z0, z1, kind, mass, msrc, mat, what, ds=DS, coll="box", keepout=False):
    o = doc.addObject("Part::Box", name)
    if frame == "stk":
        o.setExpression(".Placement.Base.x", "Params.stk_x0 - (%s)" % repr(round(b1, 3))); o.setExpression(".Placement.Base.y", "Params.stk_y0 + (%s)" % repr(round(a0, 3)))
    else:
        o.setExpression(".Placement.Base.x", "Params.cv_x0 + (%s)" % repr(round(a0, 3))); o.setExpression(".Placement.Base.y", "Params.cv_y0 + (%s)" % repr(round(b0, 3)))
    if frame == "stk":
        o.setExpression("Length", "%s mm" % repr(round(b1 - b0, 3))); o.setExpression("Width", "%s mm" % repr(round(a1 - a0, 3)))
    else:
        o.setExpression("Length", "%s mm" % repr(round(a1 - a0, 3))); o.setExpression("Width", "%s mm" % repr(round(b1 - b0, 3)))
    o.setExpression(".Placement.Base.z", "%s + (%s)" % (zbase, repr(round(z0, 3)))); o.setExpression("Height", "%s mm" % repr(round(z1 - z0, 3)))
    grp.addObject(o); o.recompute()
    o.Label2 = "%s | ASSUMED size and position (perfboard carriers); %s" % (what, ds)
    if not keepout:
        add_physics(o, mass_g=mass, source=msrc, material=mat, datasheet=ds, collision=coll)
        o.Density = mass / (o.Shape.Volume / 1000.0) if (o.Shape.Volume > 0 and mass) else 0
    vo = o.ViewObject
    if vo:
        vo.ShapeColor = COL.get(kind, (0.5, 0.5, 0.5)); vo.Transparency = 70 if keepout else 0
    return o
MASS = {"GH4": 0.3, "XH2": 0.6, "XH3": 0.8, "XH4": 1.0, "XH5": 1.2, "XH6": 1.5, "XH8": 2.0}
EST = "estimate (ASSUMED part, mass typical for the family)"
SOCK, SN_L, SN_W = 8.5, 20.0, 15.0     # female header height (cb_socket_h), SN65 breakout envelope (sn_L x sn_W, ASSUMED)
def mapper(frame, which):
    """JSON rect (x1, x2, y1, y2) -> frame rect (a0, a1, b0, b1)."""
    if frame == "stk":
        ox, oy = (0, 0) if which == "A" else (OX, OY)
        return lambda x1, x2, y1, y2: (LA - (x2 + ox), LA - (x1 + ox), (y1 + oy) - WA / 2, (y2 + oy) - WA / 2)
    if CV_ROT180: return lambda x1, x2, y1, y2: (LC - x2, LC - x1, WC - y2, WC - y1)
    return lambda x1, x2, y1, y2: (x1, x2, y1, y2)
def carrier(prefix, which, frame, zbase, down=False):
    d = J[which]; M = mapper(frame, which); s = -1 if down else 1
    L, W = d["size_x"], d["size_y"]
    def z(h0, h1):
        return (-1.6 - h1, -1.6 - h0) if down else (1.6 + h0, 1.6 + h1)
    out = []
    # board (frame rect of the whole board)
    a0, a1, b0, b1 = M(0, L, 0, W)
    zb = (-1.6, 0) if down else (0, 1.6)
    b = box(prefix + "_Board", gE, frame, a0, a1, b0, b1, zbase, zb[0], zb[1], "board", 0, "estimate (area x 1.6 mm x 1.85 g/cm3, FR4/perfboard)", "perfboard FR4 1.6 mm",
            "%s: %s x %s perfboard (hole-level layout %s)" % (prefix, L, W, which))
    b.Mass = "%g g" % (L * W * 1.6 * 1.85e-3); b.Density = 1.85; out.append(b)
    cnt = {}
    for it in d["items"]:
        x1, x2, y1, y2, h, kind, ref, label = it["x1"], it["x2"], it["y1"], it["y2"], it["h_above_board"], it["kind"], it["ref"], it["label"]
        tail = label.split()[-1]
        what = "%s %s" % (ref, label)
        if kind == "dk":
            nm = ("DevKit_" if "DevKitC" in label else "SuperMini_") + re.search(r"\((.*?)\)", label).group(1).capitalize().replace("Vacuum", "Vac")
            long_x = (x2 - x1) >= (y2 - y1)
            if long_x: strips = [(x1 + 0.5, x2 - 0.5, y1 + 0.5, y1 + 0.5 + 2.54), (x1 + 0.5, x2 - 0.5, y2 - 0.5 - 2.54, y2 - 0.5)]
            else: strips = [(x1 + 0.5, x1 + 0.5 + 2.54, y1 + 0.5, y2 - 0.5), (x2 - 0.5 - 2.54, x2 - 0.5, y1 + 0.5, y2 - 0.5)]
            for j, sr in enumerate(strips):
                r = M(*sr); zz = z(0, SOCK)
                o = box("%s_%s_Header%d" % (prefix, nm, j + 1), gE, frame, r[0], r[1], r[2], r[3], zbase, zz[0], zz[1], "hdr", 0.8, EST, "plastic + metal", "female header strip under %s (8.5 mm, ASSUMED)" % ref)
                out.append(o)
            r = M(x1, x2, y1, y2); zz = z(SOCK, h)
            o = box("%s_%s" % (prefix, nm), gE, frame, r[0], r[1], r[2], r[3], zbase, zz[0], zz[1], "devkit", 8.0 if "DevKitC" in label else 2.0, EST, "PCB + components", what + " on female headers"); out.append(o)
        elif kind == "mod" and "SN65" in label:
            nm = "SN65_" + re.search(r"\((.*?)\)", label).group(1).capitalize().replace("Vacuum", "Vac")
            for j, sr in enumerate([(x1, x2, y1, y1 + 2.54), (x1, x2, y2 - 2.54, y2)]):
                r = M(*sr); zz = z(0, SOCK)
                out.append(box("%s_%s_Header%d" % (prefix, nm, j + 1), gE, frame, r[0], r[1], r[2], r[3], zbase, zz[0], zz[1], "hdr", 0.8, EST, "plastic + metal", "female header strip under %s (8.5 mm, ASSUMED)" % ref))
            xc, yc = (x1 + x2) / 2, (y1 + y2) / 2; r = M(xc - SN_L / 2, xc + SN_L / 2, yc - SN_W / 2, yc + SN_W / 2); zz = z(SOCK, h)
            out.append(box("%s_%s" % (prefix, nm), gE, frame, r[0], r[1], r[2], r[3], zbase, zz[0], zz[1], "sn", 3.0, EST, "PCB + components", what + " (20 x 15 breakout envelope, ASSUMED) on female headers"))
        else:
            if kind == "con":
                k = tail; cnt[k] = cnt.get(k, 0) + 1; nm = "%s%d" % (k, cnt[k]); ms = MASS.get(k, 1.0); colr = "gh" if k.startswith("GH") else "xh"
            elif kind == "mod": nm = ref.split("_")[1]; ms = 0.5; colr = "mod"
            else: nm = ref.split("_")[1]; ms = 0.3; colr = "disc"
            r = M(x1, x2, y1, y2); zz = z(0, h)
            out.append(box("%s_%s" % (prefix, nm), gE, frame, r[0], r[1], r[2], r[3], zbase, zz[0], zz[1], colr, ms, EST, "plastic + metal" if kind == "con" else "components", what))
    return out, M
zlo, zup, zcv = "Params.stk_z0", "Params.stk_up_z", "Params.cv_ceiling"
low, MA = carrier("CarrierLower", "A", "stk", zlo)
up, MB = carrier("CarrierUpper", "B", "stk", zup)
# ---- risers (M2 hex standoffs, envelope 4.0 dia): B corner holes mapped onto free A holes; positions in A's JSON frame (x, y)
RIS = [(2.54, 5.08), (99.06, 5.08), (2.54, 76.2), (99.06, 71.12)]
for i, (x, y) in enumerate(RIS):
    a, b = LA - x, y - WA / 2
    o = doc.addObject("Part::Cylinder", "Riser_%d" % (i + 1)); gE.addObject(o)
    o.setExpression(".Placement.Base.x", "Params.stk_x0 - (%s)" % repr(round(b, 3))); o.setExpression(".Placement.Base.y", "Params.stk_y0 + %s" % repr(round(a, 3)))
    o.setExpression(".Placement.Base.z", "Params.stk_z0 + Params.pcb_t"); o.setExpression("Height", "Params.stk_riser_h"); o.Radius = 2.0
    o.Label2 = "M2 hex standoff (4.0 AF, ASSUMED length = Params.stk_riser_h 23.5 = 20.5 tallest part + 3 clearance; not a stock length: 25 mm stock gives +1.5) between carriers A and B | ASSUMED"
    o.recompute()
    add_physics(o, mass_g=1.8, source="estimate (M2 x 23.5 aluminium hex spacer)", material="aluminium", datasheet="generic M2 hex standoff (ASSUMED)", collision="cylinder")
    o.Density = 1.8 / (o.Shape.Volume / 1000.0); o.ViewObject.ShapeColor = COL["riser"]
vac, MC = carrier("CarrierVac", "C", "cv", zcv, down=True)
# ---------------------------------------------------------------- keep-outs: antenna overhang (6.35 mm past the pin-1 end, PETG passes RF) and USB cable (25 mm beyond the USB end)
ANT = "DevKit antenna overhang (6.35 mm past the PCB end, no copper / metal): ASSUMED pin-1 end = antenna end"
USB = "USB-C cable keep-out: 25 mm (ASSUMED) beyond the USB end, 16 mm wide, 12 mm tall"
def ko_box(name, frame, zbase, M, rect, z0, z1, what, down=False):
    r = M(*rect)
    return box(name, gK, frame, r[0], r[1], r[2], r[3], zbase, z0, z1, "disc", 0, "", "", what, keepout=True)
for prefix, which, frame, zbase, M in (("CarrierLower", "A", "stk", zlo, MA), ("CarrierUpper", "B", "stk", zup, MB)):
    for it in J[which]["items"]:
        if it["kind"] != "dk": continue
        x1, x2, y1, y2 = it["x1"], it["x2"], it["y1"], it["y2"]; nm = re.search(r"\((.*?)\)", it["label"]).group(1).capitalize(); yc = (y1 + y2) / 2
        ko_box("Antenna_%s_%s" % (prefix, nm), frame, zbase, M, (x1 - 6.35, x1, yc - 9, yc + 9), 1.6 + SOCK - 0.5, 1.6 + SOCK + 3, ANT)
        ko_box("USB_%s_%s" % (prefix, nm), frame, zbase, M, (x2, x2 + 25, yc - 8, yc + 8), 1.6 + SOCK, 1.6 + SOCK + 12, USB)
# vacuum carrier: SuperMini (ceramic antenna on the board, no overhang): pin-1 end = antenna end = y1 end (user rule), USB end = y2 end; the antenna zone is 6.35 mm beyond the y1 end
# (reaches 0.76 mm past the board edge), the USB cable keep-out 25 mm beyond the y2 end. Hung: parts and keep-outs below the board.
for it in J["C"]["items"]:
    if it["kind"] != "dk": continue
    x1, x2, y1, y2 = it["x1"], it["x2"], it["y1"], it["y2"]; xc = (x1 + x2) / 2
    ko_box("Antenna_CarrierVac", "cv", zcv, MC, (xc - 9, xc + 9, y1 - 6.35, y1), -1.6 - SOCK - 5 - 3, -1.6 - SOCK - 5 + 0.5, "SuperMini antenna zone (6.35 mm beyond the y1 = pin-1 end): ASSUMED")
    ko_box("USB_CarrierVac_Vac", "cv", zcv, MC, (xc - 8, xc + 8, y2, y2 + 25), -1.6 - SOCK - 12, -1.6 - SOCK + 0.0, USB + " (SuperMini USB end = y2 end, ASSUMED)")
for o in gK.Group:
    o.ViewObject.ShapeColor = (0.9, 0.2, 0.2) if o.Name.startswith(("Antenna", "PiUSB")) else (0.95, 0.6, 0.1)
doc.recompute()
bad = [o.Name for o in gE.Group + gK.Group if not o.isValid() or o.Shape.isNull()]
print("carrier objects:", len(gE.Group), "keepouts:", len(gK.Group), "invalid:", bad)
doc.save()
