import FreeCAD as App
V = App.Vector
doc = App.getDocument("rice_bot")
sh = doc.Params
P = "Params."
sh.set("B" + str([r for r in range(3, 108) if sh.getAlias("B%d" % r) == "cam_x"][0]), "34")
rows = [
("# Keep-outs and reserved space",),
("pi_cable_ko", 20, "mm", "Cable space at the Pi USB/Ethernet end (brief)"),
("nano_air_size", 40, "mm", "Nano 40 mm fan footprint (brief); position on the board approx (centered)"),
("nano_air_h", 10, "mm", "Free air above the Nano heatsink fan (brief)"),
("nozzle_zone_len", 20, "mm", "PLACEHOLDER X length reserved for the nozzle body"),
("nozzle_zone_top", 30, "mm", "PLACEHOLDER top of the nozzle body"),
]
r = 109
for row in rows:
    if len(row) == 1:
        sh.set("A%d" % r, row[0]); r += 1; continue
    a, v, u, n = row
    sh.set("A%d" % r, a); sh.set("B%d" % r, str(v)); sh.setAlias("B%d" % r, a); sh.set("C%d" % r, u); sh.set("D%d" % r, n)
    r += 1
doc.recompute()

RED, VAC = (0.90, 0.10, 0.10), (0.55, 0.25, 0.85)
def box(name, group, L, W, H, x0, y0, z0, note, color=RED, tr=80, parent=None):
    o = doc.addObject("Part::Box", name)
    for prop, e in [("Length", L), ("Width", W), ("Height", H), (".Placement.Base.x", x0), (".Placement.Base.y", y0), (".Placement.Base.z", z0)]:
        o.setExpression(prop, e)
    o.Label2 = note
    o.ViewObject.ShapeColor = color; o.ViewObject.Transparency = tr
    (parent or doc.getObject(group)).addObject(o)
    return o

# --- Drive keep-outs (left, plus a rotated link for the right) ---
dk = doc.addObject("App::Part", "DriveKeepOuts_L"); doc.KO_Drive.addObject(dk)
dk.Label2 = "Motor travel, wheel well and swing-arm space (left). DriveKeepOuts_R links to it."
box("MotorTravel_L", None, P + "gearbox_dia + 2", P + "motor_len", P + "gearbox_dia + 2 * " + P + "susp_travel",
    "-(" + P + "gearbox_dia / 2 + 1)", P + "motor_inner_y", P + "motor_axis_z - " + P + "gearbox_dia / 2 - " + P + "susp_travel",
    "Motor envelope swept by +/- susp_travel", parent=dk)
box("WheelWell_L", None, P + "wheel_dia + 6", P + "wheel_width + 4", P + "wheel_dia + " + P + "susp_travel + 3",
    "-(" + P + "wheel_dia / 2 + 3)", P + "wheel_inner_y - 2", "0", "Wheel + 3 mm radial / 2 mm side clearance, + travel", parent=dk)
box("SwingArmZone_L", None, P + "arm_zone_x_front - " + P + "arm_zone_x_rear", P + "motor_outer_y + 3.5 - " + P + "arm_zone_y_in",
    P + "upper_deck_top - " + P + "deck - (" + P + "motor_axis_z - " + P + "gearbox_dia / 2 - " + P + "susp_travel)",
    P + "arm_zone_x_rear", P + "arm_zone_y_in", P + "motor_axis_z - " + P + "gearbox_dia / 2 - " + P + "susp_travel",
    "PLACEHOLDER space reserved for the printed swing arm, pivot and spring", parent=dk)
lk = doc.addObject("App::Link", "DriveKeepOuts_R"); lk.LinkedObject = dk
lk.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(0, 0, 1), 180)); doc.KO_Drive.addObject(lk)

# --- Lidar scan plane ---
sp = doc.addObject("Part::Cylinder", "ScanPlane")
sp.setExpression("Radius", P + "scan_disc_r"); sp.setExpression("Height", "2 * " + P + "scan_clearance")
sp.setExpression(".Placement.Base.x", P + "lidar_x"); sp.setExpression(".Placement.Base.z", P + "lidar_scan_z - " + P + "scan_clearance")
sp.Label2 = "Lidar scan plane +/- scan_clearance, radius turn_radius + 20; nothing but the lidar may enter"
sp.ViewObject.ShapeColor = RED; sp.ViewObject.Transparency = 85
doc.KO_Sensors.addObject(sp)

# --- Camera view cone (pyramid frustum, same placement as the camera) ---
cv = doc.addObject("App::Part", "CameraView"); doc.KO_Sensors.addObject(cv)
cv.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), 25))
for ax, k in zip("xyz", ["cam_x", "cam_y", "cam_z"]):
    cv.setExpression(".Placement.Base." + ax, P + k)
