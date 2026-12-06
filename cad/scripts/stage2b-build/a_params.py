# Stage 2b: vacuum-path and lower-mount parameters (rows 238+), print_fill, and the stage-1 values that move.
# Run after lib.py (names persist in the FreeCAD session).
rows = [
 ("# Vacuum path (stage 2b). Air path: nozzle -> riser -> bend -> duct over the battery -> bin -> filter -> WS7040 -> exhaust", None, None, None),
 ("duct_wall", "2", "mm", "Min wall of the nozzle, duct, bin and shroud (task: >= 2)"),
 ("duct_in_w", "50", "mm", "Duct inner width (Y) in the riser and over the battery"),
 ("duct_in_h", "7", "mm", "Duct inner height over the battery: 50 x 7 = 350 mm2 >= inlet 300 (limited by the lidar adapter above)"),
 ("riser_in_d", "7", "mm", "Riser inner depth (X): 50 x 7 = 350 mm2"),
 ("riser_x", "-6.5", "mm", "Riser inner centre X (between the encoders, behind the axle)"),
 ("joint_z", "50", "mm", "Nozzle / duct slip-joint plane (nozzle spigot slides into the duct socket)"),
 ("spigot_len", "6", "mm", "Slip-joint engagement length"),
 ("duct_out_w", "=duct_in_w + 2 * (2 * duct_wall + fit_clear)", "mm", "Duct outer width: socket wall over the spigot wall (derived)"),
 ("duct_bend_r", "10", "mm", "Inner radius of the riser-to-horizontal bend (centreline 13.5 >= 1 x riser_in_d)"),
 ("nozzle_flare", "2", "mm", "Bell-mouth flare per side at the sole (smooth contraction into the 60 x 5 throat)"),
 ("nozzle_throat_z", "=nozzle_gap + 3", "mm", "Height of the 60 x 5 throat above the floor (derived)"),
 ("nozzle_wall_x", "3", "mm", "Nozzle wall measured horizontally on the inclined part (>= duct_wall perpendicular at 47 deg)"),
 ("s_top_z", "44", "mm", "Top of the S-bend: the riser is vertical from here to joint_z"),
 ("bridge_t", "3", "mm", "Nozzle bridge flange under the base plate (ties the front strip to the plate behind the riser)"),
 ("bridge_x0", "-28", "mm", "Bridge rear X (under the plate strip in front of the battery)"),
 ("bridge_x1", "41", "mm", "Bridge front X (front strip; plate front edge at 42)"),
 ("bridge_hw", "29", "mm", "Bridge half-width (inside the motor wells, |Y| < 30.5)"),
 ("nozzle_screw_xf", "36", "mm", "Front bridge screws X (on the plate front strip)"),
 ("nozzle_screw_xr", "-24.5", "mm", "Rear bridge screws X (full-thickness strip between the riser opening and the battery recess)"),
 ("nozzle_screw_y", "20", "mm", "Bridge screws |Y|"),
 ("gasket_t", "1.5", "mm", "PLACEHOLDER foam gasket thickness (task)"),
 ("bin_wall", "=duct_wall", "mm", "Bin wall and floor"),
 ("lid_t", "=wall", "mm", "Bin lid thickness"),
 ("lid_lip_h", "2", "mm", "Locating lip under the lid (inside the bin walls)"),
 ("pull_tab_h", "2", "mm", "Lid pull tab height (top <= max_part_z)"),
 ("filter_t", "1.5", "mm", "PLACEHOLDER filter sheet (task 1-2 mm)"),
 ("filter_frame_t", "2", "mm", "Filter frame thickness (presses the sheet onto the bin floor grille)"),
 ("filter_x0", "-155", "mm", "Filter sheet rear X"),
 ("filter_x1", "-115", "mm", "Filter sheet front X"),
 ("filter_hw", "24", "mm", "Filter sheet half-width"),
 ("grille_x0", "-152", "mm", "Floor grille (filter window) rear X; covers the fan inlet X -145..-125"),
 ("grille_slot", "7", "mm", "Floor grille slot width (4 slots, 3 ribs)"),
 ("grille_rib", "2", "mm", "Floor grille rib width"),
 ("grille_hw", "21", "mm", "Floor grille half-width"),
 ("flap_t", "0.5", "mm", "PLACEHOLDER inlet flap sheet (silicone or mylar)"),
 ("flap_ledge", "4", "mm", "Flap ledge depth inside the bin front wall"),
 ("fan_gasket_od", "44", "mm", "PLACEHOLDER fan-inlet gasket ring OD"),
 ("shroud_top", "62", "mm", "Fan sleeve top (below the duct flange at 64.5)"),
 ("clamp_lip_t", "2", "mm", "Clamp lip thickness over the fan rim (outside the bin footprint)"),
 ("clamp_lip_r", "30.5", "mm", "Clamp lips reach in to this radius from the fan axis"),
 ("clamp_tab_x", "-129", "mm", "Side clamp tabs centre X (clear of the e-stop body and the bin)"),
 ("clamp_tab_w", "8", "mm", "Clamp tab width"),
 ("foot_t", "3", "mm", "Shroud feet on the fan bosses"),
 ("exhaust_wall", "=duct_wall", "mm", "Exhaust tube wall"),
 ("grille_shell_y0", "8", "mm", "Exhaust grille placeholder (future shell) Y range"),
 ("grille_shell_y1", "42", "mm", ""),
 ("grille_shell_z0", "30", "mm", "Exhaust grille placeholder Z range"),
 ("grille_shell_z1", "60", "mm", ""),
 ("# Lower power shelf and vacuum-node mount (stage 2b)", None, None, None),
 ("shelf_t", "3", "mm", "Power shelf plate (top at lower_shelf_top = 12 mm above the Qi coil)"),
 ("shelf_leg_dia", "8", "mm", "Shelf legs (M3 insert from below)"),
 ("shelf_leg1_x", "-113", "mm", "Shelf legs: >= coil r + qi_clear + screw from the coil axis"),
 ("shelf_leg1_y", "-62", "mm", ""),
 ("shelf_leg2_x", "-128", "mm", ""),
 ("shelf_leg2_y", "-96", "mm", ""),
 ("shelf_leg3_x", "-56", "mm", ""),
 ("shelf_leg3_y", "-72.5", "mm", ""),
 ("shelf_rest_x", "-58", "mm", "Plain rest post (no fastener: too close to the coil)"),
 ("shelf_rest_y", "-112", "mm", ""),
 ("shelf_rear_x0", "-132", "mm", "Shelf rear part X range"),
 ("shelf_rear_x1", "-96", "mm", ""),
 ("shelf_rear_y0", "-104", "mm", "Shelf rear part Y range"),
 ("shelf_rear_y1", "-58", "mm", ""),
 ("shelf_front_x1", "-52", "mm", "Shelf front part X max (arm bracket at -50)"),
 ("shelf_front_y0", "-116", "mm", "Shelf front part Y range"),
 ("shelf_front_y1", "-68.5", "mm", "(battery-tray side wall at -67.7)"),
 ("shelf_corner_x0", "-124", "mm", "Shelf corner under the INA226 / D36V50F5_B"),
 ("shelf_corner_y0", "-114", "mm", ""),
 ("rail_w", "2", "mm", "Board rails / cradle walls"),
 ("vac_mount_x0", "-142", "mm", "Vacuum-node carrier X range"),
 ("vac_mount_x1", "-118", "mm", ""),
 ("vac_mount_y0", "-89.5", "mm", "Vacuum-node carrier Y range"),
 ("vac_mount_y1", "-44", "mm", ""),
 ("vac_boss_x0", "-137", "mm", "Carrier insert bosses X (between the two boards)"),
 ("vac_boss_x1", "-123", "mm", ""),
 ("vac_boss_y", "-68.25", "mm", ""),
 ("# Stage 2b bought placeholders (masses in g)", None, None, None),
 ("filter_sheet_m", "0.5", "g", "PLACEHOLDER estimate: 40 x 48 x 1.5 polyester felt ~0.15 g/cm3"),
 ("gasket_duct_m", "0.1", "g", "PLACEHOLDER estimate: EPDM foam ~0.15 g/cm3"),
 ("gasket_fan_m", "0.3", "g", "PLACEHOLDER estimate: EPDM foam ~0.15 g/cm3"),
 ("flap_m", "0.3", "g", "PLACEHOLDER estimate: 0.5 mm silicone 1.2 g/cm3"),
]
r = 238
for name, val, unit, note in rows:
    SH.set("A%d" % r, "'" + name if name.startswith("#") else name)
    if val is not None:
        SH.set("B%d" % r, val)
        SH.setAlias("B%d" % r, name)
        SH.set("C%d" % r, unit)
        SH.set("D%d" % r, note)
    r += 1
