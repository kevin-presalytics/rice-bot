# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Single-level alt, step w: foam seals.
# 1. Deletes 4 leftover master objects (Gasket_DuctBin_Outer/_Hole, Gasket_FanInlet_Outer/_Hole): their Cuts were pruned
#    in step a, they still followed master Params and sat inside RiserDuct / TopPlate / WS7040 (no single-level meaning:
#    the blower draws from the fan-box plenum, so there is no fan-inlet seal).
# 2. Models the 3 real seals of the single-level air path as Envelopes/Seals (Part::Cut = outer frame minus opening, all
#    driven by Params), each filling its gap exactly at the INSTALLED thickness gasket_t:
#      Seal_DuctBin    flat duct C outlet (RiserDuct end) <-> bin front wall inlet        (YZ frame, X gap)
#      Seal_FilterLobe fan-box rear lobe <-> bin lobe filter window                        (YZ frame, X gap)
#      Seal_BinRim     bin top rim <-> BinHatch seal rim (main + lobe ring)               (XY ring, Z gap)
#    EPDM closed-cell tape gasket_free_t 1.5 thick, squeezed to gasket_t 1.0 (33 %) in all three gaps. The two X gaps were
#    literal 1 mm before; they now follow gasket_t (RiserDuct sketch, fanbox_lobe_x0).
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/w_seals.py
import FreeCAD as App, re
doc = App.getDocument("rice_bot_carriers"); P = doc.Params

def addp(name, val, unit, note):
    c = P.getCellFromAlias(name)
    if c:
        P.set(c, str(val)); r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        P.set(("D" if col == "B" else "J") + r, "'" + note); return
    r = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)

# ---- 1. leftovers
for n in ("Gasket_DuctBin_Outer", "Gasket_DuctBin_Hole", "Gasket_FanInlet_Outer", "Gasket_FanInlet_Hole"):
    o = doc.getObject(n)
    if o is not None:
        assert not o.InList, (n, [x.Name for x in o.InList])
        doc.removeObject(n)

# ---- params: installed seal thickness drives all three gaps
addp("gasket_free_t", 1.5, "mm", "EPDM closed-cell foam tape, free thickness (BOM B31)")
addp("gasket_t", 1.0, "mm", "Seal gap = installed foam thickness: gasket_free_t squeezed 33 % (duct C-bin, fan-box lobe-bin lobe, bin rim-hatch rim)")
addp("seal_density", 0.2, "g/cm3", "ESTIMATE closed-cell EPDM sponge density (tape product not chosen)")
addp("fanbox_lobe_x0", "=bin_lobe_x0 + gasket_t", "mm", "Fan box rear lobe outer face: bin lobe front face + seal gap")
doc.recompute()
sk = doc.getObject("DuctC_Sketch")
for k, e in list(sk.ExpressionEngine):
    if "Params.bin_x0_sl + 1" in e:
        sk.setExpression(k, e.replace("Params.bin_x0_sl + 1", "Params.bin_x0_sl + Params.gasket_t"))

# ---- 2. seals
env = doc.Envelopes
grp = doc.getObject("Seals")
if grp is None:
    grp = doc.addObject("App::DocumentObjectGroup", "Seals"); env.addObject(grp)
left = [o.Name for o in doc.Objects if o.Name.startswith("Seal_")]     # remove every earlier seal and its operands, dependants first
for _ in range(8):
    for n in list(left):
        o = doc.getObject(n)
        if o is None: left.remove(n); continue
        if not [u for u in o.InList if u.TypeId != "App::DocumentObjectGroup"]: doc.removeObject(n); left.remove(n)
assert not left, left

def box(name, x, y, z, L, W, H):
    b = doc.addObject("Part::Box", name)
    for k, e in (("Length", L), ("Width", W), ("Height", H), (".Placement.Base.x", x), (".Placement.Base.y", y), (".Placement.Base.z", z)):
        b.setExpression(k, e)
    return b

def fuse(name, objs):
    f = doc.addObject("Part::MultiFuse", name); f.Shapes = objs; f.Refine = True; return f

def seal(name, outer, hole, label2):
    c = doc.addObject("Part::Cut", name); c.Base = outer; c.Tool = hole; c.Refine = True
    c.Label2 = label2; grp.addObject(c)
    return c

# duct C outlet <-> bin front wall: frame = duct C end face (outer) minus the bin inlet / duct bore, X gap gasket_t
o = box("Seal_DuctBin_Outer", "Params.bin_x0_sl", "Params.bin_y0_sl", "Params.duct_c_bot",
        "Params.gasket_t", "Params.duct_c_y1 - Params.bin_y0_sl", "Params.bin_top_sl - Params.duct_c_bot")
h = box("Seal_DuctBin_Hole", "Params.bin_x0_sl - 1", "Params.bin_y0_sl + Params.bin_wall", "Params.duct_c_bot + Params.wall",
        "Params.gasket_t + 2", "Params.duct_c_y1 - Params.wall - (Params.bin_y0_sl + Params.bin_wall)", "Params.top_plate_bot - 2 * Params.wall - Params.duct_c_bot")
