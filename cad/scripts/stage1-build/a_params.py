import FreeCAD as App
# ---- Key parameters: (alias, value-or-formula, unit, note) ----
P = [
("# Body / footprint (design-brief §2)",),
("turn_radius", 175, "mm", "Rear arc radius about the origin; whole body inside it"),
("front_offset", 50, "mm", "Axle to flat front face"),
("body_width_front", "=2*sqrt(turn_radius^2 - front_offset^2)", "mm", "Width at the front corners (derived)"),
("toe_kick_height", 100, "mm", "ASSUMED, measure the real cabinets"),
("toe_kick_depth", 75, "mm", "ASSUMED, measure"),
("front_zone_max_z", "=toe_kick_height - 10", "mm", "Max height within toe_kick_depth of the front face"),
("front_zone_x", "=front_offset - toe_kick_depth", "mm", "Rear edge of the front zone (derived)"),
("outline_margin", 5, "mm", "PLACEHOLDER: shell wall + clearance kept free inside the D outline"),
("wall", 2.4, "mm", "Default printed wall"),
("deck", 4, "mm", "Printed deck/plate thickness"),
("print_x", 220, "mm", "Printer volume X (ASSUMED)"),
("print_y", 220, "mm", "Printer volume Y (ASSUMED)"),
("print_z", 250, "mm", "Printer volume Z (ASSUMED)"),
("# Drive (brief §3)",),
("wheel_dia", 68, "mm", "ASSUMED, wheel product not chosen"),
("wheel_width", 26, "mm", "ASSUMED"),
("wheel_recess_dia", 20, "mm", "approx (brief)"),
("wheel_recess_depth", 6, "mm", "PLACEHOLDER"),
("axle_z", "=wheel_dia / 2", "mm", "Axle height = wheel radius"),
("motor_gap", 66, "mm", "Clear gap between the encoder ends (duct passes here)"),
("motor_shaft_offset", 7, "mm", "JGB37 output shaft offset from the motor axis"),
("motor_axis_z", "=axle_z + motor_shaft_offset", "mm", "Motor body sits ABOVE the shaft"),
("gearbox_dia", 37, "mm", "JGB37 gearbox"),
("gearbox_len", 26.5, "mm", "JGB37 gearbox"),
("motor_can_dia", 35, "mm", "approx"),
("motor_can_len", 33, "mm", "approx"),
("encoder_dia", 37, "mm", "approx"),
("encoder_len", 16, "mm", "approx"),
("motor_len", "=gearbox_len + motor_can_len + encoder_len", "mm", "derived"),
("motor_inner_y", "=motor_gap / 2", "mm", "Encoder end Y"),
("motor_outer_y", "=motor_inner_y + motor_len", "mm", "Gearbox output face Y"),
("shaft_dia", 6, "mm", "D shaft"),
("shaft_len", 15, "mm", "JGB37 output shaft"),
("susp_travel", 5, "mm", "Swing-arm travel +/- (brief §4.2)"),
("hub_gap", 1, "mm", "PLACEHOLDER gap gearbox face to hub boss"),
("hub_len", 9.2, "mm", "Pololu 6 mm hub length, from vendor STEP"),
("wheel_inner_y", "=motor_outer_y + hub_gap + hub_len", "mm", "Wheel inner face (on the hub flange)"),
("arm_zone_x_rear", -50, "mm", "PLACEHOLDER swing-arm space, rear limit (pivot behind axle)"),
("arm_zone_x_front", 22, "mm", "PLACEHOLDER swing-arm space, front limit"),
("arm_zone_y_in", 66, "mm", "PLACEHOLDER swing-arm space, inner Y (outboard of the battery)"),
("caster_x", -145, "mm", "Ball caster on Y = 0 (brief §3)"),
("caster_mount_z", 20.95, "mm", "Caster mount face above floor, from the Pololu #955 STEP"),
("# Levels",),
("base_z", "=caster_mount_z", "mm", "Base plate underside"),
("plate_top_z", "=base_z + deck", "mm", "Base plate top = lower level floor"),
("upper_deck_top", "=motor_axis_z + gearbox_dia / 2 + susp_travel + 1 + deck", "mm", "Upper deck top: motor top + travel + 1 mm + deck"),
("board_standoff", 3, "mm", "PLACEHOLDER PCB standoff height"),
("board_z", "=upper_deck_top + board_standoff", "mm", "Underside of boards on the upper deck"),
("lower_board_z", "=plate_top_z + board_standoff", "mm", "Underside of boards on the base plate"),
("lower_shelf_top", 38, "mm", "PLACEHOLDER small shelf over the Qi coil (>= coil top + qi_clear)"),
("# Lidar",),
("lidar_x", -60, "mm", "brief §2"),
("lidar_top_z", 140, "mm", "Highest point of the robot (brief §2)"),
("lidar_height", 41.3, "mm", "RPLIDAR C1 datasheet / STEP"),
("lidar_scan_offset", 30.5, "mm", "Scan plane above the lidar base: middle of the STEP window Z 23.1-37.8 (approx, verify)"),
("lidar_base_z", "=lidar_top_z - lidar_height", "mm", "derived"),
("lidar_scan_z", "=lidar_base_z + lidar_scan_offset", "mm", "derived"),
("scan_clearance", 5, "mm", "ASSUMED min gap below the scan plane for everything else"),
("scan_disc_r", "=turn_radius + 20", "mm", "Scan keep-out radius (brief)"),
("max_part_z", "=lidar_scan_z - scan_clearance", "mm", "Highest allowed point of anything but the lidar"),
("# Vacuum",),
("nozzle_width", 60, "mm", "brief §2"),
("nozzle_slot", 5, "mm", "brief §2"),
("nozzle_x", 20, "mm", "Inlet center X"),
("nozzle_gap", 4, "mm", "Lip to floor"),
("duct_width", 58, "mm", "Riser outer width between the motors (motor_gap - 2x4)"),
("duct_ob_width", 45, "mm", "Duct outer width over the battery (inner ~40x10 = 400 mm2 > 300 inlet)"),
("duct_bottom", 61, "mm", "Duct over the battery, underside (battery top + 1)"),
("duct_top", 76, "mm", "Duct over the battery, top"),
("bin_x_front", -100, "mm", "Bin front wall"),
("bin_len", 60, "mm", "Bin outer length X"),
("bin_width", 56, "mm", "Bin outer width Y (fits between Nano and relay)"),
("bin_bottom", 70, "mm", "Bin underside (fan top + filter frame)"),
("bin_top", 122, "mm", "Bin top (below max_part_z); removable from the top, behind the lidar"),
("fan_inlet_dia", 20, "mm", "WS7040 approx, verify"),
("# Camera",),
("cam_x", 36, "mm", "Camera board center X"),
("cam_y", 0, "mm", ""),
("cam_z", 76, "mm", "Camera board center Z"),
("camera_tilt", 25, "deg", "Down from horizontal (brief)"),
("cam_board_w", 25, "mm", "approx"),
("cam_board_h", 24, "mm", "approx"),
("cam_board_t", 1.6, "mm", "approx"),
("cam_lens_dia", 14, "mm", "approx"),
("cam_lens_len", 12, "mm", "approx"),
("cam_hfov", 108, "deg", "From 120 deg diagonal at 4:3 (approx)"),
("cam_vfov", 92, "deg", "From 120 deg diagonal at 4:3 (approx)"),
("cam_cone_len", 150, "mm", "Length of the view-cone keep-out"),
("# E-stop",),
("estop_x", -140, "mm", "Rear left, behind the Nano"),
("estop_y", 50, "mm", ""),
("estop_panel_z", 104, "mm", "Top-cover height at the e-stop (head top = panel + 20 <= max_part_z)"),
("# Qi",),
("qi_skin", 2, "mm", "Plastic skin under the coil (brief: <= 2)"),
("qi_clear", 10, "mm", "No metal within this distance of the coil"),
]
# ---- Parts table: key, L(X), W(Y), H(Z), x(center), y(center), z(bottom), mass g, note ----
T = [
("nano", 100, 80, 29, -76, 70, "=board_z", 150, "Jetson Nano 2GB dev kit envelope approx (brief §3); mass §13"),
("pi", 56, 85, 25, -58, -72.5, "=board_z", 50, "Pi 4B 85x56 board + heatsink/fan ~25 approx; long side along Y, USB/Eth end faces -Y"),
("canable", 18, 45, 9, -45, -137.5, "=board_z + 4", 10, "CANable 2.0 45x18x9 approx, in a Pi USB port; mass PLACEHOLDER"),
("lidar_c1", "", "", "", "=lidar_x", 0, "=lidar_base_z", 110, "Vendor STEP rplidar-c1 (cable/adapter solids removed); mass §13"),
("lidar_adapter", 73, 52, 16, -62, 0, "=duct_top + 2", 10, "C1 USB adapter board, from STEP solid bbox approx; mass PLACEHOLDER"),
("camera", "", "", "", "=cam_x", "=cam_y", "=cam_z", 5, "IMX219-120 approx; mass §13"),
("imu", 20, 15, 3, 0, 0, "=board_z", 2, "ICM-42688-P breakout approx; mass PLACEHOLDER"),
("tof_l", 13, 18, 3, 38, 150, 15, 2, "ToF cliff sensor approx, facing down; mass PLACEHOLDER"),
("tof_r", 13, 18, 3, 38, -150, 15, 2, "ToF cliff sensor approx; mass PLACEHOLDER"),
("bump_sw_l", 10, 20, 6, 40, 60, 35, 2, "Bumper microswitch approx; mass PLACEHOLDER"),
("bump_sw_r", 10, 20, 6, 40, -60, 35, 2, "Bumper microswitch approx; mass PLACEHOLDER"),
("drop_sw_l", 10, 20, 6, -40, 90, 40, 2, "Wheel-drop microswitch on the swing arm approx; mass PLACEHOLDER"),
("drop_sw_r", 10, 20, 6, -40, -90, 40, 2, "Wheel-drop microswitch approx; mass PLACEHOLDER"),
("sensor_node", 52, 26, 12, 10, 45, "=board_z", 8, "ESP32-C6-DevKitC-1 approx; mass §13"),
("sensor_can", 20, 15, 4, 28, 72, "=board_z", 3, "SN65HVD230 approx; mass PLACEHOLDER"),
("drive_node", 52, 26, 12, 10, -45, "=board_z", 8, "ESP32-C6-DevKitC-1 approx"),
("drive_can", 20, 15, 4, 28, -72, "=board_z", 3, "SN65HVD230 approx; mass PLACEHOLDER"),
("drv_l", "", "", "", 28, 97, "=board_z", 2, "Vendor STEP DRV8874 carrier; mass PLACEHOLDER"),
("drv_r", "", "", "", 28, -97, "=board_z", 2, "Vendor STEP DRV8874 carrier; mass PLACEHOLDER"),
("power_node", 26, 52, 12, -101, -88, "=board_z", 8, "ESP32-C6-DevKitC-1 approx, antenna end toward -Y"),
("power_can", 15, 20, 4, -127, -45, "=board_z", 3, "SN65HVD230 approx; mass PLACEHOLDER"),
("vac_node", 22.5, 18, 5, -130, -55, "=lower_board_z", 3, "ESP32-C6 mini approx; mass §13"),
("vac_can", 20, 15, 4, -130, -80, "=lower_board_z", 3, "SN65HVD230 approx; mass PLACEHOLDER"),
("battery", 70, 130, 35, -59, 0, "=plate_top_z", 600, "4S LFP 1x4 row approx (shape not chosen); mass §13"),
("relay", 30, 30, 40, -103, -45, "=board_z", 20, "Relay + socket approx; mass = 1/5 of §13 power-bay 100 g"),
("fuse", 40, 60, 25, -73, 98, "=lower_board_z", 20, "Mini blade fuse block approx; 1/5 of 100 g"),
("dcdc50_a", "", "", "", -130, -75, "=board_z", 20, "Vendor STEP D36V50F5; 1/5 of 100 g"),
("dcdc50_b", "", "", "", -110, -100, "=lower_shelf_top + 6", 20, "Vendor STEP D36V50F5; 1/5 of 100 g"),
("dcdc28", "", "", "", -110, -75, "=lower_shelf_top", 20, "Vendor STEP D36V28F5; 1/5 of 100 g"),
("charger", 57, 25, 10, -80, -95, "=lower_shelf_top + 10", 10, "Charger 25 Click approx; mass PLACEHOLDER"),
("ina226", 25, 20, 3, -110, -100, "=lower_shelf_top", 3, "INA226 breakout approx; mass PLACEHOLDER"),
("qi_coil", 50, "", 3, -88, -102, "=base_z + qi_skin", 30, "Qi coil D50x3 approx; mass §13 (coil + board)"),
("qi_board", 40, 30, 6, -75, -95, "=lower_shelf_top", 0, "Qi receiver board approx; mass in qi_coil"),
("estop_head", 40, "", 20, "=estop_x", "=estop_y", "=estop_panel_z", 40, "22 mm e-stop head D40x20 approx; mass PLACEHOLDER"),
("estop_body", 28, "", 50, "=estop_x", "=estop_y", "=estop_panel_z - 50", 0, "e-stop body D28x50 below the panel approx"),
("fan", 70, "", 40, -135, 0, "=plate_top_z", 100, "WS7040 D70x40 approx, verify; 1/3 of §13 fan+bin 300 g"),
("fan_outlet", 31, 20, 20, -150.5, 25, "=plate_top_z + 10", 0, "WS7040 tangential outlet 20x20 approx, exhausts to the rear"),
("fan_driver", 40, 50, 15, -115, 62, "=lower_board_z", 100, "WS7040 driver 50x40x15 approx; 1/3 of 300 g"),
("bin", "", "", "", "", "", "", 100, "Printed bin (reserved space only); 1/3 of 300 g"),
("caster_ball", "", "", "", "=caster_x", 0, 0, 30, "Vendor STEP Pololu #955; mass = midpoint of §13 20-40 g"),
("motor", "", "", "", "", "", "", 170, "Each JGB37-520 + encoder; mass §13"),
("wheel", "", "", "", "", "", "", 40, "Each wheel; mass §13"),
("hub", "", "", "", "", "", "", 10, "Each Pololu hub; mass PLACEHOLDER"),
]
doc = App.newDocument("rice_bot")
sh = doc.addObject("Spreadsheet::Sheet", "Params")
sh.Label = "Params"
sh.set("A1", "Rice-Bot parameters (mm, deg, g). Frame: base_footprint, +X fwd, +Y left, +Z up. Edit column B; parts table below row 120.")
sh.set("A2", "Name"); sh.set("B2", "Value"); sh.set("C2", "Unit"); sh.set("D2", "Source / note")
r = 3
for row in P:
    if len(row) == 1:
        r += 1; sh.set("A%d" % r, row[0]); r += 1; continue
    a, v, u, n = row
    sh.set("A%d" % r, a)
    sh.set("B%d" % r, v if isinstance(v, str) else str(v))
    sh.setAlias("B%d" % r, a)
    sh.set("C%d" % r, u); sh.set("D%d" % r, n)
    r += 1
