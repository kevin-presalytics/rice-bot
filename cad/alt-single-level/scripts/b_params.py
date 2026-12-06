# Single-level alt, step b: Params. Changes existing values and appends a "Single-level" section.
# Run: cad/alt-single-level/scripts/bk.sh cad/alt-single-level/scripts/b_params.py
import FreeCAD as App, re
doc = App.getDocument("rice_bot_single_level")
P = doc.Params

def setp(alias, value, note=None):
    c = P.getCellFromAlias(alias)
    assert c, alias
    P.set(c, str(value))
    if note:
        r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        notecol = {"B": "D"}.get(col)
        if notecol: P.set(notecol + r, "'" + note)

doc.Label = "rice_bot_sl"
P.Label2 = "SINGLE-LEVEL ALTERNATIVE (cad/alt-single-level), not the master"
P.set("A1", "'SINGLE-LEVEL ALTERNATIVE of the Rice-Bot (cad/alt-single-level/README.md). Master = cad/rice-bot.FCStd. mm, deg, g. Frame: base_footprint, +X fwd, +Y left, +Z up.")
# --- changed master values
setp("turn_radius", 178, "SINGLE-LEVEL: owner limit ~14 in wide (355.6) -> 175..178; 178 = max")
setp("toe_kick_height", 101.6, "Measured 4 in (owner 2026-12-01)")
setp("toe_kick_depth", 101.6, "Measured 4 in (owner 2026-12-01)")
setp("lidar_x", -6, "SINGLE-LEVEL: lidar in a cup in the top plate over the duct; -6 so the cup (r 36.4) clears the camera at x 34")
setp("lidar_top_z", "=toe_kick_height - sl_toe_kick_clear", "SINGLE-LEVEL: lidar top = toe-kick - clearance (owner: top <= ~95)")
setp("battery_x", -95, "SINGLE-LEVEL: crosswise right behind the duct riser")
setp("battery_y", -10, "SINGLE-LEVEL: shifted 10 to the right so the fan fits in the left bay")
setp("fan_x", -95, "SINGLE-LEVEL: left bay, beside the battery")
setp("fan_y", "=fanbox_y0 + wall + 0.6 + fan_L / 2", "SINGLE-LEVEL: left bay; outlet turned to +Y (exhaust through the left wall)")
setp("fuse_x", -83); setp("fuse_y", -108); setp("fuse_z", "=plate_top_z")
setp("relay_x", -121); setp("relay_y", -91); setp("relay_z", "=plate_top_z")
setp("fan_driver_x", -83); setp("fan_driver_y", -105); setp("fan_driver_z", "=hang_z - fan_driver_H")
setp("dcdc50_a_x", -74); setp("dcdc50_a_y", -61); setp("dcdc50_a_z", "=hang_z")
setp("dcdc50_b_x", -101); setp("dcdc50_b_y", -61); setp("dcdc50_b_z", "=hang_z")
setp("dcdc28_x", -123.5); setp("dcdc28_y", -59); setp("dcdc28_z", "=hang_z")
setp("drv_l_z", "=hang_z"); setp("drv_r_z", "=hang_z")
setp("imu_x", 0); setp("imu_y", 47.5); setp("imu_z", "=hang_z - imu_H")
setp("vac_node_x", -35); setp("vac_node_y", 95); setp("vac_node_z", "=hang_z - vac_node_H")
setp("vac_can_x", -5); setp("vac_can_y", 95); setp("vac_can_z", "=hang_z - vac_can_H")
setp("ina226_x", -5); setp("ina226_y", -97); setp("ina226_z", "=hang_z - ina226_H")
setp("lidar_adapter_L", 25); setp("lidar_adapter_W", 40)
setp("lidar_adapter_x", -33.5); setp("lidar_adapter_y", -57.5); setp("lidar_adapter_z", "=plate_top_z + 3")
setp("cam_z", 60, "SINGLE-LEVEL: board top ~72 under the top plate (74.5)")
setp("bumper_top", "=top_plate_top - 1", "SINGLE-LEVEL: 1 mm under the top-plate top")

