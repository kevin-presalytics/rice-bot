# CAN Protocol (message catalogue)

| | |
|---|---|
| **Status** | **v0.2 (2026-12-05).** [`ricebot.dbc`](ricebot.dbc) is now the **source of truth**; this page is its readable form. `ricebot-can` is generated from the DBC (§6). Change the DBC first, then this page. |
| **Related** | [nodes.md](nodes.md) (who sends what) · [firmware-requirements.md](../software-architecture/firmware-requirements.md) · [ros2-architecture.md](../software-architecture/ros2-architecture.md) |

## 1. Conventions
- CAN 2.0B, **11-bit standard IDs**, 500 kbit/s, classic frames (≤ 8 bytes; the ESP32-C6 TWAI has no CAN FD).
- **Little-endian (Intel)** multi-byte signals. **Integers with fixed scaling, no floats.** The scale and unit of every signal are in the DBC (`factor`, `offset`, `unit`).
- **Lower ID = higher priority.** ID ranges:

  | Range | Use |
  |---|---|
  | `0x000–0x0FF` | Safety and system (`ESTOP`, `SYSTEM_STATE`) |
  | `0x100–0x1FF` | Commands, Pi → node |
  | `0x200–0x2FF` | High-rate telemetry |
  | `0x300–0x3FF` | Low-rate status |
  | `0x600–0x6FF` | Reserved: parameter get/set (later) |
  | `0x700–0x77F` | `HEARTBEAT` (`0x700 + node_id`) |
  | `0x780–0x7FF` | `BOOT_INFO` (`0x780 + node_id`) |

- **`seq` (rolling counter):** a u8 in commands and status that increments on every frame. A receiver treats a repeated `seq` as **not fresh**, so a stuck sender re-transmitting an old buffer can't keep a watchdog alive. Cumulative-counter messages (`WHEEL_ODOM`) don't need one.
- **Freshness:** every receiver has a timeout per message (§4). On timeout it falls back to the safe state for that message.
- **Units on the wire:** mm, mm/s, mA, mV, °C, % and raw sensor counts. `can_bridge` converts to SI for ROS.
- CAN's own 15-bit CRC protects each frame, so there's no application CRC.

## 2. Messages

### `ESTOP` · `0x010` · event · len 4
Sent by a node that detects an emergency (in practice the power node for the e-stop button, the Pi, or any node with an internal fault); every node acts on it. Cliff and wheel-drop are **not** e-stops: the sensor node only reports them in `BUMP_CLIFF` and the drive node reacts locally (owner, 2026-12-05).

| Byte | Signal | Type | Values |
|---|---|---|---|
| 0 | `source` | u8 | node ID |
| 1 | `reason` | u8 enum | 1 BUTTON, 2–3 reserved, 4 NODE_FAULT, 5 PI_REQUEST, 6 COMMS_LOSS |
| 2 | `active` | u8 bool | 1 = e-stop asserted |
| 3 | `seq` | u8 | |

- Sent 3 times, 10 ms apart, on assertion, then once a second while the condition holds.
- **Latching (owner, 2026-12-05):** every node stays stopped after `ESTOP` until it sees `SYSTEM_STATE.armed` go **0 → 1** again (an operator reset through the Pi), even after the source clears.

### `SYSTEM_STATE` · `0x020` · 10 Hz · len 4 · Pi → all (owner, 2026-12-05)

| Byte | Signal | Type | Values |
|---|---|---|---|
| 0 | `mode` | u8 enum | 0 IDLE, 1 MAPPING, 2 PATROL, 3 SPOT_CLEAN, 4 RETURN, 5 DOCKED, 6 FAULT |
| 1 | `armed` | u8 bool | Motion and vacuum allowed |
| 2 | `flags` | u8 bits | b0 DOCKING (the cliff reflex ignores the dock ramp), b1 TOE_KICK_APPROACH (slow approach, bumper contact expected) |
| 3 | `seq` | u8 | |

Why it's needed: a single place for "may the robot move at all", the latch reset after `ESTOP`, and the docking exception to the cliff reflex (the dock ramp must not trip it, [battery-and-charging §4.1](../hardware/battery-and-charging.md#41-coil-placement)).

