# Stage 2b: lower power shelf over the Qi coil, vacuum-node carrier, and the base-plate holes they and the
# nozzle bridge need.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/b_plate_E.py").read())
grp_c = doc.getObject("Printed_Chassis")
for n in ["PowerShelf", "VacNodeMount"]:
    o = doc.getObject(n)
    if o: o.removeObjectsFromDocument(); doc.removeObject(n)

LEGS = [("shelf_leg1_x", "shelf_leg1_y"), ("shelf_leg2_x", "shelf_leg2_y"), ("shelf_leg3_x", "shelf_leg3_y")]
# ---------------- PowerShelf ----------------
b = body("PowerShelf", grp_c, "Printed PETG lower power shelf over the Qi coil (top = lower_shelf_top, 12 mm above the coil). "
         "Carries the Qi board, INA226, D36V28F5; cradle rails lift the Charger 25 Click and D36V50F5_B. 3 legs with M3 inserts "
         "(screws from below, >= 10 mm from the coil) + 1 plain rest post")
pP = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
pB = datum(b, "ShelfBottom", "XY_Plane", E("lower_shelf_top - shelf_t"))
pT = datum(b, "ShelfTop", "XY_Plane", E("lower_shelf_top"))
s = sketch(b, "ShelfRearSketch", pB); rect2(s, E("shelf_rear_x0"), E("shelf_rear_x1"), E("shelf_rear_y0"), E("shelf_rear_y1"))
pad(b, "ShelfRear", s, E("shelf_t"))
s = sketch(b, "ShelfFrontSketch", pB); rect2(s, E("shelf_rear_x1 - 1"), E("shelf_front_x1"), E("shelf_front_y0"), E("shelf_front_y1"))
pad(b, "ShelfFront", s, E("shelf_t"))
s = sketch(b, "ShelfCornerSketch", pB); rect2(s, E("shelf_corner_x0"), E("shelf_rear_x1"), E("shelf_corner_y0"), E("shelf_rear_y0 + 1"))
pad(b, "ShelfCorner", s, E("shelf_t"))
s = sketch(b, "LegSketch", pP)
for x, y in LEGS + [("shelf_rest_x", "shelf_rest_y")]: circle(s, E(x), E(y), E("shelf_leg_dia"))
pad(b, "Legs", s, E("lower_shelf_top - shelf_t - plate_top_z"))
s = sketch(b, "LegInsertSketch", pP)
for x, y in LEGS: circle(s, E(x), E(y), E("insert_dia"))
pocket(b, "LegInserts", s, E("insert_len"), reversed=True)
# cradle rails: charger 25 Click over the Qi board, D36V50F5_B over the INA226
s = sketch(b, "ChargerRailSketch", pT)
cx0, cx1 = "charger_x - charger_L / 2", "charger_x + charger_L / 2"
rect2(s, E(cx0), E(cx1), E("qi_board_y - qi_board_W / 2 - 2 - rail_w"), E("qi_board_y - qi_board_W / 2 - 2"))
rect2(s, E(cx0), E(cx1), E("qi_board_y + qi_board_W / 2 + 2"), E("qi_board_y + qi_board_W / 2 + 2 + rail_w"))
pad(b, "ChargerRails", s, E("charger_z - lower_shelf_top"))
s = sketch(b, "RegulatorRailSketch", pT)
ix0, ix1 = "ina226_x - ina226_L / 2", "ina226_x + ina226_L / 2"
rect2(s, E(ix0), E(ix1), E("ina226_y - ina226_W / 2 - 0.5 - rail_w"), E("ina226_y - ina226_W / 2 - 0.5"))
rect2(s, E(ix0), E(ix1), E("ina226_y + ina226_W / 2 + 0.5"), E("ina226_y + ina226_W / 2 + 0.5 + rail_w"))
pad(b, "RegulatorRails", s, E("dcdc50_b_z - lower_shelf_top"))
doc.recompute(); shelf = b

