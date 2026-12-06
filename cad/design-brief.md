# CAD Design Brief — First Pass (v0.1)

The single reference for building the first-pass Rice-Bot assembly. Sources: [ADR 0004](../docs/decisions/0004-chassis-layout.md), [component-selection §13](../hardware/component-selection.md), [BOM](../hardware/bom.md). Values marked **(assumed)** are first-pass placeholders, not decisions. Change them in `Params`, not here, and list them as open items.

## 1. Frame and units
- Millimetres. Origin = floor directly below the midpoint of the drive axle (ROS `base_footprint`). **+X forward, +Y left, +Z up.**
- Everything is driven from the `Params` spreadsheet in `cad/rice-bot.FCStd`.

## 2. Key parameters (initial values)

| Alias | Value | Meaning |
|---|---|---|
| `turn_radius` | 175 | Rear arc radius about the origin. The whole body fits inside it. |
| `front_offset` | 50 | Axle to the flat front face (front face at X = +50) |
| `body_width_front` | 2·√(r² − d²) ≈ 335 | Width at the front corners (derived) |
| `wheel_dia` | 68 **(assumed)** | Drive wheels (product not chosen) |
| `wheel_width` | 26 **(assumed)** | |
| `motor_gap` | 66 | Clear gap between the inner (encoder) ends of the two motors, for the duct |
| `nozzle_width` | 60 | Inlet opening width (Y) |
| `nozzle_slot` | 5 | Inlet opening depth (X); sized for ~3.5–4 L/s (component-selection §10.2) |
| `nozzle_x` | 20 | Inlet center, 30 mm behind the front face |
| `nozzle_gap` | 4 | Nozzle lip to the floor (target 3–5) |
| `toe_kick_height` | 100 **(assumed, measure)** | Typical US cabinet toe-kick |
| `toe_kick_depth` | 75 **(assumed, measure)** | |
| `front_zone_max_z` | `toe_kick_height` − 10 | Max height of anything within `toe_kick_depth` of the front face |
| `lidar_x` | −60 | Lidar center, 60 mm behind the axle, on Y = 0 |
| `lidar_top_z` | 140 | Top of the lidar = highest point of the robot |
| `wall` | 2.4 | Default printed wall thickness |
| `deck` | 4 | Printed deck/plate thickness |

## 3. Bought parts (envelopes or vendor STEP)
Vendor STEP files are in `cad/vendor/` (see its README). Use them where they exist; otherwise build a simple envelope solid from these dimensions (*approx.* = mark it approx.).

