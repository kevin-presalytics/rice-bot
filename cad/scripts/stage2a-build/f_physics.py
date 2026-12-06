# Physics properties on every component (stage 1 envelopes/vendor parts + stage 2a printed parts).
# Masses live in Params (<alias>_m); each object's Mass is an expression on it. Where one alias covers
# several solids (motor = encoder + can + gearbox + shaft, e-stop head + body, ...), it is split by modeled volume.
URL = {
 "lidar": "https://www.slamtec.com/en/C1/Spec https://files.waveshare.com/wiki/RPLIDAR-C1/SLAMTEC_rplidar_datasheet_C1_v1.0_en.pdf",
 "caster": "https://www.pololu.com/product/955", "drv": "https://www.pololu.com/product/4035",
 "d50": "https://www.pololu.com/product/4091", "d28": "https://www.pololu.com/product/3782", "hub": "https://www.pololu.com/product/1083",
 "motor": "https://abra-electronics.com/electromechanical/motors/gear-motors/metal-gearmotors/jgb37-520-series/jgb37-520-6v45-e-6v-45rpm-jgb37-520-high-torque-class-geared-motor-with-encoderand-wires.html",
 "pi": "https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-product-brief.pdf https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf",
 "nano": "https://developer.nvidia.com/embedded/learn/jetson-nano-2gb-devkit-user-guide",
 "esp": "https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/user_guide.html",
 "espmini": "https://www.espboards.dev/esp32/esp32-c6-super-mini/", "sn65": "https://www.ti.com/product/SN65HVD230",
 "canable": "https://canable.io/", "imu": "https://invensense.tdk.com/products/motion-tracking/6-axis/icm-42688-p/",
 "tof": "https://www.st.com/en/imaging-and-photonics-solutions/vl53l4cd.html", "cam": "https://www.waveshare.com/imx219-120-camera.htm",
 "fan": "https://pdf.directindustry.com/pdf/zhejiang-weicheng-blower-co-ltd/wm7040-12v/4571541-1105264.html",
 "batt": "https://mantech.co.za/Datasheets/Products/r-lfp12.8v6ah-230619a.pdf",
 "chg": "https://www.mikroe.com/charger-25-click https://www.mouser.com/datasheet/2/272/Charger_25_Click-3318480.pdf",
 "qi": "https://www.microchip.com/en-us/development-tool/QI-WIRELESS-15W-RECEIVER", "ina": "https://www.ti.com/product/INA226",
 "none": "none published (generic part, product not chosen)",
}
# alias -> (objects, material, datasheet key, mass source)
EST13 = "estimate (component-selection section 13)"
ESTPH = "estimate (placeholder, nothing published for the generic part)"
C = {
 "nano": (["JetsonNano"], "dev kit: PCB + aluminium heatsink + fan", "nano", EST13 + "; no mass in the NVIDIA user guide"),
 "pi": (["RaspberryPi4B"], "PCB FR4 + components + heatsink/fan", "pi", EST13 + "; not in the product brief"),
 "canable": (["CANable2"], "PCB FR4 + components", "canable", ESTPH),
 "lidar_c1": (["Lidar_C1"], "plastic housing, motor, optics", "lidar", "datasheet (Slamtec C1: 110 g)"),
 "lidar_adapter": (["LidarUSBAdapter"], "PCB FR4 + components", "lidar", ESTPH),
 "camera": (["CameraBoard", "CameraLens"], "PCB + M12 lens", "cam", EST13),
 "imu": (["IMU_ICM42688"], "PCB FR4 breakout", "imu", ESTPH),
 "tof_l": (["ToF_Cliff_L"], "PCB FR4 breakout", "tof", ESTPH), "tof_r": (["ToF_Cliff_R"], "PCB FR4 breakout", "tof", ESTPH),
 "bump_sw_l": (["BumperSwitch_L"], "plastic microswitch", "none", ESTPH), "bump_sw_r": (["BumperSwitch_R"], "plastic microswitch", "none", ESTPH),
 "drop_sw_l": (["WheelDropSwitch_L"], "plastic microswitch", "none", ESTPH), "drop_sw_r": (["WheelDropSwitch_R"], "plastic microswitch", "none", ESTPH),
 "sensor_node": (["SensorNode_ESP32C6"], "PCB FR4 + components", "esp", EST13), "drive_node": (["DriveNode_ESP32C6"], "PCB FR4 + components", "esp", EST13),
 "power_node": (["PowerNode_ESP32C6"], "PCB FR4 + components", "esp", EST13), "vac_node": (["VacuumNode_ESP32C6mini"], "PCB FR4 + components", "espmini", EST13),
 "sensor_can": (["SensorNode_SN65HVD230"], "PCB FR4 breakout", "sn65", ESTPH), "drive_can": (["DriveNode_SN65HVD230"], "PCB FR4 breakout", "sn65", ESTPH),
 "power_can": (["PowerNode_SN65HVD230"], "PCB FR4 breakout", "sn65", ESTPH), "vac_can": (["VacuumNode_SN65HVD230"], "PCB FR4 breakout", "sn65", ESTPH),
 "drv_l": (["DRV8874_L"], "PCB FR4 + components", "drv", "product page (Pololu #4035 specs: 0.9 g)"),
 "drv_r": (["DRV8874_R"], "PCB FR4 + components", "drv", "product page (Pololu #4035 specs: 0.9 g)"),
 "battery": (["Battery_4S_LFP"], "LiFePO4 cells + BMS", "batt", EST13 + "; the example 12.8 V 6 Ah datasheet pack is 820 g but a different shape (151x65x93.5)"),
 "relay": (["Relay_Socket"], "plastic + copper coil", "none", "estimate (1/5 of the section 13 power-bay 100 g)"),
 "fuse": (["FuseBlock"], "plastic + brass", "none", "estimate (1/5 of the section 13 power-bay 100 g)"),
 "dcdc50_a": (["D36V50F5_A"], "PCB FR4 + components", "d50", "product page (Pololu #4091 specs: 7.0 g)"),
 "dcdc50_b": (["D36V50F5_B"], "PCB FR4 + components", "d50", "product page (Pololu #4091 specs: 7.0 g)"),
 "dcdc28": (["D36V28F5"], "PCB FR4 + components", "d28", "product page (Pololu #3782 specs: 3.3 g)"),
 "charger": (["Charger25Click"], "PCB FR4 + components", "chg", ESTPH),
 "ina226": (["INA226"], "PCB FR4 breakout", "ina", ESTPH),
 "qi_coil": (["QiCoil", "QiReceiverBoard"], "copper coil + ferrite; PCB", "qi", EST13 + " (coil + board, split by modeled volume)"),
 "estop_head": (["EStop_Head", "EStop_Body"], "plastic + contact block", "none", ESTPH + "; head + body split by modeled volume"),
 "fan": (["WS7040_Blower", "WS7040_Outlet"], "plastic housing + BLDC motor", "fan", "estimate (1/3 of the section 13 fan+bin+nozzle 300 g); page not reachable"),
 "fan_driver": (["WS7040_Driver"], "PCB FR4 + components", "fan", "estimate (1/3 of the section 13 fan+bin+nozzle 300 g)"),
 "caster_ball": (["Caster"], "steel ball + steel housing", "caster", "product page (Pololu #955: 30 g, 1.05 oz)"),
 "motor": (["Encoder_L", "MotorCan_L", "Gearbox_L", "Shaft_L"], "steel/brass gearbox, DC motor, encoder", "motor", EST13 + "; split by modeled volume"),
 "wheel": (["Wheel_L"], "rubber tyre + plastic rim (assumed)", "none", EST13),
 "hub": (["Hub_L"], "aluminium", "hub", "product page (Pololu #1083 specs: 6.8 g per hub)"),
 "spring": (["Spring_L", "Spring_R"], "steel compression spring", "none", "estimate (placeholder, spring not chosen)"),
}
# Params masses from the product pages
for cell, v, note in [("H139", "0.9", None), ("H140", "0.9", None), ("H148", "7.0", None), ("H149", "7.0", None), ("H150", "3.3", None), ("H164", "6.8", None)]:
    SH.set(cell, v)