# ---------------- VacNodeMount ----------------
VB = [("vac_boss_x0", "vac_boss_y"), ("vac_boss_x1", "vac_boss_y")]
b = body("VacNodeMount", grp_c, "Printed PETG carrier for the vacuum node (ESP32-C6 SuperMini) and its SN65HVD230, next to the "
         "blower; boards sit on the 3 mm carrier between rails, 2x M3 from below into inserts")
pP = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
pC = datum(b, "CarrierTop", "XY_Plane", E("lower_board_z"))
s = sketch(b, "CarrierSketch", pP); rect2(s, E("vac_mount_x0"), E("vac_mount_x1"), E("vac_mount_y0"), E("vac_mount_y1"))
pad(b, "Carrier", s, E("lower_board_z - plate_top_z"))
s = sketch(b, "BossSketch", pC)
for x, y in VB: circle(s, E(x), E(y), E("boss_dia"))
pad(b, "InsertBosses", s, E("insert_len + 1 - (lower_board_z - plate_top_z)"))
s = sketch(b, "InsertSketch", pP)
for x, y in VB: circle(s, E(x), E(y), E("insert_dia"))
pocket(b, "Inserts", s, E("insert_len"), reversed=True)
s = sketch(b, "BoardRailSketch", pC)
rect2(s, E("vac_node_x - vac_node_L / 2"), E("vac_node_x + vac_node_L / 2"), E("vac_node_y + vac_node_W / 2"), E("vac_node_y + vac_node_W / 2 + rail_w"))
rect2(s, E("vac_can_x - vac_can_L / 2"), E("vac_can_x + vac_can_L / 2"), E("vac_can_y - vac_can_W / 2 - rail_w"), E("vac_can_y - vac_can_W / 2"))
pad(b, "BoardRails", s, E("rail_w"))
doc.recompute(); vm = b

# ---------------- base-plate holes ----------------
def plate_top(bd):
    for o in bd.Group:
        if o.TypeId == "PartDesign::Plane" and o.Label.startswith("PlateTop"):
            return o
for bd, feats in ((doc.BasePlate_Left, ["NozzleScrewHoles", "NozzleScrewCounterbores"]), (doc.BasePlate_Right, ["ShelfScrewHoles", "VacMountScrewHoles"])):
    for f in feats:
        o = doc.getObject(f)
        if o is None: continue
        sk = o.Profile[0] if o.Profile else None
        bd.removeObject(o); doc.removeObject(o.Name)
        if sk: bd.removeObject(sk); doc.removeObject(sk.Name)
NS = [("nozzle_screw_xf", "nozzle_screw_y"), ("nozzle_screw_xf", "-nozzle_screw_y"), ("nozzle_screw_xr", "nozzle_screw_y"), ("nozzle_screw_xr", "-nozzle_screw_y")]
bd = doc.BasePlate_Left; top = plate_top(bd)
s = sketch(bd, "NozzleScrewHoleSketch", top)
for x, y in NS: circle(s, E(x), E(y), E("m3_clear"))
pocket(bd, "NozzleScrewHoles", s, through=True)
s = sketch(bd, "NozzleScrewHeadSketch", top)
for x, y in NS: circle(s, E(x), E(y), E("gb_head_dia"))
pocket(bd, "NozzleScrewCounterbores", s, E("gb_head_depth"))
bd = doc.BasePlate_Right; top = plate_top(bd)
s = sketch(bd, "ShelfScrewHoleSketch", top)
for x, y in LEGS: circle(s, E(x), E(y), E("m3_clear"))
pocket(bd, "ShelfScrewHoles", s, through=True)
s = sketch(bd, "VacMountScrewHoleSketch", top)
for x, y in VB: circle(s, E(x), E(y), E("m3_clear"))
pocket(bd, "VacMountScrewHoles", s, through=True)
doc.recompute()
for o in (shelf, vm):
    printed_physics(o)
doc.recompute()
for o in (shelf, vm, doc.BasePlate_Left, doc.BasePlate_Right):
    print(o.Name, "valid", o.Shape.isValid(), "solids", len(o.Shape.Solids), "vol cm3 %.2f" % (o.Shape.Volume / 1000), o.Shape.BoundBox, "issues", check_body(o))
