# Single-level alt, step m: top plate detail parameters.
import FreeCAD as App, re
doc = App.getDocument("rice_bot_single_level"); P = doc.Params
def addp(name, val, unit, note):
    c = P.getCellFromAlias(name)
    if c: P.set(c, str(val)); P.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)
addp("cup_ear_x0", -30, "mm", "Lidar cup rear ears X (M3 insert, top-plate screw); clear of the riser")
addp("cup_ear_x1", 26, "mm", "Lidar cup front ears X")
addp("cup_ear_y", 36, "mm", "Lidar cup ears +-Y")
addp("hatch_t", 3, "mm", "Bin hatch thickness (sits in a rebate, flush with the top plate)")
addp("hatch_lip", 3, "mm", "Hatch rebate ledge width around the bin opening")
addp("drv_pcb_t", 1.57, "mm", "Pololu carrier PCB thickness (drawing)")
addp("nano_grille_x0", -93, "mm", "Nano grille first slot X (4 slots grille_slot / grille_rib, over NanoFanAir)")
addp("nano_grille_y0", -112, "mm", "Nano grille slots Y start")
addp("nano_grille_y1", -76, "mm", "Nano grille slots Y end")
doc.recompute(); print([o.Name for o in doc.Objects if not o.isValid()]); doc.save()