### `DRIVE_CMD` · `0x100` · 50 Hz · len 6 · Pi → Drive

| Byte | Signal | Type | Scale / unit | Range |
|---|---|---|---|---|
| 0–1 | `left_mm_s` | i16 | 1 mm/s | ±1000 (clamped on the node to the configured max) |
| 2–3 | `right_mm_s` | i16 | 1 mm/s | ±1000 |
| 4 | `flags` | u8 bits | b0 BRAKE_ON_ZERO | |
| 5 | `seq` | u8 | | |

### `VACUUM_CMD` · `0x110` · 10 Hz · len 4 · Pi → Vacuum

| Byte | Signal | Type | Scale / unit |
|---|---|---|---|
| 0 | `run` | u8 enum | 0 OFF, 1 ON. **The explicit on/off switch** (owner, 2026-12-05) |
| 1 | `fan_pct` | u8 | 0–100 %, speed used while `run = ON` (kept when switching off, so ON resumes at the same speed) |
| 2 | `light_pct` | u8 | 0–100 %, floor-light PWM. The floor light is on the vacuum node (owner, 2026-12-05), controlled independently of `run` |
| 3 | `seq` | u8 | |

**On/off is a normal, frequent operation.** `mission_manager` switches the vacuum on only while there's debris to pick up, and off in transit, on the way home, and when nothing is detected (policy in [HLD §8.1](../docs/high-level-design.md#81-vacuum-onoff-policy)). Switching off is always allowed. Switching on needs `SYSTEM_STATE.armed`.

### `POWER_CMD` · `0x120` · event · len 4 · Pi → Power

| Byte | Signal | Type | Values |
|---|---|---|---|
| 0 | `request` | u8 enum | 0 NONE, 1 OK_TO_POWER_DOWN (map saved, Pi shutting down), 2 CANCEL_POWER_DOWN, 3 NANO_RAIL_ON, 4 NANO_RAIL_OFF, 5 SET_WAKE |
| 1–2 | `wake_in_min` | u16 | Minutes until the scheduled wake; 0 = none (used with SET_WAKE and OK_TO_POWER_DOWN) |
| 3 | `seq` | u8 | |

The power node answers by reflecting the new state in `POWER_STATUS` (`pending_shutdown_s`, rails). The Pi resends until it sees that.

### `INDICATOR_CMD` · `0x130` · on change + 1 Hz · len 4 · Pi → Sensor (owner, 2026-12-05)

| Byte | Signal | Type | Values |
|---|---|---|---|
| 0 | `led_pattern` | u8 enum | 0 OFF, 1 SOLID, 2 SLOW_BLINK, 3 FAST_BLINK, 4 PULSE |
| 1 | `led_color` | u8 enum | 0 WHITE, 1 GREEN, 2 BLUE, 3 YELLOW, 4 RED, 5 PURPLE |
| 2 | `buzzer` | u8 enum | 0 NONE, 1 CHIRP, 2 DOUBLE_CHIRP, 3 ALARM, 4 ERROR |
| 3 | `seq` | u8 | |

On `ESTOP` the sensor node switches to RED FAST_BLINK by itself, so the LED doesn't depend on the Pi.

### `WHEEL_ODOM` · `0x200` · 50 Hz · len 8 · Drive → Pi

| Byte | Signal | Type | Unit |
|---|---|---|---|
| 0–3 | `ticks_l` | i32 | encoder counts, cumulative since boot (wraps) |
| 4–7 | `ticks_r` | i32 | encoder counts, cumulative since boot (wraps) |

Cumulative counts tolerate lost frames. The bridge takes the wrapping difference. Counts per wheel turn: `ricebot-params` A-E02 (2464, assumed until bench test HV-2).

### `DRIVE_STATUS` · `0x201` · 10 Hz · len 8 · Drive → Pi

