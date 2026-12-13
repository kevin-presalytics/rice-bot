PT = 'PT-style thread-forming screw for plastics (30 deg, EJOT PT / WN 1411 type), zinc steel'
# BOM item table for the SINGLE-LEVEL alternative (adapted from cad/scripts/drawings-build/bom_items.py; data only).
# Row: (ItemNo, PartName, Qty, BomRef in hardware/bom.md, Source, objects carrying the item, units those objects represent, notes)
# Printed items P01.. follow printlib.printed_parts() order. Hardware counts come from the model's hole sketches
# (2026-12-02 fastening rule; insert_walls.py: M3 insert 24; PT pilots M3 39, M2.5 8, M2 18).
PRINTED = ['SwingArm_L', 'ArmBracket_L', 'SwingArm_R', 'ArmBracket_R', 'ToFMount_L', 'ToFMount_R', 'BasePlate_RL', 'BasePlate_FL', 'BasePlate_RR', 'SeamStrap_Y1', 'SeamStrap_Y2', 'SeamStrap_Y3', 'SeamStrap_L1', 'SeamStrap_L2', 'SeamStrap_R1', 'SeamStrap_R2', 'BasePlate_FR', 'NozzleDuct', 'RiserDuct', 'Bin', 'FanBox', 'BumperGuide_L', 'BumperGuide_R', 'SwitchMount_L', 'SwitchMount_R', 'TopPlate_RL', 'BinHatch', 'Bumper_L', 'Bumper_R', 'BumperSplice', 'LidarCup', 'TopPlate_FL', 'TopPlate_FR', 'TopPlate_RR', 'EStopPanel']

