# Mounting validation, step d: lower mounts.
#  PowerShelf: D36V28F5 on 2 M2 standoffs at its diagonal holes (it lay on its underside parts, unscrewed); INA226 in a lip
#  frame with 2 tie slots (size unpublished); Qi receiver board: 1 tie at its -X end (outside the charger rails); charger:
#  tie holes through both rails under the board (click boards have no holes). The D36V50F5_B rails were removed in step a.
#  VacNodeMount: tie channels under the carrier for the SuperMini and its SN65 (rails only before).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
addp("qi_tie_dx", "15.5", "mm", "Qi-board tie slots: X offset (toward -X) from qi_board_x, outside the charger rails")
addp("rail_tie_dz", "2.5", "mm", "Charger rail tie holes: centre this far below the charger underside (above the Qi board top)")
addp("vac_tie_d", "1.5", "mm", "Tie channels under the vacuum-node carrier: depth (carrier 3 -> 1.5 left above)")
doc.recompute()
S, VM = doc.PowerShelf, doc.VacNodeMount
for bd in (S, VM):   # orphan sketches from an interrupted run
    for o in [o for o in bd.Group if o.TypeId == "Sketcher::SketchObject" and not o.InList[1:] and o.Label in
              ("RegulatorStandoffSketch", "RegulatorInsertSketch", "INA226CradleSketch", "TieSlotSketch", "RailTieHoleSketch", "TieChannelSketch")]:
        if not [x for x in o.InList if x.TypeId != "PartDesign::Body"]: bd.removeObject(o); doc.removeObject(o.Name)
for lab in ("D36V28F5Standoffs", "D36V28F5Inserts", "INA226Cradle", "ShelfTieSlots", "RailTieHoles"): remove_feature(S, lab)
for lab in ("D36V28F5StandoffTop", "RailTiePlane"):
    o = feat(S, lab)
    if o: S.removeObject(o); doc.removeObject(o.Name)
pT = feat(S, "ShelfTop")
D28 = [("dcdc28_x - d28_hole_dx / 2", "dcdc28_y - d28_hole_dy / 2"), ("dcdc28_x + d28_hole_dx / 2", "dcdc28_y + d28_hole_dy / 2")]
s = relabel(sketch(S, "D36V28F5StandoffSketch", pT), "D36V28F5StandoffSketch"); circles(s, D28, "m2_standoff_dia")
relabel(pad(S, "D36V28F5Standoffs", s, E("shelf_standoff")), "D36V28F5Standoffs")
st = relabel(datum(S, "D36V28F5StandoffTop", "XY_Plane", E("lower_shelf_top + shelf_standoff")), "D36V28F5StandoffTop")
s = relabel(sketch(S, "D36V28F5InsertSketch", st), "D36V28F5InsertSketch"); circles(s, D28, "m2_insert_dia")
relabel(pocket(S, "D36V28F5Inserts", s, E("shelf_standoff + shelf_t - insert_floor")), "D36V28F5Inserts")
s = relabel(sketch(S, "INA226CradleSketch", pT), "INA226CradleSketch")
ring_c(s, "ina226_x", "ina226_y", "ina226_L", "ina226_W", "fit_clear + cradle_wall", "-fit_clear")
relabel(pad(S, "INA226Cradle", s, E("cradle_lip")), "INA226Cradle")
OFF = "fit_clear + cradle_wall + tie_gap + tie_slot_t / 2"
s = relabel(sketch(S, "ShelfTieSlotSketch", pT), "ShelfTieSlotSketch")
for sg in "-+":   # INA226: tie across its short side (Y)
    rect_c(s, "ina226_x", "ina226_y %s (ina226_W / 2 + %s)" % (sg, OFF), "tie_slot_w", "tie_slot_t")
for sg in "-+":   # Qi board: one tie across Y at its -X end
    rect_c(s, "qi_board_x - qi_tie_dx", "qi_board_y %s (qi_board_W / 2 + tie_gap + tie_slot_t / 2)" % sg, "tie_slot_w", "tie_slot_t")
relabel(pocket(S, "ShelfTieSlots", s, through=True), "ShelfTieSlots")
# rail tie holes: XZ plane (normal -Y) through both rails at the charger centre
rp = relabel(datum(S, "RailTiePlane", "XZ_Plane", E("-charger_y")), "RailTiePlane")
s = relabel(sketch(S, "RailTieHoleSketch", rp), "RailTieHoleSketch")
rect_c(s, "charger_x", "charger_z - rail_tie_dz", "tie_slot_w", "tie_slot_t")
relabel(pocket(S, "RailTieHoles", s, through=True, symmetric=True), "RailTieHoles")
doc.recompute(); print(fix_check(S))
# vacuum-node carrier: tie channels across X under each board
for lab in ("TieChannels",): remove_feature(VM, lab)
pP = feat(VM, "PlateTop")
s = relabel(sketch(VM, "TieChannelSketch", pP), "TieChannelSketch")
for k in ("vac_node", "vac_can"):
    rect_r(s, "vac_mount_x0 - 1", "vac_mount_x1 + 1", "%s_y - tie_slot_w / 2" % k, "%s_y + tie_slot_w / 2" % k)
relabel(pocket(VM, "TieChannels", s, E("vac_tie_d"), reversed=True), "TieChannels")
doc.recompute(); print(fix_check(VM))
doc.save()
