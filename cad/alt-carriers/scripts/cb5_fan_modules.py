# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Carriers variant, perfboard update: the fan FET module and the INA180 current-sense module leave carrier C and become stand-alone hung modules
# (envelopes inherited from the old carrier parts: FET 20 x 13.5 x 8, INA180 15 x 9.5 x 3; ASSUMED). Placed at the free hung spot nearest the blower
# (search over the top-plate underside: 3.5 mm cradle margin to every solid; FET 59 mm from the blower centre). They hang in snap cradles like the IMU / INA226.
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/cb5_fan_modules.py
import FreeCAD as App, re
doc = App.getDocument("rice_bot_carriers")
exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/sl_lib.py").read())
refresh_aliases()
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c: SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name); SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)
N = "ASSUMED: envelope inherited from the old carrier-C part; stand-alone since the perfboard update"
for k, (x, y, L, W, H, m, what) in {"fanfet": (-35, 170, 20, 13.5, 8, 4, "fan FET module (N-MOSFET, 3.3 V gate)"), "ina180": (-35, 190, 15, 9.5, 3, 1, "INA180 fan current-sense module")}.items():
    addp(k + "_x", x, "mm", "%s centre X: hung spot nearest the blower with free cradle space (%s)" % (what, N))
    addp(k + "_y", y, "mm", "%s centre Y" % what)
    addp(k + "_L", L, "mm", "%s length (%s)" % (what, N)); addp(k + "_W", W, "mm", "%s width" % what); addp(k + "_H", H, "mm", "%s height incl. parts" % what)
    addp(k + "_m", m, "g", "%s mass (ASSUMED, as on the old carrier)" % what)
    addp(k + "_z", "=hang_z - %s_H" % k, "mm", "%s bottom (top at hang_z)" % what)
SH.recompute(); doc.recompute(); refresh_aliases()
grp = doc.getObject("Env_Vacuum")
for k, nm, what in (("fanfet", "FET_Fan", "Fan power switch, N-MOSFET module"), ("ina180", "INA180_Fan", "Fan current sense, INA180 module")):
    if doc.getObject(nm): doc.removeObject(nm)
    o = doc.addObject("Part::Box", nm); grp.addObject(o)
    for p, e in ((".Placement.Base.x", "Params.%s_x - Params.%s_L / 2"), (".Placement.Base.y", "Params.%s_y - Params.%s_W / 2")): o.setExpression(p, e % (k, k) if e.count("%s") == 2 else e % k)
    o.setExpression(".Placement.Base.z", "Params.%s_z" % k); o.setExpression("Length", "Params.%s_L" % k); o.setExpression("Width", "Params.%s_W" % k); o.setExpression("Height", "Params.%s_H" % k)
    o.recompute()
    o.Label2 = "%s | ASSUMED envelope and position (stand-alone since the perfboard update; was on carrier C), hung from the top plate in a snap cradle" % what
    add_physics(o, source="estimate (ASSUMED part, mass typical for the family; was on the old carrier C)", material="PCB + components", datasheet="module not chosen (ADR 0013)", collision="box",
                mass_expr="Params.%s_m * 1 g" % k, density_expr="Params.%s_m / .Shape.Volume * 1000" % k)
    o.ViewObject.ShapeColor = (0.20, 0.55, 0.60)
doc.recompute()
for n in ("FET_Fan", "INA180_Fan"):
    b = doc.getObject(n).Shape.BoundBox; print(n, [round(v, 1) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)], doc.getObject(n).Mass, round(doc.getObject(n).Density, 3))
doc.save()