| Byte | Signal | Type | Scale / unit |
|---|---|---|---|
| 0–1 | `meas_l_mm_s` | i16 | 1 mm/s |
| 2–3 | `meas_r_mm_s` | i16 | 1 mm/s |
| 4 | `cur_l` | u8 | 25 mA/LSB (0–6.375 A) |
| 5 | `cur_r` | u8 | 25 mA/LSB |
| 6 | `faults` | u8 bits | b0 DRIVER_L, b1 DRIVER_R (nFAULT), b2 STALL_L, b3 STALL_R, b4 CMD_TIMEOUT, b5 ESTOP_LATCHED, b6 CLIFF_BLOCK, b7 NOT_ARMED |
| 7 | `seq` | u8 | |

### `IMU_GYRO` · `0x210` / `IMU_ACCEL` · `0x211` · 100 Hz each · len 8 · Sensor → Pi

| Byte | `IMU_GYRO` | `IMU_ACCEL` |
|---|---|---|
| 0–1 | `gx` i16 | `ax` i16 |
| 2–3 | `gy` i16 | `ay` i16 |
| 4–5 | `gz` i16 | `az` i16 |
| 6 | `sample_seq` u8 (same value in the pair) | `sample_seq` u8 |
| 7 | `flags` u8 (b0 saturated, b1 FIFO overrun) | `temp_c` i8 (1 °C) |

- **Ranges (owner, 2026-12-05, defaults for now):** gyro ±500 °/s (≈ 0.0153 °/s/LSB); accel ±4 g (1/8192 g/LSB). The robot turns at most ~3 rad/s ≈ 172 °/s.
- Axes are in the IMU chip frame; the URDF `imu_link` transform rotates them in ROS.
- The pair is split across two IDs only because 6 axes + metadata exceed 8 bytes.

### `BUMP_CLIFF` · `0x220` · 50 Hz **+ immediately on change** · len 6 · Sensor → Pi, Drive

| Byte | Signal | Type | Unit |
|---|---|---|---|
| 0 | `bits` | u8 | b0 BUMPER_L, b1 BUMPER_R, b2 WHEEL_DROP_L, b3 WHEEL_DROP_R, b4 CLIFF_L, b5 CLIFF_R, b6 TOF_L_ERR, b7 TOF_R_ERR |
| 1–2 | `cliff_l_mm` | u16 | floor distance |
| 3–4 | `cliff_r_mm` | u16 | floor distance |
| 5 | `seq` | u8 | |

A ToF error counts as a cliff (fail safe) unless `SYSTEM_STATE.flags.DOCKING` is set.

### `BATTERY` · `0x300` · 1 Hz · len 8 · Power → Pi

| Byte | Signal | Type | Scale / unit |
|---|---|---|---|
| 0–1 | `voltage_mv` | u16 | 1 mV |
| 2–3 | `current_ma` | i16 | 1 mA, **+ = charging**, − = discharging (±32 A) |
| 4 | `soc` | u8 | 0.5 %/LSB (0–100 %) |
| 5 | `pack_temp_c` | i8 | 1 °C |
| 6 | `flags` | u8 bits | b0 SOC_VALID (after the first full charge), b1 TEMP_VALID, b2 LOW (≤ 25 %, return-to-dock reserve B4) |
| 7 | `seq` | u8 | |

### `VACUUM_STATUS` · `0x310` · 10 Hz **+ immediately on state change** · len 8 · Vacuum → Pi

| Byte | Signal | Type | Scale / unit |
|---|---|---|---|
| 0 | `state` | u8 enum | 0 OFF, 1 STARTING (soft-start ramp), 2 RUNNING (at the commanded speed), 3 STOPPING, 4 JAM, 5 FAULT. **The running state** the Pi checks against its command |
| 1 | `current` | u8 | 25 mA/LSB (0–6.375 A; the WS7040 draws ≤ 4.8 A) |
| 2–3 | `rpm` | u16 | 1 rpm (0 if the driver has no tach output) |
| 4 | `fan_pct` | u8 | % actually applied right now (follows the ramp) |
| 5 | `cmd_seq_ack` | u8 | `seq` of the last `VACUUM_CMD` the node applied, so the Pi knows its on/off command arrived |
| 6 | `faults` | u8 bits | b0 OVERCURRENT, b1 JAM, b2 NO_TACH, b3 CMD_TIMEOUT, b4 ESTOP_LATCHED, b5 NOT_ARMED (an ON command was refused) |
| 7 | `seq` | u8 | |

