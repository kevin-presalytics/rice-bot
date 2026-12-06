# Rust Software Architecture

| | |
|---|---|
| **Status** | Draft v0.1 |
| **Date** | 2026-11-30 |
| **Parent** | [High-Level Design](../docs/high-level-design.md) §5 |

---

## 1. Summary

Rice-Bot is a **Rust-first** project. Rust is used for:

- **all ESP32 firmware** (`no_std`, `esp-hal` + `embassy`)
- **a shared CAN message crate** that compiles into both the firmware and the Jetson code, so both sides always agree on the protocol
- **every custom ROS 2 node** on the Jetson (using `r2r`)

Mature C++ ROS packages (Nav2, slam_toolbox, robot_localization, drivers) are used as they are rather than rewritten. The rice detector starts in Python because Rust's GPU and TensorRT support on the Jetson is weak (see §7).

ROS 2 nodes talk to each other over the network (DDS), so mixing Rust, C++ and Python nodes is a normal, supported setup.

---

## 2. Language Allocation

| Component | Language | Library / crate | Reason |
|---|---|---|---|
| Drive, vacuum, sensor and power node firmware | **Rust** (`no_std`) | `esp-hal`, `embassy`; the power node also uses `esp-radio` (Wi-Fi) + `embassy-net` | Safe concurrency on the microcontroller, async tasks, and code shared with the Pi |
| CAN message definitions + codec | **Rust** (`no_std`) | generated from `ricebot.dbc` | One source of truth used by every node |
| Control logic (PID, watchdog, ramps) | **Rust** (`no_std`) | pure crate, no hardware dependencies | Unit-testable on a laptop |
| `can_bridge` | **Rust** | `r2r`, `socketcan`, `tokio` | Async CAN + ROS in one program |
| `diff_drive_odom` | **Rust** | `r2r` | Simple math; merged into `can_bridge` (§5.1) |
| `floor_projector` | **Rust** | `r2r`, `nalgebra` | Homography + TF math |
| `semantic_map` | **Rust** | `r2r`, `serde` | Hotspot store, keep-out mask |
| `mission_manager` | **Rust** | `r2r` (incl. Nav2 action client) | State machines map well onto Rust enums |
| Dev tools (bus monitor, log decoder, bus-load calculator) | **Rust** | `clap`, `socketcan` | Reuses `ricebot-can` |
| `rice_detector` | **Python** (v1) | `jetson-inference`, OpenCV | GPU/TensorRT path that works on the Nano |
| SLAM, localization, navigation, drivers | **C++** (off the shelf) | slam_toolbox, robot_localization, Nav2, sllidar_ros2 | Mature; no reason to rewrite |
| Launch files, parameters | **Python / YAML** | ROS 2 launch | Standard ROS practice |

---

## 3. ROS 2 Client Library Choice

### Decision: **`r2r`**

| Option | Pros | Cons |
|---|---|---|
| **r2r** ✅ | Builds with plain `cargo`; async/tokio-native; supports publishers, subscribers, services, parameters and action clients; widely used | Generates message bindings from the active ROS environment at build time (needs ROS sourced, plus `libclang`); not part of the official ROS project |
| rclrs (ros2_rust) | Closest to "official"; feels like rclcpp; colcon integration | Builds with colcon and needs extra setup; API still evolving |
| ros2-client + RustDDS | Pure Rust, no ROS install needed | Fewer features; QoS and tooling gaps; less tested with Nav2 |

**Why r2r:** `can_bridge` is a naturally async program (CAN frames arriving, ROS messages arriving, timers firing). With `tokio` + `socketcan` + `r2r` streams, all of it can live in one `select!` loop. Cargo-native builds also keep the Rust workspace independent of colcon.

**Fallback:** if r2r blocks progress (for example message generation problems inside the Jetson container), switch to **rclrs**. Keeping ROS-specific code in a thin layer (§5.3) keeps this switch cheap.

### Notes
- Set `IDL_PACKAGE_FILTER` so r2r only generates bindings for the message packages we use (`std_msgs`, `geometry_msgs`, `sensor_msgs`, `nav_msgs`, `nav2_msgs`, `diagnostic_msgs`, `action_msgs`, `ricebot_msgs`). This cuts build time a lot.
- Custom messages live in `ros2_ws/src/ricebot_msgs` and must be built with colcon and sourced **before** building the Rust workspace.

---

## 4. Embedded Stack (ESP32 nodes)

### 4.1 MCU choice: **ESP32-C6 on all four nodes** ([ADR 0005](../docs/decisions/0005-node-microcontrollers.md))