| Part | Model | Notes |
|---|---|---|
| RPLIDAR C1 | `vendor/rplidar-c1.step` | 55.6 × 55.6 × 41.3. Keep-out: the scan plane (a thin disc at the scanning window height, radius ≥ `turn_radius`+20) must not intersect anything. |
| Ball caster (Pololu ¾″ metal) ×1 | `vendor/pololu-ball-caster-3-4in-metal.step` | At the rear on Y = 0, near the rear arc (e.g. X ≈ −145). Its mounting height sets the deck height. Read it from the STEP. |
| DRV8874 carrier ×2 | `vendor/pololu-drv8874-carrier.step` | Near the motors |
| D36V50F5 ×2, D36V28F5 ×1 | `vendor/pololu-d36v50f5.step`, `vendor/pololu-d36v28f5.step` | Power bay |
| 6 mm hub ×2 | `vendor/pololu-hub-6mm.step` | Wheel hubs on the motor shafts |
| ESP32-C6-DevKitC-1 ×3 | envelope 52 × 26 × 12 *approx.* (optionally put `vendor/esp32-c6-wroom-1.step` on it) | Drive node near the motors; sensor node near the center (IMU on it); power node in the power bay, antenna end clear of metal |
| ESP32-C6 mini ×1 | 22.5 × 18 × 5 *approx.* | Vacuum node near the fan |
| SN65HVD230 ×4 | 20 × 15 × 4 *approx.* | Next to each ESP32 |
| CANable 2.0 | 45 × 18 × 9 *approx.* | In a Pi USB port |
| ICM-42688-P breakout | 20 × 15 × 3 *approx.* | On or near the sensor node, near X = 0, Y = 0 |
| JGB37-520 motor + encoder ×2 | Gearbox Ø37 × 26.5; motor can Ø35 × 33; encoder cap Ø37 × 16 *approx.*; **output shaft Ø6 D, 15 long, offset 7 mm from the motor axis**; 6× M3 face holes on Ø31 PCD *approx.* | Shaft axis = the wheel axle (Y axis at Z = wheel_dia/2). Rotate the motor so its body sits **above** the shaft (more ground clearance). Inner encoder ends at Y = ±`motor_gap`/2. |
| Drive wheels ×2 | Envelope cylinder Ø`wheel_dia` × `wheel_width` with a Ø20 hub recess *approx.* | On the hubs, outboard of the gearbox face |
| Raspberry Pi 4B | 85 × 56 × 1.6 board; holes 58 × 49 M2.5, 3.5 from the edge; ~17 tall connectors, ~25 with heatsink + fan *approx.* | USB/Ethernet end accessible. Keep-out for cables on that end (20 mm). |
| Jetson Nano 2 GB dev kit | 100 × 80 × 29 *approx.* (vendor STEP needs a login) | Short CSI ribbon to the camera, so put it toward the front. Keep-out: 40 mm fan airflow above the heatsink (10 mm). |
| IMX219-120 camera | 25 × 24 × 1.6 board + lens Ø14 × 12 *approx.* | Front-center, rigid, below `front_zone_max_z`, tilted down (`camera_tilt` ≈ 25°) to see the floor 20–60 cm ahead. The view cone must not hit the body or bumper. |
| WS7040-12V blower | Envelope ~Ø70 × 40 with a Ø~20 inlet on the axis and a ~20 × 20 tangential outlet *approx., verify* | Plus its driver board 50 × 40 × 15 *approx.* Behind the bin and filter. Exhaust out of the body (rear or top), not toward the floor at the nozzle. |
| Battery 4S LFP | **1×4 row, 130 × 70 × 35** *approx.* (pack shape not chosen) | Low and **just behind the axle**. Removable/serviceable. |
| Charger 25 Click | 57 × 25 × 10 *approx.* | Power bay |
| Qi receiver coil + board | Coil Ø50 × 3; board 40 × 30 × 6 *approx.* | Coil flat on the **underside** behind the axle, under a ≤ 2 mm plastic skin, no metal within 10 mm. |
| INA226 breakout | 25 × 20 × 3 *approx.* | Power bay |
| Relay + socket | 30 × 30 × 40 *approx.* | Power bay |
| Mini blade fuse block | 60 × 40 × 25 *approx.* | Power bay, accessible |
| E-stop | 22 mm panel hole; head Ø40 × 20 above the panel; body Ø28 × 50 below *approx.* | Top surface, reachable, **below the lidar scan plane**, outside the front zone |
| ToF cliff sensors ×2 | 13 × 18 × 3 *approx.* | Facing down at the two front corners, 10–20 mm above the floor |
| Microswitches | 20 × 10 × 6 *approx.* | 2 behind the bumper (left/right), 2 wheel-drop switches on the swing arms |

