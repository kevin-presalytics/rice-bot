# Rice-Bot — High-Level Design

| | |
|---|---|
| **Status** | Draft v0.6 (ADRs 0002–0004: compute, power, chassis layout) |
| **Date** | 2026-11-30 |
| **Type** | Personal learning project |

---

## 1. Overview

Rice-Bot is a small autonomous floor robot that finds and vacuums up rice the dog leaves on the floor. It maps the home with lidar and camera, uses a camera-based object detector to decide when to turn the vacuum on and off, and uses a **CAN bus** for all communication between the main computer and the embedded subsystems.

The project is mainly for **learning**. Where there's a choice, the design picks the option that teaches a transferable skill (CAN, ROS 2, SLAM, embedded control, computer vision) over the easiest off-the-shelf shortcut.

### 1.1 Goals

| # | Goal |
|---|---|
| G1 | Detect rice (and similar small debris) on the floor with the camera, and vacuum it automatically |
| G2 | Build a 2D SLAM map of the home with lidar (with optional camera fusion) and save it |
| G3 | Navigate autonomously with the saved map: patrol known hotspots and clean detected rice |
| G4 | Use a CAN bus for all communication between the main computer and the embedded nodes |
| G5 | Stay safe: watchdogs, e-stop, and avoiding hazards (dog poop, cables, socks) |
| G6 | Stay low cost: originally $200–350 apart from the Nano; the current BOM is ~$981, or ~$906 if the Pi is owned (see [`hardware/bom.md`](../hardware/bom.md)) |
| G7 | **Rust-first:** all firmware and custom ROS 2 nodes in Rust (see [Rust Software Architecture](../software-architecture/rust.md)) |

### 1.2 Non-goals (for v1)

- General-purpose whole-house vacuuming (coverage of every square metre)
- Multi-floor maps, stairs, or outdoor use
- ~~Automatic charging dock~~: now in scope as a **home station with an off-the-shelf Qi pad** (requirements in [`hardware/battery-and-charging.md`](../hardware/battery-and-charging.md)). Build phase still to be decided.
- Cloud connectivity or a phone app

---

## 2. System Architecture

```
                    Camera (IMX219, CSI)
                          │
                 ┌────────┴────────┐  Ethernet / UDP   ┌──────────── Raspberry Pi 4B (Ubuntu 24.04, ROS 2 Jazzy) ────────────┐
                 │ Jetson Nano 2 GB│  detections ────► │  vision_bridge · floor_projector · semantic_map · mission_manager    │◄── Lidar (RPLIDAR C1)
                 │ detector only   │                   │  slam_toolbox · robot_localization · Nav2 · can_bridge               │    USB
                 │ (no ROS)        │                   └──────────────────────────────────┬───────────────────────────────────┘
                 └─────────────────┘                                                      │ USB-CAN (CANable 2.0, candleLight / gs_usb)
   ═════════════════════════ CAN 2.0B · 500 kbit/s · 120 Ω termination at each end · JST-GH 4-pin (CAN + 5 V) ═════════════════
          │                            │                             │                             │
   ┌──────┴───────┐            ┌───────┴───────┐             ┌───────┴───────┐             ┌───────┴────────┐
   │ Drive node   │            │ Vacuum node   │             │ Sensor node   │             │ Power node     │
   │ ESP32-C6     │            │ ESP32-C6      │             │ ESP32-C6      │             │ ESP32-C6       │
   │ Rust, TWAI   │            │ Rust, TWAI    │             │ Rust, TWAI    │             │ Rust, TWAI     │
   │ 2× motors    │            │ fan + PWM     │             │ IMU, bumpers, │             │ battery, charge│
   │ encoders,PID │            │ current sense │             │ cliff, drops  │             │ Pi/Nano power, │
   └──────────────┘            └───────────────┘             └───────────────┘             │ Wi-Fi wake     │
                                                                                           └────────────────┘
```

Compute split: see [ADR 0002](decisions/0002-compute-architecture.md).

### 2.1 Responsibility split

