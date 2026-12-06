# Single-level alt, step d: top plate thick enough for M3 inserts; follow-up moves. Measures the drive wells.
import FreeCAD as App, Part, re
doc = App.getDocument("rice_bot_single_level"); P = doc.Params
def setp(a, v, note=None):
    c = P.getCellFromAlias(a); P.set(c, str(v))
    if note:
        r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        P.set(("D" if col == "B" else "J") + r, "'" + note)
setp("top_plate_t", "=insert_len + insert_floor", "Top plate thickness: M3 ruthex insert + floor (6.9), so every top-plate screw goes into an insert in the plate or a support")
setp("estop_axis_z", 51, "E-stop axis height: head 31..71 under the top plate (71.6)")
setp("cam_z", 58, "SINGLE-LEVEL: camera board top ~70 under the top plate (71.6)")
for k, v in {"vac_node_x": -35, "vac_node_y": 57, "vac_can_x": -33, "vac_can_y": 75}.items(): setp(k, v)
doc.recompute()
print("top_plate_bot", P.get("top_plate_bot"), "hang_z", P.get("hang_z"), "pi_org_z", P.get("pi_org_z"), "invalid", [o.Name for o in doc.Objects if not o.isValid()])
# drive wells: drive solids within the base-plate slab +- suspension travel
slab = Part.makeBox(600, 600, P.get("deck") + 2 * P.get("susp_travel"), App.Vector(-300, -300, P.get("base_z") - P.get("susp_travel")))
for side in ("L", "R"):
    shapes = []
    du = doc.getObject("DriveUnit_" + side)
    shapes.append(Part.getShape(du, "", needSubElement=False, transform=True) if du.TypeId == "App::Link" else Part.getShape(du))
    for n in ("SwingArm_", "Spring_", "WheelDropSwitch_"):
        o = doc.getObject(n + side); shapes.append(o.Shape)
    for s in shapes:
        c = s.common(slab)
        if c.Volume > 0.01:
            b = c.BoundBox; print(side, "%.1f..%.1f  %.1f..%.1f  z %.1f..%.1f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
doc.save()
