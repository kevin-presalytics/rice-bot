# Hardware Assumptions

| | |
|---|---|
| **Status** | v0.1 (2026-12-05). The software is being built **before the parts are ordered** (owner, 2026-12-05). Every hardware number the firmware, `can_bridge` or the sim plant depends on is listed here with where it came from and how to check it once the part is in hand. |
| **Code** | [`src/lib/ricebot-params`](../src/lib/ricebot-params/src/lib.rs): the same constants, same IDs. Values shared with the URDF/Gazebo are also in [`robot.yaml`](../src/modules/ros/ros2_ws/src/ricebot_description/config/robot.yaml). |
| **Check** | `cargo test` in `src/lib` fails if this page, the crate and `robot.yaml` disagree (`ricebot-params/tests/doc_sync.rs`). |

## How this works
- **One number, three places, one test.** Each assumption has an ID (`A-…`). The table row here, the constant in `ricebot-params` and (where mirrored) the `robot.yaml` key carry the same value, and the doc-sync test checks them.
- **The sim uses the same numbers as the firmware.** The plant models the motors, encoders, IMU, ToF, fan and battery from these constants, so the firmware is tested against the hardware it *assumes*. When a measurement differs, change the value, re-run the sim tests, and see what breaks.
- **Status says how far to trust a value:**

| Status | Meaning | Action |
|---|---|---|
| DATASHEET | From a vendor datasheet or listing | Spot-check on the bench where the "Verify" column says so |
| CAD | Read from the CAD model | Re-read if the CAD changes; measure the build |
| DERIVED | Computed from other rows (formula given) | Recompute when an input changes (unit tests check the formulas) |
| DESIGN | Our choice or a tunable | Tune on hardware; no measurement needed |
| ASSUMED | Engineering assumption with a stated basis | **Measure** (HV test) |
| PLACEHOLDER | Unknown; a stand-in so the code runs | **Measure** (HV test); results that depend on it aren't meaningful yet |
| MEASURED | Measured on the real hardware | Record date and method in the Basis column |

**Updating after a measurement:** change the value in the row and in `ricebot-params` (and `robot.yaml` if mirrored), set the status to MEASURED, put the date and method in Basis, recompute any DERIVED rows, then run `cargo test` in `src/lib` and the sim regression tests.

## 1. Constants

Column "Verify" names the hardware-validation test in §2.

### Drive geometry (`drive`)
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-W01 | `drive::WHEEL_RADIUS_M` | 0.034 | m | ASSUMED | 68 mm wheel, product not chosen ([component-selection](../hardware/component-selection.md)) | HV-3 |
| A-W02 | `drive::TRACK_M` | 0.2634 | m | CAD | 2 × 131.7 mm wheel centres (master CAD, R175) | HV-3 |
| A-W03 | `drive::MAX_SPEED_MPS` | 0.3 | m/s | DESIGN | HLD §9 | — |
| A-W04 | `drive::MAX_ACCEL_MPS2` | 0.5 | m/s² | DESIGN | Firmware D4 | — |
| A-W05 | `drive::WHEEL_MU` | 1.0 | — | ASSUMED | Rubber on wood/tile (sim only) | HV-3 |