cv.setExpression(".Placement.Rotation.Angle", P + "camera_tilt")
cv.Label2 = "Camera view cone keep-out, cam_hfov x cam_vfov, cam_cone_len long"
w = doc.addObject("Part::Wedge", "CameraCone")
w.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(0, 0, 1), -90))   # wedge +Y -> camera +X
a = P + "cam_lens_dia / 2"
hw = "(" + a + " + " + P + "cam_cone_len * tan(" + P + "cam_hfov / 2))"
hv = "(" + a + " + " + P + "cam_cone_len * tan(" + P + "cam_vfov / 2))"
y0 = P + "cam_board_t / 2 + " + P + "cam_lens_len"
for prop, e in [("Ymin", y0), ("Ymax", y0 + " + " + P + "cam_cone_len"),
                ("Xmin", "-" + a), ("Xmax", a), ("Zmin", "-" + a), ("Zmax", a),
                ("X2min", "-" + hw), ("X2max", hw), ("Z2min", "-" + hv), ("Z2max", hv)]:
    w.setExpression(prop, e)
w.ViewObject.ShapeColor = (1.0, 0.85, 0.2); w.ViewObject.Transparency = 85
cv.addObject(w)

# --- Compute keep-outs ---
box("NanoFanAir", "KO_Compute", P + "nano_air_size", P + "nano_air_size", P + "nano_air_h",
    P + "nano_x - " + P + "nano_air_size / 2", P + "nano_y - " + P + "nano_air_size / 2", P + "nano_z + " + P + "nano_H",
    "Free air above the Nano heatsink fan (approx position)")
box("PiPortCables", "KO_Compute", P + "pi_L", P + "pi_cable_ko", P + "pi_H",
    P + "pi_x - " + P + "pi_L / 2", P + "pi_y - " + P + "pi_W / 2 - " + P + "pi_cable_ko", P + "pi_z",
    "Cable space at the Pi USB/Ethernet end")

# --- Qi metal-free zone ---
q = doc.addObject("Part::Cylinder", "QiMetalFree")
q.setExpression("Radius", P + "qi_coil_L / 2 + " + P + "qi_clear")
q.setExpression("Height", P + "qi_coil_z + " + P + "qi_coil_H + " + P + "qi_clear - " + P + "base_z")
q.setExpression(".Placement.Base.x", P + "qi_coil_x"); q.setExpression(".Placement.Base.y", P + "qi_coil_y")
q.setExpression(".Placement.Base.z", P + "base_z")
q.Label2 = "No metal within qi_clear of the Qi coil"
q.ViewObject.ShapeColor = RED; q.ViewObject.Transparency = 80
doc.KO_Power.addObject(q)

# --- Vacuum path: space reserved for the printed nozzle, duct, filter and bin ---
G = "KO_VacuumPath"
batt_front = "(" + P + "battery_x + " + P + "battery_L / 2)"
box("NozzleZone", G, P + "nozzle_zone_len", P + "nozzle_width + 2 * " + P + "wall", P + "nozzle_zone_top - " + P + "nozzle_gap",
    P + "nozzle_x - " + P + "nozzle_zone_len / 2", "-(" + P + "nozzle_width / 2 + " + P + "wall)", P + "nozzle_gap",
    "Nozzle body: 60x5 inlet at nozzle_x, lip nozzle_gap above the floor", VAC, 70)
box("DuctRiser", G, P + "nozzle_x - " + P + "nozzle_zone_len / 2 - " + batt_front, P + "duct_width",
    P + "upper_deck_top - " + P + "deck - " + P + "nozzle_gap",
    batt_front, "-" + P + "duct_width / 2", P + "nozzle_gap",
    "Duct rising between the encoder ends, behind the nozzle", VAC, 70)
box("DuctOverBattery", G, batt_front + " - " + P + "bin_x_front", P + "duct_ob_width", P + "duct_top - " + P + "duct_bottom",
    P + "bin_x_front", "-" + P + "duct_ob_width / 2", P + "duct_bottom",
    "Duct over the battery into the bin front (passes through a slot in the upper deck)", VAC, 70)
box("FilterZone", G, P + "bin_len", P + "bin_width", P + "bin_bottom - " + P + "fan_z - " + P + "fan_H",
    P + "bin_x_front - " + P + "bin_len", "-" + P + "bin_width / 2", P + "fan_z + " + P + "fan_H",
    "Filter frame between the bin and the fan inlet", VAC, 70)
box("BinZone", G, P + "bin_len", P + "bin_width", P + "bin_top - " + P + "bin_bottom",
    P + "bin_x_front - " + P + "bin_len", "-" + P + "bin_width / 2", P + "bin_bottom",
    "Debris bin, lifts out through the top cover behind the lidar", VAC, 70)

doc.recompute()
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
for n in ["MotorTravel_L", "WheelWell_L", "SwingArmZone_L", "ScanPlane", "NanoFanAir", "PiPortCables", "QiMetalFree",
          "NozzleZone", "DuctRiser", "DuctOverBattery", "FilterZone", "BinZone", "CameraCone", "CameraLens"]:
    o = doc.getObject(n); s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); bb = s.BoundBox
    print(n, "x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
doc.save()
