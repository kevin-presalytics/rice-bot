# Single-level alt, step c: R = 218 layout. Params values, envelope placements / rotations, rebuilt keep-outs.
# Radius study (scratch layout checker, 3D boxes, outline_margin 5): 178 / 185 / 200 / 210 / 214 / 216 fail, 218 fits.
# Run: cad/alt-single-level/scripts/bk.sh cad/alt-single-level/scripts/c_layout.py
import FreeCAD as App, re
V = App.Vector; Rot = App.Rotation
doc = App.getDocument("rice_bot_single_level")
P = doc.Params

def cell(alias):
    c = P.getCellFromAlias(alias); assert c, alias; return c

def setp(alias, value, note=None):
    c = cell(alias); P.set(c, str(value))
    if note:
        r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        P.set(("D" if col == "B" else "J") + r, "'" + note)   # parts-table rows keep notes in column J

def addp(name, val, unit, note):
    """Append a row to the single-level section (or update it if the alias exists)."""
    if P.getCellFromAlias(name):
        setp(name, val, note); return
    last = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells())
    r = last + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)

SL = "SINGLE-LEVEL R218: "
setp("turn_radius", 218, SL + "smallest radius where every component fits on one level with outline_margin 5 (study in README); 178 (owner 14 in) does not fit")
setp("lidar_x", -2, SL + "lidar in a square cup (|x|,|y| <= 31.2 from the centre) between the motors; camera bracket in front at x 29.4")
setp("battery_y", 20, SL + "battery 20 to the left: makes room for the Nano in the right bay")
setp("fan_x", -101, SL + "left bay; e-stop body passes in front of the fan box")
setp("caster_x", -185, SL + "rear, under the bin; longer wheelbase for the wheel share")
# Nano: right bay, 100 along Y, ports on the rear edge (-X), CSI edge facing +Y; vendor envelope turned -90 deg about Z
setp("nano_org_x", -119, SL + "Robot X of the Nano envelope origin (front-left hole); envelope yaw -90: board x -137.2..-57")
setp("nano_org_y", -50, SL + "Robot Y of the Nano envelope origin; board y -146..-46")
setp("nano_z", "=plate_top_z + nano_standoff", SL + "Nano on the base plate, 4 mm printed standoffs")
setp("lidar_cup_r", 31.2, SL + "Half-size of the square lidar cup outside: C1 half-width 27.8 (vendor STEP) + 1 clearance + wall 2.4")
# hanging Pi
addp("pi_hang_standoff", 3, "mm", "Pi standoff under the top plate: underside parts 3.55 below the PCB top (vendor STEP) - pad 1.7 + 0.5 -> 2.35, rounded to 3")
addp("pi_org_x", 36.5, "mm", "Robot X of the Pi envelope origin (PCB top surface, GPIO end); hangs components down, ports to -X: board x -51.9..41")
addp("pi_org_y", -202.5, "mm", "Robot Y of the Pi envelope origin; board y -205..-146.5 (1.8 from the right wheel)")
addp("pi_org_z", "=top_plate_bot - pi_hang_standoff - pi_pad_t - pi_pcb_t", "mm", "Robot Z of the Pi PCB top (component) surface, facing down")
addp("pi_cooler_h", "=pi_H - pi_pad_t - pi_pcb_t", "mm", "Cooler + air keep-out below the hanging Pi (master PiCoolerZone height)")
addp("estop_axis_z", 52, "mm", "E-stop axis height: horizontal, in a pocket in the left wall (head 32..72, body 38..66)")
addp("estop_face_y", "=sqrt(turn_radius ^ 2 - (abs(estop_x) + estop_head_L / 2) ^ 2)", "mm",
     "E-stop head outer face Y: the head corners stay on the D outline (nothing protrudes)")
setp("estop_x", -50, SL + "E-stop axis X (left side wall, between the left wheel and the fan box)")
setp("estop_y", 0, SL + "unused in the single-level layout (axis along +Y, see estop_face_y)")
# board positions
vals = {
    "fuse_x": 20, "fuse_y": 177,
    "relay_x": -175, "relay_y": -28,
    "charger_x": -170.7, "charger_y": -74.5, "charger_z": "=plate_top_z + board_standoff",
    "fan_driver_x": -157, "fan_driver_y": -75,
    "dcdc50_a_x": -74, "dcdc50_a_y": 66, "dcdc50_b_x": -101, "dcdc50_b_y": 66, "dcdc28_x": -123.5, "dcdc28_y": 66,
    "qi_coil_x": -166, "qi_coil_y": 57,
    "qi_board_x": -37, "qi_board_y": 95, "qi_board_z": "=hang_z - qi_board_H",
    "vac_node_x": -3, "vac_node_y": 100, "vac_can_x": -30, "vac_can_y": 60,
    "sensor_can_x": -5, "sensor_can_y": 72, "sensor_can_z": "=hang_z - sensor_can_H",
    "sensor_node_L": 25.4, "sensor_node_W": 51.8, "sensor_node_x": 19.7, "sensor_node_y": 176, "sensor_node_z": "=hang_z - sensor_node_H",
    "drive_node_x": -19, "drive_node_y": -162.7, "drive_node_z": "=plate_top_z + board_standoff",
    "power_node_L": 51.8, "power_node_W": 25.4, "power_node_x": -19, "power_node_y": -189.7, "power_node_z": "=plate_top_z + board_standoff",
    "drive_can_x": 25, "drive_can_y": -159.5, "drive_can_z": "=plate_top_z + board_standoff",
    "power_can_L": 20, "power_can_W": 15, "power_can_x": 25, "power_can_y": -187.5, "power_can_z": "=plate_top_z + board_standoff",
    "lidar_adapter_L": 25, "lidar_adapter_W": 40, "lidar_adapter_x": -15.5, "lidar_adapter_y": 170, "lidar_adapter_z": "=plate_top_z + board_standoff",
    "canable_x": -75.5, "canable_y": -152.5, "canable_z": "=plate_top_z",
    "pwr_sw_y": -30, "chg_y": -60,
}
for k, v in vals.items():
    setp(k, v)