print("key params end row", r)
r = 120
sh.set("A%d" % r, "# Parts table (bought parts). L=X, W=Y, H=Z (cylinders: L = diameter). x, y = center; z = bottom. Masses in g.")
r += 1
for c, h in zip("ABCDEFGHI", ["Part", "L", "W", "H", "x", "y", "z", "mass", "Source / note"]):
    sh.set("%s%d" % (c, r), h)
r += 1
for row in T:
    key = row[0]
    sh.set("A%d" % r, key)
    for c, suf, v in zip("BCDEFGH", ["L", "W", "H", "x", "y", "z", "m"], row[1:8]):
        if v == "":
            continue
        sh.set("%s%d" % (c, r), v if isinstance(v, str) else str(v))
        sh.setAlias("%s%d" % (c, r), "%s_%s" % (key, suf))
    sh.set("I%d" % r, row[8])
    r += 1
sh.setColumnWidth("A", 170); sh.setColumnWidth("D", 160); sh.setColumnWidth("I", 420)
doc.recompute()
doc.saveAs("/home/kevin/projects/rice-bot/cad/rice-bot.FCStd")
print("rows", r, "upper_deck_top", sh.upper_deck_top, "scan", sh.lidar_scan_z, "max_part_z", sh.max_part_z,
      "wheel_inner_y", sh.wheel_inner_y, "bwf", sh.body_width_front, "board_z", sh.board_z)