| Layer | Runs on | Responsible for | Timing |
|---|---|---|---|
| **High-level** | Raspberry Pi 4B | SLAM, localization, planning, mission logic, CAN bridge | Soft real-time, 5–30 Hz |
| **Perception** | Jetson Nano 2 GB | Camera capture and debris/hazard detection (TensorRT) | 5–10 Hz |
| **Bus** | CAN | Commands, telemetry, safety messages | 1–100 Hz per message |
| **Low-level** | ESP32 nodes | Motor PID, vacuum switching, sensor sampling, watchdogs | Hard real-time, ≥ 1 kHz loops |

**Rule:** The Pi never runs a control loop that must be on time to stay safe. It sends *setpoints*, and the nodes enforce them and protect themselves.

---

## 3. Hardware

### 3.1 Platform

- **Differential drive** (2 driven wheels plus a caster), Roomba-style. It can turn in place, drive slowly and precisely, and gives simple odometry.
- **A D-shaped base** ([ADR 0004](decisions/0004-chassis-layout.md)): a flat front with the **drive axle ~40–60 mm behind it**, and a rear arc centered on the axle so the whole body fits inside its own turning circle. Starting size ~225 mm long × ~340 mm wide; final size from CAD.
- The vacuum nozzle is narrow (~60 mm), on the centerline **just ahead of the drive axle**, ~25–40 mm behind the front face. Nothing protrudes. There's no brush roll or side brush.
- **The front section is low enough to fit under a cabinet toe-kick**, so the nozzle reaches ~25–40 mm from the kick-plate. A rear ball caster; the center of mass is just behind the axle.

### 3.2 Main components

| Subsystem | Component (initial choice) | Notes |
|---|---|---|
| Main computer | Raspberry Pi 4B (4 GB+) | Ubuntu 24.04, ROS 2 Jazzy native. CAD reserves room for a Pi 5 upgrade. |
| Inference | NVIDIA Jetson Nano **2 GB** (owned) | JetPack 4.6, detector only, no ROS. Ethernet to the Pi. |
| Lidar | **Slamtec RPLIDAR C1** | 2D DTOF, 12 m, 5 kHz / 10 Hz, IP54, USB adapter. On top, ~60 mm behind the axle. |
| Camera | IMX219 CSI or USB camera, angled down | Looks at the floor ~20–60 cm ahead of the nozzle |
| CAN interface (Pi) | CANable 2.0 (candleLight firmware) | Appears as `can0` through SocketCAN |
| CAN nodes | 4× ESP32-C6-DevKitC-1 (drive, vacuum, sensor, power) | Built-in CAN controller (TWAI) and pulse counter; RISC-V, so they work with the standard Rust toolchain and have built-in USB-JTAG |
| CAN transceivers | 4× SN65HVD230 (3.3 V) | One per node, plus a spare |
| Drive motors | 2× 12 V gearmotors with quadrature encoders (e.g. JGB37-520, 100–200 RPM) | |
| Motor driver | TB6612FNG or similar | Pick to match motor stall current |
| Vacuum | **Wonsmart WS7040-12V** brushless blower + driver board (PWM speed) | ≤ 4.8 A (≤ 58 W); its own fused rail, plus a 5 A resettable breaker on the fan branch |
| Vacuum switch | Logic-level N-MOSFET (driver power) + PWM to the driver's speed input | Soft-start via the speed ramp |
| IMU | MPU-6050 / BNO055 | On the sensor node |
| Bumpers / cliff | Microswitches; IR cliff sensors (e.g. TCRT5000) | On the sensor node |
| Battery | Ready-made **4S LiFePO4** pack with BMS (12.8 V, ~77 Wh, BMS rated above the measured peak, expected ~10–15 A) | Charged wirelessly by a Qi pad at the home station ([ADR 0003](decisions/0003-power-system.md)) |
| Power conversion | 5 V / 5 A buck (Pi), 5 V / 5 A buck (Nano), 5 V / 3 A buck (logic) | Each computer on its own converter |
| Safety | Main switch, fuses, physical e-stop button | The e-stop cuts motor and vacuum power directly |

