# Carriers variant, perfboard update: the flat duct C ends 0.8 mm before the hung vacuum carrier C (was: battery edge - 1.2 = 79.0).
# C (86.4 x 55.9) needs y 78.0 .. 133.9 between the duct end and the fan-box lobe (y 134.5); everything that used duct_c_y1 follows (RiserDuct, Bin inlet window, D36 bay).
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/cb4_duct_end.py
import FreeCAD as App
doc = App.getDocument("rice_bot_carriers")
exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/sl_lib.py").read())
refresh_aliases()
c = SH.getCellFromAlias("duct_c_y1")
SH.set(c, "=cv_y0 - 0.8"); SH.set("D" + c[1:], "'CARRIERS perfboard update: flat duct C outer +Y edge = vacuum carrier C south edge (cv_y0) - 0.8 mm (was battery edge - 1.2 = 79.0)")
SH.recompute(); doc.recompute()
for n in ("RiserDuct", "Bin"):
    o = doc.getObject(n); bb = o.Shape.BoundBox
    print(n, o.Shape.isValid(), len(o.Shape.Solids), round(o.Shape.Volume), "x %.1f..%.1f y %.1f..%.1f" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax), check_body(o))
print("duct_c_y1", SH.get("duct_c_y1"))
doc.save()
