# Stage 3 (follow-up): swing-arm thin walls. The 6 counterbored gearbox screws left 0.42 mm to the hub clearance and 0.85 mm
# to the disc rim; a bigger disc hits the deck. Options tried (validate_parts / e2):
#  (a) 3 alternating holes: every alternating set contains a hole at 240 or 300 deg next to the hub (0.42 mm web stays) -> no
#  (b) 6 plain holes, low-head heads on the outer face: the hub flange face is 1.2 mm from the arm face (Y 113.7 vs 112.5) and
#      covers the 240 / 300 deg holes radially, so a 2.0 mm head there hits it -> no
#  (c) chosen: plain clearance holes (no counterbores) at 0, 60, 120, 180 deg only (the 4 outside the hub flange, 1.56 mm radial
#      clearance), heads on the outer face. Head envelopes GearboxScrewHead1..4_L in DriveUnit_L (DriveUnit_R follows by the link).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
ANG = (0, 60, 120, 180)
rows = [("gb_screw_angles", "'0, 60, 120, 180", "deg", "Gearbox face screws used (stage 3: the 240 / 300 deg holes sit under the hub flange; text, used by j_arm_screws.py)"),
        ("gb_head_d", "5.5", "mm", "DIN 7984 M3 low-head screw head diameter (envelope)"),
        ("gb_head_h", "2", "mm", "DIN 7984 M3 head height (envelope)"),
        ("gb_screw_m", "0.6", "g", "PLACEHOLDER estimate, M3 x 10 low-head steel screw incl. shank (only the head is modeled)")]
for i, (nm, v, u, n) in enumerate(rows):
    r = 519 + i; SH.set("A%d" % r, nm); SH.set("B%d" % r, v); SH.set("C%d" % r, u); SH.set("D%d" % r, n)
    if not v.startswith("'"): SH.setAlias("B%d" % r, nm); ALIASES.add(nm)
doc.recompute()
b = doc.SwingArm_L
pts = [(E("gb_pcd / 2 * cos(%d)" % a), E("motor_axis_z + gb_pcd / 2 * sin(%d)" % a)) for a in ANG]
for lab, d in (("GearboxScrewSketch", "m3_clear"), ("ScrewHeadSketch", "gb_head_dia")):
    sk = [f for f in b.Group if f.Label.startswith(lab)][0]
    sk.deleteAllGeometry()
    for x, y in pts: circle(sk, x, y, E(d))
cb = feat(b, "ScrewHeadCounterbores"); cb.Suppressed = True
b.Label2 = ("Printed PETG trailing arm, left. Plate on the JGB37 gearbox face (4x M3 low-head at 0/60/120/180 deg, heads on the outer face; "
            "the counterbores are suppressed), pivot on a shoulder bolt behind the axle")
doc.recompute()
# head envelopes (in the left drive unit; the right unit is a link and follows)
du = doc.DriveUnit_L
for i, a in enumerate(ANG, 1):
    nm = "GearboxScrewHead%d_L" % i
    if doc.getObject(nm): du.removeObject(doc.getObject(nm)); doc.removeObject(nm)
    c = doc.addObject("Part::Cylinder", nm); du.addObject(c)
    c.setExpression("Radius", E("gb_head_d / 2")); c.setExpression("Height", E("gb_head_h"))
    c.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), -90))      # cylinder axis along +Y
    c.setExpression(".Placement.Base.x", E("gb_pcd / 2 * cos(%d)" % a))
    c.setExpression(".Placement.Base.y", E("motor_outer_y + arm_plate_t"))
    c.setExpression(".Placement.Base.z", E("motor_axis_z + gb_pcd / 2 * sin(%d)" % a))
    c.Label2 = "DIN 7984 M3 low-head screw head (envelope Ø5.5 x 2.0) on the swing arm's outer face, into the gearbox face; mass incl. shank PLACEHOLDER"
    add_physics(c, source="estimate (placeholder: M3 x 10 low-head steel screw, length not chosen)", material="steel",
                datasheet="DIN 7984 (head 5.5 x 2.0)", collision="none", mass_expr=E("gb_screw_m * 1 g"), density=1.0)
    c.ViewObject.ShapeColor = (0.55, 0.55, 0.6)
doc.recompute()
for i in range(1, 5):
    doc.getObject("GearboxScrewHead%d_L" % i).setExpression("Density", E("gb_screw_m / .Shape.Volume * 1000"))
heads = " + ".join("GearboxScrewHead%d_L.Shape.Volume" % i for i in range(1, 5))
r = doc.DriveUnit_R
r.setExpression("Mass", E("(motor_m + hub_m + wheel_m + 4 * gb_screw_m) * 1 g"))
r.setExpression("Density", E("(motor_m + hub_m + wheel_m + 4 * gb_screw_m) / (Encoder_L.Shape.Volume + MotorCan_L.Shape.Volume + Gearbox_L.Shape.Volume + "
                             "Shaft_L.Shape.Volume + Hub_L.Shape.Volume + Wheel_L.Shape.Volume + %s) * 1000" % heads))
doc.recompute()
print(fix_check(b), doc.SwingArm_R.Shape.isValid())
print("DriveUnit_R mass", r.Mass, "invalid:", [o.Name for o in doc.Objects if not o.isValid()])
s = doc.Hub_L.Shape.copy(); s.Placement = doc.Hub_L.getGlobalPlacement()
for i in range(1, 5):
    h = doc.getObject("GearboxScrewHead%d_L" % i).Shape
    print("head %d: to hub %.2f mm, to wheel %.2f mm" % (i, h.distToShape(s)[0], h.distToShape(doc.Wheel_L.Shape)[0]))
doc.save()
# second step: the spring seat (D spring_od + 1) left 1.0 mm to the ledge ends; seat = spring_od + 2 * fit_clear (1.2 mm walls)
sk = [f for f in doc.SwingArm_L.Group if f.Label.startswith("SpringSeatSketch")][0]
for k, e in list(sk.ExpressionEngine):
    if "spring_od + 1" in e: sk.setExpression(k, e.replace("Params.spring_od + 1", "Params.spring_od + 2 * Params.fit_clear"))
doc.recompute(); doc.save()
print(fix_check(doc.SwingArm_L))
