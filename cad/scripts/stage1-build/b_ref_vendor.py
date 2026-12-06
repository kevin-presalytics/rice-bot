import FreeCAD as App, Part, Sketcher, math
V = App.Vector
doc = App.getDocument("rice_bot")
BREP = "/home/kevin/projects/rice-bot/cad/vendor/brep/"

def grp(name, label, parent=None):
    g = doc.addObject("App::DocumentObjectGroup", name)
    g.Label = label
    if parent: parent.addObject(g)
    return g

ref = grp("Reference", "Reference")
env = grp("Envelopes", "Envelopes")
ko = grp("KeepOuts", "KeepOuts")
for n in ["Drive", "Compute", "Sensors", "CAN_Nodes", "Power", "Vacuum"]:
    grp("Env_" + n, n, env)
for n in ["Drive", "Sensors", "Compute", "Power", "VacuumPath"]:
    grp("KO_" + n, n, ko)

# ---- D outline sketch (fully constrained, driven by Params) ----
sk = doc.addObject("Sketcher::SketchObject", "D_Outline")
sk.Label = "D_Outline"
sk.Label2 = "Body outline: rear arc r = turn_radius about the axle, flat front at X = front_offset"
sk.Placement = App.Placement()
r, d = 175.0, 50.0
a = math.acos(d / r)
sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), r), a, 2 * math.pi - a), False)
yc = math.sqrt(r * r - d * d)
sk.addGeometry(Part.LineSegment(V(d, -yc, 0), V(d, yc, 0)), False)
sk.addConstraint(Sketcher.Constraint("Coincident", 0, 3, -1, 1))
i = sk.addConstraint(Sketcher.Constraint("Radius", 0, r)); sk.renameConstraint(i, "TurnRadius")
sk.addConstraint(Sketcher.Constraint("Coincident", 1, 1, 0, 2))
sk.addConstraint(Sketcher.Constraint("Coincident", 1, 2, 0, 1))
sk.addConstraint(Sketcher.Constraint("Vertical", 1))
i = sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, 1, 1, d)); sk.renameConstraint(i, "FrontOffset")
sk.setExpression("Constraints.TurnRadius", "Params.turn_radius")
sk.setExpression("Constraints.FrontOffset", "Params.front_offset")
ref.addObject(sk)

ext = doc.addObject("Part::Extrusion", "D_Prism")
ext.Label = "D_Prism"
ext.Label2 = "D outline extruded from the floor to lidar_top_z (used for the outline check)"
ext.Base = sk; ext.DirMode = "Custom"; ext.Dir = V(0, 0, 1); ext.Solid = True
ext.setExpression("LengthFwd", "Params.lidar_top_z")
ref.addObject(ext)

c = doc.addObject("Part::Circle", "TurningCircle")
c.Label2 = "Turning circle r = turn_radius about the origin"
c.setExpression("Radius", "Params.turn_radius")
ref.addObject(c)

fz = doc.addObject("Part::Box", "FrontZone_Limit")
fz.Label2 = "Forbidden volume: within toe_kick_depth of the front face and above front_zone_max_z"
fz.setExpression("Length", "Params.toe_kick_depth")
fz.setExpression("Width", "2 * Params.turn_radius")
fz.setExpression("Height", "Params.lidar_top_z + 10 - Params.front_zone_max_z")
fz.setExpression(".Placement.Base.x", "Params.front_zone_x")
fz.setExpression(".Placement.Base.y", "-Params.turn_radius")
fz.setExpression(".Placement.Base.z", "Params.front_zone_max_z")
ref.addObject(fz)

# ---- Vendor parts, normalized to a local frame ----
def norm_center_bottom(s):
    bb = s.BoundBox
    s.translate(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, -bb.ZMin))
    return s

def vendor(name, fname, shape, key, group, note):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    o.Label2 = "Vendor STEP cad/vendor/%s.step; %s" % (fname, note)
    for ax in "xyz":
        o.setExpression(".Placement.Base." + ax, "Params.%s_%s" % (key, ax))
    doc.getObject(group).addObject(o)
    return o

s = Part.read(BREP + "rplidar-c1.brep")
sol = [x for i, x in enumerate(s.Solids) if i not in range(7, 14)]
lid = Part.makeCompound(sol)
vendor("Lidar_C1", "rplidar-c1", lid, "lidar_c1", "Env_Sensors",
       "native frame (rotation axis at X=Y=0, base at Z=0); cable + USB adapter solids 7-13 removed")

s = Part.read(BREP + "pololu-ball-caster-3-4in-metal.brep")
s.rotate(V(0, 0, 0), V(1, 0, 0), -90); s.translate(V(0, 0, 20.95))
vendor("Caster", "pololu-ball-caster-3-4in-metal", s, "caster_ball", "Env_Drive",
       "rotated -90 deg about X; ball bottom at Z=0, mount face at Z=20.95")

for name, key in [("DRV8874_L", "drv_l"), ("DRV8874_R", "drv_r")]:
    s = norm_center_bottom(Part.read(BREP + "pololu-drv8874-carrier.brep"))
    vendor(name, "pololu-drv8874-carrier", s, key, "Env_CAN_Nodes", "centered in XY, bottom at Z=0")
for name, key in [("D36V50F5_A", "dcdc50_a"), ("D36V50F5_B", "dcdc50_b")]:
    s = norm_center_bottom(Part.read(BREP + "pololu-d36v50f5.brep"))
    vendor(name, "pololu-d36v50f5", s, key, "Env_Power", "centered in XY, bottom at Z=0")
s = norm_center_bottom(Part.read(BREP + "pololu-d36v28f5.brep"))
vendor("D36V28F5", "pololu-d36v28f5", s, "dcdc28", "Env_Power", "centered in XY, bottom at Z=0")

doc.recompute()
bad = [o.Name for o in doc.Objects if not o.isValid()]
print("invalid:", bad)
print("sketch dof ok:", sk.solve(), "lidar bb", doc.Lidar_C1.Shape.BoundBox, "caster bb", doc.Caster.Shape.BoundBox)
print("prism vol", round(ext.Shape.Volume))
doc.save()