### 3.3 Power architecture

```
 Battery (4S LiFePO4, BMS) ──┬── Main switch ──┬── Fuse ── E-stop relay ──┬── Motor driver ── Drive motors
                   │                 │                          └── 5 A breaker ── Vacuum MOSFET ── Vacuum motor
                   │                 ├── Fuse ── 5 V 5 A buck ── load switch* ── Raspberry Pi 4B (+ lidar via USB)
                   │                 ├── Fuse ── 5 V 5 A buck ── load switch* ── Jetson Nano 2 GB (USB-C)
                   │                 └── Fuse ── 5 V 3 A buck ── ESP32 nodes, sensors (via JST-GH bus cable)
                   ├── INA226 shunt → Power node (battery voltage, current, energy)
                   └── Fuse ── CC/CV charger ◄── Qi receiver coil ◄┄┄ Qi pad on the home station
   * switched by the power node: deep standby on the dock, remote wake over Wi-Fi
```
Full part choices and trade studies: [`hardware/component-selection.md`](../hardware/component-selection.md).

**Key point:** Motor and vacuum inrush must never brown out the Pi or the Nano. Use separate converters and soft-start the vacuum.

---

## 4. CAN Network Design

### 4.1 Physical layer

- CAN 2.0B, 11-bit identifiers, **500 kbit/s**
- Twisted pair for CAN-H and CAN-L, with a common ground. 120 Ω termination at the two physical ends of the bus.
- Message definitions are kept in a **DBC file** (`can-network/ricebot.dbc`), which is the single source of truth. `dbc-codegen` turns it into the shared `no_std` Rust crate `ricebot-can`, which both the ESP32 firmware and the Pi nodes use. `cantools` and SavvyCAN can still read it for debugging.

### 4.2 Message map (initial)

Lower ID means higher priority.

| ID | Name | Sender → Receiver | Rate | Payload (draft) |
|---|---|---|---|---|
| `0x010` | `ESTOP` | Any → All | Event | reason code |
| `0x100` | `DRIVE_CMD` | Pi → Drive | 20–50 Hz | `left_mm_s` int16, `right_mm_s` int16, `seq` uint8 |
| `0x110` | `VACUUM_CMD` | Pi → Vacuum | 10 Hz | `enable` bool, `pwm_pct` uint8, `seq` uint8 |
| `0x200` | `WHEEL_ODOM` | Drive → Pi | 50 Hz | `ticks_l` int32, `ticks_r` int32 |
| `0x201` | `DRIVE_STATUS` | Drive → Pi | 10 Hz | measured speeds, motor currents, fault flags |
| `0x210` | `IMU_GYRO` | Sensor → Pi | 100 Hz | gyro xyz int16 |
| `0x211` | `IMU_ACCEL` | Sensor → Pi | 100 Hz | accel xyz int16 |
| `0x220` | `BUMP_CLIFF` | Sensor → Pi | 50 Hz + on change | bitfield |
| `0x120` | `POWER_CMD` | Pi → Power | Event | standby request, rail enables (Nano), wake schedule |
| `0x300` | `BATTERY` | Power → Pi | 1 Hz | voltage mV, current mA, state of charge %, pack temp |
| `0x320` | `POWER_STATUS` | Power → Pi | 1 Hz + on change | docked, charging state, rail states, wake reason |
| `0x310` | `VACUUM_STATUS` | Vacuum → Pi | 10 Hz | state, current mA, fault flags |
| `0x700 + node_id` | `HEARTBEAT` | Each node → All | 10 Hz | state, uptime, error counters |

Estimated bus load is about 15–20% at 500 kbit/s, leaving plenty of room to grow.

The full catalogue, including `SYSTEM_STATE`, `INDICATOR_CMD` and `BOOT_INFO` (added 2026-12-05), byte layouts and timeouts, is in [`can-network/can-protocol.md`](../can-network/can-protocol.md) (worst-case load ~12%).

