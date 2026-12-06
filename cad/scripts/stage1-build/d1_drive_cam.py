import FreeCAD as App, Part
V = App.Vector
doc = App.getDocument("rice_bot")
P = "Params."
ROT_Y_POS = App.Rotation(V(1, 0, 0), -90)   # cylinder local Z -> world +Y
ROT_Y_NEG = App.Rotation(V(1, 0, 0), 90)    # local Z -> world -Y

def cyl_y(name, r, h, x, y, z, note, color):
    o = doc.addObject("Part::Cylinder", name)
    o.Placement = App.Placement(V(0, 0, 0), ROT_Y_POS)
    o.setExpression("Radius", r); o.setExpression("Height", h)
    o.setExpression(".Placement.Base.x", x); o.setExpression(".Placement.Base.y", y); o.setExpression(".Placement.Base.z", z)
    o.Label2 = note
    o.ViewObject.ShapeColor = color
    return o

GREY, DARK, SILVER = (0.55, 0.55, 0.60), (0.08, 0.08, 0.08), (0.80, 0.80, 0.85)
du = doc.addObject("App::Part", "DriveUnit_L")
du.Label2 = "Left motor + hub + wheel in the base_footprint frame. DriveUnit_R is a link to this, rotated 180 deg about Z."
doc.Env_Drive.addObject(du)
parts = [
    cyl_y("Encoder_L", P + "encoder_dia / 2", P + "encoder_len", "0", P + "motor_inner_y", P + "motor_axis_z",
          "JGB37-520 encoder cap D37x16 approx", GREY),
    cyl_y("MotorCan_L", P + "motor_can_dia / 2", P + "motor_can_len", "0", P + "motor_inner_y + " + P + "encoder_len", P + "motor_axis_z",
          "JGB37-520 motor can D35x33 approx", GREY),
    cyl_y("Gearbox_L", P + "gearbox_dia / 2", P + "gearbox_len", "0", P + "motor_outer_y - " + P + "gearbox_len", P + "motor_axis_z",
          "JGB37-520 gearbox D37x26.5", GREY),
    cyl_y("Shaft_L", P + "shaft_dia / 2", P + "shaft_len", "0", P + "motor_outer_y", P + "axle_z",
          "6 mm D output shaft, 15 long, 7 mm below the motor axis", SILVER),
]
# hub (vendor): native Z -2.5..6.7, flange at the low end; shift so the flange outer face is at local Z = 0
s = Part.read("/home/kevin/projects/rice-bot/cad/vendor/brep/pololu-hub-6mm.brep")
s.translate(V(0, 0, 2.5))
hub = doc.addObject("Part::Feature", "Hub_L")
hub.Shape = Part.makeCompound([s])
hub.Placement = App.Placement(V(0, 0, 0), ROT_Y_NEG)
hub.setExpression(".Placement.Base.x", "0"); hub.setExpression(".Placement.Base.y", P + "wheel_inner_y")
hub.setExpression(".Placement.Base.z", P + "axle_z")
hub.Label2 = "Vendor STEP cad/vendor/pololu-hub-6mm.step; flange outer face at the wheel inner face, boss toward the motor"
hub.ViewObject.ShapeColor = SILVER
parts.append(hub)
blank = cyl_y("WheelBlank_L", P + "wheel_dia / 2", P + "wheel_width", "0", P + "wheel_inner_y", P + "axle_z",
              "Wheel D68x26 ASSUMED (product not chosen)", DARK)
rec = cyl_y("WheelRecess_L", P + "wheel_recess_dia / 2", P + "wheel_recess_depth", "0", P + "wheel_inner_y", P + "axle_z",
            "Hub recess D20 approx, depth PLACEHOLDER", DARK)
wh = doc.addObject("Part::Cut", "Wheel_L")
wh.Base = blank; wh.Tool = rec
wh.Label2 = "Wheel = blank minus hub recess (ASSUMED size)"
wh.ViewObject.ShapeColor = DARK
blank.ViewObject.Visibility = False; rec.ViewObject.Visibility = False
for o in parts + [wh, blank, rec]:
    du.addObject(o)
lk = doc.addObject("App::Link", "DriveUnit_R")
lk.LinkedObject = du
lk.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(0, 0, 1), 180))
lk.Label2 = "Link to DriveUnit_L rotated 180 deg about Z (edit the left side only)"
doc.Env_Drive.addObject(lk)

# ---- Camera (App::Part placed at cam_x/y/z, tilted down by camera_tilt about +Y) ----
def cam_part(name, group, note):
    cp = doc.addObject("App::Part", name)
    cp.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), 25))
    for ax, k in zip("xyz", ["cam_x", "cam_y", "cam_z"]):
        cp.setExpression(".Placement.Base." + ax, P + k)
    cp.setExpression(".Placement.Rotation.Angle", P + "camera_tilt")
    cp.Label2 = note
    doc.getObject(group).addObject(cp)
    return cp
cam = cam_part("Camera_IMX219", "Env_Sensors", "IMX219-120 camera; local +X = optical axis; tilted down by camera_tilt")
b = doc.addObject("Part::Box", "CameraBoard")
b.setExpression("Length", P + "cam_board_t"); b.setExpression("Width", P + "cam_board_w"); b.setExpression("Height", P + "cam_board_h")
b.setExpression(".Placement.Base.x", "-" + P + "cam_board_t / 2"); b.setExpression(".Placement.Base.y", "-" + P + "cam_board_w / 2")
b.setExpression(".Placement.Base.z", "-" + P + "cam_board_h / 2")
b.Label2 = "IMX219 board 25x24x1.6 approx"; b.ViewObject.ShapeColor = (0.20, 0.40, 0.90)
l = doc.addObject("Part::Cylinder", "CameraLens")
l.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), 90))
l.setExpression("Radius", P + "cam_lens_dia / 2"); l.setExpression("Height", P + "cam_lens_len")
l.setExpression(".Placement.Base.x", P + "cam_board_t / 2")
l.Label2 = "Lens D14x12 approx"; l.ViewObject.ShapeColor = DARK
cam.addObject(b); cam.addObject(l)

doc.recompute()
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
for n in ["Encoder_L", "Gearbox_L", "Shaft_L", "Hub_L", "Wheel_L", "CameraBoard", "CameraLens"]:
    o = doc.getObject(n); bb = o.Shape.copy(); bb.Placement = o.getGlobalPlacement(); bb = bb.BoundBox
    print(n, "x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
print("R link bb", Part.getShape(lk).BoundBox)
print("cam placement", cam.Placement)
doc.save()
