# CAN Nodes

| | |
|---|---|
| **Status** | Draft v0.1 (2026-12-04). Hardware per node from [component-selection §3](../hardware/component-selection.md#3-can-nodes-esp32-c6) and [battery-and-charging](../hardware/battery-and-charging.md); message names from [can-protocol.md](can-protocol.md). Design questions settled by the owner on 2026-12-05 (can-protocol §5). |
| **Bus** | CAN 2.0B, 11-bit IDs, 500 kbit/s, 120 Ω at both ends ([HLD §4](../docs/high-level-design.md#4-can-network-design)) |

| Node ID | Device | Board | Physical role |
|---|---|---|---|
| `0x01` | **Pi** | Raspberry Pi 4B + CANable 2.0 (`can0`) | Brain: `can_bridge` is its only CAN user |
| `0x02` | **Drive** | ESP32-C6-DevKitC-1 | Wheel motors, encoders |
| `0x03` | **Sensor** | ESP32-C6-DevKitC-1 | IMU, bumpers, cliff ToF, wheel-drop, buzzer + RGB LED |
| `0x04` | **Vacuum** | ESP32-C6 SuperMini | Blower, floor light |
| `0x05` | **Power** | ESP32-C6-DevKitC-1 (Wi-Fi) | Battery monitor, charger, rails, e-stop sense, wake |

All four ESP32 nodes: SN65HVD230 transceiver, firmware in Rust (`esp-hal` + `embassy`), built from `src/modules/firmware/<node>-node` on the shared `node-common` crate. Requirements derived from this page: [firmware-requirements.md](../software-architecture/firmware-requirements.md).

---

## Pi (`0x01`)
- **Hardware:** CANable 2.0 (candleLight / gs_usb) → SocketCAN `can0`. Bus end, so termination is on.
- **Sends:** `DRIVE_CMD` 50 Hz, `VACUUM_CMD` 10 Hz, `SYSTEM_STATE` 10 Hz, `POWER_CMD` on event, `INDICATOR_CMD` on change, `HEARTBEAT` 10 Hz.
- **Receives:** everything.
- **If it dies:** its commands and heartbeat stop. Drive and vacuum time out after 200 ms and stop. The power node sees the missing heartbeat (normal at shutdown).

## Drive (`0x02`)
- **Hardware:** 2× JGB37-520 12 V motors with Hall quadrature encoders (~2,500 counts per wheel turn, ~7,000 edges/s at full speed); 2× Pololu DRV8874 carriers (PWM/PH, current-sense output, nFAULT, nSLEEP).
- **Pins (~14):** encoders 4 (PCNT), motor PWM + direction 4 (MCPWM), current-sense ADC 2, nFAULT/nSLEEP 2, CAN 2.
- **Does:**
  - wheel speed PID at ≥ 1 kHz, setpoints in mm/s from `DRIVE_CMD`;
  - acceleration limiting;
  - stall and over-current detection;
  - encoder counting.
- **Sends:**
  - `WHEEL_ODOM` 50 Hz (cumulative ticks)
  - `DRIVE_STATUS` 10 Hz
  - `HEARTBEAT` 10 Hz
  - `BOOT_INFO` once at boot
- **Receives:** `DRIVE_CMD`, `ESTOP`, `BUMP_CLIFF` (cliff/wheel-drop reflex), `SYSTEM_STATE` (armed flag).
- **Safe state:** **brake** (both low-side switches on, PWM 0) (owner, 2026-12-05).
  - **When:** no valid `DRIVE_CMD` for 200 ms; `ESTOP`; a cliff or wheel-drop bit in `BUMP_CLIFF`; not armed; a driver fault.
  - **Reflex:** cliff/wheel-drop stops the motors **without waiting for the Pi**. Forward motion stays blocked until the bit clears and a new command arrives.
  - **Backstop:** the physical e-stop also cuts the motor rail through the relay.

## Sensor (`0x03`)
- **Hardware:**
  - ICM-42688-P IMU (SPI) near the centre of rotation;
  - 2× VL53L4CD ToF cliff sensors (I²C, XSHUT for addressing);
  - 2 bumper and 2 wheel-drop microswitches;
  - buzzer and RGB status LED.
- **Pins (~17):** SPI 5, I²C 2, XSHUT 2, bumpers 2, wheel-drop 2, buzzer/LED 2, CAN 2.
- **Does:**
  - samples the IMU at ≥ 100 Hz (FIFO);
  - reads the ToF sensors at ~50 Hz;
  - debounces the switches;
  - judges cliffs (threshold + hysteresis);
  - drives the LED and buzzer.
- **Sends:**
  - `IMU_GYRO` and `IMU_ACCEL` at 100 Hz (paired by `sample_seq`)
  - `BUMP_CLIFF` at 50 Hz **and immediately on any change**
  - `HEARTBEAT`
- **Receives:** `INDICATOR_CMD`, `SYSTEM_STATE`, `ESTOP` (switches the LED to the e-stop pattern).
- **Cliff and wheel-drop are reported only** (in `BUMP_CLIFF`), never sent as `ESTOP`; the drive node reacts to them itself (owner, 2026-12-05).
- **Safe state:** keeps reporting; it has no actuators except the LED and buzzer.

## Vacuum (`0x04`)
- **Hardware:**
  - WS7040-12V blower driver board (PWM speed input, FG/tach output if present);
  - logic-level MOSFET cutting the driver's supply;
  - INA180 or ACS724 current sense;
  - LED floor light (PWM).
- **Pins (~7):** fan PWM 1, fan supply enable 1 (MOSFET; not in the earlier pin budget), tach 1, current ADC 1, light PWM 1, CAN 2 = **7**. Check the SuperMini has 7 usable pins.
- **Does:**
  - soft-starts and ramps the fan;
  - detects clogs and jams from current/rpm (a full bin, a sock);
  - dims the floor light.
- **Sends:** `VACUUM_STATUS` 10 Hz **and immediately on any state change** (OFF / STARTING / RUNNING / STOPPING / JAM / FAULT, with the acknowledged command `seq`), `HEARTBEAT`.
- **Receives:** `VACUUM_CMD` (explicit `run` ON/OFF + speed: the Pi switches the vacuum on and off routinely), `ESTOP`, `SYSTEM_STATE`.
- **Safe state:** fan PWM 0 and driver supply off; light off. Triggered by no `VACUUM_CMD` for 200 ms, `ESTOP`, or a jam detected.

## Power (`0x05`)
- **Hardware:**
  - INA226 battery monitor (I²C);
  - MikroE Charger 25 Click (BQ25792, I²C) and its status line;
  - pack NTC (ADC);
  - D36V50F5 enable pins (Pi rail, Nano rail);
  - e-stop NO contact and relay sense;
  - wake button;
  - status LED;
  - Wi-Fi (MQTT, wake + status only).
- **Pins (~12):** I²C 2, charger status 1, NTC 1, rail enables 2, e-stop/relay sense 2, wake button 1, LED 1, CAN 2.
- **Does:**
  - coulomb counting (state of charge resets to 100 % at charge termination);
  - configures the charger for LFP (14.4–14.6 V);
  - stops charging on temperature (below 0 °C or above 45 °C);
  - switches the rails;
  - deep standby on the dock;
  - wakes the Pi on a schedule, the button, or Wi-Fi.
- **Sends:**
  - `BATTERY` 1 Hz
  - `POWER_STATUS` 1 Hz and on change
  - `ESTOP` when the e-stop contact opens
  - `HEARTBEAT`
- **Receives:**
  - `POWER_CMD`: the standby request, the "OK to power down" handshake after the map save ([slam.md](../planning-stack/slam.md)), Nano rail on/off, and the wake schedule.
  - The Pi's `HEARTBEAT`, to time its shutdown.
- **Shutdown rule:** cut the Pi's rail only after `POWER_CMD = OK_TO_POWER_DOWN`, then the Pi heartbeat stopping, then a delay. If the heartbeat stops without the handshake (crash), wait a longer timeout first.
- **Safety:** runs no motion reflexes. Its Wi-Fi only accepts *wake* and *report status* (battery-and-charging W3).

---

## Message flow summary

| Message | Pi | Drive | Sensor | Vacuum | Power |
|---|---|---|---|---|---|
| `ESTOP` | **T**/R | R | R | R | **T**/R |
| `SYSTEM_STATE` | **T** | R | R | R | R |
| `DRIVE_CMD` | **T** | R | | | |
| `VACUUM_CMD` | **T** | | | R | |
| `POWER_CMD` | **T** | | | | R |
| `INDICATOR_CMD` | **T** | | R | | |
| `WHEEL_ODOM` | R | **T** | | | |
| `DRIVE_STATUS` | R | **T** | | | |
| `IMU_GYRO` / `IMU_ACCEL` | R | | **T** | | |
| `BUMP_CLIFF` | R | R | **T** | | |
| `BATTERY` | R | | | | **T** |
| `POWER_STATUS` | R | | | | **T** |
| `VACUUM_STATUS` | R | | | **T** | |
| `HEARTBEAT` | T/R | T | T | T | T/R |
| `BOOT_INFO` | R | T | T | T | T |

T = transmits, R = receives (sets the node's hardware acceptance filter).
