import FreeCAD as App
doc = App.getDocument("rice_bot"); sh = doc.Params
def setv(a, v): sh.set(sh.getCellFromAlias(a), str(v))
setv("caster_x", -155); setv("battery_x", -57); setv("tof_l_x", 33); setv("tof_r_x", 33)
r = int(sh.getCellFromAlias("caster_x")[1:]); sh.set("D%d" % r, "Ball caster on Y = 0; moved back from the brief's e.g. -145 for wheel share (stage 1)")
doc.recompute()
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
print(doc.Caster.Shape.BoundBox, doc.Battery_4S_LFP.Shape.BoundBox, doc.DuctRiser.Shape.BoundBox)
doc.save()