setp("fan_outlet_x", "=fan_x - 15.5", SL + "WS7040 outlet, master orientation (exhausts to -X, rear-left wall)")
setp("fan_outlet_y", "=fan_y + 25")
doc.recompute()

# ---- envelope placements / rotations
FLIP = Rot(V(1, 0, 0), 180)
for n in ["DRV8874_L", "DRV8874_R", "D36V50F5_A", "D36V50F5_B", "D36V28F5"]:
    o = doc.getObject(n); pl = o.Placement; pl.Rotation = FLIP; o.Placement = pl
    o.Label2 = (o.Label2 + " | " if o.Label2 else "") + "hangs under the top plate (flipped)"
nano = doc.JetsonNano; pl = nano.Placement; pl.Rotation = Rot(V(0, 0, 1), -90); nano.Placement = pl
pi = doc.RaspberryPi4B
pi.setExpression(".Placement.Base.x", "Params.pi_org_x")
pi.setExpression(".Placement.Base.y", "Params.pi_org_y")
pi.setExpression(".Placement.Base.z", "Params.pi_org_z")
M = App.Matrix(-1, 0, 0, 0,   0, 0, -1, 0,   0, -1, 0, 0,   0, 0, 0, 1)   # local x -> -X, y (up) -> -Z, z -> -Y
pl = pi.Placement; pl.Rotation = Rot(M); pi.Placement = pl
pi.Label2 = "Pi 4B envelope; HANGS components-down under the top plate on 3 mm standoffs; ports to -X"
for n, base_y in (("EStop_Head", "Params.estop_face_y - Params.estop_head_H"),
                  ("EStop_Body", "Params.estop_face_y - Params.estop_head_H - Params.estop_body_H")):
    o = doc.getObject(n)
    o.setExpression(".Placement.Base.x", "Params.estop_x")
    o.setExpression(".Placement.Base.y", base_y)
    o.setExpression(".Placement.Base.z", "Params.estop_axis_z")
    pl = o.Placement; pl.Rotation = Rot(V(1, 0, 0), -90); o.Placement = pl
    o.Label2 = "E-stop, horizontal, recessed in a pocket in the left wall (axis +Y)"
doc.recompute()

# ---- keep-outs: remove the deck-era ones, rebuild with the single-level geometry
for n in ["PiPortCables", "PiCoolerZone", "NanoFanAir", "NanoUSB3_PLACEHOLDER", "NanoUSBC_Plug", "NanoRJ45_Plug",
          "CANableUSB_Plug", "CANableUSB_OverBoard", "CANableUSB_Riser", "CANableUSB_DeckRun", "CANableTerminalAccess",
          "Antenna_SensorNode", "Antenna_DriveNode", "Antenna_PowerNode"]:
    if doc.getObject(n): doc.removeObject(n)

def ko(name, grp, xa, xb, ya, yb, za, zb, label2, color=(1.0, 0.5, 0.0)):
    """Keep-out box from expression ranges [xa, xb] x [ya, yb] x [za, zb] (Params aliases prefixed with Params.)."""
    E = lambda s: re.sub(r"(?<![\w.])([A-Za-z_]\w*)(?![\w(])", lambda m: "Params." + m.group(1) if P.getCellFromAlias(m.group(1)) else m.group(1), str(s))
    b = doc.addObject("Part::Box", name)
    b.setExpression(".Placement.Base.x", E(xa)); b.setExpression(".Placement.Base.y", E(ya)); b.setExpression(".Placement.Base.z", E(za))
    b.setExpression("Length", E("(%s) - (%s)" % (xb, xa))); b.setExpression("Width", E("(%s) - (%s)" % (yb, ya)))
    b.setExpression("Height", E("(%s) - (%s)" % (zb, za)))
    b.Label2 = label2
    doc.getObject(grp).addObject(b)
    if App.GuiUp:
        b.ViewObject.ShapeColor = color; b.ViewObject.Transparency = 80
    return b