### Motors (`motor`): JGB37-520 12 V 56:1, at the gearbox output
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-M01 | `motor::RATED_VOLTAGE_V` | 12.0 | V | DATASHEET | Vendor table, [hardware/datasheets/](../hardware/datasheets/) | — |
| A-M02 | `motor::GEAR_RATIO` | 56 | — | DATASHEET | Vendor table | HV-2 |
| A-M03 | `motor::NO_LOAD_SPEED_RAD_S` | 18.64 | rad/s | DATASHEET | 178 rpm | HV-1 |
| A-M04 | `motor::NO_LOAD_CURRENT_A` | 0.120 | A | DATASHEET | Vendor table | HV-1 |
| A-M05 | `motor::STALL_TORQUE_NM` | 0.981 | N·m | DATASHEET | 10 kg·cm | HV-5 |
| A-M06 | `motor::STALL_CURRENT_A` | 2.3 | A | DATASHEET | Vendor table | HV-5 |
| A-M07 | `motor::RESISTANCE_OHM` | 5.217 | Ω | DERIVED | V / I_stall | HV-1 (multimeter) |
| A-M08 | `motor::KT_NM_PER_A` | 0.4498 | N·m/A | DERIVED | T_stall / (I_stall − I_noload) | HV-1 |
| A-M09 | `motor::KE_V_S_PER_RAD` | 0.6102 | V·s/rad | DERIVED | (V − I_noload·R) / ω_noload | HV-1 |
| A-M10 | `motor::ROTOR_INERTIA_KG_M2` | 2.0e-3 | kg·m² | PLACEHOLDER | Not on the sheet. ~6.4e-7 kg·m² rotor (520-size can, solid-cylinder estimate) × 56². Added to the wheel joint inertia in the sim: it also keeps the delayed torque loop stable | HV-1 (spin-down) |

### Encoders (`encoder`)
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-E01 | `encoder::PPR` | 11 | pulses/motor rev/channel | ASSUMED | Typical for JGB37-520 Hall encoders; not on the sheet | HV-2 |
| A-E02 | `encoder::COUNTS_PER_WHEEL_REV` | 2464 | counts | DERIVED | PPR × 4 × gear ratio | HV-2 |

### Motor driver and speed loop (`driver`): Pololu DRV8874 carrier
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-DR01 | `driver::PWM_FREQ_HZ` | 20000 | Hz | DESIGN | Inaudible (firmware D5) | — |
| A-DR02 | `driver::MAX_DUTY` | 0.822 | — | DERIVED | A-M01 / A-P04: ≤ 12 V at a 14.6 V pack | — |
| A-DR03 | `driver::CURRENT_SENSE_V_PER_A` | 1.12 | V/A | ASSUMED | DRV8874 IPROPI 450 µA/A × the carrier's IPROPI resistor; check both values on the TI and Pololu pages | HV-4 |
| A-DR04 | `driver::STALL_CURRENT_A` | 1.5 | A | ASSUMED | Between running load and the 2.3 A stall | HV-5 |
| A-DR05 | `driver::STALL_TIME_S` | 0.3 | s | DESIGN | Firmware D6 | — |
| A-DR06 | `driver::SPEED_KP` | 0.002 | duty/(mm/s) | PLACEHOLDER | Tune in sim, then on the robot | HV-6 |
| A-DR07 | `driver::SPEED_KI` | 0.02 | duty/mm | PLACEHOLDER | Tune in sim, then on the robot | HV-6 |
| A-DR08 | `driver::SPEED_LOOP_HZ` | 1000 | Hz | DESIGN | Firmware D3 | — |

### IMU (`imu`): ICM-42688-P
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-I01 | `imu::GYRO_RANGE_DPS` | 500 | °/s | DESIGN | Owner, 2026-12-05 | — |
| A-I02 | `imu::ACCEL_RANGE_G` | 4 | g | DESIGN | Owner, 2026-12-05 | — |
| A-I03 | `imu::GYRO_LSB_PER_DPS` | 65.5 | LSB/(°/s) | DATASHEET | Sensitivity at ±500 °/s | HV-7 |
| A-I04 | `imu::ACCEL_LSB_PER_G` | 8192 | LSB/g | DATASHEET | Sensitivity at ±4 g | HV-7 |
| A-I05 | `imu::RATE_HZ` | 100 | Hz | DESIGN | CAN rate (can-protocol) | — |
| A-I06 | `imu::GYRO_NOISE_STDDEV_RAD_S` | 3.5e-4 | rad/s | DERIVED | 2.8 mdps/√Hz × √50 Hz (datasheet noise density) | HV-7 |
| A-I07 | `imu::ACCEL_NOISE_STDDEV_MPS2` | 4.9e-3 | m/s² | DERIVED | 70 µg/√Hz × √50 Hz | HV-7 |
| A-I08 | `imu::MOUNT_X_M` | 0.0 | m | CAD | Sensor node near the turn centre | — |
| A-I09 | `imu::MOUNT_Z_M` | 0.074 | m | CAD | | — |