### 4.3 Safety behaviour on the bus

- **Command watchdog:** The drive and vacuum nodes go to a safe state (motors off, vacuum off) if no valid `*_CMD` arrives for **200 ms**.
- **Local reflexes:** The sensor node **reports** bumpers, cliffs and wheel-drops in `BUMP_CLIFF` (they are not e-stops). The drive node stops on its own when it sees a cliff or wheel-drop bit, without waiting for the Pi, and brakes (owner, 2026-12-05).
- **E-stop latch:** after any `ESTOP`, every node stays stopped until the Pi re-arms it through `SYSTEM_STATE` (owner, 2026-12-05).
- **Heartbeats:** The Pi tracks the state of every node. A missing heartbeat raises a fault and stops the mission.
- **Bus-off recovery:** Nodes keep CAN error counters and report them in their heartbeat.

---

## 5. Software Architecture (Pi + Nano)

### 5.1 Platform

- **Pi 4B:** Ubuntu 24.04 with **ROS 2 Jazzy installed natively**, the same distro as the Ubuntu 24.04 dev machine and the Gazebo Harmonic simulation.
- **Nano 2 GB:** JetPack 4.6 (Ubuntu 18.04) running only the detector (`jetson-inference`, native, no ROS). It sends detections over UDP to a Rust `vision_bridge` node on the Pi ([ADR 0002](decisions/0002-compute-architecture.md)). See [ADR 0001](decisions/0001-robotics-framework.md) for why ROS 2 was chosen over Copper.
- Headless; RViz/Foxglove runs on a laptop over Wi-Fi
- **Languages:** Rust for custom nodes (using the `r2r` ROS 2 client library) and all firmware (`esp-hal` + `embassy`). Off-the-shelf C++ packages are used as they are. The detector starts in Python. Full details are in [`software-architecture/rust.md`](../software-architecture/rust.md).

### 5.2 ROS 2 nodes

Full catalogue, topic contract and process layout: [`software-architecture/ros2-architecture.md`](../software-architecture/ros2-architecture.md). Hardware numbers the software assumes before parts arrive: [`hardware-assumptions.md`](hardware-assumptions.md). CAN side: [`can-network/nodes.md`](../can-network/nodes.md) and [`can-network/can-protocol.md`](../can-network/can-protocol.md).

| Node | Language | Package / source | Inputs | Outputs |
|---|---|---|---|---|
| `can_bridge` | Rust | custom (`r2r` + `socketcan` + `ricebot-can`) | `can0`, `/cmd_vel`, `/vacuum/cmd` | `/odom` (wheel odometry computed here), `/imu`, `/bumpers`, `/battery`, `/vacuum/status`, `/diagnostics` |
| `ekf` | C++ | `robot_localization` | `/odom`, `/imu` | `/odometry/filtered`, `odom→base_link` TF |
| `lidar_driver` | C++ | `sllidar_ros2` | USB | `/scan` |
| `camera` | C++ | `gscam` / `v4l2_camera` | CSI/USB | `/camera/image_raw` |
| `slam` | C++ | `slam_toolbox` | `/scan`, TF | `/map`, `map→odom` TF |
| `nav` | C++ | `Nav2` (+ Keepout Filter) | map, TF, `/scan`, keep-out mask | `/cmd_vel` |
| `rice_detector` | Python (v1) | custom (jetson-inference / OpenCV), **runs on the Nano without ROS** | camera image | UDP detection packets (image coords + class) |
| `vision_bridge` | Rust | custom (`r2r` + `tokio` UDP) | UDP packets from the Nano | `/detections` |
| `floor_projector` | Rust | custom (`r2r` + `nalgebra`) | `/detections`, camera homography, TF | `/debris` (map-frame points) |
| `semantic_map` | Rust | custom | `/debris`, robot pose | hotspot list, keep-out mask, saved hotspot file |
| `mission_manager` | Rust | custom (state machine; Nav2 action client) | everything above | Nav2 goals, `/vacuum/cmd`, mode state |