The Pi expects `cmd_seq_ack` to follow within 300 ms of a change, and `state = RUNNING` within the soft-start time (~1.5 s) after ON, or `OFF` within ~1 s after OFF. Otherwise `mission_manager` retries, then raises a fault.

### `POWER_STATUS` · `0x320` · 1 Hz + on change · len 6 · Power → Pi

| Byte | Signal | Type | Values |
|---|---|---|---|
| 0 | `charge_state` | u8 enum | 0 NOT_CHARGING, 1 PRECHARGE, 2 CC, 3 CV, 4 DONE, 5 FAULT_TEMP, 6 FAULT_OTHER |
| 1 | `rails` | u8 bits | b0 PI_EN, b1 NANO_EN, b2 MOTOR_RELAY_ON, b3 ESTOP_PRESSED, b4 DOCKED (Qi power present), b5 WIFI_UP |
| 2 | `wake_reason` | u8 enum | 0 POWER_ON, 1 SCHEDULE, 2 BUTTON, 3 WIFI, 4 CHARGE_DONE |
| 3 | `pending_shutdown_s` | u8 | Seconds until the Pi rail is cut; 0 = none |
| 4 | `faults` | u8 bits | b0 CHARGER_I2C, b1 MONITOR_I2C, b2 NTC_OPEN, b3 OVER_TEMP, b4 UNDER_VOLTAGE |
| 5 | `seq` | u8 | |

### `HEARTBEAT` · `0x700 + node_id` · 10 Hz · len 8 · every node (already in `ricebot-can`)

| Byte | Signal | Type |
|---|---|---|
| 0 | `state` | u8 enum: 0 BOOT, 1 OK, 2 DEGRADED, 3 FAULT, 4 STANDBY |
| 1–4 | `uptime_ms` | u32 |
| 5 | `tx_err` | u8 (TWAI transmit error counter) |
| 6 | `rx_err` | u8 (TWAI receive error counter) |
| 7 | `seq` | u8 |

### `BOOT_INFO` · `0x780 + node_id` · once at boot + on request · len 8 (owner, 2026-12-05)

| Byte | Signal | Type |
|---|---|---|
| 0–2 | `fw_major`, `fw_minor`, `fw_patch` | u8 each |
| 3–6 | `git_hash` | u32 (first 8 hex digits) |
| 7 | `reset_reason` | u8 enum (0 POWER_ON, 1 BROWNOUT, 2 WATCHDOG, 3 PANIC, 4 SOFTWARE) |

Lets the Pi log exactly which firmware each node runs, and catch brown-outs and watchdog resets.

## 3. Bus load (worst case)
At ~135 bits per 8-byte frame (including stuff bits and inter-frame space):

| Messages | Frames/s |
|---|---|
| `DRIVE_CMD` 50, `WHEEL_ODOM` 50, `BUMP_CLIFF` 50 | 150 |
| `IMU_GYRO` + `IMU_ACCEL` | 200 |
| `SYSTEM_STATE` 10, `VACUUM_CMD` 10, `DRIVE_STATUS` 10, `VACUUM_STATUS` 10 | 40 |
| `HEARTBEAT` 5 × 10 | 50 |
| `BATTERY`, `POWER_STATUS`, `INDICATOR_CMD`, events | ~5 |
| **Total** | **~445 frames/s ≈ 60 kbit/s ≈ 12 % of 500 kbit/s** |

Plenty of headroom, so the IMU could go to 200 Hz later.

## 4. Freshness timeouts (receiver side)

| Receiver | Message | Timeout | Action |
|---|---|---|---|
| Drive | `DRIVE_CMD` (fresh `seq`) | 200 ms | Stop motors (`CMD_TIMEOUT`) |
| Drive | `SYSTEM_STATE` | 300 ms | Treat as not armed: stop |
| Drive | `BUMP_CLIFF` | 100 ms | Treat as cliff: block forward motion |
| Vacuum | `VACUUM_CMD` | 200 ms | Fan off (`CMD_TIMEOUT`); the Pi keeps sending OFF at 10 Hz, so silence is a fault, not the normal way to switch off |
| Vacuum | `SYSTEM_STATE` | 300 ms | Fan off |
| Sensor | `INDICATOR_CMD` | none | Keep the last pattern; the Pi heartbeat loss shows its own pattern |
| Power | Pi `HEARTBEAT` | 300 ms when running; long timeout without the handshake | Starts the shutdown timer (see nodes.md) |
| Pi | any node `HEARTBEAT` | 300 ms | `/diagnostics` ERROR; `mission_manager` → FAULT |
| Pi | `WHEEL_ODOM` | 100 ms | EKF input stale → stop the mission |
| Pi | `IMU_*` | 50 ms | EKF input stale → degraded |