### Cliff sensors (`cliff`): VL53L4CD ×2
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-C01 | `cliff::FLOOR_DISTANCE_MM` | 16 | mm | CAD | ToF at Z 15–18 (cad/layout-notes.md) | HV-8 |
| A-C02 | `cliff::THRESHOLD_MM` | 36 | mm | ASSUMED | Floor + 20 mm | HV-8 |
| A-C03 | `cliff::HYSTERESIS_MM` | 5 | mm | ASSUMED | | HV-8 |
| A-C04 | `cliff::CONSECUTIVE_SAMPLES` | 2 | samples | DESIGN | Firmware S4 | — |
| A-C05 | `cliff::RATE_HZ` | 50 | Hz | DESIGN | Firmware S3 | — |
| A-C06 | `cliff::NOISE_STDDEV_MM` | 3.0 | mm | PLACEHOLDER | Sim noise; replace with the HV-8 spread | HV-8 |
| A-C07 | `cliff::MOUNT_X_M` | 0.033 | m | CAD | cad/layout-notes.md front zone | — |
| A-C08 | `cliff::MOUNT_Y_M` | 0.156 | m | CAD | ±, just outboard of the wheel wells | — |

### Switches (`switches`)
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-B01 | `switches::DEBOUNCE_MS` | 5 | ms | DESIGN | Firmware S5 | HV-9 |
| A-B02 | `switches::BUMPER_TRAVEL_M` | 0.004 | m | PLACEHOLDER | Bumper travel to the hard stop; bumper not designed. Sim: prismatic joint limit | HV-9 |
| A-B03 | `switches::BUMPER_ACTUATION_M` | 0.0015 | m | PLACEHOLDER | Travel at which the microswitch closes (typical lever-switch pre-travel). Sim: the plant closes the switch at this joint travel | HV-9 |
| A-B04 | `switches::BUMPER_SPRING_N_PER_M` | 300 | N/m | PLACEHOLDER | Return spring per bumper half. Sim: joint spring | HV-9 |

### Vacuum (`vacuum`): WS7040-12V + driver board
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-V01 | `vacuum::FAN_PWM_FREQ_HZ` | 1000 | Hz | PLACEHOLDER | Driver board's PWM input spec not in the listing | HV-10 |
| A-V02 | `vacuum::FAN_MAX_CURRENT_A` | 4.8 | A | DATASHEET | Manufacturer listing | HV-10 |
| A-V03 | `vacuum::FAN_FULL_POWER_W` | 58 | W | DATASHEET | Manufacturer listing | HV-10 |
| A-V04 | `vacuum::RUN_CURRENT_MIN_A` | 0.5 | A | PLACEHOLDER | Jam/clog band, low edge (a blocked inlet unloads a centrifugal fan) | HV-10 |
| A-V05 | `vacuum::RUN_CURRENT_MAX_A` | 5.0 | A | DESIGN | Jam/clog band, high edge. Owner 2026-12-05: was 4.5 A, which is the fan's normal full-speed draw (58 W / 13 V) and tripped false JAMs as the pack sagged. 5.0 A clears 58 W at 12.0 V (4.9 A) | HV-10 |
| A-V06 | `vacuum::JAM_TIME_S` | 0.5 | s | DESIGN | Firmware V4 | — |
| A-V07 | `vacuum::SOFT_START_S` | 1.0 | s | DESIGN | Firmware V1 | HV-10 |
| A-V08 | `vacuum::TACH_PULSES_PER_REV` | 0 | pulses/rev | PLACEHOLDER | 0 = no tach output; unknown whether the driver has FG | HV-10 |
| A-V09 | `vacuum::CURRENT_SENSE_V_PER_A` | 0.4 | V/A | PLACEHOLDER | Sense part not chosen (INA180 or ACS724) | HV-10 |
| A-V10 | `vacuum::DEFAULT_FAN_PCT` | 70 | % | DESIGN | Throttled for noise and power; set from the nozzle bench test | HV-10 |
| A-V11 | `vacuum::FAN_TIME_CONSTANT_S` | 0.3 | s | ASSUMED | Sim fan spin-up/down lag | HV-10 |
| A-V12 | `vacuum::CAPTURE_WIDTH_M` | 0.070 | m | ASSUMED | 60 mm inlet + 5 mm each side (sim pickup) | HV-10 |
| A-V13 | `vacuum::PICKUP_MIN_FAN_PCT` | 50 | % | ASSUMED | Lowest speed that lifts rice (sim pickup) | HV-10 |
| A-V14 | `vacuum::NOZZLE_X_M` | 0.020 | m | CAD | design-brief `nozzle_x` | — |
| A-V15 | `vacuum::FAN_BREAKER_TRIP_A` | 5.0 | A | DESIGN | Owner 2026-12-05: resettable breaker on the vacuum rail, replaces the 15 A fuse F2. Hardware backstop behind the firmware JAM (A-V05) | HV-10 |
| A-V16 | `vacuum::FAN_BREAKER_TRIP_TIME_S` | 1.0 | s | PLACEHOLDER | Time over the trip current before it opens; part not chosen (eFuse: ms; thermal blade breaker: s–min at 115 %). Longer than JAM_TIME_S so the firmware acts first. Sim: the breaker resets when FAN_EN drops | HV-10 |