| Chip | CPU | CAN (TWAI) | Rust toolchain |
|---|---|---|---|
| ESP32-C3 ❌ (no pulse counter for encoders) | RISC-V, single core | 1× | Stock `rustup` target (`riscv32imc-unknown-none-elf`) |
| **ESP32-C6** ✅ | RISC-V | 2× | Stock `rustup` target (`riscv32imac-unknown-none-elf`) |
| ESP32 (classic) | Xtensa, dual core | 1× | Needs Espressif's forked toolchain (`espup`) |

The RISC-V parts work with standard Rust and have a **built-in USB-JTAG**, so flashing and debugging need no extra hardware. This **changes the HLD's original "ESP32 dev board" choice to ESP32-C3/C6.** All TWAI controllers support classic CAN 2.0B only, not CAN FD.

### 4.2 Firmware crates

| Crate | Purpose |
|---|---|
| `esp-hal` | Espressif's official `no_std` hardware abstraction layer, including the TWAI driver, PWM (LEDC/MCPWM), the pulse counter for encoders, ADC and I²C |
| `embassy-executor`, `embassy-time`, `embassy-sync` | Async tasks, timers and channels on the MCU |
| `esp-backtrace`, `esp-println` | Panic handling and logging during development |
| `heapless` | Fixed-size collections with no memory allocator |
| `ricebot-can` | Shared message codec (§5.2) |
| `ricebot-control` | Shared PID, watchdog and ramp logic (§5.2) |

### 4.3 Node task structure (shared pattern)

Every node runs the same set of embassy tasks:

```
┌──────────────────────────── node firmware ─────────────────────────────┐
│  can_rx_task ──► decode (ricebot-can) ──► Channel<Command> ──┐         │
│                                                              ▼         │
│  control_task (fixed rate, e.g. 1 kHz) ◄── watchdog.feed() ── Command   │
│      │  PID / ramp / safety checks (ricebot-control)                   │
│      ▼                                                                 │
│  hardware (PWM, GPIO, encoders, ADC)                                   │
│                                                                        │
│  telemetry_task (e.g. 50 Hz) ──► encode ──► can_tx                     │
│  heartbeat_task (10 Hz)       ──► encode ──► can_tx                     │
│  estop_task (highest priority) ── listens for ESTOP / local triggers   │
└────────────────────────────────────────────────────────────────────────┘
```