### 5.3 Data flow, from detection to vacuuming

```
camera → rice_detector (Nano) → vision_bridge → floor_projector → semantic_map ─┐
                                                         ▼
           Nav2 ◄── goal ── mission_manager ── vacuum on/off ──► can_bridge ──► Vacuum node
```

---

## 6. Perception — Debris Detection

### 6.1 Approach

1. **Phase A: classical baseline.** Use OpenCV to threshold and find small bright blobs in a floor region of interest. This is quick to build and gives a benchmark.
2. **Phase B: learned detector.** Train SSD-MobileNet with `jetson-inference` `detectNet` on photos of the actual floor, then run it with TensorRT on the Nano.

### 6.2 Classes

| Class | Action |
|---|---|
| `rice` (patch or cluster) | **Vacuum** |
| `kibble` / `crumbs` | Vacuum (stretch goal) |
| `dog_poop` | **Avoid**, mark as a keep-out zone, and alert |
| `cable`, `sock`, `toy` | **Avoid** (would jam the intake) |

The label is *patches* of rice rather than single grains (each ~6 mm). This makes training and detection much more reliable.

### 6.3 Floor projection

- The camera is rigidly mounted at a fixed height and tilt.
- A one-time **homography calibration** (a checkerboard laid on the floor) maps image pixels to floor (x, y) positions in `base_link`.
- TF then converts each detection into the `map` frame for the semantic map.

### 6.4 Performance targets

| Metric | Target |
|---|---|
| Detection rate | ≥ 5 Hz |
| Rice-patch recall | ≥ 90% within the camera's region of interest |
| False vacuum triggers | < 1 per 10 minutes |
| Hazard (poop/cable) recall | As close to 100% as possible. Missing one costs far more than a false alarm. |

---

## 7. Mapping & Localization

- **Primary SLAM:** `slam_toolbox` (2D lidar) with EKF-fused wheel odometry and IMU.
- **Optional camera fusion:** evaluate **RTAB-Map** (lidar plus camera) for visual loop closure if lidar-only maps drift. An RGB-D camera (e.g. OAK-D Lite) would be a later upgrade.
- **Semantic layer:** Detected debris and hazards are stored as points or areas in the map frame, with timestamps and counts. This builds a **hotspot map** over time, such as the area around the dog's bowl.
- **Persistence:** No separate mapping session. The robot maps while it cleans: each run loads the saved slam_toolbox pose graph (`maps/home.posegraph` + `.data`), keeps mapping on top of it, and saves it again on the dock before the Pi shuts down. The occupancy grid `maps/home.{pgm,yaml}` (for Nav2) and the hotspots `maps/hotspots.yaml` are saved alongside it. Details, including safe-save rules: [`planning-stack/slam.md`](../planning-stack/slam.md).

---

## 8. Operating Modes

```
           ┌──────────┐  map saved    ┌──────────┐
  boot ──► │   IDLE   │ ◄──────────── │ MAPPING  │
           └────┬─────┘ ────────────► └──────────┘
                │  start clean          (teleop or explore_lite)
                ▼
           ┌──────────┐  rice seen    ┌────────────┐
           │  PATROL  │ ────────────► │ SPOT_CLEAN │
           │ hotspots │ ◄──────────── │ approach + │
           └────┬─────┘  done/lost    │ vacuum     │
                │                     └────────────┘
                │ battery low / done
                ▼
           ┌──────────┐
           │  RETURN  │ ──► DOCKED (charging, deep standby) ──wake──► IDLE
           └──────────┘
   Any state ── bumper/cliff/e-stop/node fault ──► FAULT (motors + vacuum off)
```