## 4. Printed parts (PETG)
Print volume **220 × 220 × 250 mm** (owner confirmed 2026-12-01). Split anything larger into parts joined with M3 screws and heat-set inserts (Ø4.2 holes for M3 inserts). **Fastening rule (owner, 2026-12-02; replaces "inserts everywhere" from 2026-12-01):** brass heat-set inserts only on joints opened often (top/access panels onto their posts, battery-access parts, anything opened for routine service). Everything assembled once or rarely (seam straps, brackets, mounts, ducts, bumpers, board posts) uses **self-tapping screws for plastics into printed pilot holes** (pilot size from the screw maker's design guide). Small boards without mounting holes sit in **snap-in cradles**. Board standoffs stay printed into the plates. Other exceptions: the C1 base threads, the gearbox face. Design for printing: flat bottoms, ≤ 45° overhangs, 2.4 mm walls, 0.3 mm clearance for fits.

1. **Base plate**, D-shaped, split front/rear. Wheel wells, the caster mount, the nozzle opening, a thin skin over the Qi coil, cable pass-throughs, and mounting bosses for everything on the lower level.
2. **Swing-arm motor mounts ×2** (trailing arm). A clamp around the gearbox using the M3 face holes; the pivot pin behind the axle; a spring pocket above the arm; a wheel-drop microswitch; travel stops ±5 mm.
3. **Nozzle + duct.** A 60 × 5 mm inlet with a `nozzle_gap` lip, rising and running back **between the motors' inner ends** into the bin. Smooth bends; cross-section ≥ the inlet area.
4. **Bin + filter frame.** Removable from the top or rear, with a ~120–200 ml volume. A filter sheet sits between the bin and the fan inlet.
5. **Fan mount + exhaust outlet.**
6. **Battery tray / strap** and **power-bay plate**.
7. **Upper deck** on standoffs, for the Pi, Nano and CAN nodes, with cable routing.
8. **Lidar mount:** the top of the lidar at `lidar_top_z`, centered at `lidar_x`, with nothing above its scan plane.
9. **Camera bracket:** fixed tilt, rigid, at the front.
10. **Floating front bumper:** covers the flat front and the front corners, with ~5 mm of travel onto 2 microswitches; it stays within the D outline when released.
11. **Top cover / shell:** the D outline, with openings for the lidar, e-stop, bin access and the Nano fan. The front zone stays below `front_zone_max_z`.

## 5. Checks every pass must report
- Nothing extends beyond the rear arc (radius `turn_radius` about the origin) or ahead of the front face (X ≤ +50, apart from bumper travel).
- Everything with X > 50 − `toe_kick_depth` stays below `front_zone_max_z`.
- No solid–solid interference (bought parts vs. printed parts and each other).
- The lidar scan plane is unobstructed; the camera cone is clear; the e-stop is below the scan plane.
- Nozzle lip floor gap = `nozzle_gap` with the robot level on its wheels and caster.
- Mass estimate (bought parts from component-selection §13; printed parts from volume × 1.27 g/cm³ × ~40% infill factor) and **center of mass**: target X slightly negative (just behind the axle), with 60–70% of the weight on the drive wheels. With the wheels at X = 0 and the caster at X_c < 0, the wheel share is 1 − X_cm / X_c. Also |Y_cm| < 5.
- Total mass ≤ 3 kg.
- Every printed part fits the print volume.

## 6. Physical properties and datasheets (for simulation)
The CAD model is the source for the simulation's mass and inertia. Every component gets the `Physics` properties defined in `.claude/agents/cad-modeler.md`, including a datasheet hyperlink. Masses come from datasheets or product pages wherever one exists.

| Part | Datasheet / product page |
|---|---|
| RPLIDAR C1 (110 g) | https://www.slamtec.com/en/C1/Spec · https://files.waveshare.com/wiki/RPLIDAR-C1/SLAMTEC_rplidar_datasheet_C1_v1.0_en.pdf |
| Pololu ball caster ¾″ metal | https://www.pololu.com/product/955 |
| Pololu DRV8874 carrier | https://www.pololu.com/product/4035 |
| Pololu D36V50F5 | https://www.pololu.com/product/4091 |
| Pololu D36V28F5 | https://www.pololu.com/product/3782 |
| Pololu 6 mm hub | https://www.pololu.com/product/1083 |
| JGB37-520 encoder motor | https://abra-electronics.com/electromechanical/motors/gear-motors/metal-gearmotors/jgb37-520-series/jgb37-520-6v45-e-6v-45rpm-jgb37-520-high-torque-class-geared-motor-with-encoderand-wires.html (dimension reference; check the purchased listing) |
| Raspberry Pi 4B | https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-product-brief.pdf · https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf |
| Jetson Nano 2 GB dev kit | https://developer.nvidia.com/embedded/learn/jetson-nano-2gb-devkit-user-guide |
| ESP32-C6-DevKitC-1 | https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/user_guide.html |
| ESP32-C6 SuperMini | https://www.espboards.dev/esp32/esp32-c6-super-mini/ |
| SN65HVD230 | https://www.ti.com/product/SN65HVD230 |
| CANable 2.0 | https://canable.io/ |
| ICM-42688-P | https://invensense.tdk.com/products/motion-tracking/6-axis/icm-42688-p/ |
| VL53L4CD ToF | https://www.st.com/en/imaging-and-photonics-solutions/vl53l4cd.html |
| IMX219-120 camera | https://www.waveshare.com/imx219-120-camera.htm |
| WS7040-12V blower | https://pdf.directindustry.com/pdf/zhejiang-weicheng-blower-co-ltd/wm7040-12v/4571541-1105264.html |
| Battery, 12.8 V 6 Ah LFP (example) | https://mantech.co.za/Datasheets/Products/r-lfp12.8v6ah-230619a.pdf |
| MikroE Charger 25 Click | https://www.mikroe.com/charger-25-click · https://www.mouser.com/datasheet/2/272/Charger_25_Click-3318480.pdf |
| Qi receiver (example) | https://www.microchip.com/en-us/development-tool/QI-WIRELESS-15W-RECEIVER |
| INA226 | https://www.ti.com/product/INA226 |
| PETG (printed parts) | 1.27 g/cm³ solid |

You can fetch masses with `curl` from product pages (the Pololu pages list a weight). Where no mass is published, keep the §13 estimate and mark `MassSource` = `estimate`.

### Owner decisions 2026-12-01 (Pi + CANable)
- **Raspberry Pi 4B on 10 mm printed standoffs** (`board_standoff` for the Pi 3 → 10, M2.5 ruthex inserts). The microSD then passes over the duct riser (0.9 mm clear) and can be swapped with the shell off. USB boot was rejected: a stick won't fit between the ports and the rear shell (3.9 mm).
- **CANable 2.0** (USB-C, breakaway mounting holes, dimensions unpublished) connects with a short USB-A → USB-C cable (BOM B36) and sits on its own printed pad/cradle on the deck; the outline and holes are PLACEHOLDERS until the board is measured.

### Owner decisions 2026-12-01 (toe-kick + turning circle)
- **Toe-kick measured: 4 in × 4 in** → `toe_kick_height` = 101.6, `toe_kick_depth` = 101.6 (was assumed 100 × 75). `front_zone_max_z` = 91.6.
- **Option 2 chosen: lengthen the low front section** so the bumper reaches the kick-plate before the tall shell reaches the cabinet face: low zone ≈ toe-kick depth + bumper travel + margin (~104 mm from the front face). The lidar, LidarMount, Pi, Nano, e-stop and tall shell move back ~30 mm. (Rejected: keeping the 75 mm zone plus a forward ToF on the tall shell.)
- **Turning circle may grow: `turn_radius` 175 → 200 target, up to 225 allowed by the owner** (body 400–450 mm wide). Use the smallest radius that fits the re-layout with the usual margins. Re-split printed parts for the 220 × 220 bed as needed.
- **ON HOLD (same day):** the owner is considering a single-level layout where the whole bot fits under the 101.6 mm toe-kick: lidar on top (top ≈ 95, scan ≈ 85), body ≤ ≈ 80, turn_radius ≤ 225. A packing study comes before any re-layout. Open detail for option 2: low-zone length is 104 (2.5 mm trip travel) or 108.6 (5 mm full travel).
- **Owner, later the same day:** explore the single-level idea as a **separate design** in its own file (`cad/alt-single-level/`); the master `cad/rice-bot.FCStd` stays as is. Concept: one level of parts on the base plate, boards may hang from the **inside (underside) of the top plate**, and the lidar sits recessed in the body **above a narrowed vacuum path**, scan plane below the toe-kick.
- **Single-level design: `turn_radius` may go up to 300** (owner): favour a roomy layout over the tightest pack, and report the smallest radius that keeps it comfortable.
- **CORRECTION (owner, same day): the bot should be about 14 in (355.6 mm) wide → `turn_radius` ≤ ≈ 178.** This replaces the 200/225/300 allowances above, for both the master and the single-level design.
- **Goal (owner, same day): a complete single-level CAD model and drawing set with clean interference checks.** `turn_radius` starts at ≈ 178 (14 in wide) and may grow in the smallest steps needed until every component fits.