### Battery and power (`power`)
| ID | Constant | Value | Unit | Status | Basis | Verify |
|---|---|---|---|---|---|---|
| A-P01 | `power::PACK_NOMINAL_V` | 12.8 | V | ASSUMED | 4S LiFePO4 ([battery-and-charging](../hardware/battery-and-charging.md)); pack not bought | — |
| A-P02 | `power::PACK_CAPACITY_AH` | 6.0 | Ah | ASSUMED | Requirement P1 minimum | HV-11 |
| A-P03 | `power::CHARGE_V` | 14.4 | V | DESIGN | 14.4–14.6 V LFP charge setting | — |
| A-P04 | `power::PACK_FULL_V` | 14.6 | V | DATASHEET | LFP 3.65 V/cell | — |
| A-P05 | `power::PACK_EMPTY_V` | 10.0 | V | ASSUMED | 2.5 V/cell; the BMS cut-off may differ | HV-11 |
| A-P06 | `power::PACK_INTERNAL_RESISTANCE_OHM` | 0.05 | Ω | PLACEHOLDER | For voltage sag in the sim | HV-11 |
| A-P07 | `power::SHUNT_OHM` | 0.002 | Ω | PLACEHOLDER | INA226 shunt sized for ≥ 15 A peak; module not chosen | HV-12 |
| A-P08 | `power::LOW_SOC_PCT` | 25 | % | DESIGN | B4 return-to-dock reserve | HV-11 |
| A-P09 | `power::CHARGE_TEMP_MIN_C` | 0 | °C | DESIGN | battery-and-charging S4 | — |
| A-P10 | `power::CHARGE_TEMP_MAX_C` | 45 | °C | DESIGN | battery-and-charging S4 | — |
| A-P11 | `power::SHUTDOWN_DELAY_S` | 10 | s | DESIGN | Firmware P5 | — |
| A-P12 | `power::CRASH_SHUTDOWN_S` | 120 | s | DESIGN | Firmware P5 | — |
| A-P13 | `power::STANDBY_BUDGET_W` | 1.0 | W | DESIGN | Requirement C3 | HV-12 |
| A-P14 | `power::PI_LOAD_W` | 5.0 | W | ASSUMED | Power budget, typical ([component-selection §9](../hardware/component-selection.md)) | HV-12 |
| A-P15 | `power::NANO_LOAD_W` | 6.0 | W | ASSUMED | Power budget, typical | HV-12 |
| A-P16 | `power::LIDAR_LOAD_W` | 1.0 | W | ASSUMED | Power budget, typical | HV-12 |
| A-P17 | `power::NODES_LOAD_W` | 2.0 | W | ASSUMED | Power budget, ESP32 nodes + sensors + LEDs | HV-12 |
| A-P18 | `power::CHARGE_POWER_W` | 10 | W | ASSUMED | ~10 W into the pack from the 15 W Qi pad ([battery-and-charging §4](../hardware/battery-and-charging.md)) | HV-12 |
| A-P19 | `power::TERMINATION_CURRENT_A` | 0.15 | A | ASSUMED | CV taper end → charger DONE | HV-11 |
| A-P20 | `power::DOCK_ALIGN_TOLERANCE_M` | 0.04 | m | PLACEHOLDER | Qi coil misalignment (x and y) that still charges; the dock isn't designed yet. The sim plant reports power-good inside this box | HV-12 |