- **Watchdog rule:** if `control_task` hasn't received a valid command within 200 ms, it forces outputs to their safe state. The check is in `ricebot-control` and covered by unit tests.
- **The hardware watchdog** (the chip's built-in watchdog timer) is also enabled, to catch a firmware hang.
- **Panic = safe state:** the panic handler drives motor and vacuum outputs low before resetting.

---

## 5. Workspace Layout

```
rice-bot/
├── compose.yaml                       # dev/sim containers (src/README.md)
├── can-network/ricebot.dbc            # source of truth for CAN messages
└── src/
    ├── lib/                           # Cargo workspace of SHARED crates
    │   ├── ricebot-can/               # no_std · codec (hand-written now, DBC-generated later)
    │   └── ricebot-control/           # (later) no_std · PID, watchdog, ramps
    └── modules/                       # one per computer; each has its own Dockerfile
        ├── ros/                       # Cargo workspace (Pi, ROS 2 Jazzy) + rust-toolchain.toml
        │   ├── crates/
        │   │   ├── ricebot-tools/     # bin · canmon, later bus-load calc, test senders
        │   │   ├── ricebot-ros/       # (later) thin r2r helpers
        │   │   ├── can-bridge/        # (later) bin · CAN ⇄ ROS, wheel odometry
        │   │   ├── vision-bridge/     # (later) bin · UDP detections → /detections
        │   │   ├── floor-projector/   # (later)
        │   │   ├── semantic-map/      # (later)
        │   │   └── mission-manager/   # (later)
        │   └── ros2_ws/src/           # (later) ricebot_msgs, ricebot_bringup (launch, params, URDF)
        ├── models/                    # Jetson Nano: Python 3.6 detector, no ROS
        └── firmware/                  # Cargo workspace (ESP32-C6) + rust-toolchain.toml
            ├── node-common/           # no_std node logic; `sim` feature = Linux SocketCAN runtime
            ├── drive-node/
            ├── vacuum-node/
            ├── sensor-node/
            └── power-node/            # battery, charger, Pi/Nano power, Wi-Fi wake (MQTT)
```

**Why separate workspaces?** Firmware builds for a different CPU target, with different build profiles and linker settings, and each module has its own Docker image. Shared `no_std` crates live in `src/lib` and are pulled into each module workspace as path dependencies (`ricebot-can = { path = "../../lib/ricebot-can" }`). In Docker builds, `src/lib` is passed as the named build context `lib`, so each image sees only its module plus the shared crates (src/README.md).

### 5.1 Merging `diff_drive_odom` into `can_bridge`

Wheel ticks arrive at `can_bridge` at 50 Hz. Computing odometry right there avoids an extra hop and keeps the timestamps accurate, so `can_bridge` publishes `/odom` directly. If ros2_control is ever adopted, this logic moves into a hardware interface instead.

### 5.2 Shared `no_std` crates

**`ricebot-can`**
- Generated from `can-network/ricebot.dbc` by **`dbc-codegen` 0.4**, **committed** after running `src/lib/ricebot-can/generate.sh`. A `build.rs` can't be used because the module Docker builds only see `src/lib`, not `can-network/`. It produces a struct per message with typed, scaled signals plus encode/decode. Runtime dependencies: `bitvec` and `embedded-can` (both `no_std`). The `dbc_sync` test catches a DBC edited without regenerating. Done 2026-12-05.
- A small hand-written layer adds node IDs, a `Message` enum for dispatch, and sequence-counter helpers.
- No memory allocation and no `std`, so it compiles for both the ESP32 and the Jetson.
- **Tests:** a round-trip test for every message (encode → decode), plus "golden" byte-level checks for each message, run on the host in CI. The golden bytes come from **cantools** (`tools/gen_golden.py`), so the generated codec is checked against an independent implementation.

**`ricebot-control`**
- `Pid`, `RateLimiter`, `CommandWatchdog`, `SafeState` traits
- Pure logic over `f32` and timestamps, with no hardware types, so all of it is unit-tested on a laptop

### 5.3 Layering inside each Jetson node

```
┌─────────────────────────────┐
│ main.rs  (r2r wiring, I/O)  │  ← thin; the only ROS-specific code
├─────────────────────────────┤
│ core logic (pure Rust)      │  ← state machines, math, decisions; unit-tested
└─────────────────────────────┘
```

Example: `mission-manager`'s state machine is a pure function, `fn step(state, event) -> (state, Vec<Action>)`. The r2r layer turns ROS topics and Nav2 action results into `event`s, and turns `Action`s into goals and vacuum commands. This allows exhaustive tests without ROS, and keeps a later switch from r2r to rclrs to a single layer.

---

## 6. Key Jetson Nodes (Rust)

### 6.1 `can-bridge`

```
tokio::select! loop
 ├─ CAN rx (socketcan async) → ricebot_can::decode → publish ROS topics
 │                                         └─ WHEEL_ODOM → odometry → /odom + TF
 ├─ /cmd_vel stream    → (v, ω) → left/right mm/s → DRIVE_CMD    (tx at 50 Hz, re-sends last value)
 ├─ /vacuum/cmd stream → VACUUM_CMD                              (tx at 10 Hz)
 ├─ heartbeat monitor  → /diagnostics; missing node → fault event
 └─ /cmd_vel timeout   → send zero DRIVE_CMD (in addition to the node watchdog)
```

- Commands are **re-sent at a fixed rate**, not only when they change, so node watchdogs see a steady stream.
- Sequence counters let nodes detect dropped or stale frames.

### 6.2 `floor-projector`
- Subscribes to `/detections` (from the Python detector) and applies the calibrated homography (`nalgebra::Matrix3`) to get `base_link` x/y.
- Transforms to `map` using TF (via the `r2r` TF listener or a small TF buffer in `ricebot-ros`) and publishes `/debris`.

### 6.3 `semantic-map`
- Stores debris and hazards with class, position, count and last-seen time. Saved to `maps/hotspots.yaml` with `serde`.
- Publishes an `OccupancyGrid` **keep-out mask** for Nav2's *Keepout Filter*, so hazards like dog poop become no-go zones.
- Publishes a ranked hotspot list for the patrol mode.

### 6.4 `mission-manager`
- Implements the HLD §8 mode machine as `enum Mode { Idle, Mapping, Patrol, SpotClean, Return, Fault }`.
- Uses the Nav2 `NavigateToPose` **action client** through r2r.
- Owns the vacuum on/off timing logic (HLD §8.1).

---

## 7. Perception and Rust

| Option | Verdict |
|---|---|
| Python `jetson-inference` detector publishing `/detections` | ✅ **v1.** Works on the Nano's JetPack 4.6 / CUDA 10.2. |
| Rust classical CV (`opencv` crate) | Possible for the Phase A baseline, but the OpenCV bindings are heavy to build on the Nano. Python is simpler here. |
| Rust + `ort` (ONNX Runtime with the TensorRT/CUDA backend) | 🔬 Experiment later, most likely on the **Orin** (JetPack 6, modern CUDA) |

The contract is the `/detections` topic (a `vision_msgs/Detection2DArray` or a `ricebot_msgs` equivalent). The detector's language can change without affecting anything downstream.

---

## 8. Build, Deploy & Tooling

### 8.1 Host workspace (Pi binaries)

- **The robot computer is a Pi 4B running Ubuntu 24.04 + ROS 2 Jazzy natively** ([ADR 0002](../docs/decisions/0002-compute-architecture.md)). Build against the same Ubuntu 24.04 arm64 + Jazzy environment so the system library (glibc) and ROS library versions match.
- **Where to build:**
  1. **On the dev machine** in an Ubuntu 24.04 arm64 Jazzy container (`docker buildx`/QEMU, or a native cross toolchain) ✅ preferred
  2. On the Pi itself (4 cores; fine for incremental builds)
  3. On the Orin (arm64), if available
- **Deploy:** copy the binaries to the Pi (`rsync`). A `just deploy` recipe wraps this.
- Start with `cargo build --release`; set `opt-level = "s"` or enable LTO only if binary size or speed becomes a problem.

### 8.2 Firmware

| Task | Tool |
|---|---|
| Build | `cargo build --release` in `firmware/` |
| Flash + serial monitor | `espflash flash --monitor` (or `probe-rs run` via the built-in USB-JTAG) |
| Debug | `probe-rs` + VS Code |

### 8.3 Common tooling

| Concern | Choice |
|---|---|
| Task runner | `just` (`just build`, `just test`, `just flash drive-node`, `just deploy`) |
| Formatting / linting | `rustfmt`, `clippy -D warnings` |
| Logging (Jetson) | `tracing` + `tracing-subscriber`, also forwarded to the ROS log |
| Logging (firmware) | `esp-println` / `log` to start; consider `defmt` |
| Errors | `thiserror` in libraries, `anyhow` in binaries |
| Config | ROS parameters (YAML) for nodes; `serde` for data files |
| CI | GitHub Actions: fmt, clippy, host tests, firmware build check (no hardware) |

---

## 9. Testing Strategy

| Level | What | Where |
|---|---|---|
| Unit | `ricebot-can` round-trips, `ricebot-control` PID/watchdog, mission state machine, homography math | Host, CI |
| Bus-level | `can-bridge` against `vcan0` (virtual CAN) with a simulated node built from `ricebot-tools` | Linux host / container |
| Hardware-in-the-loop | Real ESP32 nodes + CANable on the bench; scripted scenarios (cable pull → watchdog stop) | Bench |
| System | Gazebo simulation of the diff-drive robot with Nav2 + slam_toolbox, with the Rust nodes unchanged | Laptop / Orin |

Using `vcan0` makes it possible to develop and test most of the Jetson-side Rust code **without any hardware**.

---

## 10. Decisions

| # | Decision | Status |
|---|---|---|
| D1 | Rust for all firmware and custom Jetson nodes | ✅ Accepted |
| D2 | `r2r` as the ROS 2 client library (rclrs as fallback) | ✅ Accepted |
| D3 | ESP32-C6 (RISC-V) on all four nodes, instead of the Xtensa ESP32s or STM32 ([ADR 0005](../docs/decisions/0005-node-microcontrollers.md)) | ✅ Accepted |
| D4 | `esp-hal` + `embassy` (`no_std`) instead of `esp-idf-hal` (`std`) | ✅ Proposed |
| D5 | DBC → `dbc-codegen` → shared `ricebot-can` crate | ✅ Accepted |
| D6 | Rice detector in Python for v1 | ✅ Accepted |
| D7 | `diff_drive_odom` merged into `can-bridge` | ✅ Proposed |
| D8 | ROS 2 (not Copper) as the framework; Jazzy as the distro; CMake limited to `ricebot_msgs`. See [ADR 0001](../docs/decisions/0001-robotics-framework.md) | ✅ Accepted (distro proposed) |

## 11. Risks & Open Questions

| # | Item | Mitigation |
|---|---|---|
| R1 | r2r message generation inside the JetPack 4.6 ROS container (libclang, ROS env) | Prototype early, in Phase 0. Fall back to rclrs. |
| R2 | `dbc-codegen` output doesn't fit `no_std` or our signal types | Patch it, or hand-write the codec (only about 11 messages) |
| R3 | Rust compile times on the Nano | Build on the Orin (§8.1) |
| R4 | `esp-hal` API changes between releases. **The TWAI (CAN) and PCNT drivers are behind the `unstable` feature in esp-hal 1.x**, and the project depends on both. | Pin exact versions in `Cargo.lock`; keep the CAN and encoder code in small modules; upgrade deliberately |
| Q1 | `esp-hal` + `embassy` (`no_std`) or `esp-idf-hal` (`std`, FreeRTOS)? | **Leaning `no_std` on all nodes** for learning value and predictable timing, accepting the `unstable` drivers (R4). **Fallback for the power node only:** `esp-idf-hal` + `esp-idf-svc` (mature Wi-Fi + MQTT), if bare-metal Wi-Fi/MQTT proves painful. `ricebot-can` works under either. |
| Q2 | Use `vision_msgs` or custom `ricebot_msgs` for detections? | Prefer `vision_msgs` if it's available in the container |
| Q3 | Adopt ros2_control later? | Not for v1 |
