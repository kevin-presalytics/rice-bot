# Layout Notes: Stage 1 (bought-part envelopes and first-pass layout)

Model: `cad/rice-bot.FCStd` (document `rice_bot`). Spec: [design-brief.md](design-brief.md). Date: 2026-11-30.
Screenshots: `drawings/stage1-iso.png`, `stage1-top.png`, `stage1-front.png` (looking at the robot's front face, from +X) and `stage1-right.png` (the robot's right side, from −Y). The scan-plane disc and front-zone box are hidden in the screenshots only.

Frame: ROS `base_footprint`, mm. Origin on the floor under the axle midpoint, +X forward, +Y left, +Z up.

## How the model is organised
| Tree item | Contents |
|---|---|
| `Params` | Spreadsheet. Key parameters in rows 3–118; **parts table from row 120** (one row per bought part: `L` (X), `W` (Y), `H` (Z), center `x`, `y`, bottom `z`, `mass`). Aliases are `<part>_L`, `<part>_x`, `<part>_m`, etc. To move a part, edit its row. |
| `Reference` | `D_Outline` (fully constrained sketch: arc `turn_radius`, front line at `front_offset`), `D_Prism` (outline extruded to `lidar_top_z`, hidden, used by the checks), `TurningCircle`, `FrontZone_Limit` (the forbidden volume above `front_zone_max_z` in the front zone). |
| `Envelopes/Drive` | `DriveUnit_L` (App::Part: encoder, motor can, gearbox, shaft, Pololu hub, wheel), `DriveUnit_R` (**App::Link** to the left unit, rotated 180° about Z: edit only the left one), `Caster`. |
| `Envelopes/Compute, Sensors, CAN_Nodes, Power, Vacuum` | Box and cylinder envelopes, plus vendor solids (`Lidar_C1`, `DRV8874_*`, `D36V50F5_*`, `D36V28F5`). `Camera_IMX219` is an App::Part tilted by `camera_tilt`. Each object's `Label2` gives its source and whether the size is approximate. |
| `KeepOuts/*` | Transparent volumes: `ScanPlane`, `CameraView/CameraCone`, `BumperZone`, `NanoFanAir`, `PiPortCables`, `QiMetalFree`, `DriveKeepOuts_L/R` (`MotorTravel`, `WheelWell`, `SwingArmZone`; the right side uses Part::Mirroring because the arm zone isn't symmetric in X). `KeepOuts/VacuumPath` reserves space for the printed parts: `NozzleZone`, `DuctRiser`, `DuctOverBattery`, `FilterZone`, `BinZone`. |

Vendor parts are loaded from `vendor/brep/*.brep` and normalised to a local frame (center XY, bottom at Z = 0; the caster has its ball at Z = 0 and its mount face at 20.95; the lidar keeps its native frame with solids 7–13, the cable and USB adapter, removed).

## Levels
| Level | Z (mm) | What's there |
|---|---|---|
| Floor to base plate underside | 0 – 20.95 | Wheels, caster, nozzle lip (Z 4), Qi coil skin, ToF sensors (Z 15–18) |
| Base plate | 20.95 – 24.95 | Set by the caster mount height (`caster_mount_z`, from the STEP) |
| Lower level | 24.95 – 65.5 | Motors (axis Z 41, ±5 travel), battery, blower, power shelf over the Qi coil (Z 38–58), fuse block, fan driver |
| Upper deck | top at 69.5 (motor top + travel + 1 + deck) | Nano, Pi, CAN nodes, drivers, relay, D36V50F5_A; boards on 3 mm standoffs (Z 72.5) |
| Lidar | base 98.7, scan plane ≈ 129.2, top 140 | Nothing else above `max_part_z` = 124.2 |

## Layout summary
- **Front zone (X > −25, ≤ 90 tall):** the motors sit coaxially on the axle, with the encoder ends at Y = ±33. The nozzle (X 20) and duct riser run between the encoder ends. On the upper deck there are only low boards: the IMU at (0, 0), the sensor node and its SN65 on the left, the drive node and its SN65 on the right, a DRV8874 on each side (top at Z 84.5). The camera is at (34, 0, 76), tilted 25°. The bumper switches are at (37, ±60), and the ToF cliff sensors are just outboard of the wheel wells at (33, ±156).
- **Centre column:** the battery lies across Y just behind the motors (X −22…−92, low). The duct runs over it (Z 61–76) to the bin. The lidar sits on a mount above the duct, with its USB adapter board underneath (Z 78–94). The **bin** (X −100…−160, Y ±28, Z 70–122, ≈140 ml inside) sits on the filter, which sits on the **WS7040 lying flat** (inlet up) at X −135. The outlet exhausts to the rear at Y +25. **The bin lifts out through the top cover behind the lidar.** That fixes the stage-0 problem where the bin could only come out the rear.
- **Left:** the Jetson Nano is on the upper deck (X −26…−126, Y 30…110), with its fan air keep-out above. Below it are the fuse block (lower level, behind the left swing arm) and the fan driver (lower level, behind the battery). The **e-stop** is at rear left (−140, 50); its head top is at Z 124, 5.2 mm under the scan plane.
- **Right:** the Pi lies with its long side along Y and its USB/Ethernet end facing −Y. The cable keep-out is toward the side wall, so it's **no longer in the front zone**. The CANable is in a USB port, reaching r = 169 mm. The power bay is split. On the upper deck, rear right: relay, D36V50F5_A, power node and SN65. On a lower shelf over the Qi coil: Qi board, charger 25 Click (long side along Y), INA226, D36V50F5_B and D36V28F5. The Qi coil is in the underside at (−88, −102). The vacuum node and its SN65 sit next to the blower.

## Bought-part table
Center (x, y), bottom z, and bounding box in the base_footprint frame (from the model after the final recompute).

| Group | Object | Level | (x, y, z_bottom) | X | Y | Z |
|---|---|---|---|---|---|---|
| CAN_Nodes | DRV8874_L | upper deck | (28, 97, 72.5) | 20.4…35.6 | 88.1…105.9 | 72.5…75.3 |
| CAN_Nodes | DRV8874_R | upper deck | (28, -97, 72.5) | 20.4…35.6 | -105.9…-88.1 | 72.5…75.3 |
| CAN_Nodes | DriveNode_ESP32C6 | upper deck | (10, -45, 72.5) | -16.0…36.0 | -58.0…-32.0 | 72.5…84.5 |
| CAN_Nodes | DriveNode_SN65HVD230 | upper deck | (28, -72, 72.5) | 18.0…38.0 | -79.5…-64.5 | 72.5…76.5 |
| CAN_Nodes | SensorNode_ESP32C6 | upper deck | (10, 45, 72.5) | -16.0…36.0 | 32.0…58.0 | 72.5…84.5 |
| CAN_Nodes | SensorNode_SN65HVD230 | upper deck | (28, 72, 72.5) | 18.0…38.0 | 64.5…79.5 | 72.5…76.5 |
| Compute | CANable2 | upper deck | (-45, -138, 76.5) | -54.0…-36.0 | -160.0…-115.0 | 76.5…85.5 |
| Compute | JetsonNano | upper deck | (-76, 70, 72.5) | -126.0…-26.0 | 30.0…110.0 | 72.5…101.5 |
| Compute | RaspberryPi4B | upper deck | (-58, -72, 72.5) | -86.0…-30.0 | -115.0…-30.0 | 72.5…97.5 |
| Drive | Caster | below base | (-155, 0, 0.0) | -166.4…-143.6 | -11.4…11.4 | 0.0…21.0 |
| Drive | Encoder_L | lower | (0, 41, 22.5) | -18.5…18.5 | 33.0…49.0 | 22.5…59.5 |
| Drive | Encoder_R | lower | (-0, -41, 22.5) | -18.5…18.5 | -49.0…-33.0 | 22.5…59.5 |
| Drive | Gearbox_L | lower | (0, 95, 22.5) | -18.5…18.5 | 82.0…108.5 | 22.5…59.5 |
| Drive | Gearbox_R | lower | (-0, -95, 22.5) | -18.5…18.5 | -108.5…-82.0 | 22.5…59.5 |
| Drive | Hub_L | lower | (0, 114, 21.3) | -12.7…12.7 | 109.5…118.7 | 21.3…46.7 |
| Drive | Hub_R | lower | (-0, -114, 21.3) | -12.7…12.7 | -118.7…-109.5 | 21.3…46.7 |
| Drive | MotorCan_L | lower | (0, 66, 23.5) | -17.5…17.5 | 49.0…82.0 | 23.5…58.5 |
| Drive | MotorCan_R | lower | (-0, -66, 23.5) | -17.5…17.5 | -82.0…-49.0 | 23.5…58.5 |
| Drive | Shaft_L | lower | (0, 116, 31.0) | -3.0…3.0 | 108.5…123.5 | 31.0…37.0 |
| Drive | Shaft_R | lower | (-0, -116, 31.0) | -3.0…3.0 | -123.5…-108.5 | 31.0…37.0 |
| Drive | Wheel_L | below base | (0, 132, -0.0) | -34.0…34.0 | 118.7…144.7 | -0.0…68.0 |
| Drive | Wheel_R | below base | (-0, -132, -0.0) | -34.0…34.0 | -144.7…-118.7 | -0.0…68.0 |
| Power | Battery_4S_LFP | lower | (-57, 0, 24.9) | -92.0…-22.0 | -65.0…65.0 | 24.9…60.0 |
| Power | Charger25Click | lower | (-75, -95, 48.0) | -87.5…-62.5 | -123.5…-66.5 | 48.0…58.0 |
| Power | D36V28F5 | lower | (-110, -75, 38.0) | -118.9…-101.1 | -85.2…-64.8 | 38.0…46.8 |
| Power | D36V50F5_A | upper deck | (-130, -75, 72.5) | -142.7…-117.3 | -87.7…-62.3 | 72.5…82.0 |
| Power | D36V50F5_B | lower | (-110, -100, 44.0) | -122.7…-97.3 | -112.7…-87.3 | 44.0…53.5 |
| Power | EStop_Body | spans decks | (-140, 50, 54.0) | -154.0…-126.0 | 36.0…64.0 | 54.0…104.0 |
| Power | EStop_Head | upper deck | (-140, 50, 104.0) | -160.0…-120.0 | 30.0…70.0 | 104.0…124.0 |
| Power | FuseBlock | lower | (-73, 98, 27.9) | -93.0…-53.0 | 68.0…128.0 | 27.9…53.0 |
| Power | INA226 | lower | (-110, -100, 38.0) | -122.5…-97.5 | -110.0…-90.0 | 38.0…41.0 |
| Power | PowerNode_ESP32C6 | upper deck | (-101, -88, 72.5) | -114.0…-88.0 | -114.0…-62.0 | 72.5…84.5 |
| Power | PowerNode_SN65HVD230 | upper deck | (-127, -45, 72.5) | -134.5…-119.5 | -55.0…-35.0 | 72.5…76.5 |
| Power | QiCoil | lower | (-88, -102, 22.9) | -113.0…-63.0 | -127.0…-77.0 | 22.9…25.9 |
| Power | QiReceiverBoard | lower | (-75, -95, 38.0) | -95.0…-55.0 | -110.0…-80.0 | 38.0…44.0 |
| Power | Relay_Socket | upper deck | (-103, -45, 72.5) | -118.0…-88.0 | -60.0…-30.0 | 72.5…112.5 |
| Sensors | BumperSwitch_L | lower | (37, 60, 35.0) | 32.0…42.0 | 50.0…70.0 | 35.0…41.0 |
| Sensors | BumperSwitch_R | lower | (37, -60, 35.0) | 32.0…42.0 | -70.0…-50.0 | 35.0…41.0 |
| Sensors | CameraBoard | spans decks | (34, 0, 64.8) | 28.2…39.8 | -12.5…12.5 | 64.8…87.2 |
| Sensors | CameraLens | spans decks | (40, 0, 64.2) | 31.8…48.6 | -7.0…7.0 | 64.2…82.0 |
| Sensors | IMU_ICM42688 | upper deck | (0, 0, 72.5) | -10.0…10.0 | -7.5…7.5 | 72.5…75.5 |
| Sensors | LidarUSBAdapter | upper deck | (-62, 0, 78.0) | -98.5…-25.5 | -26.0…26.0 | 78.0…94.0 |
| Sensors | Lidar_C1 | top | (-60, 0, 98.5) | -87.9…-32.1 | -27.9…27.9 | 98.5…140.0 |
| Sensors | ToF_Cliff_L | below base | (33, 156, 15.0) | 26.5…39.5 | 147.0…165.0 | 15.0…18.0 |
| Sensors | ToF_Cliff_R | below base | (33, -156, 15.0) | 26.5…39.5 | -165.0…-147.0 | 15.0…18.0 |
| Sensors | WheelDropSwitch_L | lower | (-40, 90, 40.0) | -45.0…-35.0 | 80.0…100.0 | 40.0…46.0 |
| Sensors | WheelDropSwitch_R | lower | (-40, -90, 40.0) | -45.0…-35.0 | -100.0…-80.0 | 40.0…46.0 |
| Vacuum | VacuumNode_ESP32C6mini | lower | (-130, -55, 27.9) | -141.2…-118.8 | -64.0…-46.0 | 27.9…33.0 |
| Vacuum | VacuumNode_SN65HVD230 | lower | (-130, -80, 27.9) | -140.0…-120.0 | -87.5…-72.5 | 27.9…31.9 |
| Vacuum | WS7040_Blower | lower | (-135, 0, 24.9) | -170.0…-100.0 | -35.0…35.0 | 24.9…65.0 |
| Vacuum | WS7040_Driver | lower | (-115, 62, 27.9) | -135.0…-95.0 | 37.0…87.0 | 27.9…43.0 |
| Vacuum | WS7040_Outlet | lower | (-150, 25, 35.0) | -166.0…-135.0 | 15.0…35.0 | 35.0…55.0 |
| VacuumPath | BinZone | upper deck | (-130, 0, 70.0) | -160.0…-100.0 | -28.0…28.0 | 70.0…122.0 |
| VacuumPath | DuctOverBattery | spans decks | (-61, 0, 61.0) | -100.0…-22.0 | -22.5…22.5 | 61.0…76.0 |
| VacuumPath | DuctRiser | below base | (-6, 0, 4.0) | -22.0…10.0 | -29.0…29.0 | 4.0…65.5 |
| VacuumPath | FilterZone | spans decks | (-130, 0, 65.0) | -160.0…-100.0 | -28.0…28.0 | 65.0…70.0 |
| VacuumPath | NozzleZone | below base | (20, 0, 4.0) | 10.0…30.0 | -32.4…32.4 | 4.0…30.0 |


## Params
All values are in `Params`. Values marked ASSUMED or PLACEHOLDER below are first-pass values, not decisions.

| Alias | Value | Note |
|---|---|---|
| `turn_radius` | 175.0 | Rear arc radius about the origin; whole body inside it |
| `front_offset` | 50.0 | Axle to flat front face |
| `body_width_front` | 335.41 | Width at the front corners (derived) |
| `toe_kick_height` | 100.0 | ASSUMED, measure the real cabinets |
| `toe_kick_depth` | 75.0 | ASSUMED, measure |
| `front_zone_max_z` | 90.0 | Max height within toe_kick_depth of the front face |
| `front_zone_x` | -25.0 | Rear edge of the front zone (derived) |
| `outline_margin` | 5.0 | PLACEHOLDER: shell wall + clearance kept free inside the D outline |
| `wall` | 2.4 | Default printed wall |
| `deck` | 4.0 | Printed deck/plate thickness |
| `print_x` | 220.0 | Printer volume X (ASSUMED) |
| `print_y` | 220.0 | Printer volume Y (ASSUMED) |
| `print_z` | 250.0 | Printer volume Z (ASSUMED) |
| `wheel_dia` | 68.0 | ASSUMED, wheel product not chosen |
| `wheel_width` | 26.0 | ASSUMED |
| `wheel_recess_dia` | 20.0 | approx (brief) |
| `wheel_recess_depth` | 6.0 | PLACEHOLDER |
| `axle_z` | 34.0 | Axle height = wheel radius |
| `motor_gap` | 66.0 | Clear gap between the encoder ends (duct passes here) |
| `motor_shaft_offset` | 7.0 | JGB37 output shaft offset from the motor axis |
| `motor_axis_z` | 41.0 | Motor body sits ABOVE the shaft |
| `gearbox_dia` | 37.0 | JGB37 gearbox |
| `gearbox_len` | 26.5 | JGB37 gearbox |
| `motor_can_dia` | 35.0 | approx |
| `motor_can_len` | 33.0 | approx |
| `encoder_dia` | 37.0 | approx |
| `encoder_len` | 16.0 | approx |
| `motor_len` | 75.5 | derived |
| `motor_inner_y` | 33.0 | Encoder end Y |
| `motor_outer_y` | 108.5 | Gearbox output face Y |
| `shaft_dia` | 6.0 | D shaft |
| `shaft_len` | 15.0 | JGB37 output shaft |
| `susp_travel` | 5.0 | Swing-arm travel +/- (brief §4.2) |
| `hub_gap` | 1.0 | PLACEHOLDER gap gearbox face to hub boss |
| `hub_len` | 9.2 | Pololu 6 mm hub length, from vendor STEP |
| `wheel_inner_y` | 118.7 | Wheel inner face (on the hub flange) |
| `arm_zone_x_rear` | -50.0 | PLACEHOLDER swing-arm space, rear limit (pivot behind axle) |
| `arm_zone_x_front` | 22.0 | PLACEHOLDER swing-arm space, front limit |
| `arm_zone_y_in` | 66.0 | PLACEHOLDER swing-arm space, inner Y (outboard of the battery) |
| `caster_x` | -155.0 | Ball caster on Y = 0; moved back from the brief's e.g. -145 for wheel share (stage 1) |
| `caster_mount_z` | 20.95 | Caster mount face above floor, from the Pololu #955 STEP |
| `base_z` | 20.95 | Base plate underside |
| `plate_top_z` | 24.95 | Base plate top = lower level floor |
| `upper_deck_top` | 69.5 | Upper deck top: motor top + travel + 1 mm + deck |
| `board_standoff` | 3.0 | PLACEHOLDER PCB standoff height |
| `board_z` | 72.5 | Underside of boards on the upper deck |
| `lower_board_z` | 27.95 | Underside of boards on the base plate |
| `lower_shelf_top` | 38.0 | PLACEHOLDER small shelf over the Qi coil (>= coil top + qi_clear) |
| `lidar_x` | -60.0 | brief §2 |
| `lidar_top_z` | 140.0 | Highest point of the robot (brief §2) |
| `lidar_height` | 41.3 | RPLIDAR C1 datasheet / STEP |
| `lidar_scan_offset` | 30.5 | Scan plane above the lidar base: middle of the STEP window Z 23.1-37.8 (approx, verify) |
| `lidar_base_z` | 98.7 | derived |
| `lidar_scan_z` | 129.2 | derived |
| `scan_clearance` | 5.0 | ASSUMED min gap below the scan plane for everything else |
| `scan_disc_r` | 195.0 | Scan keep-out radius (brief) |
| `max_part_z` | 124.2 | Highest allowed point of anything but the lidar |
| `nozzle_width` | 60.0 | brief §2 |
| `nozzle_slot` | 5.0 | brief §2 |
| `nozzle_x` | 20.0 | Inlet center X |
| `nozzle_gap` | 4.0 | Lip to floor |
| `duct_width` | 58.0 | Riser outer width between the motors (motor_gap - 2x4) |
| `duct_ob_width` | 45.0 | Duct outer width over the battery (inner ~40x10 = 400 mm2 > 300 inlet) |
| `duct_bottom` | 61.0 | Duct over the battery, underside (battery top + 1) |
| `duct_top` | 76.0 | Duct over the battery, top |
| `bin_x_front` | -100.0 | Bin front wall |
| `bin_len` | 60.0 | Bin outer length X |
| `bin_width` | 56.0 | Bin outer width Y (fits between Nano and relay) |
| `bin_bottom` | 70.0 | Bin underside (fan top + filter frame) |
| `bin_top` | 122.0 | Bin top (below max_part_z); removable from the top, behind the lidar |
| `fan_inlet_dia` | 20.0 | WS7040 approx, verify |
| `cam_x` | 34.0 | Camera board center X |
| `cam_y` | 0.0 |  |
| `cam_z` | 76.0 | Camera board center Z |
| `camera_tilt` | 25.0 | Down from horizontal (brief) |
| `cam_board_w` | 25.0 | approx |
| `cam_board_h` | 24.0 | approx |
| `cam_board_t` | 1.6 | approx |
| `cam_lens_dia` | 14.0 | approx |
| `cam_lens_len` | 12.0 | approx |
| `cam_hfov` | 108.0 | From 120 deg diagonal at 4:3 (approx) |
| `cam_vfov` | 92.0 | From 120 deg diagonal at 4:3 (approx) |
| `cam_cone_len` | 150.0 | Length of the view-cone keep-out |
| `estop_x` | -140.0 | Rear left, behind the Nano |
| `estop_y` | 50.0 |  |
| `estop_panel_z` | 104.0 | Top-cover height at the e-stop (head top = panel + 20 <= max_part_z) |
| `qi_skin` | 2.0 | Plastic skin under the coil (brief: <= 2) |
| `qi_clear` | 10.0 | No metal within this distance of the coil |
| `pi_cable_ko` | 20.0 | Cable space at the Pi USB/Ethernet end (brief) |
| `nano_air_size` | 40.0 | Nano 40 mm fan footprint (brief); position on the board approx (centered) |
| `nano_air_h` | 10.0 | Free air above the Nano heatsink fan (brief) |
| `nozzle_zone_len` | 20.0 | PLACEHOLDER X length reserved for the nozzle body |
| `nozzle_zone_top` | 30.0 | PLACEHOLDER top of the nozzle body |
| `bumper_depth` | 8.0 | PLACEHOLDER bumper skin + travel reserved behind the front face (wall + ~5 mm travel) |
| `bumper_top` | 60.0 | PLACEHOLDER bumper top; must stay under the camera cone at the front face |


## Checks (design-brief §5)
| Check | Result |
|---|---|
| Inside the rear arc / behind the front face (each envelope and vacuum zone cut by `D_Prism`) | **PASS**: 0 mm³ outside. Also **PASS** with a 5 mm `outline_margin` from the arc (closest: CANable r ≈ 169, ToF corners r ≈ 169.7). Max X of any bought part = 48.6 (camera lens). |
| Front zone (X > −25 stays below Z 90) | **PASS**: no volume in `FrontZone_Limit`. Tallest front-zone parts: camera board 87.2, ESP32 nodes 84.5. |
| Solid–solid interference (52 envelope solids, pairwise `common()` > 0.01 mm³) | **PASS**: no clashes. Keep-outs vs envelopes: no hits (each keep-out ignores its own parts). Vacuum zones vs drive keep-outs: no hits. |
| Lidar scan plane (disc r 195 at Z 129.2 ± 5) | **PASS**: nothing but the lidar enters it, and nothing is above `max_part_z` 124.2. |
| E-stop below the scan plane, outside the front zone | **PASS**: head top 124.0 (5.2 below the scan plane), X −120…−160. |
| Camera cone clear | **Envelopes PASS** (no bought part in the cone). **OPEN vs bumper:** the cone crosses the front face (X 50) at Y ±28.9, Z 42.6–77.5, so a full-width bumper 60 mm tall (`bumper_top`) would block the bottom of the image. See open issue 1. |
| Nozzle floor gap | **PASS by construction**: wheel bottoms and caster ball at Z 0.00 (the caster STEP gives 0.005), so the base plate is level and the nozzle lip is at `nozzle_gap` = 4. To be re-checked once the nozzle body exists. |
| Mass ≤ 3 kg | **1945 g bought parts** (see below). Leaves ~1055 g for printed parts, wiring and fasteners. Printed parts aren't modelled yet. |
| Center of mass, wheel share | Bought parts only: CoM (−61.6, +2.2, 55.9). **Wheel share 60.2 %** (target 60–70) with the caster at X −155. **\|Y_cm\| = 2.2 < 5 PASS.** |
| Print volume | Not applicable yet (no printed parts). The reserved vacuum zones are all < 220 mm. |

### Mass and CoM inputs
Masses are in the `mass` column of the parts table. Sources: component-selection §13 (Nano 150, Pi 50, lidar 110, camera 5, ESP32 8, C6 mini 3, motor 170 each, wheel 40 each, battery 600, Qi 30). Two group values from §13 were split evenly:
- Power bay ~100 g: 20 g each to the relay, fuse block, D36V50F5 ×2 and D36V28F5.
- Fan + bin + nozzle ~300 g: 100 g each to the blower, fan driver and bin.

The caster is 30 g (midpoint of §13's 20–40 g). Parts §13 lists without a mass use **PLACEHOLDER** values: e-stop 40, hub 10 each, CANable 10, lidar USB adapter 10, charger 10, SN65 3, INA226 3, IMU/ToF/switches/DRV8874 2 each.

The wheel share depends on that 300 g split, since the fan group sits far back. If the real blower and driver are lighter than 200 g, the share goes up.

## Changes from the stage-0 draft and the brief
- `caster_x` −145 → **−155**. The brief gave −145 as an example. With −145 the bought-part wheel share was 57 %; −155 gives 60 %. The caster stays inside the 5 mm margin (outer edge r = 166).
- The bin moved behind the lidar, onto the blower, so it is now **top-removable**. The duct runs over the battery instead of under the bin.
- The Pi ports face the right side wall instead of forward, which takes the cable keep-out out of the front zone.
- The e-stop moved from rear right to **rear left** (−140, 50). The right rear is the power bay.
- `cam_x` 34: at 36 the lens poked past the front face.
- `upper_deck_top` (the draft called it `mid_deck_top`) = 69.5.

## Open issues and assumptions
1. **Camera cone vs bumper and front shell.** With a 120° lens tilted 25°, the cone's lower edge is 71° below horizontal. It leaves the front face as low as Z 42.6. Options:
   (a) a window or notch in the bumper and front shell over Y ±30, Z 42–78 in front of the camera;
   (b) a bumper ≤ 42 mm tall across the whole front;
   (c) accept that the bumper blocks the bottom of the image. The floor band 20–60 cm ahead only needs rays 7°–19° below horizontal, which stay clear at Z > 64. The cone keep-out would then shrink to the useful band.
   Owner decision needed.
2. **Swing-arm space is a placeholder** (`arm_zone_*`: X −50…22, Y 66…112, Z 17.5…65.5). The battery (|Y| ≤ 65), fuse block (X ≤ −53) and power shelf (X ≤ −55) are placed around it. The arm design may need to move these.
3. **The upper deck needs cutouts:** a slot for the duct (X −22…−100, Y ±22.5), an opening for the bin and filter (X −100…−160, Y ±28), wheel notches (`WheelWell` reaches Z 76), the e-stop body hole (Ø28) and the camera at the front edge.
4. **The fuse block isn't easy to reach.** It is on the lower level under the Nano, so reaching it means lifting the upper deck. The brief asks for "accessible". An alternative is to swap it with the relay on the upper deck (but the relay is 40 tall).
5. **Lower power shelf over the Qi coil** (`lower_shelf_top` 38, PLACEHOLDER): the boards sit 12 mm above the coil top, which meets the 10 mm metal-free rule. It needs a printed bracket. The charger is stacked over the Qi board (Z 48–58).
6. **ToF cliff sensors at the front corners** are outboard of the wheels, 5 mm inside the arc, under the bumper wrap (Z 15–18). They need a mount hanging below the base plate.
7. **Lidar orientation (its 0° direction)** isn't set yet. The model uses the native STEP orientation (cable exit toward −X). The USB adapter envelope (73 × 52 × 16, from the STEP) fills the space under the lidar exactly (X −25.5…−98.5).
8. **The Pi 4B per the brief;** §13 says to design for the Pi 5 + Active Cooler. The envelope is the same 85 × 56 × 25 (approx.), but this needs checking.
9. **Not modelled yet:** printed parts (base plate, decks, arms, nozzle, duct, bin, shell, bumper), cables and connectors, and the WS7040 exhaust path through the shell (the outlet ends at X −166, at Y 15…35).
10. **Approximate or assumed inputs to verify with calipers:** wheel (68 × 26, not chosen), battery pack shape (130 × 70 × 35), all §3 *approx.* envelopes, the WS7040 size and outlet, the lidar scan height (30.5 above the base, from the STEP window), the toe-kick (100 × 75), `outline_margin` 5, `board_standoff` 3, `hub_gap` 1, `bumper_depth` 8, `bumper_top` 60 and the nozzle zone size.

---

# Stage 2a: chassis and drive printed parts

Date: 2026-11-30. Model: `cad/rice-bot.FCStd` (everything stays in the master file for this pass; no linked sub-files).
Screenshots (KeepOuts hidden): `drawings/stage2a-iso.png`, `stage2a-bottom.png`, `stage2a-top.png`.
Build scripts (a record, run in order a → f with `stage2a-build/run.sh`, which backs up first): `scripts/stage2a-build/`.

Parent decisions applied: Pi 4B; lidar 0° faces +X (the ▷ mark on the vendor model's top already points +X, apex at X −43.1 vs. centre −60, so no rotation was needed); caster stays at X −155.

## Parts built (tree: `Printed/Chassis`)
Every part is a PartDesign Body with datum planes and **fully constrained** sketches whose dimensions are expressions on `Params` (new rows 167–237). Right-hand arm, bracket and ToF mount are `Part::Mirroring` copies of the left ones: edit the left part.

| Part | What it is | Key features (feature names in the tree) |
|---|---|---|
| `BasePlate_Left` | Main plate piece, Y > `seam_y` | `PlateBlank` (D outline inset by `plate_inset` = wall + fit → R 172.3; front edge at `plate_front_x` = 42, behind the bumper zone), `LapStep` (bottom-half ledge), `NozzleOpening`, `DuctRiserOpening` (per KeepOuts/VacuumPath + fit), `MotorWellL/R` (gearbox ±21 where the motor dips through the plate, ±5 travel), `WheelWellL` (wheel + 3 mm), `CasterInsertHoles` (M2 inserts at the STEP's 15.5 mm pitch, flush from the top because the blower sits above), `ScrewHoles` (Ø3.4 for the tray, brackets, ToF mounts and seam screws), `MountBosses` + `MountInserts` (fuse block ×2, fan driver ×4, fan clamp ×4, 3 mm standoffs with M3 inserts), `LighteningWindows` (under the fuse block and the fan driver, which sit on standoffs), `BatteryRecess` (2 mm deep from the top under the pack), `ToFCableSlot` |
| `BasePlate_Right` | Right piece, Y < `seam_y` | Same outline and openings on its side, top-half `LapStep`, `SeamBosses` + `SeamInserts` (3 bosses, M3 from below through the left ledge), `QiCoilPocket` (Ø50.6, leaves a 2.0 mm skin under the coil), `ToFCableSlot` |
| `SwingArm_L` (+`_R`) | Trailing arm | `FaceDisc` (4 mm plate on the gearbox face, Ø39), `GearboxScrewHoles` (6× M3 on the Ø31 PCD at 0/60/…°) + `ScrewHeadCounterbores` (low-head DIN 7984, flush so the hub flange clears), `HubClearance` (Ø13 around the hub's Ø12 boss, so the wheel did not move), `ArmBeam`, `PivotBoss` + `PivotHole` (Ø4.3 for a Ø4 shoulder bolt at X −44, Z 41), `SpringLedge` + `SpringSeat` (presses the wheel-drop switch below it) |
| `ArmBracket_L` (+`_R`) | Fixed pivot bracket, on the plate | `Flange`, `PivotTower` + `PivotInsert` (horizontal M3 insert for the shoulder bolt), `SpringTab` (spring reacts against it), `UpStop` / `DownStop` posts (gap `stop_gap` 2.33 mm at X −23.5 = ±5 mm at the wheel), `SwitchPedestal` (wheel-drop microswitch, lever gap 3 mm under the ledge), `BaseInserts` (2× M3 from below through the plate) |
| `BatteryTray` | U-frame around the 130 × 70 × 35 pack | `RearWall`, `SideWalls`, `FrontLugs` (2 mm, the front stays open for the duct riser), `TrayBosses` + `TrayInserts` (4× M3 from below), `StrapSlots` (2 hook-and-loop strap slots front and rear, the strap runs over the pack at Y ±37…59, clear of the duct). The pack lifts out after undoing the strap; the tray comes off with 4 screws from below. |
| `ToFMount_L` (+`_R`) | Cliff-sensor block under the front corner | `MountBlock` (6.7 mm under the plate), `MountInserts` (2× M3 from the top), `CableSlot`. The sensor board now faces down at Z 11.25 (10–20 required). |
| Caster mount | No separate part | Two M2 heat-set inserts in the plate (`CasterInsertHoles`) |
| `Envelopes/Drive/Spring_L/_R` | Spring placeholder | Ø10 × 11.5 compression spring (bought) |

### Why the plate is split lengthwise, not front/rear
The plate is 214 mm long (X) and 345 mm wide (Y). Any front piece contains the 345 mm width near the axle, which doesn't fit a 220 × 220 bed even on the diagonal (311 mm). The only single straight cut that works runs along X: `seam_y` = −38 gives 214 × 218 (left) and 214 × 142 (right, prints rotated 70°). The seam sits on the right of the centreline so the caster, nozzle and duct openings stay in one piece and the Qi coil is far from the screws.
The lap is `lap_w` 16 mm wide, half the deck thickness each side, with 3 M3 seam screws at X 36, −101 and −155. The motor wells interrupt it between X ±21.

## Params added or changed
- New, rows 167–237: printed-part rules (`fit_clear` 0.3, `insert_dia` 4.2, `m3_clear` 3.4, `petg_density` 1.27, `petg_fill` 0.45) and all the plate, arm, bracket, tray and ToF dimensions. Each row's note says whether it is a PLACEHOLDER.
- `arm_zone_y_in` 66 → **78** (tray side bosses at |Y| 66–74).
- Wheel-drop switches → (−27, ±90, Z 35), under the arm's spring ledge.
- ToF sensors rotated 90° (18 along X) and moved to (32, ±155.5, Z 11.25) on the mounts, clear of the wheel wells.
- `fan_driver_x` −115 → **−116** (its bosses clear the tray's rear wall).
- Masses from Pololu specs pages: DRV8874 2 → **0.9** g, D36V50F5 20 → **7.0** g, D36V28F5 20 → **3.3** g, hub 10 → **6.8** g, caster 30 (confirmed). New `spring_m` 1 g (placeholder).

## Checks (design-brief §5, now including printed parts)
Run `e_check → e2_check → e3_check → e4_mass`, then `physics_report.py`.

| Check | Result |
|---|---|
| Interference: printed vs envelopes, printed vs printed, envelopes vs envelopes | **PASS**: no overlaps > 0.01 mm³. Contacts are face-to-face only (caster/plate, boards/bosses, coil/pocket floor, arm/gearbox face). |
| Printed parts vs keep-outs | **PASS**. Allowed: arms and brackets in SwingArmZone; the plate pieces in SwingArmZone too, because that zone's floor reaches under the plate. Plastic is allowed in QiMetalFree. |
| Suspension sweep (arm + drive unit rotated ±6.44° about the pivot = ±5 mm at the wheel) | **PASS**: no overlaps > 2 mm³. The only contact is the arm on its stop at full travel. Springs are excluded because they compress. |
| No metal fasteners within 10 mm of the Qi coil | **PASS**: no insert or screw hole within 35 mm of the coil axis. Skin under the coil is 2.0 mm. |
| Inside the D outline / front zone / below `max_part_z` | **PASS**. The plate edge is 2.7 mm inside the arc, inside the 5 mm `outline_margin` by design (the shell wall goes outside it). |
| Nozzle floor gap | Unchanged: the plate underside is at the caster mount face, the wheels and caster at Z 0, so the lip is at 4 by construction. Re-check when the nozzle exists. |
| Mass, CoM, wheel share (`e4_mass`, bounding-box centres, includes the 100 g reserved bin) | Bought parts **1894 g**, printed **122 g** → **2016 g ≤ 3 kg PASS**. CoM (−60.7, +3.7, 54.2). **Wheel share 60.8 %** (target 60–70). **\|Y_cm\| 3.7 < 5 PASS**, but it is closer than before because the right-side DC-DC masses dropped. |
| Print volume 220 × 220 × 250 | **PASS for all parts** (below) |

### Printed-part masses (PETG 1.27 g/cm³ × `petg_fill` 0.45) and print fit
| Part | Volume cm³ | Mass g | Best print orientation | Footprint × height mm |
|---|---|---|---|---|
| BasePlate_Left | 99.3 | 56.7 | flat, 0° | 214.3 × 218.3 × 7.0 |
| BasePlate_Right | 62.9 | 36.0 | flat, rotated 70° | 200.9 × 201.4 × 8.7 |
| SwingArm_L / _R | 6.5 | 3.7 each | on its outer face (Y up) | 58 × 57 × 28.5 |
| ArmBracket_L / _R | 11.6 | 6.6 each | on its side (Y up) | 29 × 37 × 28 |
| BatteryTray | 12.1 | 6.9 | flat | 87 × 147 × 15 |
| ToFMount_L / _R | 1.6 | 0.9 each | flat | 20 × 15 × 6.7 |
| **Total** | | **122** | | |

## Physical properties (for the URDF/Gazebo export)
Every component now has a `Physics` group: `Mass`, `MassSource`, `Material`, `Density` (effective = mass / modeled volume), `Datasheet`, `SimCollision`.
- **Printed parts:** `Mass` is an expression (`Shape.Volume × petg_density × petg_fill`), so it follows the geometry.
- **Bought parts:** `Mass` is an expression on the Params `<part>_m` alias, which stays the single source. Where one alias covers several solids (motor = encoder + can + gearbox + shaft, e-stop head + body, blower + outlet, Qi coil + board, camera board + lens), the mass is split by modeled volume. The split is frozen as a constant because a live cross-reference would be cyclic.
- **`DriveUnit_R`** (a link to the left unit) carries the unit's total mass.

`physics_report.py` summary:
- **58 components, 1918 g on solids**, plus **100 g reserved** for the bin (not modeled).
- **CoM (−57.0, +1.8, 51.1)** from solid centroids; the 63.2 % wheel share here excludes the bin. The e4 figure above (60.8 %) uses bounding-box centres and includes the bin; use e4 for the design target.
- Inertia about the CoM: Ixx 0.0106, Iyy 0.0057, Izz 0.0136 kg·m².
- Mass sources: 8 datasheet/product page (lidar, caster, DRV8874 ×2, D36V50F5 ×2, D36V28F5, hub), 9 printed (computed), 41 estimates.
- **No missing properties, no solids without Physics.**
- Vendor STEP solids are shells or simplified, so their effective densities look odd (lidar 3.4, caster 4.8 g/cm³). That is intended: mass is from the datasheet.

## Open issues (stage 2a)
1. **Lengthwise split instead of front/rear** (see above); owner to confirm. The right piece's top-half lap ledge overhangs 2 mm: print it with support under the ledge (or move its seam bosses and print it upside down).
2. **Front strip of the plate** (X 21–42) connects to the rear only through the rims outboard of the wheel wells (~24 mm wide) and the seam screw at X 36. The motor wells and the nozzle/duct openings cut across the plate. It needs stiffening from the nozzle body, the bumper mount or the upper deck, or a rib.
3. **Placeholders to verify:**
   - Hardware: M3 insert length 5.7, boss Ø8, the JGB37 face-hole rotation (holes at 0/60/…°: the 30° pattern would clash with the hub hole), the Ø4 shoulder bolt, spring Ø10 × 10 (rate not chosen), and the lever gap 3 under the switch ledge.
   - Patterns: the fuse-block (2 ears) and fan-driver (4 corners, 3.5 in) hole patterns, and the 4 fan-clamp bosses for a future clamp ring (WS7040 mounting is unknown).
   - Inserts: M2 inserts (Ø3.2 holes) for the caster screws; the caster's holes are Ø2.41 in the STEP (M2 / #2).
   - Strap 20 mm.
4. **Travel stops are close to the pivot** (stop radius 20.5 vs. 44 at the wheel). A 0.3 mm print error changes wheel travel by about 0.6 mm. Shim or adjust after printing.
5. **The bracket's spring tab cantilevers 17 mm:** print the bracket on its side or with support.
6. **ToF board retention:** the board hole pattern is unknown, so it has no screw holes yet. The 18 × 13 envelope is approximate (VL53L4CD breakout to be chosen).
7. **Not yet mounted on the lower level:** the vacuum node + SN65 (Z 27.95) and the power shelf over the Qi coil need bosses or a bracket (stage 2b). There is also no fan clamp/duct yet.
8. **Fan exhaust:** the outlet exhausts at the rear (Z 35–55). The plate stays clear of it; the shell needs a grille there.
9. **|Y_cm| 3.7 mm** is within the 5 mm limit. Watch it when the stage 2b parts go on the left.

---

# Stage 2b: vacuum path and lower-level mounts

Date: 2026-12-01. Model: `cad/rice-bot.FCStd` (all parts in the master file).
Screenshots (KeepOuts hidden): `drawings/stage2b-iso.png`, `stage2b-top.png`, `stage2b-section-xz.png`. The section is a cut at Y = 0 looking from −Y, with +X to the right. It was made from temporary objects that were deleted afterwards.
Build scripts (a record, run in order a → h with `stage2a-build/run.sh` after `stage2a-build/lib.py`): `scripts/stage2b-build/`. New read-only report: `scripts/airflow_report.py`.

Parent decisions applied: printed-part fill factor **0.55** (3 perimeters + 40 % infill) everywhere, as the single alias **`print_fill`**. This renames `petg_fill`, and every printed Mass/Density expression follows it. The lengthwise base-plate split stays (the owner confirmed the 220 × 220 bed).

## Air path
Nozzle slot (floor) → bell-mouth → **60 × 5 throat** → S-bend up and back between the encoders → vertical riser → **slip joint** → R10 bend → **50 × 7 run over the battery** → 1.5 mm gasket → bin front-wall inlet with a hanging flap → bin → filter sheet on the floor grille → 1.5 mm gasket ring → WS7040 inlet (Ø20) → blower → exhaust tube → grille at the rear arc.

Why the duct is flat (50 × 7): over the battery it must pass between the battery top (Z 60) and the lidar USB adapter, and at the bin end between the adapter's rear corner (X −98.5) and the fan top (Z 64.95). It also has to arrive at or above the bin's inner floor, so that the flow never faces an upward step. A 7 mm passage passes anything the 5 mm slot admits.

## Parts built
| Part (tree) | What it is | Key features |
|---|---|---|
| `Printed/Vacuum/Nozzle` | Inlet, S-bend riser, spigot, bridge | `OuterBellMouth` + `OuterSBend` (additive lofts), `BellMouth` (ruled flare, 2 mm per side over 3 mm) + `PassageSBend` (smooth loft through 9 horizontal sections that follow a smoothstep from `nozzle_x` to `riser_x`), `Spigot` (6 mm, slides into the Duct), **`Bridge`** (3 mm flange under the base plate, X −28…41) with `BridgeBosses` + `BridgeInserts` (4× M3 inserts). The lowest point is at Z 4.00 = `nozzle_gap`. |
| `Printed/Vacuum/Duct` | Socket, riser, bend, run, flange | `DuctSideSketch` (fully constrained XZ profile, arcs tangent to H/V lines) padded symmetric to `duct_out_w` 58.6, `OutletFlange`, `Passage` (XZ profile pocketed symmetric to 50), `Socket` (0.3 mm fit over the spigot) |
| `Printed/Vacuum/Bin` | Debris bin, lifts out through the top | `BinShell`, `Cavity`, `Inlet` (50 × 7 at the duct's level), `FloorGrille` (4 slots of 7 mm over the fan inlet), `FlapLedge` (holds the flap). Seal faces: the front wall (against `Gasket_DuctBin`, a vertical sliding seal) and the floor (against `Gasket_FanInlet`). |
| `Printed/Vacuum/FilterFrame` | Holds the filter | `Frame` + `CrossRib`: presses the 1.5 mm sheet onto the floor grille and lifts out with the bin |
| `Printed/Vacuum/BinLid` | Lid | `LidPlate`, `LocatingLip`, `PullTab` (top at Z 124.0, under `max_part_z`) |
| `Printed/Vacuum/FanShroud` | Fan clamp and exhaust | `Sleeve` (around the WS7040, up to `shroud_top` 62), `Feet` + `FootScrewHoles` (M3 into the stage 2a fan-boss inserts), `ClampTabs` (3 lips, 2 mm, over the fan rim **outside the bin footprint**: left, right, rear), `ExhaustTube` + `ExhaustPassage` (2 mm walls around the outlet, up to the outline), `TrayBossClearance`, `OutlineTrim` (r ≤ `plate_r` − 0.3) |
| `Printed/Vacuum/ExhaustGrille` | **PLACEHOLDER** shell piece at the rear arc | Wall-thick arc band (r 172.6–175, Y 8…42, Z 30…60) with 4 slots. It will be merged into the shell. |
| `Printed/Chassis/PowerShelf` | Lower power shelf over the Qi coil | Top at `lower_shelf_top` 38, which is 12 mm above the coil. `ShelfRear/Front/Corner`, `Legs` (3 with M3 inserts + 1 plain rest post), `ChargerRails` (lift the Charger 25 Click to Z 48 over the Qi board), `RegulatorRails` (lift the D36V50F5_B to Z 44 over the INA226). The Qi board, INA226 and D36V28F5 sit on the plate. |
| `Printed/Chassis/VacNodeMount` | Vacuum-node carrier | 3 mm carrier (boards at `lower_board_z`), `InsertBosses` between the two boards (they also act as rails), `BoardRails`, 2× M3 from below |
| `Envelopes/Vacuum` (bought placeholders) | `FilterSheet` (1.5 mm), `InletFlap` (0.5 mm silicone/mylar), `Gasket_DuctBin` and `Gasket_FanInlet` (1.5 mm foam) | Each has the Physics group, with masses from new Params aliases |
| Base-plate edits | | `BasePlate_Left`: `NozzleScrewHoles` + `NozzleScrewCounterbores` (low-head M3 from the top at X 36 and −24.5, Y ±20). `BasePlate_Right`: `ShelfScrewHoles`, `VacMountScrewHoles` (screws from below). |

**Front strip (stage 2a open item 2):** the nozzle's bridge flange clamps the front strip (X 30–42) to the full-thickness plate strip in front of the battery (X −22…−26) with 4 M3 screws. The riser opening no longer leaves the strip hanging.

## Params added or changed
- New, rows 238–319: vacuum path (`duct_wall`, `duct_in_w`, `duct_in_h`, `riser_in_d`, `riser_x`, `joint_z`, `spigot_len`, `duct_out_w`, `duct_bend_r`, `nozzle_flare`, `nozzle_throat_z`, `nozzle_wall_x`, `s_top_z`, `bridge_*`, `nozzle_screw_*`, `gasket_t`, `bin_wall`, `lid_*`, `filter_*`, `grille_*`, `flap_*`, `fan_gasket_od`, `shroud_top`, `clamp_*`, `foot_t`, `exhaust_wall`, `grille_shell_*`), shelf and carrier positions (`shelf_*`, `vac_mount_*`, `vac_boss_*`, `rail_w`), and placeholder masses (`filter_sheet_m`, `gasket_duct_m`, `gasket_fan_m`, `flap_m`).
- `petg_fill` 0.45 → **`print_fill` 0.55**.
- `bin_bottom` 70 → `= fan_z + fan_H + gasket_t` (66.45). `duct_bottom` → `= bin_bottom`. `duct_top` → `= duct_bottom + duct_in_h + 2·duct_wall` (77.45). `duct_ob_width` → `= duct_out_w`. `bin_len` 60 → 64. The VacuumPath keep-out boxes follow.
- Lidar USB adapter z `= duct_top + 1.5` (78.95; its top is at 95, which leaves 3.7 mm under the lidar for the mount plate).
- **IMU moved X 0 → 12**, so the deck island under it clears the duct bend (the bend reaches Z 77 at X −1…−20).
- **E-stop Y 50 → 52** (its body clears the shroud sleeve and the exhaust tube). **Fan driver Y 62 → 63** (clears the sleeve).
- `bin_m` reserve 100 → 0 (the bin is now modeled).

## Checks
| Check | Result |
|---|---|
| Interference (e2): envelopes, printed vs envelopes, printed vs printed, printed vs keep-outs | **PASS**: none > 0.01 mm³. A clash between the shroud sleeve and the battery-tray rear bosses (7.8 mm³) was fixed with `TrayBossClearance`. The vacuum parts and the placeholders are allowed inside the VacuumPath reservation boxes. |
| Suspension sweep ±5 mm vs the new parts | **PASS** (the encoders clear the riser, which is ≤ ±30.1 wide; the encoders are at ±33) |
| Metal within 10 mm of the Qi coil | **PASS** (shelf-leg inserts ≥ 13 mm from the coil edge; the rest post has no fastener) |
| D outline / front zone / `max_part_z` | **PASS**. In the 5 mm margin: the plates (as before), the FanShroud exhaust tube (it has to reach the outline) and the ExhaustGrille (it is the shell). |
| Nozzle lip | **Z 4.00 = `nozzle_gap`**. Throat 300 mm² at Z 7. |
| Mass / CoM / wheel share (e4) | Bought **1795 g** + printed **248 g** = **2043 g ≤ 3 kg PASS**. CoM (−58.2, +3.2, 52.1). **Wheel share 62.5 %** (target 60–70). \|Y_cm\| 3.2 < 5. |
| physics_report | 71 components, 2045 g, CoM (−58.1, 1.2, 51.2), wheel share 62.5 %. Ixx 0.0111, Iyy 0.0063, Izz 0.0145 kg·m². No missing properties, no solids without Physics. Printed density 0.699 g/cm³ (1.27 × 0.55). |
| Print volume | **PASS for all parts** (below) |

## Airflow (`airflow_report.py`)
- **Minimum cross-section: 300 mm² at the nozzle throat** (Z 7, X 20), which is the inlet itself. Downstream, the nozzle S-bend is 300–523 mm² measured perpendicular to the flow. **The duct is 350 mm² everywhere** (riser, bend and run; first at X −11, Z 68.5). The bin inlet and the gasket are 350 mm².
- **Path length ≈ 199 mm:** nozzle centreline 61 + duct 101 + gasket 1.5 + bin inlet to fan inlet 35.
- **Velocities at 3.5 / 4.0 L/s:** inlet throat **11.7 / 13.3 m/s** (rice needs ~10–20: OK). Duct 10.0 / 11.4 m/s, which keeps grains moving. Bin cross-section 1.3 / 1.5 m/s, so debris settles. Floor grille (1176 mm² open) 3.0 / 3.4 m/s. Fan inlet Ø20 11.1 / 12.7 m/s. Inlet dynamic pressure 82 / 107 Pa.
- System losses without the filter are a few hundred Pa (bell-mouth, two bends, expansion into the bin), small against the WS7040's 7.5 kPa maximum. 3.5–4 L/s should be reachable below full speed. The filter's resistance is unknown: bench-test it.
- **Bin volume:** cavity 160 ml gross, **154 ml net**. Debris capacity is ~124 ml when filled to 10 mm under the lid (target 120–200).

## Printed parts: mass and print fit (bed 220 × 220 × 250)
| Part | Vol cm³ | Mass g | Envelope (mm) | Suggested print orientation |
|---|---|---|---|---|
| Nozzle | 32.0 | 22.3 | 69.5 × 68 × 53 | Upright on the bridge's top face (the face against the plate), sole up. The S-bend overhang is ≤ 47°. Support only under the bridge bosses, or print them separately. |
| Duct | 32.2 | 22.5 | 100 × 58.6 × 27.5 | On its side (a ±Y face on the bed): the side profile is in the bed plane, the passage roof bridges only 7 mm, and the bend prints without support |
| Bin | 28.3 | 19.7 | 64 × 56 × 53 | Upright, open top up. The inlet roof bridges 50 mm (fine for PETG at 7 mm tall), and the flap ledge is a 4 mm overhang. |
| BinLid | 9.7 | 6.8 | 64 × 56 × 6.4 | Upside down (plate on the bed, lip up), with the pull tab printed separately or with support |
| FilterFrame | 1.1 | 0.8 | 40 × 48 × 2 | Flat |
| FanShroud | 17.0 | 11.9 | 74 × 75 × 39 | Upright on the feet. The clamp lips and the exhaust tube roof (20.6 mm bridge) are short bridges. |
| ExhaustGrille | 1.7 | 1.2 | 34 × 30 × 7.4 | On its outer face (placeholder only) |
| PowerShelf | 15.5 | 10.8 | 80 × 58 × 23 | Upside down (shelf top on the bed, legs up). The rails then need support, so alternatively print the rails as clip-on parts. |
| VacNodeMount | 3.7 | 2.6 | 24 × 45.5 × 6.7 | Flat |
| Stage 2a parts | | 126 | | Unchanged geometry. Their mass went up with `print_fill` 0.55 (base plates 69.3 + 44.0 g). |
| **Printed total** | | **248** | | |

## Open issues (stage 2b)
1. **Debris lands on the filter.** The bin floor over the fan is the filter, so rice that crosses the bin lies on it. That's fine for a first pass, but a raised filter cage (vertical filter walls around the fan inlet) would keep the filter clear. Bench-test before deciding.
2. **The lidar USB adapter is the duct's ceiling.** The duct runs 1.5 mm under it, and the adapter has 3.7 mm left for the lidar mount plate. Moving the adapter elsewhere would allow a taller duct (more margin than 350 mm²) and a thicker mount.
3. **IMU at X 12, e-stop at Y 52, fan driver at Y 63:** small layout moves (above) for the owner to confirm.
4. **The vacuum node stays on the right** next to the blower, as in stage 1. The PWM/tach wires to the fan driver (left) run ~130 mm across. It could move to the left near the driver, but \|Y_cm\| would rise slightly.
5. **Fan clamp:** 3 lips over the rim, placed by the bin footprint and the e-stop. The WS7040's real mounting features are unknown: re-do this once the fan is in hand. The rear feet's screw heads sit 1.75 mm under the exhaust tube, so use low-head screws.
6. **Placeholders:** gaskets 1.5 mm (foam type, compression), filter sheet 1.5 mm (media not chosen), flap (silicone or mylar, glued under `FlapLedge`), bin lid seal (none modeled), and the exhaust grille (it belongs to the future shell). Their masses are estimates.
7. **The upper deck** (not modeled yet) needs a slot for the duct (X −98.5…1.3, Y ±29.3), an island for the IMU at X 2…22, and an opening for the bin and lid.
8. **The nozzle section factors are baked in** for the current `nozzle_x`/`riser_x`/`s_top_z`. If you move these a lot, re-run `airflow_report.py` to confirm the passage stays ≥ 300 mm².
9. **Board retention on the shelf and the carrier** is by rails only. The hole patterns (SuperMini: none, Click: none, Pololu: #2) need nylon screws or ties near the coil.

---

# Stage 2c: upper structure (deck, lidar mount, camera bracket, bumper, top shell)

Date: 2026-12-01. Model: `cad/rice-bot.FCStd` (all parts in the master file).
Screenshots (KeepOuts hidden): `drawings/stage2c-iso.png`, `stage2c-iso-shell-hidden.png`, `stage2c-front.png` (from +X), `stage2c-top.png`, `stage2c-right.png` (from −Y).
Build scripts (a record): `scripts/stage2c-build/` (replay order in `scripts/README.md`).

Parent decisions applied: bed 220 × 220 × 250 (owner); camera tilt reduced and the bumper notched for the camera; lidar USB adapter moved off the duct; stage 2b moves accepted (IMU X 12, e-stop Y 52, fan driver Y 63). The duct was **not** raised: freeing the adapter's space was enough for a 5 mm lidar plate plus a ribbed beam under it.

## Levels (updated)
| Level | Z (mm) | What's there |
|---|---|---|
| Base plate + pillars | 20.95 – 65.5 | Pillars (Ø10, on the base plates) carry the deck |
| Upper deck | 65.5 – 69.5 | Boards on 3 mm standoffs / cradles (Z 72.5) |
| Front cover (X > −25.5) | skin 87.6 – 90 | Over the front zone, hoods the bumper (bumper top 86) |
| Lidar plate | 93.7 – 98.7 | 5 mm plate under the C1, ribs down to 78.45 (1 mm over the duct) |
| E-stop panel | 101.6 – 104 | Bottom of a Ø42 well in the rear cover |
| Rear cover top | 113.6 – 116 | Relay top 112.5 underneath; scan plane band starts at 124.2 |

## Parts built
Trees: `Printed/Upper` (deck, lidar mount, camera bracket, bumper) and `Printed/Shell`. Every printed part is a PartDesign Body with fully constrained sketches on named datum planes, driven by `Params` (new rows 321–476). `Bumper_R`, `BumperGuide_R` and `Shell_FrontRight` are `Part::Mirroring` copies: edit the left part.

| Part | What it is | Key features |
|---|---|---|
| `UpperDeck_Left` / `_Right` | 4 mm deck, split lengthwise at `deck_seam_y` −22 | `DeckBlank` (D outline r `deck_r`, front X 42), `LapStep` (16 mm lap in the front strip; 1 M3 lap screw at X 6 + the camera-bracket screws through the lap), `DuctBinSlot` (|Y| ≤ 29.6 from the rear to X 1.6: duct, bin lift-out), `ClampTabClearance` (fan-shroud clamp tabs), `WheelNotch` (wheel + suspension sweep, to the front edge), `EStopHole` Ø30, `CameraNotch`, `CablePasses` (5 slots 8 × 20), `BoardStandoffs` + `StandoffInserts0/1` (Pi 58 × 49 M2.5, Nano 86 × 58 M2.5 *approx.*, IMU 2× M2 *placeholder*, D36V50F5_A 3× M2 from the STEP, relay 2× M3 *placeholder*), `CradleLedges` + `CradleLips` (hole-less boards: 3 DevKitC-1, 3 SN65, 2 DRV8874, lidar USB adapter), `LidarLegBosses`/`LapBosses` with inserts, `ScrewHoles` (camera bracket, lap, front-cover posts, deck lugs), `PillarScrewHoles` + `PillarScrewCounterbores` (low-head M3 into the pillar tops). The IMU island is the front strip between the duct slot (X 1.6) and the camera notch; it is one piece (left) and doesn't touch the lidar mount. |
| `BasePlate_Left` / `_Right` (edited) | Stage 2a plates | New: `DeckPillars` (10 pillars Ø10, positions `pil*` from a free-space search) + `DeckPillarInserts`, `BumperGuideScrewHoles`, `ShellScrewHoles` |
| `LidarMount` | Holds the C1 with its top at `lidar_top_z` | `Plate` 5 mm (`lidar_plate_t`, ≥ 4) under the whole C1 footprint, `LidarScrewHoles` (4× M2.5 on the 43 × 43 square read from the STEP), `Ribs` (4, down to 1 mm over the duct), `Web` (in front of the C1, X −31.7…−26.2), `Foot` + 2 `Legs` on deck bosses at (−22, ±36) with `LegScrewHoles`/`Counterbores` (M3 from the top). Why a cantilever: the Nano (Y ≥ 30) and Pi (Y ≤ −30) flank the duct (|Y| ≤ 29.3) along the whole lidar length, so the only free deck spots are just in front of them; the foot stays under Z 90 where it enters the front zone. Nothing reaches the scan plane. |
| `CameraBracket` | Rigid, fixed at `camera_tilt` | `CameraPlane` (datum tilted by `camera_tilt` through the board centre), `BackPlate` (narrow part drops through the deck notch), `BoardStandoffs` + `BoardScrewHoles` (21 × 12.5 M2 *approx.*, `cam_standoff` 3 *placeholder*), `CheekL/R`, `Feet` + `FootInserts` (2× M3 per side from below the deck). The CSI ribbon leaves the board's lower edge under the back plate and runs back over the IMU and the lidar foot to the Nano front edge (keep-outs `CSIRibbon_Run`, `CSIRibbon_ToNano`, ~90 mm). |
| `Bumper_L` (+ `_R`) | Floating bumper, split at Y = 0 | `SkinBlank`/`Hollow` (2.4 mm skin: flat front X 47.6–50 plus the corner arc back to `bumper_end_x` 12), `CornerRelief` (the arc part starts above the plate, Z 25.95, so it can move back past the plate edge), `CameraNotch` (Y ±24 above Z 54), `GuideTab` + `GuideSlot` (slot = pin + 5 mm travel; the pin is the stop when released, so the bumper stays inside the D outline), `SpliceBoss` + `SpliceInsert` |
| `BumperSplice` | Joins the halves | 2.4 mm plate, 2× M3 into the halves' inserts, behind the skin at Z 32–48 |
| `BumperGuide_L` (+ `_R`) | On the base plate at Y ±90 | `Block`, `PinInsert` (M3 shoulder screw Ø4 = guide pin), `SpringBore` (return spring, Ø5 *placeholder*, `BumperSpring_L/_R` envelopes), `BaseInserts` (2× M3 from below) |
| `Shell_FrontLeft` (+ `_Right`) | Front cover | Skin at 87.6–90 from X −25.5 to the front face (hoods the bumper), side wall from the step to X 6 (behind the bumper arc + travel), `PlateLugs` (1, M3 insert from below), `Posts` + `PostInserts` (2 posts to the deck) |
| `Shell_RearLeft` | Rear cover, left | Walls r 172.6–175 down to the plate underside, top at 116, riser at X −27.9…−25.5; `EStopTower`/`EStopWell` (Ø42 well, panel at `estop_panel_z`) + `EStopHole` (Ø22.3 with an anti-rotation key notch *placeholder*), `LidarOpening` (±29.3, open to the step), `BinOpening` (lid lifts out), `NanoWindow` (riser open over Y 30–110: Nano exhaust/ports), `NanoIntakeGrille` (5 slots over the 40 mm fan), `ExhaustGrille` (5 slots 3.5 × 26 at the fan outlet; **replaces the stage 2b placeholder body, now deleted**), `SeamTongues` (alignment under the right half), `PlateLugs` (3) and `DeckLugs` (2) |
| `Shell_RearRight` | Rear cover, right | Same shell, `PowerSwitchChargePort` (rocker 19 × 13 at Y −84 and Ø8 jack at Y −66, Z 50, both *placeholders*; keep-outs `PowerSwitchSpace`, `ChargePortSpace` 20 mm deep), `PlateLugs` (3), `DeckLugs` (2) |
| Bought placeholders | | `BumperSpring_L/_R` (Ø5, 0.3 g each, *placeholder*) with Physics |

Joints: each shell piece screws to the base plate (lugs with M3 inserts, screws from below) and the rear pieces also to the deck (lugs on the deck top); the front pieces screw to the deck with 2 posts each. Seams: deck = lap + screws; bumper = splice plate; front/rear covers = butt joints at Y = 0 and X −25.5, located by the lugs, plus a tongue under the rear seam.

## Camera (parent decision)
- **`camera_tilt` 25 → 10°**, `cam_vfov` 92 → **77 *approx.*** (parent), `cam_z` 76 → 74 (board top 85.8 under the front cover). `cam_hfov` stays 108 (conservative for the keep-out).
- Rays from 48.5° below to 28.5° above the horizontal: **floor visible from ~60 mm ahead of the front face to the horizon**. Floor 200 mm ahead = 9.4° below the optical axis, 600 mm ahead = 3.2° above it; both well inside the ±38.5° half-FOV, so the 20–60 cm band sits near the image centre.
- The cone crosses the front face at Y ±14.7, Z 59.6–79.9. The bumper centre section stops at Z 54 (notch ±24 wide): **cone-to-bumper clearance 3.8 mm, cone-to-front-cover 6.8 mm**, also with the bumper at full travel.

## Lidar USB adapter
The stage 1 envelope (73 × 52 × 16) was the bounding box of STEP solid 7, which is the **cable loop and plug** (B-spline surfaces plus a pin connector), not an adapter board. The adapter is now a **PLACEHOLDER 40 × 25 × 10** board in a cradle on the deck left of the Nano at (−70, 125); measure the real board. The C1's plug sits on its rear face (X −97…−88, Z 101–107), above the lidar plate and in front of the bin.

## Params added or changed
- New rows 321–476: lidar mount, deck, standoffs/hole patterns, cradles, pillars, camera bracket, bumper, shell, lugs, posts, ports (each row's note says *placeholder* / *approx.* where it applies).
- Changed: `camera_tilt` 10, `cam_vfov` 77, `cam_z` 74, `bumper_top` 60 → `= front_zone_max_z − wall − 1.6` (86), lidar adapter 40 × 25 × 10 at (−70, 125, `board_z`), `power_can_x` −127 → −128 (cradle clears the relay), e-stop body top now at the panel underside (`estop_body_z = estop_panel_z − wall − estop_body_H`; the 22 mm bushing passes the panel).
- Removed: the stage 2b `ExhaustGrille` body (now part of `Shell_RearLeft`).

## Checks
| Check | Result |
|---|---|
| Interference (e2): envelopes, printed vs envelopes, printed vs printed, printed vs keep-outs | **PASS**: none > 0.01 mm³. Allowed: the camera lens and the bumper springs inside `BumperZone`; the bumper parts fill it. |
| Suspension sweep ±5 mm vs deck, pillars, shell | **PASS** (no overlaps > 2 mm³) |
| Bumper travel sweep, 0 and 5 mm (halves + splice; springs compress) | **PASS**: no overlaps with any solid or keep-out. At full travel the skin is **0.6 mm** from the switch bodies, so the microswitch levers (not modelled) must actuate within ~5 mm. |
| Scan plane (r 195, Z 124.2–134.2) | **PASS**: only the lidar enters it; highest other point 124.0 (e-stop head, bin lid) |
| E-stop | Head top 124.0, **5.2 mm below the scan plane**, outside the front zone |
| Camera cone vs bumper and shell | **PASS** (3.8 / 6.8 mm clearance, also at full bumper travel) |
| D outline / front zone / `max_part_z` | **PASS**. Within the 5 mm margin (by design): plates, deck, fan shroud, bumper, shell |
| Metal within 10 mm of the Qi coil | **PASS** (lug 222° chosen so its insert stays 11.7 mm from the coil) |
| Nozzle lip | Z 4.00 = `nozzle_gap`; throat 300 mm² (unchanged) |
| Print fit (220 × 220 × 250) | **PASS for all 30 printed parts** (table below) |
| Mass / CoM / wheel share (e4) | Bought **1795 g** + printed **662 g** = **2458 g ≤ 3 kg PASS**. CoM (−56.4, +3.2, 55.7). **Wheel share 63.6 %** (target 60–70). **\|Y_cm\| 3.2 < 5 PASS**. |
| physics_report | **85 components, 2460 g**, CoM (−56.3, 1.5, 55.0), wheel share 63.7 %. Inertia about the CoM: Ixx 0.0157, Iyy 0.0087, Izz 0.0206 kg·m². No missing properties, no solids without Physics. |
| airflow_report | Unchanged path (min 300 mm² at the throat, duct 350 mm², bin 154 ml net). New: the rear grille has **325 mm²** open over the 424 mm² exhaust passage → 10.8 / 12.3 m/s at 3.5 / 4 L/s (≈ 70–90 Pa, small against the WS7040's 7.5 kPa). |

## Printed parts: mass, print fit and orientation (all parts, PETG × `print_fill` 0.55)
| Part | Vol cm³ | Mass g | Fit envelope (mm) | Print orientation |
|---|---|---|---|---|
| BasePlate_Left | 114.3 | 79.8 | 214.3 × 218.3 × 44.6 | Flat, pillars up (no support) |
| BasePlate_Right | 78.1 | 54.5 | 200.9 × 201.4 × 44.6 (rot 70°) | Flat, pillars up; support under the top-half lap ledge |
| UpperDeck_Left | 87.1 | 60.9 | 211.7 × 198.3 × 9.0 | Flat, top up (no support) |
| UpperDeck_Right | 85.7 | 59.9 | 194.1 × 197.9 × 9.0 (rot 54°) | Flat, top up; support under the 2 mm lap ledge |
| LidarMount | 34.5 | 24.1 | 69.3 × 79.0 × 26.2 | Upside down (plate on the bed); small support under the foot arms |
| CameraBracket | 3.9 | 2.7 | 40.0 × 40.6 × 17.5 | On its feet; the back plate leans 10° |
| Bumper_L / _R | 34.3 | 23.9 each | 164.2 × 165.8 × 38.0 (rot ~45°) | Front face on the bed; tab and boss point up |
| BumperSplice | 1.2 | 0.8 | 16 × 32 × 2.4 | Flat |
| BumperGuide_L / _R | 1.8 | 1.3 each | 14 × 16 × 10 | Base down; the Ø5.6 spring bore bridges |
| Shell_FrontLeft / _Right | 38.5 | 26.9 each | 174.6 × 173.1 × 69.0 (rot ~45°) | Skin down; support under the lug |
| Shell_RearLeft | 100.0 | 69.9 | 171.5 × 166.8 × 95.0 | Top down; support under the lugs and the e-stop panel |
| Shell_RearRight | 103.0 | 72.0 | 166.8 × 165.5 × 95.0 | Top down; support under the lugs |
| Nozzle | 32.0 | 22.3 | 69.5 × 68 × 53 | As stage 2b (upright on the bridge face) |
| Duct | 32.2 | 22.5 | 100 × 58.6 × 27.5 | On its side |
| Bin | 28.3 | 19.7 | 64 × 56 × 53 | Upright, open top up |
| BinLid | 9.7 | 6.8 | 64 × 56 × 6.4 | Upside down |
| FilterFrame | 1.1 | 0.8 | 40 × 48 × 2 | Flat |
| FanShroud | 17.0 | 11.9 | 74 × 75 × 39 | Upright on the feet |
| PowerShelf | 15.5 | 10.8 | 80 × 58 × 23 | Upside down (or clip-on rails) |
| VacNodeMount | 3.7 | 2.6 | 24 × 45.5 × 6.7 | Flat |
| SwingArm_L / _R | 6.5 | 4.6 each | 58 × 57 × 28.5 | On its outer face |
| ArmBracket_L / _R | 11.6 | 8.1 each | 29 × 37 × 28 | On its side |
| BatteryTray | 12.1 | 8.5 | 87 × 147 × 15 | Flat |
| ToFMount_L / _R | 1.6 | 1.1 each | 20 × 15 × 6.7 | Flat |
| **Total** | | **662** | | |

## Open issues (stage 2c)
1. **Approximate or placeholder inputs to verify:** Nano 86 × 58 holes; IMX219 21 × 12.5 holes and the 3 mm standoff; lidar USB adapter size (40 × 25 × 10); C1 screw size (M2.5 from the STEP threads); relay and IMU hole patterns; ESP32-C6-DevKitC-1, SN65 and DRV8874 have no holes, so they sit in cradles (they need a strap or a dab of glue); vertical FOV 77°; bumper spring Ø5 and rate, guide shoulder screw Ø4; e-stop key notch 3.2 × 1.7; power switch 19 × 13 and charge jack Ø8 (not chosen); bumper bottom 12.
2. **Bumper switch actuation:** the skin stops 0.6 mm short of the switch bodies at full travel; pick a lever switch whose actuation point is within ~4 mm, or add a pad on the skin. The switches (stage 1 envelopes at Z 35) still have no printed mount.
3. **Bumper corners stop at Z 25.95** (above the base plate) so the arc can move back past the plate edge; low obstacles at the corners rely on the flat front, the ToF sensors and the wheels. The alternative is to relieve the plate's front corners by 1.2 mm and bring the corners down to Z 12.
4. **The lidar mount is a cantilever** from two legs in front of the C1 (rear end ~60 mm out), stiffened by 4 ribs and the web. Check it for wobble on the bench; a rear tie to the shell top is possible if needed.
5. **E-stop well:** the head (Ø40) sits in a Ø42 well with its top 8 mm above the cover. Check that it's easy to hit; a wider well would cut into the bin opening.
6. **Shell seams** are butt joints held by the lugs (plus a tongue on the rear seam). If the covers flex, add screw tabs across the seams.
7. **Cable routing:** 5 deck pass-throughs plus the wheel notches; the CSI ribbon route (~90 mm) is reserved but the Nano's CSI connector position is approximate.
8. The deck's front strip and IMU island are rigidly screwed (lap + camera bracket + pillars at X 29/35); the IMU is not vibration-isolated.

---

# Stage 3 / Final: open items closed, validation, exports

Date: 2026-12-01. Model: `cad/rice-bot.FCStd`. Build scripts (a record, run with `stage2a-build/run.sh`, which backs up first): `scripts/stage3-build/` a → j (`lib3.py` loads the stage 2a/2c helpers). New Params rows **477–522** (each note says *PLACEHOLDER* / *approx.* where it applies).
Screenshots: `drawings/final-iso.png`, `final-iso-shell-hidden.png`, `final-top.png`, `final-front.png` (from +X), `final-right.png` (from −Y), `final-bottom.png`, `final-exploded.png` (made from temporary offset copies that were deleted; the model is not exploded).

## A. Open items closed
| Item | What was done |
|---|---|
| 1. Bumper switch mounts | `Printed/Upper/SwitchMount_L` (+ `_R` mirror): block on the base plate (2 M3 inserts from below, new `SwitchMountScrewHoles` in both plates), switch on top with 2 M2 inserts (pitch `bsw_hole_pitch` 9.5 *PLACEHOLDER*). Lever envelopes `Envelopes/Sensors/BumperSwitchLever_L/_R` at the free position. Geometry is driven by `bsw_gap` 1.5 (skin to lever tip), `bsw_pretravel` 1.0 *PLACEHOLDER* and `bsw_lever_free` 4.1 *PLACEHOLDER*; the switch X follows from them. **Actuation sweep (e2): lever contact 1.5 mm, trip 2.5 mm (target 1.5–4), hard stop 5.0 mm** on the mount's front face (`bsw_stop_x`), where the lever tip is still 0.6 mm above the switch body (overtravel used 2.5 mm). The guide pins also stop at 5.0. Switch requirement: PT ≤ 1.0 and OT ≥ 2.5 at a lever tip 4.1 mm proud of the body. Switch Y 60 → 61. |
| 2. Bumper corners vs plate | `FrontCornerTrim` on both base plates: the front-corner edge is an arc of `bumper_trim_r` (= `plate_r`) about (−`bumper_travel`, 0), i.e. the plate edge moved back by the travel (trim 1.2 mm at the plate front, 0 at X −2.5). `Bumper_L`'s `CornerRelief` is **suppressed**, so the corners now come down to `bumper_bottom` (Z 12). Sweep: plate-to-bumper gap 0.30 mm at full travel, no overlaps at 0 / 5 mm. |
| 3. Cradled boards | `TieSlots` through both decks (`tie_slot_w` 4 × `tie_slot_t` 2 *PLACEHOLDER*, for ties ≤ 3.6 wide) beside the cradles of the sensor/drive DevKitC-1, their SN65s, both DRV8874 and the lidar USB adapter. Positions are chosen by `d_tie_slots.py` (must be fully in deck material, not on a boss, not over another board, nothing under the deck). The power node and its SN65 are boxed in by the relay, Pi and deck edge: they get **snap clips** (`ClipRelief`, `SnapClipPosts`, `SnapClipHooks`: freestanding 1.2 mm posts, 0.5 mm hook; post strain ~3.6 % on assembly, check on the first print). |
| 4. Seam alignment | **Front covers:** `Shell_FrontRight` is now a Body whose BaseFeature is `Construction/Shell_FrontRight_Mirror` (mirror of the left; edit the left), plus `SeamTongues` (2) under the left skin (a pure mirror would have put clashing tongues on both halves). **Front/rear step:** `StepTongues` on both rear covers, forward under the front skin. **Rear seam:** tongues already existed. **Base-plate lap and deck lap:** 2 printed pins (Ø3 × 1.6, `LapAlignPins` / `DeckLapAlignPins`) on the lower ledge of the left pieces into Ø3.6 through holes in the right pieces. |
| 5. Lidar cantilever | New `scripts/lidar_stiffness.py` (beam estimate, 110 g at 2 g = 2.16 N, E 1500 MPa *ASSUMED* for printed PETG): before **0.30 mm** at the lidar centre, almost all from torsion of the thin foot arms. Added `LegGussets` (arm + leg become one 7 × 10 block outboard of the duct slot, `GussetScrewHoles`). After: **0.105 mm** (upper bound 0.195 mm if the twist runs on to the leg axis through the screw hole), 0.18 mm at the plate's rear end. Not included: deck and boss flex, screw joints. The leg counterbores (0.35 mm walls) were suppressed; the low-head screws sit on the arm top (head top Z ≈ 84.5, under the front cover). |

Other changes made while validating (section B): `insert_floor` 1.2 (new) under every blind M3 insert (`tray_boss_h`, `tof_mount_t`, `seam_boss_h`, `lug_t`, `cam_foot_t`, `splice_boss_len`, vac-carrier, nozzle-bridge and deck-lap bosses, deck standoff insert depth; the ToF board moves 0.2 mm down to Z 11.05); `standoff_dia` 6 → 6.6; bumper guide `guide_blk_x0` 26 → 24.5, `guide_blk_hw` 8 → 8.3, `guide_scr_dx` 3.3, `spring_x0` 33.3; switch mount `swm_*`; ToF inserts `tof_ins_dx` 5.4; camera feet `cam_foot_x0` 22.2, `cam_foot_y1` 23.3; `SeamSliverTrim` on both plates (0.2–0.7 mm strips along the seam between the riser opening and the right motor well); `RiserSliverTrim` on `Shell_RearLeft` (0.7 mm strip between the lidar opening and the Nano window); `clip_hook_t` 1.2.

**Swing-arm gearbox screws (`stage3-build/j_arm_screws.py`).** The 6 counterbored screws left 0.42 mm to the hub clearance and 0.85 mm to the disc rim, and a bigger disc (Ø39.8 or more) hits the upper deck at full up-travel (0.1 mm left at Ø39). Options checked in order: (a) 3 alternating holes: every alternating set has a hole at 240° or 300° next to the hub, so the 0.42 mm web stays; (b) 6 plain holes with the heads on the outer face: the hub flange face is only 1.2 mm from the arm face (Y 113.7 vs 112.5) and covers the 240°/300° holes, so a 2.0 mm head there would hit it. **Chosen (c):** 4 plain Ø3.4 holes at 0/60/120/180° (`gb_screw_angles`, the four outside the hub flange), `ScrewHeadCounterbores` suppressed, DIN 7984 heads on the outer face modeled as `Envelopes/Drive/DriveUnit_L/GearboxScrewHead1..4_L` (Ø5.5 × 2.0; the right unit follows through the link; mass `gb_screw_m` 0.6 g *PLACEHOLDER* each, added to `DriveUnit_R`'s mass expression). Head clearance: 1.56 mm to the hub flange, 4.2 mm to the wheel; the arm sweep is clean. The arm's spring seat (Ø `spring_od + 1`) also left 1.0 mm to the ledge ends: it is now `spring_od + 2 · fit_clear` (Ø10.6). **Arm min wall 1.22 mm.** Check that 4 screws hold the gearbox well enough (the JGB37 face pattern is approximate).

## B. Validation (`scripts/validate_parts.py`, method in its header)
Print orientations are stored on every printed part in a new **`Print`** property group (`PrintOrientation` text, `PrintRotation`, `PrintNotes`), chosen from an overhang survey of the six axis directions (`stage3-build/g_print_props.py`). Wall thickness: ray casting from ~3000 points on the BRep faces along the inward normal to the nearest near-anti-parallel wall (wedges and chamfers are not counted). Overhang: down-facing area steeper than 45° in the print orientation; horizontal ceilings count as bridges if walls on both sides are ≤ 20 mm apart; "supports" if sloped overhang + unbridged ceilings > 50 mm².

**32 of 32 parts pass every check.** Shapes: all valid, closed, single solid. Sketches: all fully constrained. Fit: all fit 220 × 220 × 250 in their orientation. Holes: every insert/screw pocket uses the right alias (M3 clearance 3.4, M3 insert 4.2, M2.5 insert 3.6, M2 insert 3.2, M2.5 clearance 2.9, M2 pilot 1.8). Physics: complete on every part.

| Part | Orientation | Wall min | Overhang mm² (sloped / unbridged) | Supports | Result |
|---|---|---|---|---|---|
| SwingArm_L / _R | outer face down | 1.22 | 13 (10 / 0) | no | pass (after the 4-screw / spring-seat fix; was 0.42) |
| ArmBracket_L / _R | on its side | 2.90 | 188 (29 / 135) | yes | pass |
| BatteryTray | flat | 1.20 | 249 (0 / 194) | yes | pass |
| ToFMount_L / _R | flat | 1.20 | 0 | no | pass |
| BasePlate_Left | flat, pillars up | 1.20 | 0 | no | pass |
| BasePlate_Right | flat, pillars up | 1.20 | 2635 (0 / 2635: lap ledge) | yes | pass |
| PowerShelf | on its front end | 1.90 | 369 (227 / 131) | yes | pass |
| VacNodeMount | flat | 1.20 | 28 | no | pass |
| Duct | on its side | 1.98 | 784 (bridged) | no | pass |
| Bin | upright | 2.00 | 308 (0 / 308: inlet roof 50 mm) | yes | pass |
| FilterFrame | flat | 2.00 | 0 | no | pass |
| BinLid | on its rear edge (brim) | 2.00 | 210 (0 / 210) | yes | pass |
| FanShroud | upright on the feet | 1.26 | 622 (0 / 622: clamp lips, tube roof) | yes | pass |
| Nozzle | on its side | 1.20 | 1515 (522 / 569) | yes | pass |
| LidarMount | plate on the bed | 1.80 | 574 (0 / 574: foot and gussets) | yes | pass |
| CameraBracket | on its feet | 1.20 | 399 (86 / 258) | yes | pass |
| Bumper_L / _R | front face down | 1.20 | 14 | no | pass |
| BumperSplice | flat | 2.40 | 0 | no | pass |
| BumperGuide_L / _R | base down | 1.20 | 58 (22 / 0) | no | pass |
| UpperDeck_Left | flat | 1.20 | 70 | no | pass |
| UpperDeck_Right | flat | 1.20 | 815 (0 / 719: lap ledge) | yes | pass |
| SwitchMount_L / _R | base down | 1.20 | 28 | no | pass |
| Shell_FrontLeft / _Right | skin down | 1.20 | 74 / 182 (tongues, lugs) | yes | pass |
| Shell_RearLeft | top down | 1.20 | 2285 (lugs, tongues, e-stop panel) | yes | pass |
| Shell_RearRight | top down | 1.20 | 559 | yes | pass |

The support flag is conservative (20 mm bridge limit; PETG often bridges 30–50 mm). Real support is clearly needed under the lap ledges (BasePlate_Right, UpperDeck_Right), the rear-cover lugs and tongues, and the nozzle.

Full suite after the fixes: **e_check → e2 → e3 → e4 → physics_report → airflow_report → lidar_stiffness → validate_parts all run.** e2: no clashes (printed/envelope/keep-out), arm sweep ±5 mm and bumper sweep 0/5 mm clean, switch actuation PASS, no metal within `qi_clear` of the coil (allowed: the snap-clip hooks reach 0.5 mm into the coarse PowerNode board envelopes). e3: inside the D outline, front zone and `max_part_z` OK, camera cone clear (3.8 mm to the bumper, 6.8 mm to the front cover), nozzle lip Z 4.00, throat 300 mm². Airflow unchanged (min 302 mm² nozzle, duct 350 mm², bin 154 ml net).

**Mass / CoM / wheel share:** e4 (bounding-box centres): bought **1801 g** + printed **670 g** = **2471 g ≤ 3 kg**, CoM (−56.1, +3.1, 55.7) mm, **wheel share 63.8 %**, |Y_cm| 3.1 < 5. `physics_report`: 93 components, 2473 g, CoM (−56.0, 1.5, 54.9), wheel share 63.9 %, no missing properties. `export_physics.py` (the right drive unit expanded per solid): 102 components, 2.472 kg, CoM (−0.0560, 0.0033, 0.0552) m, wheel share 63.9 %.

## C. Exports (`cad/exports/`)
- `stl/<Part>.stl` × 32 (L and R separately), pre-rotated into `PrintRotation`, on Z = 0, linear deflection 0.05 mm / angular 0.2 rad (measured chord deviation ≤ 0.025 mm at facet centres).
- `step/<Part>.step` × 32 in the assembly position (base_footprint frame, mm); `step/rice-bot-assembly.step`: all printed parts and bought-part envelopes, both drive units (108 solids); keep-outs not included.
- `physics/components.json` + `components.csv`: per component (kg, m, kg·m² about the CoM, base_footprint axes), material, MassSource, Datasheet, SimCollision, suggested link; per-link aggregates (parallel-axis) with joint type, origin, axis and limits: base_link 1.829 kg, left/right_arm 0.176 kg (arm + motor + 4 screw heads; revolute about Y at the pivot (−0.044, ±0.098, 0.041), ±6.44°), left/right_wheel 0.048 kg (wheel + hub + shaft; continuous about Y at (0, ±0.132, 0.034)), caster 0.030, lidar 0.110 (frame on the scan plane, Z 0.129), camera 0.005 (pitched 10°), bumper 0.051 (prismatic along −X, 0–5 mm, trips at 2.5 mm). Regenerate with `scripts/export_physics.py`.
- `print-list.md`: every printed part with orientation, mass, supports, inserts, and the hardware list from the model's hole sketches (83 M3 inserts, 8 M2.5, 11 M2; 79 M3 screws into inserts, 8 low-head M3 into the gearboxes, 4 D4 shoulder screws, 4 M2.5 into the C1, 11 M2 + 4 M2 self-tapping; 4 springs, 4 lever switches, 7 cable ties, 1 strap). Regenerate with `scripts/export_all.py`.

## E. Remaining open issues (prioritized)
1. **Swing-arm to gearbox: 4 screws instead of 6** (the two under the hub flange are unused) and only 0.1 mm between the arm disc and the deck at full up-travel. Confirm the JGB37 face hole pattern and orientation, the hub flange position and the screw length with the real parts; if 4 screws are not enough, notch the deck over the arms and use 6 with a larger disc.
2. **Choose the bumper microswitch** and check its lever against the placeholders (lever tip 4.1 above the body, PT ≤ 1.0, OT ≥ 2.5 at the tip, hole pitch 9.5, M2). If the lever differs, change `bsw_lever_free` / `bsw_pretravel` and re-run e2 (the switch position follows).
3. **Printed-PETG stiffness is assumed** (`petg_E` 1500 MPa): bench-check the lidar mount for wobble; the estimate ignores the deck and the screw joints.
4. **Snap clips** for the power node and its SN65: hook 0.5 mm over the PCB edge; check against the real boards' edge components and the clip strain on the first print. The deck cable-tie slots assume ties ≤ 3.6 mm wide that hug the deck underside (1 mm above the motor travel at the sensor node).
5. **Supports:** the right base plate and right deck lap ledges (2 mm, full length) and the rear-cover lugs need support; consider moving the lap bosses and printing those pieces upside down.
6. **Insert hardware placeholders:** M3 insert length 5.7 (all boss heights follow `insert_len + insert_floor`), M2.5 (3.6) and M2 (3.2) hole sizes, D4 shoulder screws, springs (rates not chosen).
7. Everything still listed as approximate in the stage 1–2c notes: toe-kick size, wheel, battery pack, WS7040 mounting and outlet, lidar scan height, Nano/IMX219/IMU/relay hole patterns, lidar USB adapter size, power switch / charge jack.
8. **Physics:** 53 of 102 component masses are estimates (see `MassSource`); weigh the drive units, battery and blower when they arrive and update the `<part>_m` aliases, then re-run `export_physics.py`. The URDF should place base_link and the joint origins from `components.json` (joint origins are given in base_footprint coordinates at the neutral pose).

# Drawings & BOM (2026-12-01)

Scripts: `scripts/drawings-build/` (order and purpose in `scripts/README.md`), `scripts/ruthex-build/`, `scripts/insert_walls.py`. Document units: `rice_bot` now uses the **Standard (mm, kg, s, °)** unit system at the document level (it was "Building US"); global preferences unchanged.

## Raspberry Pi 4B: detailed vendor model
- `Envelopes/Compute/RaspberryPi4B` is now the vendor model (`vendor/brep/raspberry-pi-4b.brep`, 89 solids), same object name, rotated from its native frame (PCB in XZ, components +Y) so the components face up and the USB/Ethernet end faces −Y. Placement by expression: X `pi_x − pi_L/2`, Y `pi_y + pi_W/2`, Z `pi_z + pi_pad_t + pi_pcb_t`. New Params `pi_pcb_t` 1.6 and `pi_pad_t` 0.1 (the mounting-hole pads are 0.1 proud of the PCB underside and rest on the standoffs). The old box was deleted (backups keep it); Physics (50 g, still an estimate: the product brief gives no mass) and Mounting properties were copied; colours: PCB green, connectors grey, pins gold.
- Holes: the model's 4 Ø2.7 holes sit on the spec pattern (58 × 49, 3.5 from the non-USB end and both long edges) and on the deck inserts with **0.000 mm** deviation (`validate_mounts`).
- `pi_x` −58 → **−57.5**: the USB-C jack overhangs the −X long edge by 2.5 and touched `PowerNode_ESP32C6` (0.3 mm gap now). The standoffs follow.
- The heatsink/fan (BOM 1.4, not chosen) is not in the vendor model: its space is kept by `KeepOuts/Compute/PiCoolerZone` (board footprint, PCB top to `pi_z + pi_H` = 97.5); its mass stays inside the Pi's 50 g.
- Heights: PCB top Z 74.3, tallest part (USB/Ethernet) Z 90.5: 38.7 below the scan plane (129.2); ports 3.9 mm from `Shell_RearRight`, cooler zone 1.6 mm from it.
- **Found with the vendor model (owner decisions, not fixed):**
  1. **microSD card vs duct:** the card overhangs the non-USB end by 4.5 mm under the board (Z 71.3–72.1) and enters the duct riser wall (31.5 mm³, `Duct` and `DuctOverBattery`). Options: move the Pi 5 mm to −Y (the Ethernet jack then enters the `WheelWell_R` margin by ~76 mm³), boot from USB without a card, or notch the riser wall (air-path wall).
  2. **CANable 2.0:** its product page (canable.io) says USB-C connector + breakaway mounting holes, so it can't plug into the Pi's USB-A port; it needs a short USB-A to C cable (BOM B36, not in bom.md) and its own mount. In the vendor model the USB ports are 9 / 27 from the −X edge (the GPIO header is on +X), so the envelope at `canable_x` (9 from the +X edge) sits in front of the **Ethernet jack** (130.6 mm³ overlap). Plugging into a real USB port at X −77 or −59 puts the 45 mm envelope through the rear shell. The envelope is left in place, marked provisional (`MountStatus` unverified, `validate_mounts` OPEN).
  3. The Ethernet jack corner reaches 1.5 mm into the top of the `WheelWell_R` keep-out (10 mm³); the swept wheel clears it (e2b sweep clean).
- Jetson Nano: no Jetson Nano 2 GB STEP in `vendor/`; the envelope stays.

## ruthex heat-set inserts (owner's choice)
3DJake RUT-GE-KASTEN-001 (https://www.3djake.com/ruthex/m2-m3-m4-m5-threaded-insert-assortment-box): M3 **RX-M3x5.7** (OD 4.6, hole 4.0, L 5.7, min wall 1.6), M2 **RX-M2x4** (OD 3.6, hole 3.2, L 4.0, min wall 1.3), M2.5 RX-M2.5x5.7 (dims to confirm).
- Params: `insert_dia` 4.2 → **4.0**; `insert_len` 5.7 (unchanged); `caster_insert_dia` / `m2_insert_dia` 3.2 (unchanged); `m2_insert_len` 4.0 (unchanged, now ruthex); `m25_insert_dia` 3.6 PLACEHOLDER; new `m3_insert_wall` 1.6 and `m2_insert_wall` 1.3.
- Pocket depth: the M3 blind pockets are `insert_len` deep with `insert_floor` 1.2 beyond (no extra margin); the M2 switch-mount pockets follow the same rule with `m2_insert_len`; the M2/M2.5 standoff pockets run through standoff + deck minus the floor (≥ 4).
- Walls raised to the ruthex minimum (found by `insert_walls.py`, 29 pockets below before): `m2_standoff_dia` 5.6 → 5.8 (= insert + 2 × 1.3; D36V50F5 decks, D36V28F5 shelf), bumper guide `guide_scr_dx` 3.3 → 3.6, `guide_scr_dy` 5 → 5.3, `guide_blk_hw` 8.3 → 8.9, `spring_x0` 33.3 → 33.6; switch mount `swm_scr_dx` 3.3 → 3.6, `swm_scr_dy` 6.7 → 6.4; camera feet `cam_foot_x0` 22.2 → 21.9, `cam_foot_y1` 23.3 → 23.6; ToF `tof_ins_dx` 5.4 → 5.6; nozzle `bridge_x0` −28 → −28.5. Now **93 pockets, 0 below the minimum** (M3 75, M2 14, M2.5 4).

## Item numbers and BOM
- Every Physics component carries a `BOM` property group (`ItemNo`, `PartName`, `Qty`, `BomRef` = row in `hardware/bom.md`). P01–P32 printed (print-list order, L/R separate), B01–B49 bought (B01–B31 modeled, B32–B49 not modeled), H01–H15 hardware. `DriveUnit_R` (a Link) carries "B13 B14 B15 H06".
- Spreadsheet `BOM` (full data, 11 columns) and `BOM_Print` (shortened text for the drawing); `exports/bom.csv`, `exports/bom.md`. Modeled mass: printed 671.8 + bought 1795.3 + hardware 7.4 (springs, gearbox screw heads) = **2474.5 g = physics_report**; printed + bought alone is 7.4 g less.
- Not listed: off-robot items (Qi pad, PD adapter, gamepad, filament, bench tools). Items not in bom.md yet: inlet flap (B30), gasket tape (B31), USB-A to C cable for the CANable (B36).

## Drawings (`drawings/`)
| Page | Files | Content |
|---|---|---|
| `Exploded_Drawing` | `exploded-drawing.pdf/.svg/.png` | Iso of `Exploded_Assembly` (scale 1 : 2.86), 54 balloons (32 printed + 22 major bought), parts list (item + name, 78 rows incl. hardware) |
| `Envelope_Drawing` | `envelope-drawing.pdf/.svg/.png` (**draft, superseded**: 5 small height dims drawn mirrored) | Third-angle front (robot front) / top / right side at 1 : 2.5 + iso 1 : 5, overall and key dimensions, CoM marker, notes. **Not in the saved model**: FreeCAD crashed (2026-12-01 12:30) before the page was saved; rebuild with `f_envelope_page.py`, then `physics_report.py` + `g_envelope_dims.py`, then `i_export.py` |
| `BOM_Sheet`, `_2`, `_3` | `bom-sheet-1..3.pdf/.svg/.png` | `BOM_Print`, 34 rows per sheet |

- `Exploded_Assembly` (top-level, hidden): App::Links to every visible component, placement = target placement + offset by expression; offsets in Params `explode_shell_dz`, `explode_upper_dz`, `explode_mid_dz`, `explode_drive_dy`, `explode_bumper_dx`. Excluded from the checks (`full_interference` by label; the e-scripts only read Envelopes/KeepOuts/Printed).
- **Exploded view = headless projection.** A live TechDraw part view of the 83-part assembly (~9000 visible edges) took 20–40 min of GUI time per redraw (and every PDF export triggers one); the coarse (polygon) mode was no better. So `j_exploded_svg.py` runs the same precise hidden-line removal (`TechDraw.projectEx`, ~1 min) in `freecadcmd` and writes an SVG that the page shows as a Symbol view. After model changes: save, run `j_exploded_svg.py` headless, then `k_exploded_symbol.py`.
- The envelope views show only the parts visible from outside with the shell on (`EXTERIOR` list in `f_envelope_page.py`), to keep the hidden-line computation short.
- Template: `drawings/templates/A3_RiceBot_ThirdAngle.svg` / `_NoProjection.svg` (copies of FreeCAD's ISO 5457 minimal A3, the projection symbol changed to third angle or removed).

## Owner changes, 2026-12-01 afternoon
- **Pi on 10 mm posts** (`scripts/pi-canable-build/a_pi_standoffs.py`): new Params `pi_standoff` 10, `m25_insert_wall` 1.6; `m25_standoff_dia` 6.0 → **6.8**; `pi_z` = `upper_deck_top + pi_standoff` (79.5). Features `PiStandoffTop`, `PiStandoffExtSketch` + `PiStandoffExtension` (pad 7 mm on the old 3 mm posts), `PiStandoffInsertSketch` + `PiStandoffInserts` (M2.5 holes from the new top, depth post + deck − floor). Result: microSD clears the duct (DuctOverBattery hit gone), the Ethernet jack clears `WheelWell_R`; posts 0.51 mm from the board's underside parts; Pi top Z 97.5, `PiCoolerZone` top 104.5 (shell roof 116). **New clash: the microSD card (Z 78.4–79.2) now enters a `LidarMount` rib (18.7 mm³, X −63…−52, Y −27.8…−25.5).** The free band between the duct top (77.45) and the rib bottom (~78.45) is only 1 mm for a 0.8 mm card, so no standoff height fixes both; options: notch the rib over the card, boot from USB (no card), or `pi_standoff` ≈ 9.2 (0.1 mm each side, not practical).
- **CANable 2.0 mount: no free spot found.** Headless searches (`freecadcmd`, every 5 mm, both orientations, both USB directions) for the 45 × 18 × 9 PLACEHOLDER envelope + USB-C plug/cable keep-out + terminal access (25 + 12 mm; relaxed to 12 + 8 mm for a right-angle plug; also on edge, and on the base plate), fully on deck material, ≥ 3 mm inside the shell, clear of every envelope/part/keep-out: 0 positions on the upper deck (either half), 0 on edge, 0 on the base plate. Blockers: shell margin, deck holes/notches, Nano, Pi, DevKitC-1 nodes, D36V50F5, DRV8874. The envelope stays where it was (in front of the Ethernet jack, OPEN). Options for the owner: measure the real board (it may be smaller), mount it stacked on standoffs over another board, on the shell's inner wall, or under the deck.

## Jetson Nano 2 GB: NVIDIA vendor model (2026-12-01 evening)

Scripts: `scripts/nano-build/` (a → g; a and b headless with `freecadcmd`, c–g with `stage2a-build/run.sh`).

- **Source:** NVIDIA's P3541 dev-kit STEP (`vendor/jetson-nano-2gb/675_13541_batuu_dev_kit_top_ass_asm.stp`, Creo, 44.7 MB). `a_import_brep.py` imports it headless (Import.insert, ~45 s), places every leaf solid with its App::Part parents' placements and writes `vendor/brep/jetson-nano-2gb.brep` (691 solids, 25 490 faces, 30 MB, STEP frame) + `jetson-nano-2gb.json` (solid → STEP part number, bbox).
- **Measured (carrier PCB solid, STEP frame):** PCB 100 × 79 × 1.57, R0.6 corners, X −4…96, Y −17…62. **4 mounting holes Ø2.75 at (0,0) (86,0) (0,58) (86,58): 86 × 58**, 4 mm from the CSI short edge, 10 from the other short edge, 17 from the port long edge, 4 from the opposite long edge. Two more Ø2.75 at (12.2, 58.5) / (75.8, 58.5) carry the module standoffs. Ports on the −Y edge (USB-C, HDMI, USB3 gap, 2 × USB2 stacked, RJ45, micro-B; overhang 1.15), CSI J5 (vertical 15-pin) on the −X edge at Y 17.8–40.2 (matches NVIDIA DG-09729 Fig. 2-3), 40-pin header along X 83.5–88.5, heatsink 58.7 × 39.4, top Z 28.27, no fan. Underside: microSD socket to −3.25, through-hole pins to −1.98.
- **USB 3.0 Type-A is missing** in the v1.1 model (only its footprint: 9 signal holes, shell tabs at X 32.2 / 45.0). `KeepOuts/Compute/NanoUSB3_PLACEHOLDER`: X from the shell-tab pads (31.55–45.65), depth to the signal pads, front and height (17.73, an upper bound) copied from the stacked USB2 beside it.
- **Orientation: turned 180° about Z** (ports face +Y, the left shell wall; J5 on the front edge). The ports-forward orientation (+90°, toward `NanoWindow`) does not fit: the 100 mm port edge would run Y 20…120, into `DuctOverBattery` (1122 mm³) and `BinZone`, and moving it left puts it into the shell / `WheelWell_L`. 180° keeps the old 100 × 80 footprint, puts J5 where `CSIRibbon_ToNano` arrives and USB-C next to its 5 V regulator `D36V50F5_B`.
- **Object:** `Envelopes/Compute/JetsonNano` (same name; the box was deleted, the backups keep it), Part::Feature with the BREP; placement by expression: X `nano_org_x`, Y `nano_org_y`, Z `nano_z` (STEP origin = the front-left mounting hole). Physics (150 g estimate, NVIDIA publishes no mass), Mounting and BOM groups copied; `MountStatus` = verified-from-vendor-model. `XA_JetsonNano` re-pointed. Colours: PCB green, module dark green, heatsink aluminium, connectors grey.
- **Params:** `nano_W` 80 → 79, `nano_H` 29 → 28.27 (heatsink top), `nano_x` −76 → **−75.75** (0.25 mm to the e-stop body at the rear and to `LidarMount` at the front; the old box touched the e-stop), `nano_z` = `upper_deck_top + nano_standoff` (73.5), `nano_hole_dx/dy` 86 / 58 (unchanged values, now measured), `nano_insert_hole` = `m25_insert_dia`; new `nano_pcb_t` 1.57, `nano_under` 3.25, `nano_standoff` 4, `nano_hole_ox/oy` 3 / −6.5, `nano_hs_x/y` (heatsink centre), `nano_cable_ko` = `pi_cable_ko`, `nano_org_x/y`.
- **Deck (`UpperDeck_Left`):** the Ø10.6 drill-to-suit pads and Ø1.5 pilots removed; new `NanoStandoffSketch` → `NanoStandoffs` (4 × Ø6.8 × 4 mm), `NanoStandoffTop` datum, `NanoInsertSketch` → `NanoStandoffInserts` (M2.5 ruthex Ø3.6, 6.8 deep). Holes 0.000 from the board holes, posts 0.97 from the nearest underside part (40-pin header pins), lowest underside part 0.75 above the deck.
- **Keep-outs:** `NanoFanAir` and the shell `NanoIntakeGrille` now follow the heatsink centre (`nano_hs_x/y`, 18.8 mm toward −Y from the board centre); `NanoUSBC_Plug`, `NanoRJ45_Plug` (receptacle face × `nano_cable_ko`, the ports in use); CSI: `CSIRibbon_ToNano` extended along the front edge to J5 (Y −8…74.7) + `CSIRibbon_IntoJ5` over J5 (ribbon route now ~45 mm longer).
- **Clearances:** deck 0, e-stop body 0.25, `LidarMount` 0.25 (front edge), Duct 1.2, Bin 2.5, `LidarUSBAdapter` 1.85 in front of the HDMI / USB3 / USB2 ports (unused: the Nano needs only USB-C, RJ45 and CSI); RJ45 plug zone ends 0.8 mm from the shell wall; heatsink top Z 101.8 (27.4 below the scan plane), `NanoFanAir` 1.8 below the shell roof.
- **Checks:** e2 (allowed: `NanoUSB3_PLACEHOLDER` on its own footprint parts) and full_interference show no Nano clash; validate_mounts PASS (Nano 8/8); insert_walls 97 pockets (M2.5 8), 0 low; validate_parts 32/32.
- **Tool changes:** `e2_check.common_vol` crops the other shape to the overlap box before testing each vendor solid (e2 went past 90 s with the 691-solid model; now ~75 s, still close to the limit); `validate_parts` counts one hole per position (the Pi's M2.5 pockets were counted twice) and labels measured aliases by insert size; `validate_mounts.ph_nano` replaces the Nano pad check; `j_exploded_svg` anchors B02 on the heatsink.
- **Performance with the full model** (GUI, same session, warm): file 12.1 → 17.3 MB; open 24.8 → 36.4 s (the first, cold open of the old file took 65 s); full recompute (every feature touched) 32–36 → 36 s; fitAll + saveImage (iso, 1600 × 1000) 0.5–0.7 → 1.2 s; the Nano has 25 490 faces / 68 877 edges (≈ 55 % of the model's faces); e2 74 s; full_interference 246 s; assembly STEP 85 MB. A 127-face envelope generator is kept for later (`nano-build/b_envelope.py` → `vendor/brep/jetson-nano-2gb-envelope.brep`, not in the model) plus a reference STL of the full model (`vendor/jetson-nano-2gb/jetson-nano-2gb-full-reference.stl`).
- **Owner decisions:** ports face the left shell wall (RJ45 plug + cable has ~20 mm to the wall: use a short or right-angle patch cable); the LidarUSBAdapter blocks the unused USB/HDMI ports; spot-check the holes with calipers; the J5 ribbon needs a bend into a top-entry connector only 1.65 mm below the ribbon run; Nano mass still the 150 g estimate.

## CANable 2.0 under the upper deck (2026-12-01 night, owner-approved)

Script: `scripts/canable-build/a_canable_under_deck.py` (re-runnable; `stage2a-build/run.sh`).

- **Where:** free strip R1 outboard of the right wheel (ray map by the coordinator, 5 mm grid). Measured limits: `WheelWell_R` keep-out Y ≥ −146.7, a `Shell_FrontRight` inner feature at Y −163.2 (X −25.5…−6.8), shell / bumper inner faces Y −166.6, the `ToFMount_R` M3 screw heads on the plate top at X 27 / 37, `BumperZone` X ≥ 42; the upper deck ends at X −37 here (front zone under the front shell, Z 87.6). Only ~16 mm is free in Y with 2 mm margins, so the 45 × 18 × 9 PLACEHOLDER board **stands on its long edge**: X −30…15, Y −159.6…−150.6, Z 24.95…42.95 (`canable_x` −7.5, `canable_y` −155.1, `canable_z` = `plate_top_z`; the envelope's Length/Width/Height are now `canable_W`/`canable_H`/`canable_L`).
- **Mount (on `BasePlate_Right`, printed with the plate):** `CANableCradleBase` datum → `CANableRailSketch` → `CANableRails` (two 1.2 walls, `fit_clear` 0.3 per side, `can_cradle_h` 6 high); `CANableClipSketch` → `CANableClipPosts` (2 × `clip_w` 5 on the outboard wall, `can_clip_dx` 8 from the ends, up to the board top + 1.2); `CANableClipTop` → `CANableClipHookSketch` → `CANableClipHooks` (0.5 over the top edge, `clip_hook_t` 1.2). Push the board down into the channel; the posts flex outward (13.2 mm free above the wall). Chosen over a deck-hung clip because the board stays put when the deck is lifted and the plate prints flat. Margins: mount 2.4 to `WheelWell_R`, 2.1 to `Shell_FrontRight`; board 3.9 / 3.6.
- **Terminal:** at the −X end, in front of / under the deck front edge: `KeepOuts/Compute/CANableTerminalAccess` (12 mm past the end, plate to deck underside) is reachable once the deck is lifted.
- **USB cable:** right-angle USB-C at the +X end (`CANableUSB_Plug`, `can_usb_ra` 8 PLACEHOLDER), back over the board above the clip hooks (`CANableUSB_OverBoard`), up in front of the deck edge and through **`CANableCablePass`** (new 14 × 12 through-slot in `UpperDeck_Right` at X −54.5…−40.5, Y −162.1…−150.1: 3.5 from the deck edge, 1.5 from the existing deck notch, 1.4 from the outline arc) (`CANableUSB_Riser`), then on the deck to `PiPortCables` (`CANableUSB_DeckRun`). Route ~17 cm; use a ≥ 25 cm USB-A to right-angle USB-C cable (B36) so the deck can be lifted with it plugged in. Thread the USB-C end down through the pass. The cable crosses over the terminal zone: lift it aside to reach the terminal.
- **New Params:** `can_cradle_h` 6, `can_clip_dx` 8 (design values), `can_usb_ra` 8, `can_cable_d` 10, `can_pass_x` 14, `can_pass_y` 12 (PLACEHOLDER), `can_term_ko` 12, `can_pass_cx` −47.5, `can_pass_cy` −156.1.
- **Result:** the CANable / Pi Ethernet clash (126.65 mm³) is gone; e2, full_interference and validate_mounts show nothing on the CANable; validate_parts 32/32 (a first pass position left a 0.1 mm sliver against the deck notch; moved).

### Proposal (not moved): other upper-deck boards that could go underneath
Region extents from the ray map, ±5 mm; each needs the same measured-limits check as the CANable.
1. **DRV8874_L / _R** (15.2 × 17.8, deck at X 20–36, Y ±88–106) → **R5** on the base plates, X 25–40, Y ±60–79 (the bumper guides take Y ±81–99), next to each motor: frees ~19 × 21 per side on the front deck and shortens the motor leads. Flat cradle; check `MotorTravel` (X ±19.5) and the camera / ToF cables.
2. **LidarUSBAdapter** (40 × 25 × 10 PLACEHOLDER, left deck X −90…−50, Y 112–138, 1.85 mm in front of the Nano's USB/HDMI ports) → **R4** under the left deck (X −130…−95, Y 90…105, 40 × 20), on edge like the CANable: unblocks the Nano's port edge and frees 40 × 25 on the left deck. Needs a deck pass for its USB cable to the Pi (right deck, so a longer cable) and the lidar lead.
3. **PowerNode_ESP32C6 + PowerNode_SN65HVD230** (25.4 × 51.8 + 15 × 20, right deck X −136…−88, Y −114…−35) → **R6** (X −125…−95, Y −115…−55, above the power shelf, ≥ 17 free): DevKitC lengthwise along Y in a cradle, the SN65 beside it or in **R2** (X −95…−55, Y −140…−125). Frees ~26 × 58 + 15 × 20 on the right deck (room for the relay / fuse block or the Pi cooler). Caveat: only ~17.5 mm between the shelf top (48) and the deck underside for a 12 mm DevKitC with headers, and its Wi-Fi antenna (remote wake) would sit under the deck near the battery wiring.
4. **R1L** (left outboard strip, mirror of the CANable's) stays free for a second small board (e.g. `SensorNode_SN65HVD230`, 20 × 15, or a future CAN device). The `ToFMount_L` screw heads sit at X 27 / 37 there too.
Not recommended: the IMU (must stay on its deck plinth near the centre) and the sensor/drive DevKitC nodes (their antennas and pin headers need the deck's open space).

## Pi 4B + Jetson Nano: single-solid envelopes (2026-12-01 late)

Owner: "let's create the single part solid model for the pi and the nano" (FreeCAD was too slow with the vendor models). Scripts: `scripts/pi-build/` (a, b, d headless; c with `stage2a-build/run.sh`) and `scripts/nano-build/b_envelope.py`.

- **What changed:** only the `Shape` of `Envelopes/Compute/RaspberryPi4B` and `JetsonNano`. Same objects, names, group, Params placement expressions, Physics / Mounting / BOM properties, `XA_*` exploded links, `NanoUSB3_PLACEHOLDER` keep-out. `Density` follows its expression (mass / new volume): Pi 50 g / 29.5 cm³ = 1.694 g/cm³ (was 2.759), Nano 150 g / 106.3 cm³ = 1.412 g/cm³ (was 3.308). Colours: PCB green, boxes grey, Nano heatsink aluminium.
- **Envelope:** vendor PCB outline with the 4 measured mounting holes (Pi Ø2.7 on 58 × 49, Nano Ø2.75 on 86 × 58, 0.000 mm from the deck inserts) + one box per feature, each the bounding box of the vendor geometry of that feature (Pi: RJ45, USB 2.0 / 3.0 stacks, 40-pin and PoE headers, CSI, DSI, 2 × micro-HDMI, audio, USB-C, SoC, RAM, 3 chips, microSD socket and card; Nano: the 16 groups of `b_envelope.py`). Features that go through the PCB get two boxes (above / below the PCB underside): one box put the header housing footprint under the board and dropped the post clearance to 0.2 mm. Faces: Pi 11 217 → 141, Nano 25 490 → 133.
- **Coverage (`b_coverage.py`):** 0.000 mm³ of significant vendor material (smallest side ≥ 2 mm) outside either envelope. Outside are only low parts: Pi 9.6 mm³ (the 0.1 mm PCB pads), Nano 175 mm³ (passives, inductors, labels, up to 1.68 mm above / 1.33 mm below the PCB). `d_residual_check.py`: that residual overlaps no other component.
- **Vendor-model notes:** in the Pi STEP the micro-HDMI jacks and part of the USB 3.0 stack exist only as loose face shells (1978 shells, no solids); their boxes come from the shells' bounding boxes. The full models stay as `vendor/brep/raspberry-pi-4b.brep` and `jetson-nano-2gb.brep` (reference only); see `vendor/README.md` to regenerate.
- **Checks:** e2: `LidarMount` / Pi microSD **23.54 mm³** (was 18.72: the card is now its bounding box; known, owner decision open); no new clash; the Nano still clears the e-stop and `LidarMount` (0.25 mm, no overlap). e2b, e3, e4 (2473 g, CoM (−55.6, 3.7, 55.6), wheel share 64.2 %) unchanged; physics_report 2475 g, no flags; validate_parts 32/32; validate_mounts PASS (post clearance to the material under the board: Pi 1.16, Nano 1.15; the old 0.51 for the Pi was measured to the audio jack *above* the board); insert_walls 97 pockets, 0 low; full_interference: the 4 known items only.
- **Performance** (GUI, same session, warm; measured as for the Nano import):

| | before | after |
|---|---|---|
| file size | 17.4 MB | 9.2 MB |
| open (warm) | 33.3 s | 25.7 s |
| full recompute (all geometry touched) | 35.8 s | 32.5 s |
| fitAll + saveImage iso 1600 × 1000 | 0.6 s | 0.4 s |
| faces, all Part features (visible) | 59 640 (47 726) | 23 185 (11 271) |
| e2_check | 68.6 s | 52.7 s |
| full_interference (headless, wall / pair checks) | 224 s / 207 s | 51 s / 45 s |
| assembly STEP | 85 MB | 24 MB |

## Fastening rule: inserts only where opened often (2026-12-02)

Owner rule (`design-brief.md` §4); scripts `scripts/selftap-build/`; details in `README.md` "Fastening" and `mounting-validation.md`.

| | before | after |
|---|---|---|
| Heat-set inserts | 102 (M3 83, M2.5 8, M2 11) | **30** M3: shell lugs/posts 16, deck pillars 10, pivots 2, bumper guide pins 2 |
| PT self-tapping screws (pilot holes) | 4 (camera, M2 pilot 1.8) | **71**: M3 × 10 31, M3 × 8 12, M3 × 16 2, M2.5 × 8 4, M2.5 × 6 4, M2 × 5 6, M2 × 6 8, M2 × 10 4 (+ 10 for the drill-to-suit pads) |
| Hole-less boards retained by | cable ties (10 boards), clips (3) | snap arms + lips on all 13 (ties optional) |

- **Why each insert stays:** shell (opened for every service and battery change), deck pillars (the deck lifts off for the electronics), shoulder-screw seats (pivots and guide pins are taken apart to change springs; a self-tapper would wear out the boss).
- **Pilot geometry:** EJOT DELTA PT boss design: pilot 0.8 d1, boss 2 d1, engagement 2 d1, 0.5 d1 extra depth (Params `st_*`). Thin lugs got through pilots (`c_through.py`) so the full lug is engaged. `m2_tap_dia` (camera) now = `st_m2_pilot` 1.6. The Pi posts were re-made full height (`PiStandoffInserts` length) to avoid a closed void.
- **Screw lengths** (`e_screw_lengths.py`): clamped part + available engagement, rounded down to the kit lengths. Seam and deck-lap screws come from below through the 2 mm ledge (M3 × 8). Nozzle bridge: PT M3 × 8 with the head in the existing Ø6.3 × 2 counterbores, so the kit's pan head must be ≤ 6.0 × 2.0 (verify; else deepen `gb_head_depth` there).
- **Checks:** e2: only the known `LidarMount` / Pi microSD 23.54 mm³; the new snap lips touch nothing (allowed contacts unchanged). e2b, e3 unchanged. e4 2475 g, CoM (−55.5, 3.7, 55.6), wheel share 64.2 %. physics_report: no flags. airflow unchanged. lidar_stiffness 0.195 mm. validate_parts 32/32 (16 need supports). validate_mounts PASS (4 LIMIT). insert_walls: 30 inserts 0 low, 71 pilot holes 0 low wall, 0 short. full_interference: the 4 known items only (blower/outlet, LidarMount/Pi, power node + SN65 clips).
- **BOM:** inserts from the ruthex 100-pc M3 pack ($8.17); one PT M2/M2.5/M3 assortment (~$12 approx); `hardware/bom.md` 7.2 now $26 (was $40), total ~$981 (~$906 with the Pi owned).