## 5. Design decisions (owner, 2026-12-05)
- [x] **`SYSTEM_STATE` added:** mode, armed flag, DOCKING and TOE_KICK_APPROACH flags.
- [x] **E-stop latching:** nodes stay stopped until the Pi re-arms them (`armed` 0 → 1), even after the cause clears.
- [x] **Cliff and wheel-drop are reported, not e-stops:** the sensor node reports them in `BUMP_CLIFF`; the drive node stops locally (firmware D9). `ESTOP` reasons 2–3 are reserved.
- [x] **Drive safe state: brake** (both low-side switches on), not coast.
- [x] **`INDICATOR_CMD` and `BOOT_INFO` added.**
- [x] **IMU:** ±500 °/s, ±4 g, 100 Hz, as defaults for now.
- [x] **Floor light on the vacuum node**, in `VACUUM_CMD` (`light_pct`), independent of the vacuum's on/off.
- [x] **Tuning values** (PID gains, cliff thresholds, timeouts) are **compile-time constants for v1**. The `0x600` parameter range stays reserved for later.


## 6. DBC and generated code (2026-12-05)
- **[`ricebot.dbc`](ricebot.dbc):** 23 messages. Valid in cantools strict mode; opens in SavvyCAN, Kvaser Database Editor, cantools.
- **How the DBC maps this page:**
  - **Flag bytes are single-bit signals** (`docking`, `bumper_l`, `stall_r`, …), named after the bits above. In `POWER_STATUS` the fault bits carry a `_fault` suffix (`charger_i2c_fault`, `monitor_i2c_fault`).
  - **Enums are `VAL_` tables** with the numbers above.
  - **Per-node messages are one DBC message per node:** `HEARTBEAT_PI` … `HEARTBEAT_POWER` (0x701–0x705) and `BOOT_INFO_DRIVE` … `BOOT_INFO_POWER` (0x782–0x785), all with the same layout.
  - **Scaled signals** carry their factor (currents 25 mA/LSB, `soc` 0.5 %/LSB). IMU and encoder values stay raw counts; their scale is in `ricebot-params` (A-I03, A-I04, A-E02), so a range change doesn't change the DBC.
  - **Cycle times** are in `GenMsgCycleTime`. Event messages have `GenMsgSendType = "event"`.
  - **`ESTOP`** lists every node as a transmitter (`BO_TX_BU_`).
- **[`src/lib/ricebot-can`](../src/lib/ricebot-can):**
  - **Generated code:** `src/messages.rs`, produced by `dbc-codegen` 0.4 through `generate.sh` and committed. It has one struct per message with typed getters/setters and `new(..)` (which refuses out-of-range values), plus one enum per `VAL_` table.
  - **Hand-written layer (`lib.rs`):**
    - `NodeId` and `Frame`;
    - `decode()` into one `Message` enum, with the heartbeats and boot-infos folded into `Heartbeat { node, .. }` and `BootInfo { node, .. }`;
    - `SeqCounter` and `Freshness` (the `seq` rules).
  - **Tests:**
    - `tests/golden.rs`: 46 byte-exact vectors computed by **cantools**, an independent DBC implementation (`tools/gen_golden.py`);
    - ID, layout and `seq` unit tests;
    - `dbc_sync`, which fails if the DBC changed without re-running `generate.sh`.
- **Changing the protocol:**
  1. Edit `ricebot.dbc`.
  2. Run `src/lib/ricebot-can/generate.sh` (needs cargo; use the firmware container).
  3. Run `uv run --with cantools src/lib/ricebot-can/tools/gen_golden.py`.
  4. Update this page.
  5. Run `cargo test` in `src/lib`.
