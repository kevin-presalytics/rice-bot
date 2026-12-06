# Single-level alt, step h: riser clears the battery, bin clears the fan shroud, filter sheet moved into the bin lobe.
import FreeCAD as App
doc = App.getDocument("rice_bot_single_level"); P = doc.Params
def setp(a, v, note=None):
    c = P.getCellFromAlias(a); P.set(c, str(v))
    if note: P.set("D" + c[1:], "'" + note)
setp("duct_b_x0", "=battery_x + battery_L / 2 + 1", "Riser front face: 1 mm in front of the battery")
setp("bin_y1_sl", 99, "Bin main part left side (1 mm right of the fan box rear lobe)")
f = doc.FilterSheet
f.setExpression(".Placement.Base.x", "Params.bin_lobe_x0 - Params.bin_wall - Params.filter_t")
f.setExpression(".Placement.Base.y", "Params.bin_y1_sl")
f.setExpression(".Placement.Base.z", "Params.filter_win_z0 - 1")
f.setExpression("Length", "Params.filter_t")
f.setExpression("Width", "Params.bin_lobe_y1 - Params.bin_wall - Params.bin_y1_sl")
f.setExpression("Height", "Params.filter_win_z1 - Params.filter_win_z0 + 2")
f.Label2 = "Filter sheet (PLACEHOLDER media), inside the bin lobe against its front-wall window; air presses it onto the wall"
doc.recompute()
print(P.get("duct_b_x0"), f.Shape.BoundBox, [o.Name for o in doc.Objects if not o.isValid()])
doc.save()