**LFP OCV curve** (`power::OCV_PER_CELL`, ASSUMED, typical LiFePO4, HV-11): SoC 0 / 5 / 10 / 20 / 40 / 60 / 80 / 95 / 100 % → 2.50 / 3.00 / 3.20 / 3.25 / 3.29 / 3.31 / 3.33 / 3.40 / 3.60 V per cell, 4 cells. Used by the sim battery model and the power node's boot-time SoC estimate.

## 2. Hardware-validation tests (HV)
Run these when the parts arrive. Each one updates the listed rows; then re-run the sim tests with the new values.

| Test | Setup | Measures | Updates |
|---|---|---|---|
| HV-1 Motor bench | One motor at 12 V, no load; multimeter; spin-down video | No-load speed and current, winding resistance, spin-down time | A-M03, A-M04, A-M07–A-M10 |
| HV-2 Encoder count | Turn the output shaft 10 times by hand with the drive node counting | Counts per output revolution | A-E01, A-E02, A-M02 |
| HV-3 Wheel calibration | Drive 2 m straight, spin 10 turns in place (UMBmark-style) | Effective wheel radius and track; slip on each floor | A-W01, A-W02, A-W05 |
| HV-4 Current sense | Known current through the driver (motor held, ammeter in series) | IPROPI volts per amp | A-DR03 |
| HV-5 Stall | Wheel held at a few duties | Stall current, torque (spring scale on a lever) | A-M05, A-M06, A-DR04 |
| HV-6 Speed-loop tuning | Robot on blocks, then on the floor; step setpoints, log `DRIVE_STATUS` | Rise time, overshoot, steady error | A-DR06, A-DR07 |
| HV-7 IMU static | 10 min still, then a measured 360° turn | Bias, noise, scale | A-I03, A-I04, A-I06, A-I07 |
| HV-8 ToF floors | Robot on each floor type, over a table edge, on the dock ramp | Floor distance, spread, edge distance | A-C01–A-C03, A-C06 |
| HV-9 Switches | Scope or logic analyser on each switch | Bounce time | A-B01 |
| HV-10 Vacuum bench | Fan on a bench supply, across PWM duty; inlet open, nozzle on the floor, inlet blocked | Current vs duty and supply voltage (12.0–14.4 V), tach, PWM frequency accepted, pickup at each speed, breaker trip time at the stalled-impeller current | A-V01–A-V05, A-V15, A-V16, A-V07–A-V10 |
| HV-11 Battery run | Full charge → patrol until LOW, logging `BATTERY` | Capacity, voltage curve, sag under load, cut-off | A-P02, A-P05, A-P06, A-P08 |
| HV-12 Power draw | Bench supply + meter per rail, then INA226 vs meter | Loads per device, standby draw, shunt calibration | A-P07, A-P13–A-P17 |

## 3. Not covered yet
- **Geometry** other than the rows above (outline, lidar, camera, caster, masses) stays in `robot.yaml`, from CAD.
- **Protocol timing** (command timeouts, rates) lives in [can-protocol.md](../can-network/can-protocol.md) and goes into `ricebot-can` from the DBC, not here.