BOUGHT = [
 ("B01", "Raspberry Pi 4B (4 GB or more)", 1, "1.1", "Raspberry Pi 4 Model B", ["RaspberryPi4B"], 1, "detailed vendor model; mass includes the heatsink/fan (B33)"),
 ("B02", "Jetson Nano 2 GB dev kit", 1, "1.2", "NVIDIA Jetson Nano 2 GB Developer Kit (owned)", ["JetsonNano"], 1, "NVIDIA vendor STEP (P3541 v1.1; USB 3.0 connector missing: placeholder keep-out); holes 4 x Ø2.75 on 86 x 58 from the model, M2.5 PT screws into pilots; mass estimate"),
 ("B03", "CANable 2.0 USB-CAN adapter", 1, "3.4", "Openlight Labs CANable 2.0 (USB-C)", ["CANable2"], 1, "bom.md qty 2 (1 robot + 1 bench); on BasePlate_FR, on edge in a channel with 2 snap clips"),
 ("B04", "RPLIDAR C1 lidar", 1, "2.1", "Slamtec RPLIDAR C1", ["Lidar_C1"], 1, ""),
 ("B05", "RPLIDAR C1 USB adapter board", 1, "2.1", "included with the RPLIDAR C1", ["LidarUSBAdapter"], 1, "comes with B04"),
 ("B06", "IMX219 camera, 120 deg lens", 1, "2.2", "Waveshare IMX219-120", ["CameraBoard", "CameraLens"], 1, ""),
 ("B07", "IMU breakout ICM-42688-P", 1, "2.4", "ICM-42688-P SPI breakout (product not fixed)", ["IMU_ICM42688"], 1, ""),
 ("B08", "ToF cliff sensor VL53L4CD", 2, "2.5", "VL53L4CD breakout (or VL6180X)", ["ToF_Cliff_L", "ToF_Cliff_R"], 2, ""),
 ("B09", "Lever microswitch", 4, "2.6", "lever microswitch, pack of 10 (bumper 2, wheel drop 2)", ["BumperSwitch_L", "BumperSwitch_R", "WheelDropSwitch_L", "WheelDropSwitch_R", "BumperSwitchLever_L", "BumperSwitchLever_R"], 4, "levers modeled on the 2 bumper switches"),
 ("B10", "ESP32-C6-DevKitC-1 (N8) node board", 3, "3.1", "Espressif ESP32-C6-DevKitC-1-N8", ["SensorNode_ESP32C6", "DriveNode_ESP32C6", "PowerNode_ESP32C6"], 3, "sensor, drive, power nodes; bom.md qty 5 (+ bench, spare)"),
 ("B11", "ESP32-C6 SuperMini node board", 1, "3.2", "ESP32-C6 SuperMini", ["VacuumNode_ESP32C6mini"], 1, "vacuum node; bom.md qty 2 (+ spare)"),
 ("B12", "CAN transceiver SN65HVD230 breakout", 4, "3.3", "TI SN65HVD230 breakout (e.g. Waveshare)", ["SensorNode_SN65HVD230", "DriveNode_SN65HVD230", "PowerNode_SN65HVD230", "VacuumNode_SN65HVD230"], 4, "bom.md qty 6 (+ bench, spare)"),
 ("B13", "Drive motor JGB37-520 12 V 178 rpm, encoder", 2, "4.1", "JGB37-520 12 V ~178 rpm, Hall encoder", ["Encoder_L", "MotorCan_L", "Gearbox_L", "Shaft_L"], 1, "right unit = link of the left (DriveUnit_R)"),
 ("B14", "Wheel hub 6 mm D-shaft", 2, "4.2", "Pololu universal aluminium hub 6 mm", ["Hub_L"], 1, "right via DriveUnit_R"),
 ("B15", "Wheel 65-70 mm rubber", 2, "4.2", "65-70 mm rubber wheel (product not chosen)", ["Wheel_L"], 1, "right via DriveUnit_R; size ASSUMED"),
 ("B16", "Ball caster 3/4 in metal", 1, "4.3", "Pololu #955", ["Caster"], 1, ""),
 ("B17", "Motor driver DRV8874 carrier", 2, "4.4", "Pololu #4035", ["DRV8874_L", "DRV8874_R"], 2, ""),
 ("B18", "Vacuum blower WS7040-12V", 1, "5.1", "Wonsmart WS7040-12V brushless blower", ["WS7040_Blower", "WS7040_Outlet"], 1, ""),
 ("B19", "Blower driver board (WS7040)", 1, "5.1", "driver board sold with the WS7040", ["WS7040_Driver"], 1, ""),
 ("B20", "Filter sheet (cut to fit)", 1, "5.4", "replacement vacuum filter sheet", ["FilterSheet"], 1, "placeholder 1.5 mm"),
 ("B21", "Battery 12.8 V 4S LiFePO4 ~6 Ah with BMS", 1, "6.1", "ready-made 4S LFP pack (buy after the vacuum test)", ["Battery_4S_LFP"], 1, "shape not chosen"),
 ("B22", "Charger MikroE Charger 25 Click", 1, "6.2", "MikroE Charger 25 Click (BQ25792)", ["Charger25Click"], 1, ""),
 ("B23", "Qi receiver 15 W (coil + board)", 1, "6.3", "15 W Qi receiver module, 5-12 V out", ["QiCoil", "QiReceiverBoard"], 1, ""),
 ("B24", "Battery monitor INA226 breakout", 1, "6.6", "INA226 breakout + shunt", ["INA226"], 1, ""),
 ("B25", "5 V regulator Pololu D36V50F5", 2, "6.8", "Pololu #4091", ["D36V50F5_A", "D36V50F5_B"], 2, ""),
 ("B26", "5 V regulator Pololu D36V28F5", 1, "6.9", "Pololu #3782", ["D36V28F5"], 1, ""),
 ("B27", "E-stop 22 mm latching, NC + NO", 1, "6.10", "22 mm mushroom e-stop (product not chosen)", ["EStop_Head", "EStop_Body"], 1, ""),
 ("B28", "Relay 12 V 30-40 A + socket", 1, "6.11", "12 V automotive relay + socket", ["Relay_Socket"], 1, ""),
 ("B29", "Mini blade fuse block 4-6 way", 1, "6.14", "mini blade fuse block", ["FuseBlock"], 1, "fuses: B45"),
 ("B30", "Double-sided foam tape (VHB), 1 mm", 1, "-", "3M VHB or similar (not in bom.md yet)", [], 0, "not modeled: holds the 2 lip-less hanging CAN boards (VacCAN, SensorCAN) and the battery foam pads"),
 ("B31", "Foam gasket tape, EPDM closed-cell 1.5 mm", 1, "-", "EPDM foam tape (not in bom.md yet)", ["Seal_DuctBin", "Seal_FilterLobe", "Seal_BinRim"], 1, "3 seals cut from 1 roll, modeled installed at gasket_t 1.0 (33 % squeeze): duct C-bin, fan-box lobe-filter window, bin rim-hatch"),
 # bought, not modeled (on the robot)
 ("B32", "microSD card 64 GB A2", 2, "1.3", "64 GB A2 / U3 microSD", [], 0, "not modeled; Pi + Nano"),
 ("B33", "Pi heatsink + 5 V fan, low profile", 1, "1.4", "product not chosen", [], 0, "not modeled: space reserved (KeepOuts PiCoolerZone), mass in B01"),
 ("B34", "Nano fan 40 mm 5 V", 1, "1.5", "40 mm 5 V fan", [], 0, "not modeled (NanoFanAir keep-out); mass in B02"),
 ("B35", "Ethernet cable Cat6 flat ~0.3 m", 1, "1.6", "Cat6 flat patch cable", [], 0, "not modeled (PiPortCables keep-out)"),
 ("B36", "USB-A to USB-C cable, short", 1, "-", "for the CANable 2.0 (USB-C, canable.io); right-angle USB-C end; route ~17 cm, so >= 25 cm for slack when the deck is lifted (PLACEHOLDER)", [], 0, "not modeled; not in bom.md yet"),
 ("B37", "CSI ribbon 15-pin 1 mm 30 cm", 1, "2.3", "15-pin FFC", [], 0, "not modeled (CSI ribbon keep-out)"),
 ("B38", "Floor light LED strip 12 V", 1, "2.7", "white LED strip, short", [], 0, "not modeled"),
 ("B39", "Buzzer + RGB LED", 1, "2.8", "buzzer, WS2812 or discrete LED", [], 0, "not modeled"),
 ("B40", "JST-GH 4-pin cables + headers", 1, "3.5", "pre-crimped JST-GH kit", [], 0, "not modeled"),
 ("B41", "Fan power switch, logic-level MOSFET module", 1, "5.2", "N-MOSFET module, 3.3 V gate", [], 0, "not modeled"),
 ("B42", "Fan current sense INA180 / ACS724", 1, "5.3", "INA180 or ACS724 module", [], 0, "not modeled"),
 ("B43", "NTC thermistor 10 k", 2, "6.7", "10 kOhm NTC", [], 0, "not modeled"),
 ("B44", "Main switch DC >= 20 A", 1, "6.12", "rocker or key switch", [], 0, "not modeled (power-switch keep-out)"),
 ("B45", "Mini blade fuses (assortment)", 1, "6.14", "fuse assortment", [], 0, "not modeled"),
 ("B46", "XT60 connector pairs", 5, "6.13", "XT60", [], 0, "not modeled"),
 ("B47", "Wire 16 + 22 AWG silicone, CAN twisted pair", 1, "6.15", "wire set", [], 0, "not modeled"),
 ("B48", "Bulk capacitors 470-1000 uF", 1, "6.16", "electrolytic kit", [], 0, "not modeled"),
 ("B49", "Pre-filter mesh (fine)", 1, "5.4", "fine mesh, cut to fit", [], 0, "not modeled"),
]
HARDWARE = [
 # Fastening rule 2026-12-02 (design-brief 4): inserts only where a joint is opened often; PT self-tapping screws elsewhere.
 # Counts from the model (insert_walls.py: 24 insert pockets, 65 pilot holes = M3 39, M2.5 8, M2 18). Pilot data: Params st_*
 # (EJOT DELTA PT boss design: hole 0.8 d1, boss 2 d1, engagement 2 d1). Screw length = clamped part + engagement, the
 # longest kit length that keeps the tip >= 0.5 d1 above a blind pilot's bottom.
 ("H01", "M3 heat-set insert ruthex RX-M3x5.7", 24, "7.2", "ruthex RX-M3x5.7 (100-pc pack): hole 4.0, L 5.7", [], 0,
  "kept only where opened often: top plate onto pillars/posts 14 + lidar-cup ears 4 (top-plate screws), RiserDuct lugs 2 (battery access), shoulder-screw seats 4 (pivots, guide pins: machine thread)"),
 ("H02", "M3 x 8 socket head, top plate to supports", 18, "7.2", "ISO 4762 M3 x 8", [], 0, "counterbored in the top plate: wall pillars 8, posts 6, lidar-cup ears 4 (into inserts)"),
 ("H03", "M3 x 8 socket/pan head, RiserDuct from below", 2, "7.2", "ISO 4762 / ISO 7380 M3 x 8", [], 0, "through the 4 mm base plate into the 2 RiserDuct inserts (battery access)"),
 ("H04", "M3 low-head screw DIN 7984 into the gearbox face", 8, "7.2", "DIN 7984 M3", ["GearboxScrewHead1_L", "GearboxScrewHead2_L", "GearboxScrewHead3_L", "GearboxScrewHead4_L"], 4, "4 per arm; heads modeled (right via DriveUnit_R)"),
 ("H05", "Shoulder screw D4, M3 thread (PLACEHOLDER)", 4, "4.5", "ISO 7379 D4 / M3", [], 0, "swing-arm pivots 2, bumper guide pins 2 (into inserts)"),
 ("H06", "M2.5 x 5 screw (ISO 7380)", 4, "7.2", "M2.5 x 5", [], 0, "RPLIDAR C1 from below the cup floor: 3.5 mm thread (max 4)"),
 ("H07", "PT screw M3 x 10 pan head", 23, "7.2", "%s; pilot st_m3_pilot 2.4" % PT, [], 0,
  "from below through the 4 mm base plate: ArmBracket 4, BumperGuide 4, SwitchMount 4, NozzleDuct 2, FanBox 3, EStopPanel 2; ToFMount 4 from the top (engagement 6)"),
 ("H08", "PT screw M3 x 10 countersunk", 14, "7.2", "%s, 90 deg countersunk; pilot 2.4" % PT, [], 0, "flush in the base plate into the 7 SeamStraps (through pilots, engagement 6)"),
 ("H09", "PT screw M3 x 8 pan head", 2, "7.2", "%s; pilot 2.4" % PT, [], 0, "BumperSplice (2 mm) into Bumper_L/_R (engagement 6)"),
 ("H10", "PT screw M2.5 x 6 pan head", 8, "7.2", "%s; pilot st_m25_pilot 2.0 (M2.6 if the kit has no M2.5: set st_m25_d 2.6)" % PT, [], 0, "Pi 4 hanging posts 4, Jetson Nano posts 4 (board 1.6 + engagement 4.4)"),
 ("H11", "PT screw M2 x 5 pan head", 8, "7.2", "%s; pilot st_m2_pilot 1.6" % PT, [], 0, "D36V50F5 x2 (3 each), D36V28F5 (2) on the top-plate posts (engagement 3.4)"),
 ("H12", "PT screw M2 x 10 pan head", 4, "7.2", "%s; pilot 1.6" % PT, [], 0, "bumper microswitches (6 mm body + engagement 4)"),
 ("H13", "PT screw M2 x 6 pan head", 6, "7.2", "%s; pilot 1.6" % PT, [], 0, "caster 2 (2.2 flange, through the plate); camera board 4 on the lidar cup (board not measured)"),
 ("H14", "Compression spring, swing arm D10 x 11.5 (PLACEHOLDER)", 2, "4.5", "spring, rate not chosen", ["Spring_L", "Spring_R"], 2, ""),
 ("H15", "Compression spring, bumper return D5 (PLACEHOLDER)", 2, "4.5", "spring, rate not chosen", ["BumperSpring_L", "BumperSpring_R"], 2, ""),
]