s1 = seal("Seal_DuctBin", o, h, "EPDM foam seal, flat duct C outlet to bin front wall (gasket_t installed; tape gasket_free_t). Estimate, product not chosen")
# fan-box lobe <-> bin lobe filter window: frame = overlap of the two faces minus the filter window
o = box("Seal_FilterLobe_Outer", "Params.bin_lobe_x0", "Params.fanbox_lobe_y0", "Params.bin_floor_sl",
        "Params.gasket_t", "Params.bin_lobe_y1 - Params.fanbox_lobe_y0", "Params.bin_top_sl - Params.bin_floor_sl")
h = box("Seal_FilterLobe_Hole", "Params.bin_lobe_x0 - 1", "Params.bin_y1_sl + Params.bin_wall", "Params.filter_win_z0",
        "Params.gasket_t + 2", "Params.bin_lobe_y1 - 3 * Params.bin_wall - Params.bin_y1_sl", "Params.filter_win_z1 - Params.filter_win_z0")
s2 = seal("Seal_FilterLobe", o, h, "EPDM foam seal, fan-box rear lobe to bin lobe filter window (gasket_t installed). Estimate, product not chosen")
# bin rim <-> hatch seal rim: ring = bin outline (main + lobe) minus the bin cavities, Z gap gasket_t on top of the bin
z, H = "Params.bin_top_sl", "Params.gasket_t"
om = box("Seal_BinRim_OuterMain", "Params.bin_x1_sl", "Params.bin_y0_sl", z, "Params.bin_x0_sl - Params.bin_x1_sl", "Params.bin_y1_sl - Params.bin_y0_sl", H)
ol = box("Seal_BinRim_OuterLobe", "Params.bin_lobe_x1", "Params.bin_y1_sl - Params.bin_wall", z,
         "Params.bin_lobe_x0 - Params.bin_lobe_x1", "Params.bin_lobe_y1 - Params.bin_y1_sl + Params.bin_wall", H)
hm = box("Seal_BinRim_HoleMain", "Params.bin_x1_sl + Params.bin_wall", "Params.bin_y0_sl + Params.bin_wall", z + " - 1",
         "Params.bin_x0_sl - Params.bin_x1_sl - 2 * Params.bin_wall", "Params.bin_y1_sl - Params.bin_y0_sl - 2 * Params.bin_wall", H + " + 2")
hl = box("Seal_BinRim_HoleLobe", "Params.bin_lobe_x1 + Params.bin_wall", "Params.bin_y1_sl - Params.bin_wall - 1", z + " - 1",
         "Params.bin_lobe_x0 - Params.bin_lobe_x1 - 2 * Params.bin_wall", "Params.bin_lobe_y1 - Params.bin_y1_sl + 1", H + " + 2")
s3 = seal("Seal_BinRim", fuse("Seal_BinRim_Outer", [om, ol]), fuse("Seal_BinRim_Hole", [hm, hl]),
          "EPDM foam seal, bin top rim to BinHatch seal rim (gasket_t installed). Estimate, product not chosen")
doc.recompute()

for s in (s1, s2, s3):
    for x in s.OutListRecursive: x.ViewObject.Visibility = False
    s.ViewObject.ShapeColor = (0.15, 0.15, 0.15, 0.0)
    for t, p in (("App::PropertyMass", "Mass"), ("App::PropertyString", "MassSource"), ("App::PropertyString", "Material"),
                 ("App::PropertyFloat", "Density"), ("App::PropertyString", "Datasheet"), ("App::PropertyEnumeration", "SimCollision")):
        if p not in s.PropertiesList: s.addProperty(t, p, "Physics")
    rho = float(P.get("seal_density"))
    s.Mass = App.Units.Quantity("%.4f g" % (s.Shape.Volume / 1000.0 * rho))
    s.Density = rho
    s.MassSource = "estimate (closed-cell EPDM sponge ~%.2f g/cm3 x modeled volume; tape product not chosen)" % rho
    s.Material = "EPDM closed-cell foam tape, %.1f mm free, installed at %.1f mm" % (float(P.get("gasket_free_t")), float(P.get("gasket_t")))
    s.Datasheet = "none published (generic part, product not chosen)"
    s.SimCollision = ["mesh", "box", "cylinder", "none"]; s.SimCollision = "none"
doc.recompute()
bad = [o.Name for o in doc.Objects if not o.isValid()]
print("invalid", bad)
for s in (s1, s2, s3):
    b = s.Shape.BoundBox
    print(s.Name, "solids", len(s.Shape.Solids), "vol %.1f" % s.Shape.Volume, "mass %.2f g" % s.Mass.getValueAs("g").Value,
          [round(v, 2) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)])
for n in ("RiserDuct", "FanBox", "BinHatch"):
    b = doc.getObject(n).Shape.BoundBox; print(n, [round(v, 2) for v in (b.XMin, b.XMax, b.ZMin, b.ZMax)], doc.getObject(n).isValid())
if not bad:
    doc.save(); print("saved")
