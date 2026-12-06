# Stage 3 A1: printed bumper-switch mounts (left body, right = mirror), lever envelopes, base-plate screw holes.
# The switch sits on the block; the bumper skin meets the lever after bsw_gap, the switch trips after bsw_pretravel more,
# and the block's front face (bsw_stop_x) is the hard stop at bumper_travel, 0.6 mm before the lever could reach the body.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
grp_u = doc.Printed_Upper
remove_body("SwitchMount_R"); remove_body("SwitchMount_L")
b = body("SwitchMount_L", grp_u, "Printed PETG bumper-switch mount, left (right = mirror): block on the base plate (2 M3 inserts from below), "
         "switch on top with 2 M2 inserts (hole pitch PLACEHOLDER), front face = hard stop for the bumper at bumper_travel")
pP = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
pT = datum(b, "SwitchSeat", "XY_Plane", E("bump_sw_l_z"))
s = sketch(b, "BlockSketch", pP)
rect_r(s, "swm_x0", "bsw_stop_x", "bump_sw_l_y - bump_sw_l_W / 2", "bump_sw_l_y + bump_sw_l_W / 2")
pad(b, "Block", s, E("bump_sw_l_z - plate_top_z"))
s = sketch(b, "SwitchInsertSketch", pT)
circles(s, [("bump_sw_l_x", "bump_sw_l_y - bsw_hole_pitch / 2"), ("bump_sw_l_x", "bump_sw_l_y + bsw_hole_pitch / 2")], "m2_insert_dia")
pocket(b, "SwitchInserts", s, E("m2_insert_len"))
BASE = [("swm_x0 + swm_scr_dx", "bump_sw_l_y - swm_scr_dy"), ("swm_x0 + swm_scr_dx", "bump_sw_l_y + swm_scr_dy")]
s = sketch(b, "BaseInsertSketch", pP); circles(s, BASE, "insert_dia")
pocket(b, "BaseInserts", s, E("insert_len"), reversed=True)
doc.recompute()
ml = b; mr = mirror_y(ml, "SwitchMount_R", grp_u)
for o in (ml, mr): printed_physics(o)
doc.recompute()
# lever envelopes (free position): box in front of the switch body face, up to the lever tip
env_s = doc.Env_Sensors
for nm, sg in (("BumperSwitchLever_L", ""), ("BumperSwitchLever_R", "-")):
    if doc.getObject(nm): doc.removeObject(nm)
    c = doc.addObject("Part::Box", nm); env_s.addObject(c)
    c.setExpression("Length", E("bsw_lever_free")); c.setExpression("Width", E("bsw_lever_len")); c.setExpression("Height", E("bsw_lever_w"))
    c.setExpression(".Placement.Base.x", E("bump_sw_l_x + bump_sw_l_L / 2"))
    c.setExpression(".Placement.Base.y", E("%s(bump_sw_l_y) - bsw_lever_len / 2" % sg))
    c.setExpression(".Placement.Base.z", E("bump_sw_l_z + bump_sw_l_H / 2 - bsw_lever_w / 2"))
    c.Label2 = ("Bumper microswitch lever envelope at its FREE position PLACEHOLDER (switch not chosen): tip bsw_gap behind the bumper skin; "
                "deflects (excluded from the bumper interference sweep, checked by the actuation sweep in e2_check)")
    add_physics(c, source="estimate (placeholder lever, switch not chosen)", material="stainless steel strip", datasheet="none: switch not chosen (placeholder)", collision="none",
                mass_expr=E("bsw_lever_m * 1 g"), density=1.0)
    c.ViewObject.ShapeColor = (0.75, 0.75, 0.8)
doc.recompute()
for nm in ("BumperSwitchLever_L", "BumperSwitchLever_R"):
    doc.getObject(nm).setExpression("Density", E("bsw_lever_m / .Shape.Volume * 1000"))
# base-plate clearance holes for the mount screws (left mount on the left plate, right mount on the right plate)
for bd, sg in ((doc.BasePlate_Left, ""), (doc.BasePlate_Right, "-")):
    for o in [o for o in bd.Group if o.Label.startswith("SwitchMountScrewHole")]:
        bd.removeObject(o); doc.removeObject(o.Name)
    s = relabel(sketch(bd, "SwitchMountScrewHoleSketch", datum_by_prefix(bd, "PlateTop")), "SwitchMountScrewHoleSketch")
    circles(s, [(x, "%s(%s)" % (sg, y)) for x, y in BASE], "m3_clear")
    relabel(pocket(bd, "SwitchMountScrewHoles", s, through=True), "SwitchMountScrewHoles")
doc.recompute()
for o in (ml, mr, doc.BasePlate_Left, doc.BasePlate_Right):
    print(o.Name, o.Shape.isValid(), len(o.Shape.Solids), "vol %.2f" % (o.Shape.Volume / 1000), o.Shape.BoundBox, check_body(o) if o.TypeId == "PartDesign::Body" else "")
for nm in ("BumperSwitch_L", "BumperSwitchLever_L", "BumperSwitch_R", "BumperSwitchLever_R"):
    print(nm, doc.getObject(nm).Shape.BoundBox)
doc.save()