| Mode | Description |
|---|---|
| **IDLE** | Motors off, sensors live, waiting for a command |
| **DOCKED** | On the home station, charging. The map is saved first (unless the run ended in FAULT), then the Pi shuts down and the power node holds deep standby until a schedule, button or Wi-Fi wake. |
| **MAPPING** | Optional: build or extend the map in one go by gamepad or `explore_lite`. Not a required first step, because every run also maps ([`slam.md`](../planning-stack/slam.md)) |
| **PATROL** | Continue mapping from the saved map (empty on the first run) and visit hotspots in priority order, with optional coverage passes |
| **SPOT_CLEAN** | Approach detected debris, vacuum over it, check that it's gone, and update the semantic map |
| **RETURN** | Navigate to the home station and dock (Nav2 docking server) |
| **FAULT** | Safe stop; needs an operator reset |

### 8.1 Vacuum on/off policy

The vacuum is **off by default** and on only while there's debris to pick up (owner, 2026-12-05). `mission_manager` sends the on/off state in every `VACUUM_CMD` (10 Hz) and checks the vacuum node's reported running state (`VACUUM_STATUS`).

| Mode / situation | Vacuum |
|---|---|
| IDLE, MAPPING, DOCKED, FAULT | Off |
| PATROL, travelling between hotspots | Off |
| PATROL, optional coverage pass over a hotspot | On for the pass |
| SPOT_CLEAN | On near the patch, per the steps below |
| RETURN (going home), battery LOW | Off |
| No detections in the region of interest for ~1 s | Off |
| `VACUUM_STATUS` JAM or FAULT | Off; alert, mark the spot, carry on without vacuum or go to FAULT |
| Commanded state not confirmed (`cmd_seq_ack` / `state`) | Retry, then FAULT |

**SPOT_CLEAN steps:**


1. A rice patch is detected and projected to map coordinates.
2. Plan an approach so the patch passes under the **nozzle centerline**.
3. Turn the **vacuum on** when the patch is within about 10 cm of the nozzle (based on odometry, because the patch leaves the camera view).
4. Drive over it slowly (~0.1 m/s).
5. Turn the **vacuum off** about 1 s after passing the patch if no new detections are in the region of interest, with hysteresis to stop it toggling rapidly.
6. Optionally back up or turn and check the spot with the camera, then mark it cleaned.

---

## 9. Safety

| Hazard | Mitigation |
|---|---|
| Pi crash or hang | Node command watchdogs (200 ms) |
| CAN wiring fault | Heartbeat monitoring; nodes default to a safe state |
| Drops (no stairs in the home; small steps only) | Cliff sensors kept as cheap insurance, a local reflex on the drive node, `ESTOP` on the bus, and wheel-drop switches ([ADR 0004](decisions/0004-chassis-layout.md)) |
| Collisions | Lidar costmap, bumpers, low speed limits (≤ 0.3 m/s) |
| Driving through dog poop | Hazard class in the detector; keep-out zone in the costmap |
| Sucking up cables or socks | Hazard classes; vacuum current monitoring for jams |
| Battery fire | LiFePO4 chemistry, a BMS, fuses, a pack temperature cutoff, a dedicated CC/CV charger, and a Qi pad with foreign-object detection, so unattended docked charging is designed for (S1–S7 in [`battery-and-charging.md`](../hardware/battery-and-charging.md)) |
| Runaway robot | Physical e-stop that cuts motor and vacuum power |

---

## 10. Repository Layout

```
rice-bot/
├── README.md
├── docs/                    # system-wide design docs (this file)
│   └── decisions/           # architecture decision records (ADRs)
├── hardware/                # component selection, BOM, power budget, electrical/wiring
├── cad/                     # chassis, vacuum nozzle/bin, sensor mounts, STL/STEP exports
├── software-architecture/   # ROS 2 architecture, Docker env, perception, firmware design
├── planning-stack/          # SLAM, localization, Nav2, semantic map, mission manager
├── can-network/             # physical layer, protocol spec, ricebot.dbc, tools, captures
│
│   ── code ──
├── compose.yaml             # simulation/dev containers: sim, pi, jetson, 4× node
├── scripts/                 # host helpers (vcan-up, smoke-test)
├── src/                     # all source code (see src/README.md)
│   ├── lib/                 # shared crates: ricebot-can (no_std), later ricebot-control
│   └── modules/             # one per computer, each with its own Dockerfile
│       ├── ros/             # Raspberry Pi: Rust ROS nodes (r2r), tools, ros2_ws (msgs, bringup)
│       ├── models/          # Jetson Nano: camera + detector (Python 3.6, no ROS)
│       └── firmware/        # ESP32-C6 nodes: node-common + drive/sensor/vacuum/power
├── models/                  # trained detector weights + training notes
└── maps/                    # saved occupancy maps + hotspots
```

