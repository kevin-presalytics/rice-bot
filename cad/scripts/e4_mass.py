EN = {e[0]: e[1] for e in ENV}
EN.update({k[0]: k[1] for k in KO})
MAP = {"nano": ["JetsonNano"], "pi": ["RaspberryPi4B"], "canable": ["CANable2"], "lidar_c1": ["Lidar_C1"],
       "lidar_adapter": ["LidarUSBAdapter"], "camera": ["CameraBoard"], "imu": ["IMU_ICM42688"],
       "tof_l": ["ToF_Cliff_L"], "tof_r": ["ToF_Cliff_R"], "bump_sw_l": ["BumperSwitch_L"], "bump_sw_r": ["BumperSwitch_R"],
       "drop_sw_l": ["WheelDropSwitch_L"], "drop_sw_r": ["WheelDropSwitch_R"],
       "sensor_node": ["SensorNode_ESP32C6"], "sensor_can": ["SensorNode_SN65HVD230"], "drive_node": ["DriveNode_ESP32C6"],
       "drive_can": ["DriveNode_SN65HVD230"], "drv_l": ["DRV8874_L"], "drv_r": ["DRV8874_R"],
       "power_node": ["PowerNode_ESP32C6"], "power_can": ["PowerNode_SN65HVD230"], "vac_node": ["VacuumNode_ESP32C6mini"],
       "vac_can": ["VacuumNode_SN65HVD230"], "battery": ["Battery_4S_LFP"], "relay": ["Relay_Socket"], "fuse": ["FuseBlock"],
       "dcdc50_a": ["D36V50F5_A"], "dcdc50_b": ["D36V50F5_B"], "dcdc28": ["D36V28F5"], "charger": ["Charger25Click"],
       "ina226": ["INA226"], "qi_coil": ["QiCoil"], "qi_board": ["QiReceiverBoard"], "estop_head": ["EStop_Head"],
       "estop_body": ["EStop_Body"], "fan": ["WS7040_Blower"], "fan_outlet": ["WS7040_Outlet"], "fan_driver": ["WS7040_Driver"],
       "caster_ball": ["Caster"],
       # stage 2b: the printed bin is modeled (bin_m reserve = 0); bought vacuum placeholders
       "filter_sheet": ["FilterSheet"], "flap": ["InletFlap"], "gasket_duct": ["Gasket_DuctBin"], "gasket_fan": ["Gasket_FanInlet"]}
def ctr(names):
    bb = None
    for n in names:
        b = EN[n].BoundBox
        bb = b if bb is None else bb.united(b)
    return bb.Center
items = []
for k, names in MAP.items():
    items.append((k, g(k + "_m"), ctr(names)))
for side in ["L", "R"]:   # stage 2c: bumper return springs (one alias, two springs)
    items.append(("bumper_spring_" + side, g("bumper_spring_m"), ctr(["BumperSpring_" + side])))
for side in ["L", "R"]:   # stage 3: gearbox screw heads (4 per arm, one alias)
    for i in range(1, 5):
        items.append(("gb_screw%d_%s" % (i, side), g("gb_screw_m"), ctr(["GearboxScrewHead%d_%s" % (i, side)])))
for side in ["L", "R"]:   # stage 3: bumper switch lever envelopes (one alias, two levers)
    items.append(("bsw_lever_" + side, g("bsw_lever_m"), ctr(["BumperSwitchLever_" + side])))
for side in ["L", "R"]:
    items.append(("motor_" + side, g("motor_m"), ctr(["Encoder_" + side, "MotorCan_" + side, "Gearbox_" + side])))
    items.append(("wheel_" + side, g("wheel_m"), ctr(["Wheel_" + side])))
    items.append(("hub_" + side, g("hub_m"), ctr(["Hub_" + side])))
mt = sum(m for _, m, _ in items)
cx = sum(m * c.x for _, m, c in items) / mt
cy = sum(m * c.y for _, m, c in items) / mt
cz = sum(m * c.z for _, m, c in items) / mt
xc = g("caster_x")
print("bought-parts mass %.0f g; CoM (%.1f, %.1f, %.1f); wheel share %.1f %%" % (mt, cx, cy, cz, 100 * (1 - cx / xc)))
MASS = (mt, cx, cy, cz)
ITEMS = items
for k, m, c in sorted(items, key=lambda t: -t[1])[:12]:
    print("  %-14s %5.0f g at (%.0f, %.0f, %.0f)" % (k, m, c.x, c.y, c.z))

# --- stage 2a: printed parts (Mass property = volume x petg_density x print_fill) and print-volume fit ---
import math
def com(s):
    sol = s.Solids
    m = sum(x.Volume for x in sol)
    c = V(0, 0, 0)
    for x in sol: c = c + x.CenterOfMass * (x.Volume / m)
    return c
pitems = []
for n, s, k, o in PRN:
    pitems.append((n, doc.getObject(n).Mass.getValueAs("g").Value, com(s)))
pm = sum(m for _, m, _ in pitems)
print("printed parts (fill %.2f): %.0f g" % (g("print_fill"), pm))
for n, m, c in pitems:
    print("  %-16s %6.1f g at (%.0f, %.0f, %.0f)" % (n, m, c.x, c.y, c.z))
allit = ITEMS + pitems
mt2 = sum(m for _, m, _ in allit)
cx2 = sum(m * c.x for _, m, c in allit) / mt2
cy2 = sum(m * c.y for _, m, c in allit) / mt2
cz2 = sum(m * c.z for _, m, c in allit) / mt2
print("TOTAL (bought + printed) %.0f g; CoM (%.1f, %.1f, %.1f); wheel share %.1f %%; |Y_cm| %.1f" % (mt2, cx2, cy2, cz2, 100 * (1 - cx2 / g("caster_x")), abs(cy2)))
MASS2 = (mt2, cx2, cy2, cz2)

PX, PY, PZ = g("print_x"), g("print_y"), g("print_z")
def best_fit(s):
    best = None
    for up in ("Z", "X", "Y"):
        t = s.copy()
        if up == "X": t.rotate(V(0, 0, 0), V(0, 1, 0), 90)
        if up == "Y": t.rotate(V(0, 0, 0), V(1, 0, 0), 90)
        for a in range(0, 90, 2):
            u = t.copy(); u.rotate(V(0, 0, 0), V(0, 0, 1), a)
            b = u.BoundBox
            dims = (b.XLength, b.YLength, b.ZLength)
            ok = max(dims[0], dims[1]) <= max(PX, PY) and min(dims[0], dims[1]) <= min(PX, PY) and dims[2] <= PZ
            score = (0 if ok else 1, b.ZLength, max(dims[0], dims[1]))
            if best is None or score < best[0]:
                best = (score, up, a, dims, ok)
    return best
FIT = []
for n, s, k, o in PRN:
    sc, up, a, d, ok = best_fit(s)
    FIT.append((n, ok, up, a, d))
    print("  fit %-16s %s  up=%s rot %2d deg  %.1f x %.1f x %.1f" % (n, "OK  " if ok else "FAIL", up, a, d[0], d[1], d[2]))
