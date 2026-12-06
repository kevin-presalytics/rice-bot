import FreeCAD as App
V = App.Vector
doc = App.getDocument("rice_bot")
sh = doc.Params
P = "Params."
def row_of(alias):
    import re
    a = sh.getCellFromAlias(alias); return a
def setv(alias, v):
    sh.set(sh.getCellFromAlias(alias), str(v))
# charger rotated 90 deg (long side along Y), over the Qi board
setv("charger_L", 25); setv("charger_W", 57); setv("charger_x", -75); setv("charger_y", -95)
r = int(sh.getCellFromAlias("charger_L")[1:]); sh.set("I%d" % r, "Charger 25 Click 57x25x10 approx, rotated: long side along Y; on a shelf over the Qi board; mass PLACEHOLDER")
# bumper switches just behind the bumper zone; ToF outboard of the wheel wells at the front corners
for k, y in [("bump_sw_l", 60), ("bump_sw_r", -60)]:
    setv(k + "_x", 37)
for k, y in [("tof_l", 156), ("tof_r", -156)]:
    setv(k + "_x", 35.5); setv(k + "_y", y)
# bumper params
rows = [("bumper_depth", 8, "mm", "PLACEHOLDER bumper skin + travel reserved behind the front face (wall + ~5 mm travel)"),
        ("bumper_top", 60, "mm", "PLACEHOLDER bumper top; must stay under the camera cone at the front face")]
r = 116
for a, v, u, n in rows:
    sh.set("A%d" % r, a); sh.set("B%d" % r, str(v)); sh.setAlias("B%d" % r, a); sh.set("C%d" % r, u); sh.set("D%d" % r, n); r += 1
doc.recompute()
bz = doc.addObject("Part::Box", "BumperZone")
bz.setExpression("Length", P + "bumper_depth"); bz.setExpression("Width", P + "body_width_front"); bz.setExpression("Height", P + "bumper_top")
bz.setExpression(".Placement.Base.x", P + "front_offset - " + P + "bumper_depth")
bz.setExpression(".Placement.Base.y", "-" + P + "body_width_front / 2")
bz.Label2 = "Space for the floating bumper (skin + travel) across the flat front"
bz.ViewObject.ShapeColor = (0.9, 0.1, 0.1); bz.ViewObject.Transparency = 80
doc.KO_Sensors.addObject(bz)
# replace the rotated keep-out link by true mirrors (the arm zone is not symmetric in X)
doc.removeObject("DriveKeepOuts_R")
dr = doc.addObject("App::Part", "DriveKeepOuts_R"); doc.KO_Drive.addObject(dr)
dr.Label2 = "Right-side drive keep-outs = mirrors of the left ones about the XZ plane"
for n in ["MotorTravel_L", "WheelWell_L", "SwingArmZone_L"]:
    m = doc.addObject("Part::Mirroring", n.replace("_L", "_R"))
    m.Source = doc.getObject(n); m.Normal = V(0, 1, 0); m.Base = V(0, 0, 0)
    m.Label2 = "Mirror of " + n
    m.ViewObject.ShapeColor = (0.9, 0.1, 0.1); m.ViewObject.Transparency = 80
    dr.addObject(m)
doc.recompute()
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
for n in ["SwingArmZone_R", "Charger25Click", "ToF_Cliff_R", "BumperZone"]:
    bb = doc.getObject(n).Shape.BoundBox
    print(n, "x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
doc.save()