# --- new section
last = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells())
r = last + 2
rows = [
    ("# Single-level alternative (2026-12-01). Concept values; PLACEHOLDER = not from a datasheet", None, None, None),
    ("sl_toe_kick_clear", "6.6", "mm", "Lidar top clearance under the toe-kick (owner: >= ~6) -> lidar top 95.0"),
    ("top_plate_t", "=deck", "mm", "Top plate thickness (concept, = deck)"),
    ("top_plate_top", "=max_part_z", "mm", "Top-plate top = scan plane - scan_clearance (nothing but the lidar higher)"),
    ("top_plate_bot", "=top_plate_top - top_plate_t", "mm", "Top-plate underside: boards hang from here"),
    ("hang_standoff", "2.5", "mm", "PLACEHOLDER standoff between the top-plate underside and a hanging PCB"),
    ("hang_z", "=top_plate_bot - hang_standoff", "mm", "Mounting face of boards hanging under the top plate (PCB top side faces down)"),
    ("lidar_cup_floor_t", "4", "mm", "Lidar cup floor thickness (= deck)"),
    ("lidar_cup_r", "34", "mm", "Lidar cup inner radius: C1 base corner radius 33.0 (vendor STEP) + 1"),
    ("lidar_cup_bot", "=lidar_base_z - lidar_cup_floor_t", "mm", "Underside of the lidar cup"),
    ("duct_gap", "0.5", "mm", "Gap duct to lidar cup / battery"),
    ("duct_a_top", "=lidar_cup_bot - duct_gap", "mm", "Duct top under the lidar (the narrowed section)"),
    ("duct_a_x0", "=lidar_x - lidar_cup_r - wall - 2", "mm", "Rear end of the low duct (behind the lidar cup)"),
    ("duct_b_x0", "=battery_x + battery_L / 2 - 1", "mm", "Rear wall of the riser = 1 mm in front of the battery"),
    ("duct_c_w", "90", "mm", "PLACEHOLDER outer width of the flat duct over the battery"),
    ("duct_c_bot", "=battery_z + battery_H + duct_gap", "mm", "Underside of the flat duct over the battery"),
    ("bin_x0_sl", "=battery_x - battery_L / 2 - 3", "mm", "Bin front wall (behind the battery)"),
    ("bin_y0_sl", "-70", "mm", "PLACEHOLDER bin right side"),
    ("bin_y1_sl", "108", "mm", "PLACEHOLDER bin left side (the left part sits behind the fan box: filter window)"),
    ("bin_floor_sl", "=plate_top_z", "mm", "Bin underside (on the base plate)"),
    ("bin_top_sl", "=top_plate_bot - 0.5", "mm", "Bin top (under the hatch in the top plate)"),
    ("fanbox_x0", "=fan_x + fan_L / 2 + 0.6 + wall", "mm", "Fan box front outer face"),
    ("fanbox_y0", "=battery_y + battery_W / 2 + 0.5", "mm", "Fan box right outer face (0.5 from the battery)"),
    ("shell_in_r", "=turn_radius - wall", "mm", "Inside radius of the outer wall"),
    ("env_r_max", "=turn_radius - outline_margin", "mm", "Max radius for any component envelope (outline_margin)"),
    ("post_d", "10", "mm", "PLACEHOLDER top-plate support post diameter"),
]
for name, val, unit, note in rows:
    P.set("A%d" % r, "'" + name if not name.startswith("#") else "'" + name)
    if val is not None:
        P.set("B%d" % r, val); P.setAlias("B%d" % r, name)
        P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)
    r += 1
doc.recompute()
for a in ["turn_radius", "lidar_top_z", "lidar_base_z", "lidar_scan_z", "max_part_z", "top_plate_bot", "hang_z", "duct_a_top",
          "duct_a_x0", "duct_b_x0", "duct_c_bot", "bin_x0_sl", "fan_y", "fanbox_x0", "fanbox_y0", "body_width_front", "bumper_top"]:
    print(a, P.get(a))
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()][:20])
