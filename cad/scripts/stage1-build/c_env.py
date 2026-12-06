import FreeCAD as App
doc = App.getDocument("rice_bot")
sh = doc.Params
COL = {"Env_Compute": (0.20, 0.60, 0.20), "Env_Sensors": (0.20, 0.40, 0.90), "Env_CAN_Nodes": (0.10, 0.60, 0.60),
       "Env_Power": (0.90, 0.50, 0.10), "Env_Vacuum": (0.60, 0.30, 0.80), "Env_Drive": (0.30, 0.30, 0.30)}
# key, object name, kind, group
E = [
("nano", "JetsonNano", "box", "Env_Compute"), ("pi", "RaspberryPi4B", "box", "Env_Compute"),
("canable", "CANable2", "box", "Env_Compute"),
("lidar_adapter", "LidarUSBAdapter", "box", "Env_Sensors"), ("imu", "IMU_ICM42688", "box", "Env_Sensors"),
("tof_l", "ToF_Cliff_L", "box", "Env_Sensors"), ("tof_r", "ToF_Cliff_R", "box", "Env_Sensors"),
("bump_sw_l", "BumperSwitch_L", "box", "Env_Sensors"), ("bump_sw_r", "BumperSwitch_R", "box", "Env_Sensors"),
("drop_sw_l", "WheelDropSwitch_L", "box", "Env_Sensors"), ("drop_sw_r", "WheelDropSwitch_R", "box", "Env_Sensors"),
("sensor_node", "SensorNode_ESP32C6", "box", "Env_CAN_Nodes"), ("sensor_can", "SensorNode_SN65HVD230", "box", "Env_CAN_Nodes"),
("drive_node", "DriveNode_ESP32C6", "box", "Env_CAN_Nodes"), ("drive_can", "DriveNode_SN65HVD230", "box", "Env_CAN_Nodes"),
("power_node", "PowerNode_ESP32C6", "box", "Env_Power"), ("power_can", "PowerNode_SN65HVD230", "box", "Env_Power"),
("battery", "Battery_4S_LFP", "box", "Env_Power"), ("relay", "Relay_Socket", "box", "Env_Power"),
("fuse", "FuseBlock", "box", "Env_Power"), ("charger", "Charger25Click", "box", "Env_Power"),
("ina226", "INA226", "box", "Env_Power"), ("qi_coil", "QiCoil", "cyl", "Env_Power"),
("qi_board", "QiReceiverBoard", "box", "Env_Power"),
("estop_head", "EStop_Head", "cyl", "Env_Power"), ("estop_body", "EStop_Body", "cyl", "Env_Power"),
("vac_node", "VacuumNode_ESP32C6mini", "box", "Env_Vacuum"), ("vac_can", "VacuumNode_SN65HVD230", "box", "Env_Vacuum"),
("fan", "WS7040_Blower", "cyl", "Env_Vacuum"), ("fan_outlet", "WS7040_Outlet", "box", "Env_Vacuum"),
("fan_driver", "WS7040_Driver", "box", "Env_Vacuum"),
]
# notes from the sheet (column I) by key
notes = {}
for r in range(122, 170):
    try:
        k = sh.get("A%d" % r)
    except Exception:
        continue
    try:
        notes[k] = sh.get("I%d" % r)
    except Exception:
        pass
for key, name, kind, g in E:
    p = "Params.%s_" % key
    if kind == "box":
        o = doc.addObject("Part::Box", name)
        o.setExpression("Length", p + "L"); o.setExpression("Width", p + "W"); o.setExpression("Height", p + "H")
        o.setExpression(".Placement.Base.x", "%sx - %sL / 2" % (p, p))
        o.setExpression(".Placement.Base.y", "%sy - %sW / 2" % (p, p))
    else:
        o = doc.addObject("Part::Cylinder", name)
        o.setExpression("Radius", p + "L / 2"); o.setExpression("Height", p + "H")
        o.setExpression(".Placement.Base.x", p + "x")
        o.setExpression(".Placement.Base.y", p + "y")
    o.setExpression(".Placement.Base.z", p + "z")
    o.Label2 = notes.get(key, "")
    doc.getObject(g).addObject(o)
    vo = o.ViewObject
    if vo:
        vo.ShapeColor = (0.85, 0.05, 0.05) if key == "estop_head" else ((0.95, 0.80, 0.10) if key == "battery" else COL[g])
for n in ["Lidar_C1", "Caster"]:
    doc.getObject(n).ViewObject.ShapeColor = (0.15, 0.15, 0.15)
for n in ["DRV8874_L", "DRV8874_R"]:
    doc.getObject(n).ViewObject.ShapeColor = COL["Env_CAN_Nodes"]
for n in ["D36V50F5_A", "D36V50F5_B", "D36V28F5"]:
    doc.getObject(n).ViewObject.ShapeColor = COL["Env_Power"]
doc.recompute()
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
print("n objects", len(doc.Objects))
doc.save()
