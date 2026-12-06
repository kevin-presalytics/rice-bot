# Stage 2b: Bin (tub with inlet, flap ledge and floor grille), FilterFrame, BinLid, and the bought placeholders
# (filter sheet, inlet flap, duct gasket, fan-inlet gasket).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/b_plate_E.py").read())
grp_v = doc.getObject("Printed_Vacuum")
env_v = doc.getObject("Env_Vacuum")
for n in ["BinLid", "FilterFrame", "Bin"]:
    o = doc.getObject(n)
    if o: o.removeObjectsFromDocument(); doc.removeObject(n)
for n in ["Gasket_DuctBin", "Gasket_DuctBin_Outer", "Gasket_DuctBin_Hole", "Gasket_FanInlet", "Gasket_FanInlet_Outer", "Gasket_FanInlet_Hole", "FilterSheet", "InletFlap"]:
    if doc.getObject(n): doc.removeObject(n)

BX0, BX1 = "bin_x_front - bin_len", "bin_x_front"
IN = "bin_wall"
# ---------------- Bin ----------------
b = body("Bin", grp_v, "Printed PETG debris bin, lifts out through the top behind the lidar. Inlet in the front wall (sliding "
         "gasket seal to the Duct flange), hanging flap against fall-back, floor grille over the fan inlet under the filter")
pB = datum(b, "BinBottom", "XY_Plane", E("bin_bottom"))
pF = datum(b, "BinFloorTop", "XY_Plane", E("bin_bottom + bin_wall"))
pL = datum(b, "LedgeBottom", "XY_Plane", E("duct_top"))
pI = datum(b, "InletFace", "YZ_Plane", E("bin_x_front"))
s = sketch(b, "BinShellSketch", pB); rect2(s, E(BX0), E(BX1), E("-bin_width / 2"), E("bin_width / 2"))
pad(b, "BinShell", s, E("bin_top - lid_t - bin_bottom"))
s = sketch(b, "CavitySketch", pF); rect2(s, E(BX0 + " + bin_wall"), E(BX1 + " - bin_wall"), E("-(bin_width / 2 - bin_wall)"), E("bin_width / 2 - bin_wall"))
pocket(b, "Cavity", s, through=True, reversed=True)
s = sketch(b, "InletSketch", pI); rect2(s, E("-duct_in_w / 2"), E("duct_in_w / 2"), E("duct_bottom + duct_wall"), E("duct_top - duct_wall"))
pocket(b, "Inlet", s, E("bin_wall + 1"))
s = sketch(b, "FloorGrilleSketch", pB)
for i in range(4):
    x0 = "grille_x0 + %d * (grille_slot + grille_rib)" % i
    rect2(s, E(x0), E(x0 + " + grille_slot"), E("-grille_hw"), E("grille_hw"))
pocket(b, "FloorGrille", s, E("bin_wall + 1"), reversed=True)
s = sketch(b, "FlapLedgeSketch", pL)
rect2(s, E(BX1 + " - bin_wall - flap_ledge"), E(BX1 + " - bin_wall + 0.5"), E("-(bin_width / 2 - bin_wall + 0.5)"), E("bin_width / 2 - bin_wall + 0.5"))
pad(b, "FlapLedge", s, E("duct_wall"))
doc.recompute(); binb = b

# ---------------- FilterFrame ----------------
b = body("FilterFrame", grp_v, "Printed PETG frame: presses the filter sheet onto the bin floor grille; lifts out with the bin")
pFr = datum(b, "FrameBottom", "XY_Plane", E("bin_bottom + bin_wall + filter_t"))
GX1 = "grille_x0 + 4 * grille_slot + 3 * grille_rib"
s = sketch(b, "FrameSketch", pFr)
rect2(s, E("filter_x0"), E("filter_x1"), E("-filter_hw"), E("filter_hw"))
rect2(s, E("grille_x0"), E(GX1), E("-grille_hw"), E("grille_hw"))
pad(b, "Frame", s, E("filter_frame_t"))
s = sketch(b, "CrossRibSketch", pFr); rect2(s, E("grille_x0 - 1"), E(GX1 + " + 1"), E("-grille_rib / 2"), E("grille_rib / 2"))
pad(b, "CrossRib", s, E("filter_frame_t"))
doc.recompute(); frame = b

# ---------------- BinLid ----------------
b = body("BinLid", grp_v, "Printed PETG bin lid with a locating lip and a pull tab (top <= max_part_z)")
pLb = datum(b, "LidBottom", "XY_Plane", E("bin_top - lid_t"))
pLt = datum(b, "LidTop", "XY_Plane", E("bin_top"))
s = sketch(b, "LidSketch", pLb); rect2(s, E(BX0), E(BX1), E("-bin_width / 2"), E("bin_width / 2"))
pad(b, "LidPlate", s, E("lid_t"))
s = sketch(b, "LidLipSketch", pLb)
o = "(bin_wall + fit_clear)"; i_ = "(bin_wall + fit_clear + duct_wall)"
rect2(s, E(BX0 + " + " + o), E(BX1 + " - " + o), E("-(bin_width / 2 - %s)" % o), E("bin_width / 2 - %s" % o))
rect2(s, E(BX0 + " + " + i_), E(BX1 + " - " + i_), E("-(bin_width / 2 - %s)" % i_), E("bin_width / 2 - %s" % i_))
pad(b, "LocatingLip", s, E("lid_lip_h"), reversed=True)
s = sketch(b, "PullTabSketch", pLt); rect2(s, E("bin_x_front - bin_len / 2 - 12"), E("bin_x_front - bin_len / 2 + 12"), E("-3"), E("3"))
pad(b, "PullTab", s, E("pull_tab_h"))
doc.recompute(); lid = b