The full Rust workspace design is in [`software-architecture/rust.md`](../software-architecture/rust.md) §5.

---

## 11. Development Roadmap

| Phase | Milestone | Done when |
|---|---|---|
| **0** | Bench CAN + Rust toolchain | `ricebot-can` generated from the DBC; 2 ESP32s (Rust firmware) and the Pi (Rust `can-bridge` via r2r) exchange messages; `can-bridge` tested on `vcan0` |
| **1** | Drive base | Gamepad teleop over CAN; wheel PID; watchdog stops the motors when the cable is pulled |
| **2** | Sensing | `/scan`, `/odom` and `/imu` correct in RViz; EKF running |
| **3** | Mapping | Full home map saved with slam_toolbox (MAPPING mode) |
| **4** | Vacuum | Vacuum node switched over CAN; picks up rice on a manual pass |
| **5** | Detection v1 | Classical CV detects rice; homography calibrated; `/debris` in the map frame |
| **6** | Spot clean | Robot sees rice, drives to it, and vacuums it autonomously |
| **7** | Detection v2 | Trained detector, including hazard classes |
| **8** | Patrol | Nav2 on the saved map; hotspot patrol; semantic map saved across runs |
| **9** | Stretch | Docking/charging, RTAB-Map with camera, migration to the Orin, coverage planning |

---

## 12. Risks & Open Questions

| # | Item | Notes / mitigation |
|---|---|---|
| R1 | The Pi 4B runs short of CPU with SLAM + Nav2 | Async slam_toolbox; build the map on the dev machine over Wi-Fi; localization-only during patrol; detection is on the Nano. Pi 5 is a drop-in upgrade. |
| R2 | Rice is hard to see on some floor colors or textures | Low angled camera, region-of-interest lighting (a small LED bar), and a trained model |
| R3 | The vacuum doesn't pick up well | Prototype the nozzle early (Phase 4) and consider a side brush |
| R4 | The Nano 2 GB runs out of RAM for the detector (JetPack 4.6, Python 3.6) | Detector only, headless, swap; small SSD-MobileNet at 5 Hz. Retired: ROS 2 in Docker on JetPack 4.6 (the Nano no longer runs ROS; [ADR 0002](decisions/0002-compute-architecture.md)). |
| R5 | Rust/ROS 2 integration (r2r message generation, slow arm64 builds) | Prototype in Phase 0; build on the dev machine (arm64 container) or the Pi; rclrs as a fallback (see `software-architecture/rust.md` §11) |
| Q1 | Build the base or hack an old Roomba? | Decide before Phase 1 |
| Q2 | CAN 2.0B or CAN FD? | 2.0B, since the ESP32 TWAI controllers don't support FD |
| Q3 | Mission logic as a state machine or a behavior tree? | Start with a simple state machine, and consider BehaviorTree.CPP with Nav2 later |
| Q4 | Where does the robot "live" (home position)? | Pick a spot near the dog area |

---

## 13. Next Documents

Each subfolder's `README.md` lists its planned documents. Suggested order:

1. ✅ `software-architecture/rust.md`: language strategy and Rust workspace design
2. `can-network/can-protocol.md` + `can-network/ricebot.dbc`
3. `hardware/component-selection.md` + `hardware/bom.md`
4. `hardware/electrical.md` + `hardware/power-budget.md`
5. `software-architecture/firmware-design.md` (Rust/embassy node details)
6. `cad/` chassis layout
7. `software-architecture/ros2-architecture.md`
8. `planning-stack/mission-manager.md`