SH.set("I139", "Vendor STEP DRV8874 carrier; mass 0.9 g (Pololu #4035 specs)"); SH.set("I140", "Vendor STEP DRV8874 carrier; mass 0.9 g (Pololu #4035 specs)")
SH.set("I148", "Vendor STEP D36V50F5; mass 7.0 g (Pololu #4091 specs)"); SH.set("I149", "Vendor STEP D36V50F5; mass 7.0 g (Pololu #4091 specs)")
SH.set("I150", "Vendor STEP D36V28F5; mass 3.3 g (Pololu #3782 specs)"); SH.set("I164", "Each Pololu hub; 6.8 g (Pololu #1083 specs)")
SH.set("I161", "Vendor STEP Pololu #955; mass 30 g (Pololu specs)")
SH.set("A165", "spring"); SH.set("H165", "1"); SH.setAlias("H165", "spring_m"); SH.set("I165", "Each arm spring D10 placeholder; mass PLACEHOLDER")
doc.recompute()

def coll(o):
    if o.TypeId == "Part::Box": return "box"
    if o.TypeId == "Part::Cylinder": return "cylinder"
    return "mesh"
done = []
for alias, (objs, mat, ds, src) in C.items():
    for n in objs:
        o = doc.getObject(n)
        if len(objs) > 1 and alias != "spring":
            # volume share, frozen as a constant (a live cross-reference between the parts would be cyclic)
            frac = o.Shape.Volume / sum(doc.getObject(m).Shape.Volume for m in objs)
            mexpr = "Params.%s_m * %.4f * 1 g" % (alias, frac)
            dexpr = "Params.%s_m * %.4f / .Shape.Volume * 1000" % (alias, frac)
        else:
            mexpr = "Params.%s_m * 1 g" % alias
            dexpr = "Params.%s_m / .Shape.Volume * 1000" % alias
        add_physics(o, source=src, material=mat, datasheet=URL[ds], collision=coll(o), mass_expr=mexpr, density_expr=dexpr)
        done.append(n)
# right drive unit: an App::Link to DriveUnit_L (same parts, rotated 180 deg)
lk = doc.DriveUnit_R
add_physics(lk, source="sum of the DriveUnit_L sub-parts (link to the left unit); see their MassSource", material="drive unit: motor + hub + wheel",
            datasheet=URL["motor"] + " " + URL["hub"], collision="mesh",
            mass_expr="(Params.motor_m + Params.hub_m + Params.wheel_m) * 1 g",
            density_expr="(Params.motor_m + Params.hub_m + Params.wheel_m) / (Encoder_L.Shape.Volume + MotorCan_L.Shape.Volume + Gearbox_L.Shape.Volume + Shaft_L.Shape.Volume + Hub_L.Shape.Volume + Wheel_L.Shape.Volume) * 1000")
doc.recompute()
bad = [o.Name for o in doc.Objects if not o.isValid()]
print("physics set on", len(done) + 1, "objects; invalid:", bad)
for n in ["Lidar_C1", "Gearbox_L", "EStop_Body", "Caster", "Hub_L", "DriveUnit_R"]:
    o = doc.getObject(n); print(" ", n, round(o.Mass.getValueAs("g").Value, 2), "g  density", round(o.Density, 3), o.SimCollision)
