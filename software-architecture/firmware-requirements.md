# Firmware Requirements (ESP32-C6 nodes)

| | |
|---|---|
| **Status** | Draft v0.1 (2026-12-04), derived from [can-network/nodes.md](../can-network/nodes.md) and [can-protocol.md](../can-network/can-protocol.md). Protocol design questions settled by the owner on 2026-12-05 ([can-protocol §5](../can-network/can-protocol.md#5-design-decisions-owner-2026-12-05)). |
| **Stack** | Rust, `esp-hal` 1.x + `embassy`, target `riscv32imac-unknown-none-elf` ([rust.md](rust.md)); shared crates `ricebot-can` (codec, generated from the DBC) and `node-common` |
| **Simulation** | The same logic runs on the host in lockstep with Gazebo ([ADR 0006](../docs/decisions/0006-sim-hardware-link.md)) |

IDs: **C** = common to all nodes, **D** drive, **S** sensor, **V** vacuum, **P** power, **T** test/sim.

## 1. Common (`node-common`)

| ID | Requirement |
|---|---|
| C1 | Encode and decode every frame with `ricebot-can` only. No hand-packed bytes in node code. |
| C2 | TWAI at 500 kbit/s; a hardware acceptance filter for the IDs the node receives (nodes.md table). |
| C3 | `HEARTBEAT` at 10 Hz (±10 %) with state, uptime, TWAI error counters and `seq`. |
| C4 | `BOOT_INFO` once at boot: firmware version, git hash, reset reason. |
| C5 | Freshness tracking per received message: a timeout and a `seq` repeat check (can-protocol §4). The timeout action is the node's safe state for that message. |
| C6 | **ESTOP:** on `ESTOP` (any source), enter the safe state within **10 ms** of reception and latch it until `SYSTEM_STATE.armed` goes 0 → 1, even if the cause has cleared. |
| C7 | **Bus-off recovery:** detect bus-off, enter the safe state, restart the TWAI controller after a back-off (e.g. 100 ms, doubling to 1 s), and report counters in the heartbeat. |
| C8 | **Hardware watchdog:** the task watchdog resets the chip if the main loop stalls for > 500 ms. The reset reason is reported in `BOOT_INFO`. |
| C9 | **Time comes in as an input:** logic takes `now` from a `Clock` trait (ESP32 timer on hardware, the tick message in sim). No direct clock reads in logic code (ADR 0006). |
| C10 | **Hardware access goes through traits** (PWM, encoder, ADC, GPIO, I²C/SPI device, CAN), so the sim HAL and unit tests can stand in. |
| C11 | Logic is `no_std`, has no heap, and is unit-tested on the host (`cargo test`). |
| C12 | **Safe state at boot:** outputs start off; the node is in BOOT until its peripherals check out, then OK. Actuators stay off until armed. |
| C13 | Status LED or log output on USB-JTAG (`defmt` / `esp-println`) for bench debugging. Logging must never block the control loop. |
| C14 | Radio off on every node except power (battery-and-charging W5). |

## 2. Drive node

| ID | Requirement |
|---|---|
| D1 | Quadrature decoding of both encoders in hardware (PCNT), with no lost counts up to ≥ 10,000 edges/s per wheel. Extend the counts to i32 in software. |
| D2 | `WHEEL_ODOM` at 50 Hz with cumulative i32 ticks. |
| D3 | Wheel-speed PID per wheel at **≥ 1 kHz**, setpoint from `DRIVE_CMD` in mm/s. Feed-forward from the motor constants (Kv). Anti-windup. |
| D4 | Acceleration limit on the setpoint (configurable; e.g. 0.5 m/s²) and a max speed clamp (≤ 0.3 m/s in normal operation, per HLD §9). |
| D5 | Motor PWM via MCPWM at ≥ 20 kHz (inaudible), DRV8874 in PH/EN mode; the duty cap keeps the motor voltage ≤ its 12 V rating at the 14.6 V full-pack voltage. |
| D6 | Read both current-sense outputs (ADC). Report them in `DRIVE_STATUS` (25 mA/LSB). Stall detection: high current + low speed for > 300 ms → stop that wheel, set the STALL fault. |
| D7 | Read nFAULT → stop and report the DRIVER fault. Control nSLEEP for the safe state. |
| D8 | **Command watchdog:** no fresh `DRIVE_CMD` for 200 ms → stop (`CMD_TIMEOUT`). |
| D9 | **Cliff/wheel-drop reflex:** on a cliff or wheel-drop bit in `BUMP_CLIFF`, or no `BUMP_CLIFF` for 100 ms, stop within **20 ms** and block forward motion until the bits clear **and** a new command arrives. Reverse is allowed so the robot can back away. Ignore the cliff bits while `SYSTEM_STATE.flags.DOCKING` is set (wheel-drop still counts). |
| D10 | Not armed (`SYSTEM_STATE`) or `SYSTEM_STATE` stale → stop. |
| D11 | `DRIVE_STATUS` at 10 Hz: measured speeds, currents, faults. |
| D12 | Safe state = **brake**: PWM 0 with both low-side switches on (DRV8874 brake mode). Drivers stay awake so braking works; nSLEEP only for driver faults and standby. |

## 3. Sensor node

| ID | Requirement |
|---|---|
| S1 | ICM-42688-P over SPI, FIFO mode, ODR ≥ 200 Hz, ranges ±500 °/s and ±4 g (defaults for now). |
| S2 | `IMU_GYRO` + `IMU_ACCEL` at 100 Hz with matching `sample_seq`, and flags for saturation or FIFO overrun. |
| S3 | Two VL53L4CD on one I²C bus: assign addresses at boot via XSHUT, ranging at ~50 Hz each. Failure to range → `TOF_x_ERR` (treated as a cliff). |
| S4 | Cliff decision: distance above the threshold (configurable, from the mount height) with hysteresis, for ≥ 2 consecutive samples. |
| S5 | Bumper and wheel-drop switches: debounce ≤ 5 ms, edge interrupts. |
| S6 | `BUMP_CLIFF` at 50 Hz **and within 5 ms of any bit change**. |
| S7 | Cliff and wheel-drop are **reported only** in `BUMP_CLIFF`; the sensor node never sends `ESTOP` for them. |
| S8 | Buzzer and RGB LED from `INDICATOR_CMD`. Local override: RED FAST_BLINK on `ESTOP`; a slow amber pulse if the Pi heartbeat is lost. |

## 4. Vacuum node

| ID | Requirement |
|---|---|
| V1 | **On/off** from `VACUUM_CMD.run`; speed via PWM to the WS7040 driver (0–100 % = `fan_pct`), with a soft-start ramp on ON (e.g. 0 → target over 1 s) and a ramp-down on OFF. Switching on and off is routine and must work any number of times per run. ON is refused (NOT_ARMED) unless armed; OFF is always accepted. |
| V2 | Supply enable via the MOSFET: off whenever `fan_pct = 0` or in the safe state (cuts the driver's standby draw). |
| V3 | Fan current sense (ADC, INA180/ACS724) and tach (pulse count) if available. |
| V4 | **Jam/clog detection:** current or rpm outside the expected band for > 500 ms → JAM, fan off, report. Thresholds come from the vacuum bench test. |
| V5 | Floor-light PWM from `VACUUM_CMD.light_pct`. |
| V6 | **Command watchdog:** no fresh `VACUUM_CMD` for 200 ms → fan off (`CMD_TIMEOUT`). Not armed or `ESTOP` → fan and light off. |
| V7 | `VACUUM_STATUS` at 10 Hz **and within 10 ms of any state change**, with the running state (OFF / STARTING / RUNNING / STOPPING / JAM / FAULT), the applied fan %, current, rpm and `cmd_seq_ack` (the `seq` of the last command applied). |
| V8 | Fits the SuperMini: ≤ 7 GPIO including CAN. Verify the pins before buying the spare. |

## 5. Power node

| ID | Requirement |
|---|---|
| P1 | INA226 over I²C: pack voltage and current at ≥ 10 Hz, **coulomb counting** for SoC (reset to 100 % at charge termination). Persist the SoC and learned capacity in flash across resets. |
| P2 | Charger (BQ25792) setup over I²C for 4S LFP (14.4–14.6 V charge voltage, termination, recharge threshold), **re-applied after every charger reset**. Check the register settings against the datasheet. |
| P3 | Pack NTC: stop charging below 0 °C or above 45 °C (battery-and-charging S4). An open or shorted NTC counts as a fault, so no charging. |
| P4 | Rail control: Pi and Nano D36V50F5 enable pins. **The Pi rail is never cut while the Pi is running** except under the shutdown rule (P5) or a hardware fault. |
| P5 | **Shutdown handshake:** after `POWER_CMD OK_TO_POWER_DOWN`, the Pi's heartbeat stops, plus a delay (e.g. 10 s) → cut the Pi and Nano rails. Without the handshake, wait a longer timeout (e.g. 120 s) after heartbeat loss. Report the countdown in `pending_shutdown_s`. |
| P6 | **Deep standby** on the dock: total draw within the C3 budget (≤ ~1 W), Wi-Fi in power-save mode. |
| P7 | **Wake:** at the scheduled time, on the button, or on Wi-Fi (MQTT wake topic), switch the Pi rail on. Report the reason in `POWER_STATUS`. |
| P8 | **Wi-Fi limits:** accepts only *wake* and *report status*; MQTT with credentials. Never accepts drive, vacuum or configuration commands (W3). |
| P9 | E-stop NO contact: on press, send `ESTOP (BUTTON)` within 10 ms and report `ESTOP_PRESSED`. Relay sense reported as `MOTOR_RELAY_ON`. |
| P10 | `BATTERY` at 1 Hz and `POWER_STATUS` at 1 Hz + on change. Set the LOW flag at ≤ 25 % SoC (the B4 return-to-dock reserve). |
| P11 | Log voltage dips (INA226 alert) for the E5 reliability check. |

## 6. Test and simulation

| ID | Requirement |
|---|---|
| T1 | Every node builds for the host with `--features sim` and runs against `vcan0` plus its `ricebot-sim-wire` socket (ADR 0006). |
| T2 | Protocol round-trip tests: every message encodes and decodes to the same values in `ricebot-can` (generated tests from the DBC). |
| T3 | Safety tests on the host, with no hardware: command timeout → safe state, ESTOP latch and re-arm, cliff reflex timing, bus-off recovery (simulated error counters). |
| T4 | A bench script with `canmon` + `cansend` per node: check rates (±10 %), timeouts and the safe state on real hardware. |

## 7. What's needed before writing firmware
1. ✅ Owner decisions in [can-protocol.md §5](../can-network/can-protocol.md#5-design-decisions-owner-2026-12-05) (2026-12-05). Tuning values (PID gains, thresholds, timeouts) are compile-time constants in v1.
2. ✅ `can-network/ricebot.dbc` written and `ricebot-can` generated from it (2026-12-05, [can-protocol §6](../can-network/can-protocol.md#6-dbc-and-generated-code-2026-12-05)).
3. Pin maps per node in `firmware-design.md` (avoid the C6's USB, strapping and flash pins).
4. ✅ Hardware constants are **assumed for now** (owner, 2026-12-05: build the software before ordering parts). They live in [docs/hardware-assumptions.md](../docs/hardware-assumptions.md) and the `ricebot-params` crate, with the bench test (HV-1…12) that replaces each one. Firmware reads them only from `ricebot-params`, never as literals.
