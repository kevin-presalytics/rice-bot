# Single-level alt, step e: follow-up moves found while placing supports (lidar adapter on edge next to the cup,
# hanging CAN boards / IMU re-spaced), vacuum-path and support Params.
import FreeCAD as App, re
doc = App.getDocument("rice_bot_single_level"); P = doc.Params
def setp(a, v, note=None):
    c = P.getCellFromAlias(a); P.set(c, str(v))
    if note:
        r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        P.set(("D" if col == "B" else "J") + r, "'" + note)
def addp(name, val, unit, note):
    if P.getCellFromAlias(name): setp(name, val, note); return
    r = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)
for k, v in {"lidar_adapter_L": 10, "lidar_adapter_W": 40, "lidar_adapter_H": 25, "lidar_adapter_x": -25, "lidar_adapter_y": -56,
             "lidar_adapter_z": "=plate_top_z + 1", "imu_x": -3, "imu_y": 40, "vac_can_x": -5, "vac_can_y": 57.5,
             "sensor_can_x": -5, "sensor_can_y": 74}.items():
    setp(k, v)
setp("lidar_adapter_H", 25, "SINGLE-LEVEL: PLACEHOLDER 40 x 25 x 10 board standing on its 40 x 10 edge in a slot, right of the lidar cup (short C1 cable)")
setp("bin_floor_sl", "=qi_coil_z + qi_coil_H + 0.5", "Bin underside: 0.5 over the Qi coil, which pokes 1 mm above the plate")
addp("bin_x1_sl", -185, "mm", "Bin rear face (main part, flat; corners inside env_r_max)")
addp("bin_lobe_x0", -140, "mm", "Bin left lobe front face (behind the fan box): filter window")
addp("bin_lobe_x1", -165, "mm", "Bin left lobe rear face")
addp("bin_lobe_y1", 134, "mm", "Bin left lobe outer side (clear of the exhaust tube)")
addp("bin_wall", 2.4, "mm", "Bin wall (= wall)")
addp("filter_win_z0", 30, "mm", "Filter window bottom (bin lobe front wall)")
addp("filter_win_z1", 68, "mm", "Filter window top")
addp("fanbox_lobe_x0", -139, "mm", "Fan box rear lobe outer face (1 mm in front of the bin lobe, foam gasket)")
addp("fanbox_lobe_y0", 100, "mm", "Fan box rear lobe right side")
addp("fanbox_lobe_y1", 136.5, "mm", "Fan box rear lobe left side (2 mm under the outlet)")
addp("exh_wall", 2.4, "mm", "Exhaust tube wall")
addp("susp_top_clear", 1, "mm", "Clearance over the wheel top at full bump (top-plate wheel wells)")
addp("cup_cable_d", 8, "mm", "PLACEHOLDER C1 cable + plug passage through the lidar cup floor (rear-right corner)")
addp("m25_clear", 2.9, "mm", "M2.5 clearance hole (C1 base screws, thread depth <= 4 into the C1)")
addp("lidar_hole_sq", 43, "mm", "C1 base screw square (datasheet p.18: 4 x M2.5, 43 x 43)")
doc.recompute()
print([o.Name for o in doc.Objects if not o.isValid()], P.get("bin_floor_sl"), P.get("duct_a_x0"))
doc.save()