# Pi (hanging): local x 0..85 board, ports at local x 85..88.36 -> global X = pi_org_x - x_l; width local z -56..0 -> Y = pi_org_y - z_l
ko("PiCoolerZone", "KO_Compute", "pi_org_x - 85", "pi_org_x", "pi_org_y", "pi_org_y + 56", "pi_org_z - pi_cooler_h", "pi_org_z",
   "Pi cooler + air below the hanging board (cooler not chosen; master height)")
ko("PiPortCables", "KO_Compute", "pi_org_x - 88.36 - pi_cable_ko", "pi_org_x - 88.36", "pi_org_y + 2.5", "pi_org_y + 52.5",
   "pi_org_z - 16.34", "pi_org_z + pi_pcb_t", "Plug + cable space at the Pi USB / Ethernet end (pi_cable_ko)")
# Nano (yaw -90): X = nano_org_x + y_l, Y = nano_org_y - x_l (local frame of the master envelope)
ko("NanoFanAir", "KO_Compute", "nano_org_x + 41.3 - nano_air_size / 2", "nano_org_x + 41.3 + nano_air_size / 2",
   "nano_org_y - 44 - nano_air_size / 2", "nano_org_y - 44 + nano_air_size / 2", "nano_z + nano_H", "nano_z + nano_H + nano_air_h",
   "Free air above the Nano heatsink fan; the top plate has an intake grille above it")
ko("NanoUSBC_Plug", "KO_Compute", "nano_org_x - 17.81 - nano_cable_ko", "nano_org_x - 17.81", "nano_org_y - 6.97", "nano_org_y + 2.87",
   "nano_z + 0.66", "nano_z + 4.82", "Nano USB-C power plug + cable")
ko("NanoRJ45_Plug", "KO_Compute", "nano_org_x - 18.14 - nano_cable_ko", "nano_org_x - 18.14", "nano_org_y - 81.85", "nano_org_y - 64.05",
   "nano_z + 1.57", "nano_z + 15.32", "Nano RJ45 plug + cable (Ethernet to the Pi)")
ko("NanoUSB3_PLACEHOLDER", "KO_Compute", "nano_org_x - 18.06 - nano_cable_ko", "nano_org_x - 2.23", "nano_org_y - 45.65", "nano_org_y - 31.55",
   "nano_z + 1.57", "nano_z + 17.73", "Nano USB 3 stack + plug (PLACEHOLDER, as master)")
# CANable along X on the base plate, USB-C end +X (toward the Pi ports), screw terminal -X
ko("CANableUSB_Plug", "KO_Compute", "canable_x + canable_W / 2", "canable_x + canable_W / 2 + can_usb_ra", "canable_y - canable_H / 2",
   "canable_y + canable_H / 2", "canable_z", "canable_z + canable_L", "Right-angle USB-C plug on the CANable")
ko("CANableTerminalAccess", "KO_Compute", "canable_x - canable_W / 2 - can_term_ko", "canable_x - canable_W / 2", "canable_y - canable_H / 2",
   "canable_y + canable_H / 2", "canable_z", "canable_z + canable_L", "Screwdriver access to the CANable CAN terminal (bus end, 120 ohm)")
# ESP32 antenna overhangs
ko("Antenna_SensorNode", "KO_CAN_Nodes", "sensor_node_x - devkit_ant_w / 2", "sensor_node_x + devkit_ant_w / 2", "sensor_node_y + sensor_node_W / 2",
   "sensor_node_y + sensor_node_W / 2 + devkit_ant_len", "sensor_node_z + pcb_t", "sensor_node_z + pcb_t + devkit_ant_t", "WROOM-1 antenna overhang, +Y end")
ko("Antenna_DriveNode", "KO_CAN_Nodes", "drive_node_x + drive_node_L / 2", "drive_node_x + drive_node_L / 2 + devkit_ant_len",
   "drive_node_y - devkit_ant_w / 2", "drive_node_y + devkit_ant_w / 2", "drive_node_z + pcb_t", "drive_node_z + pcb_t + devkit_ant_t", "WROOM-1 antenna overhang, +X end")
ko("Antenna_PowerNode", "KO_CAN_Nodes", "power_node_x + power_node_L / 2", "power_node_x + power_node_L / 2 + devkit_ant_len",
   "power_node_y - devkit_ant_w / 2", "power_node_y + devkit_ant_w / 2", "power_node_z + pcb_t", "power_node_z + pcb_t + devkit_ant_t", "WROOM-1 antenna overhang, +X end")
doc.recompute()
bad = [o.Name for o in doc.Objects if not o.isValid()]
print("invalid:", bad)
for n in ["JetsonNano", "RaspberryPi4B", "EStop_Head", "EStop_Body", "D36V50F5_A", "DRV8874_L", "CANable2", "Caster", "QiCoil", "WS7040_Outlet", "PiCoolerZone", "PiPortCables", "NanoFanAir", "NanoRJ45_Plug"]:
    b = doc.getObject(n).Shape.BoundBox
    print("%-16s x %7.1f..%7.1f  y %7.1f..%7.1f  z %6.1f..%6.1f" % (n, b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
doc.save()