print("last row", r - 1)

# print_fill: one alias for the effective fill factor of every printed part (parent decision: 0.55)
SH.setAlias("B174", "print_fill")
SH.set("A174", "print_fill"); SH.set("B174", "0.55")
SH.set("D174", "Effective fill factor of printed parts: 3 perimeters + 40% infill (parent decision, stage 2b; was petg_fill 0.45)")

# stage-1 / 2a values that move
SH.set("B76", "=bin_bottom"); SH.set("D76", "Duct over the battery, underside = bin floor underside (stage 2b)")
SH.set("B77", "=duct_bottom + duct_in_h + 2 * duct_wall"); SH.set("D77", "Duct over the battery, top (derived, stage 2b)")
SH.set("B75", "=duct_out_w"); SH.set("D75", "Duct outer width over the battery (stage 2b: = duct_out_w)")
SH.set("B79", "64"); SH.set("D79", "Bin outer length X (stage 2b: 60 -> 64, rear corner r 166)")
SH.set("B81", "=fan_z + fan_H + gasket_t"); SH.set("D81", "Bin underside = fan top + fan-inlet gasket (stage 2b; was 70)")
SH.set("G126", "=duct_top + 1.5")   # lidar USB adapter stays under the lidar: top 95, 3.7 mm left for the lidar mount plate
SH.set("E128", "12"); SH.set("I128", "'ICM-42688-P breakout approx; moved to X 12 (stage 2b) so its deck island clears the duct bend; mass PLACEHOLDER")
SH.set("B101", "52"); SH.set("D101", "E-stop Y (stage 2b: 50 -> 52, body clears the fan shroud and exhaust tube)")
SH.set("F159", "63"); SH.set("I159", "'WS7040 driver 50x40x15 approx; Y 62 -> 63 in stage 2b (clears the fan sleeve); 1/3 of 300 g")
SH.set("H160", "0"); SH.set("I160", "'Printed bin now modeled (stage 2b): reserve removed")
doc.recompute()
for a in ["print_fill", "duct_out_w", "duct_bottom", "duct_top", "bin_bottom", "lidar_adapter_z", "nozzle_throat_z", "estop_y", "fan_driver_y", "imu_x"]:
    print(a, round(ev("Params." + a), 3))
bad = [o.Name for o in doc.Objects if "petg_fill" in str(o.ExpressionEngine)]
print("objects still referencing petg_fill:", bad)
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