for o in (binb, frame, lid):
    printed_physics(o)

# ---------------- bought placeholders ----------------
def box(name, L, W, H, x, y, z, label2):
    o = doc.addObject("Part::Box", name)
    for p, e in (("Length", L), ("Width", W), ("Height", H), (".Placement.Base.x", x), (".Placement.Base.y", y), (".Placement.Base.z", z)):
        o.setExpression(p, E(e))
    o.Label2 = label2
    return o
def cyl(name, d, H, x, y, z):
    o = doc.addObject("Part::Cylinder", name)
    for p, e in (("Radius", "(%s) / 2" % d), ("Height", H), (".Placement.Base.x", x), (".Placement.Base.y", y), (".Placement.Base.z", z)):
        o.setExpression(p, E(e))
    return o
fs = box("FilterSheet", "filter_x1 - filter_x0", "2 * filter_hw", "filter_t", "filter_x0", "-filter_hw", "bin_bottom + bin_wall",
         "Filter sheet PLACEHOLDER 1.5 mm (polyester felt or foam, to be chosen)")
fl = box("InletFlap", "flap_t", "duct_in_w + 1", "duct_top - (duct_bottom + duct_wall) - 0.3", "bin_x_front - bin_wall - flap_t",
         "-(duct_in_w + 1) / 2", "duct_bottom + duct_wall + 0.3", "Inlet flap PLACEHOLDER 0.5 mm silicone/mylar, glued under the flap ledge; airflow swings it open")
g1 = box("Gasket_DuctBin_Outer", "gasket_t", "bin_width - 1", "duct_top - bin_bottom", "bin_x_front", "-(bin_width - 1) / 2", "bin_bottom", "")
g2 = box("Gasket_DuctBin_Hole", "gasket_t + 2", "duct_in_w", "duct_in_h", "bin_x_front - 1", "-duct_in_w / 2", "duct_bottom + duct_wall", "")
gd = doc.addObject("Part::Cut", "Gasket_DuctBin"); gd.Base = g1; gd.Tool = g2
gd.Label2 = "Foam gasket PLACEHOLDER 1.5 mm between the Duct flange and the bin front wall (sliding seal, bin lifts out)"
c1 = cyl("Gasket_FanInlet_Outer", "fan_gasket_od", "gasket_t", "fan_x", "fan_y", "fan_z + fan_H")
c2 = cyl("Gasket_FanInlet_Hole", "fan_inlet_dia + 4", "gasket_t + 2", "fan_x", "fan_y", "fan_z + fan_H - 1")
gf = doc.addObject("Part::Cut", "Gasket_FanInlet"); gf.Base = c1; gf.Tool = c2
gf.Label2 = "Foam gasket ring PLACEHOLDER 1.5 mm on the fan top around the inlet; the bin floor presses on it"
for o in (fs, fl, gd, gf):
    env_v.addObject(o)
for o in (g1, g2, c1, c2):
    o.Visibility = False
doc.recompute()
FOAM = "estimate (placeholder: foam ~0.15 g/cm3 x modeled volume, product not chosen)"
for o, alias, mat, src in ((fs, "filter_sheet_m", "polyester felt filter (placeholder)", "estimate (placeholder: felt ~0.15 g/cm3, product not chosen)"),
                           (fl, "flap_m", "silicone sheet 0.5 mm (placeholder)", "estimate (placeholder: silicone 1.2 g/cm3, product not chosen)"),
                           (gd, "gasket_duct_m", "EPDM closed-cell foam tape (placeholder)", FOAM),
                           (gf, "gasket_fan_m", "EPDM closed-cell foam tape (placeholder)", FOAM)):
    add_physics(o, source=src, material=mat, datasheet="none published (generic part, product not chosen)", collision="box" if o.TypeId == "Part::Box" else "mesh",
                mass_expr="Params.%s * 1 g" % alias, density_expr="Params.%s / .Shape.Volume * 1000" % alias)
doc.recompute()
for o in (binb, frame, lid):
    print(o.Name, "valid", o.Shape.isValid(), "solids", len(o.Shape.Solids), "vol cm3 %.1f" % (o.Shape.Volume / 1000), o.Shape.BoundBox, "issues", check_body(o))
for o in (fs, fl, gd, gf):
    print(o.Name, o.Shape.isValid(), round(o.Shape.Volume, 1), o.Shape.BoundBox)
