# Carriers variant, step 3: re-route duct C to the moved bin. Edits the existing RiserDuct / Bin sketches (parametric), no rebuild.
#  - duct C is widened toward +Y (outer y from -duct_c_w/2 to duct_c_y1) so its end faces the bin front wall window, which now starts at bin_y0_sl (R218: duct and bin shared y -10..45, now 24.5..79)
#  - the duct end is closed (wall thick) where the bin is not behind it; the inlet window is cut into that end wall from bin_y0_sl + bin_wall to duct_c_y1 - wall
#  - the bin inlet window follows the same y range
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/cd_vacuum.py
import FreeCAD as App, re
doc = App.getDocument("rice_bot_carriers")
exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/sl_lib.py").read())
refresh_aliases()
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c:
        SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name)
    SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)
addp("fanbox_lobe_x0", "=bin_lobe_x0 + gasket_t", "mm", "Fan box rear lobe outer face: bin lobe front face + seal gap (as R218)")
addp("duct_c_y1", "=battery_y + battery_W / 2 - 1.2", "mm", "CARRIERS R258: outer +Y edge of the flat duct C (battery left edge - 1.2; the hung vacuum carrier starts at the battery edge). R218: the duct was symmetric +-duct_c_w/2")
SH.recompute(); doc.recompute(); refresh_aliases()
def ed(sk, idx, expr): doc.getObject(sk).setExpression("Constraints[%d]" % idx, expr)
ed("DuctC_Sketch", 11, "Params.duct_c_y1 - -Params.duct_c_w / 2")
ed("DuctCBore_Sketch", 8, "Params.bin_x0_sl + Params.gasket_t + Params.wall")
ed("DuctCBore_Sketch", 10, "Params.duct_b_x0 + Params.wall - (Params.bin_x0_sl + Params.gasket_t + Params.wall)")
ed("DuctCBore_Sketch", 11, "Params.duct_c_y1 - Params.wall - -(Params.duct_c_w / 2 - Params.wall)")
ed("Inlet_Sketch", 9, "Params.bin_y0_sl + Params.bin_wall")
ed("Inlet_Sketch", 11, "Params.duct_c_y1 - Params.wall - (Params.bin_y0_sl + Params.bin_wall)")
b = doc.getObject("RiserDuct")
if doc.getObject("DuctInletWindow") is None:
    f = feat_pocket(b, "DuctInletWindow", "top_plate_bot - wall", "top_plate_bot - 2 * wall - duct_c_bot",
                    rects(("bin_x0_sl + gasket_t - 1", "bin_x0_sl + gasket_t + wall + 1", "bin_y0_sl + bin_wall", "duct_c_y1 - wall")))
doc.recompute()
for n in ("RiserDuct", "Bin"):
    o = doc.getObject(n); bb = o.Shape.BoundBox
    print(n, o.Shape.isValid(), len(o.Shape.Solids), round(o.Shape.Volume), "x %.1f..%.1f y %.1f..%.1f" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax), check_body(o))
doc.save()
