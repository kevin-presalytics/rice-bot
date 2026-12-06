import FreeCAD as App, Part
V = App.Vector
doc = App.getDocument("rice_bot")
BREP = "/home/kevin/projects/rice-bot/cad/vendor/brep/"

def bake(s):
    return Part.makeCompound([s])   # keeps the child's location; compound placement = identity

def norm_center_bottom(s):
    bb = s.BoundBox
    s.translate(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, -bb.ZMin))
    return bake(s)

def setshape(o, s):
    o.Shape = s
    o.Placement = App.Placement(o.Placement.Base, App.Rotation())

s = Part.read(BREP + "pololu-ball-caster-3-4in-metal.brep")
s.rotate(V(0, 0, 0), V(1, 0, 0), -90); s.translate(V(0, 0, 20.95))
setshape(doc.Caster, bake(s))
for n, f in [("DRV8874_L", "pololu-drv8874-carrier"), ("DRV8874_R", "pololu-drv8874-carrier"),
             ("D36V50F5_A", "pololu-d36v50f5"), ("D36V50F5_B", "pololu-d36v50f5"), ("D36V28F5", "pololu-d36v28f5")]:
    setshape(doc.getObject(n), norm_center_bottom(Part.read(BREP + f + ".brep")))
doc.recompute()
for n in ["Caster", "DRV8874_L", "D36V50F5_A", "D36V50F5_B", "D36V28F5", "Lidar_C1"]:
    o = doc.getObject(n); bb = o.Shape.BoundBox
    print(n, o.Placement, "bb x[%.1f,%.1f] y[%.1f,%.1f] z[%.2f,%.2f]" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
doc.save()
