# ADR 0006 — Simulation: One Plant Node, Unix-Socket Links to the Firmware Sims

| | |
|---|---|
| **Status** | Accepted (tick rate and Gazebo plugin details open) |
| **Date** | 2026-12-02 |
| **Affects** | `compose.yaml`; `src/lib` (new `ricebot-sim-wire`); `src/modules/firmware/node-common` (`sim` feature); `src/modules/ros` (new `ricebot_plant` package, `ricebot_description` URDF plugins, `ricebot_sim` launch + `bridge.yaml`); [src/README.md](../../src/README.md) |

## Context

In the simulation, the four ESP32-C6 nodes run their firmware logic as Linux binaries on `vcan0` ([src/README.md](../../src/README.md)). Today they only send heartbeats. The robot moves in Gazebo through the DiffDrive plugin, which bypasses CAN.

The target chain is `/cmd_vel` → `can_bridge` → CAN → **drive-node firmware** → wheels → encoders → drive node → CAN → `/odom`. On the real robot, the link between a node and its hardware (PWM pins, encoders, ADCs, IMU) is local wiring, not CAN. In the simulation, something has to play that hardware, which control theory calls the **plant**, and connect it to the firmware sims.

Requirements:
- **Nothing sim-only on `vcan0`.** The robot bus carries only real DBC messages.
- **No ROS in the firmware**, not even behind the `sim` feature. The firmware image stays ROS-free.
- **The firmware logic is unchanged.** Only the sim hardware layer (HAL) differs from the ESP32 build, and sim-only code never reaches the flashed image.
- Small, periodic values (PWM, encoder counts, ADC readings, IMU samples) at about 100 Hz to 1 kHz, where the latest value matters more than delivering every one.
- The models depend on each other: battery voltage sets motor and fan torque, and every load's current drains the battery.
- **Lockstep timing.** The firmware, the plant and Gazebo advance together on sim time, so a simulation can later run faster than real time. A **1× mode, where sim time keeps pace with wall-clock time**, must be available for interactive use (teleop, RViz, the Pi's ROS stack).

## Options

### Where the hardware models live

| Option | Notes |
|---|---|
| In the firmware sims | Mixes physics into firmware code. ArduPilot's built-in models do this, but it's the exception. ❌ |
| As Gazebo system plugins (C++) | Run in step with physics, but every model is C++, and Gazebo has no DC-motor plugin to start from. |
| **In a separate plant process on the simulator side** ✅ | The usual approach (PX4, ArduPilot's external-simulator mode): the firmware gets a thin sim HAL and the simulator owns the models. Can be written in Rust. |

### How the plant is built

| Option | Notes |
|---|---|
| A separate ROS node per subsystem | The battery ⇄ load coupling becomes a loop of ROS topics: delayed, with arbitrary ordering and not repeatable. ❌ |
| **One ROS 2 node (Rust, r2r) with a module per subsystem** ✅ | Shared electrical state, a fixed step order, repeatable. Built with colcon and started by `ros2 launch`. Takes ROS parameters, sim time and remapping for free. The `sim` container already runs ROS. |

### Firmware sim ⇄ plant link

| Option | Notes |
|---|---|
| Firmware sims use ROS | Breaks "no ROS in firmware". ❌ |
| Firmware sims use gz-transport directly (`gz` crate, Harmonic feature; PX4's `gz_bridge` pattern) | No plant process for the simple case, but the firmware image needs Gazebo's C++ libraries. Realistic motor and battery models would then need C++ Gazebo plugins. Discovery uses multicast, so it depends on the network mode. Pure-Rust alternatives (`gz-transport-rs`, `rgz_transport`) are only at v0.1. ❌ |
| Second virtual CAN bus (`vcan1`) | 8-byte frames, another host interface, no request/response, and doesn't suit per-container isolation. ❌ |
| TCP / UDP on localhost | TCP's ordered delivery isn't needed (head-of-line blocking, framing, reconnects). UDP is workable but depends on the network mode. |
| Plain files on a shared mount | Needs polling, has no change notification, and allows partial reads. ❌ |
| **Unix `SOCK_SEQPACKET` sockets on a shared bind mount** ✅ | One per node. Doesn't depend on the network mode. Keeps message boundaries. Fast. Request/response fits lockstep stepping. |

## Decision

### 1. One plant node in the `sim` container

`ricebot_plant` is a **ROS 2 node written in Rust (r2r)**, built into the colcon workspace (`colcon-ros-cargo`) and started from `sim.launch.py` behind a `plant:=true` argument. Run it together with `sim_drive:=none`, which turns off the DiffDrive stand-in.

```
ricebot_plant
├── power.rs    battery: charge, voltage under load, charging when docked → power.sock
├── drive.rs    DC motors + encoders, torque to Gazebo wheel joints     → drive.sock
├── vacuum.rs   fan spin-up/current; removes rice near the nozzle         → vacuum.sock
├── sensor.rs   Gazebo IMU / bumper / cliff in the form the ESP32 sees    → sensor.sock
└── main.rs     fixed-rate loop: read sockets → step models (fixed order,
                shared electrical state) → write sockets, Gazebo, /sim/<subsystem>/*
```

- **Gazebo keeps everything that depends on the world:** friction, mass and inertia, collisions, and the IMU, contact and lidar sensors. **The plant models only what Gazebo can't know:** electrical behaviour, motors, encoders, and sensor readings as the hardware presents them to the ESP32.
- Every value going in or out is republished on `/sim/<subsystem>/*` for rqt plotting. This replaces `candump` for the hardware link.
- Model constants (motor `kt`/`ke`/resistance, gear ratio, encoder CPR, battery curve) come from datasheets, following the project rule. The parameter file layout is still to be decided (see open items).

### 2. Plant ⇄ firmware sims: per-node Unix sockets

- One `SOCK_SEQPACKET` socket per node in a folder bind-mounted into `sim` and the firmware containers (host `./run/sim-wires/` → `/run/ricebot/sim-wires/`): `drive.sock`, `sensor.sock`, `vacuum.sock`, `power.sock`.
- The **plant listens; each node sim connects** to its own socket and retries until it's there, so start order and restarts don't matter.
- **Message schemas** go in a new shared crate, **`src/lib/ricebot-sim-wire`** (`no_std`, like the rest of `src/lib`). Each node has a request/response pair, for example drive: PWM duty L/R → encoder counts L/R and motor currents.
- **Encoding: `postcard`** (serde derive, `no_std`, no allocation). Each socket message is one postcard-encoded struct, and `SOCK_SEQPACKET` keeps message boundaries, so no extra framing is needed. This works because both ends are Rust, built from the same crate at the same time, and nothing is stored. Protobuf (numbered fields, many languages) was considered and kept for links where languages or versions differ, such as Jetson → Pi detections if that ever needs a schema format. Hand-written layouts (like `ricebot-can`) were rejected as tedious and error-prone for schemas that will change often. `serde` + `postcard` are an allowed exception to `src/lib`'s "dependency-light" rule, because this crate is only used in sim builds.
- **Version handshake:** the first message on each connection is `Hello { node, schema_version }`. The plant rejects a mismatch with a clear error, so a stale build fails at startup instead of misreading bytes.
- **Firmware side:** `node-common`'s existing **`sim` feature** adds `ricebot-sim-wire` as an *optional* dependency, plus a sim HAL that implements the same hardware traits as the ESP32 HAL using the socket. Without `--features sim` Cargo doesn't compile it, so it never reaches the flashed image.

### 3. Plant ⇄ Gazebo: through `ros_gz_bridge`

The plant uses only ROS topics. The gz topic names are set in three places that must agree:

1. **URDF plugin blocks** (`ricebot_description`) load the wheel-joint plugins (ApplyJointForce for torque, or JointController for velocity) and JointStatePublisher, replacing DiffDrive. Set `<topic>` explicitly where the plugin allows it, so names don't depend on the model or world name.
2. **`ricebot_sim/config/bridge.yaml`** maps each gz topic to a ROS topic and converts the types. It stays the single list of what crosses between Gazebo and ROS.
3. **The plant** uses default `/sim/...` ROS topic names, which can be remapped in the launch file.

Joint names come from `robot.yaml` through the xacro. All sim-only topics live under `/sim/`. To check after a change: with the sim running, the expected topics appear in `gz topic -l` and `ros2 topic list`.

### 4. Timing: lockstep, with the plant driving the clock

Gazebo starts **paused**, and the plant advances it. Each **tick** of `dt` sim time works like this:

```
1. plant → each node sim:  { sim_time t, inputs: encoder counts, ADC, IMU, … }
2. node sim runs its firmware logic for time t (PID, watchdog, heartbeat due?) and replies
                           { outputs: PWM duty, fan on/off, … }
3. plant steps its models (fixed order, shared electrical state) → wheel torques
4. plant asks Gazebo for exactly dt of physics (world-control service, multi-step)
   and waits until it's done
5. plant reads joint state / sensors at t + dt, publishes /sim/*, paces (below), repeats
```

- **Sim time is the only clock.** The node sims never read the wall clock. Time comes from the tick message through a clock abstraction in `node-common`, which the ESP32 build implements with its hardware timer. Heartbeat periods, the 200 ms drive watchdog and the PID `dt` all run on it. The existing node logic already takes time as an input (`HeartbeatTx::next(…, uptime_ms, …)`). The current `thread::sleep` loop in `node-common/src/sim.rs` becomes "wait for tick, run, reply".
- **Speed is a plant parameter, `rtf`** (real-time factor):
  - `rtf: 1.0` (default): after each tick the plant sleeps until `wall_start + (t − t_start) / rtf`, so **sim time = wall-clock time**.
  - `rtf: N`: N× faster than real time. `rtf: 0`: as fast as possible, with no pacing.
  - If a tick takes longer than its time budget, the sim runs slower than requested. The plant reports the achieved rate on `/sim/rtf` and logs a warning. It never skips ticks.
- **Gazebo publishes `/clock`.** It's already bridged, so every ROS node with `use_sim_time: true` (the Pi stack, `can_bridge`, Nav2) follows the same clock at any speed.
- **What lockstep covers:** the firmware ⇄ plant ⇄ Gazebo loop is fully deterministic. **The ROS side isn't stepped.** Nav2, SLAM and `can_bridge` run on sim time but take real CPU time, so at high `rtf` they react later in sim time than they would on the robot. CAN frames on `vcan0` also travel in wall-clock time, about microseconds each. Fast runs are good for things like battery-life or coverage runs, but check control and navigation behaviour at 1×. Stepping the ROS stack too is out of scope.

### Sensor coverage (2026-12-05)

What Gazebo Harmonic provides and what the plant adds. Gazebo supplies the physics signal; the plant turns it into what the ESP32 pin or bus would see.

| Hardware | Gazebo (built in) | Plant module adds |
|---|---|---|
| RPLIDAR C1 | `gpu_lidar` ✅ → `/scan` directly (USB on the robot, no ESP32) | — |
| IMX219 camera | `camera` ✅ (wide-angle/distortion supported) | — (Nano path later) |
| ICM-42688-P IMU | `imu` ✅ (SI values + noise) | `sensor.rs`: quantize to counts at ±500 °/s / ±4 g, saturation, 100 Hz sample_seq |
| Bumpers L/R | `contact` ✅ (one bumper collision) | `sensor.rs`: split contacts into left/right switch levels (by contact position, or two collisions) |
| VL53L4CD cliff ToF ×2 | No point-ToF sensor: use a downward 1-ray (or few-ray) `gpu_lidar` per corner | `sensor.rs`: range → mm, noise (A-C06), out-of-range/error status |
| Wheel-drop switches | None (no suspension in the URDF) | `sensor.rs`: wheel off the floor from wheel `contact` sensors (or a sprung prismatic joint later) |
| Motors + gearbox | None (no DC-motor plugin) | `drive.rs`: level-2 motor model → `ApplyJointForce`; brake/coast; current for IPROPI |
| Encoders | None (`JointStatePublisher` gives angles) | `drive.rs`: wheel angle → quadrature counts (A-E02) |
| Blower + current/tach | None | `vacuum.rs`: duty → speed/current with ramp, tach, injected jam/clog; debris pickup by removing rice entities under the nozzle while running |
| Floor light | Model lights exist; runtime toggling to check (light-config service) | `vacuum.rs`: light % → `/sim/vacuum/light` (optional gz light) |
| Battery, INA226, charger, NTC | `LinearBatteryPlugin` exists but is too simple (linear, fixed loads) → not used | `power.rs`: LFP pack with sag, every load's current, charging when on the dock contacts, temperature |
| E-stop, wake button, rails | None | `power.rs`: `/sim/power/*` services for fault injection and button presses |
| Buzzer + RGB LED | None | republished on `/sim/indicator` for viewing |

URDF additions this implies: two downward cliff rays, left/right bumper handling, wheel contact sensors, dock charging contacts, and the `ApplyJointForce` + `JointStatePublisher` plugins replacing DiffDrive.

## Open items

- **Tick rate and step path:** a 1 ms tick (1 kHz, matching a 1 ms physics step) needs each tick's round trip to fit well under 1 ms at `rtf: 1`. That includes four sockets and the Gazebo step request. Measure the step request through `ros_gz_bridge`'s service bridge. If it's too slow, either use a longer tick (2–5 ms, still at or above the firmware control rate) or have the plant call Gazebo's world-control service directly through gz-transport (the `gz` crate, Harmonic feature) for that one call.
- **Firmware clock abstraction:** a small `Clock` trait in `node-common`, or embassy-time with a test/mock time driver, once embassy is in use. Decide when the ESP32 entry point is written.
- **Motor model:** level 2 (DC motor equation → joint torque, ApplyJointForce, current feeding the battery model) from the start. Constants for the JGB37-520 12 V 56:1 come from the vendor table, using no-load and stall only (`robot.yaml` `motor:`, `hardware/datasheets/`). They're unverified until bench-checked, and encoder PPR and rotor inertia are placeholders. Level 1 (duty → joint velocity, JointController) stays available as a `motor_model: velocity` fallback.
- **Plant parameters:** ✅ (2026-12-05) electrical and sensor constants come from the shared `ricebot-params` crate ([hardware-assumptions.md](../hardware-assumptions.md)), the same values the firmware uses; geometry stays in `robot.yaml`. Values in both are checked by `ricebot-params`' doc-sync test.
- **Gazebo Harmonic details:** check the plugin names, which ones accept a `<topic>` override, and the entity-removal service (used for rice pickup) against the install in the `ricebot/ros` image.

## Consequences

- **`vcan0` stays the only CAN interface.** CAN isolation (`vxcan` + `cangw`, for the phase 1 cable-pull tests) is a separate later decision. The socket link works in either network mode.
- **The firmware image stays ROS-free and Gazebo-free.** All ROS is in `sim` and `pi`.
- **New pieces:** the `ricebot-sim-wire` crate, a sim HAL in `node-common`, the `ricebot_plant` package, URDF plugin changes, `bridge.yaml` entries, a `plant` launch argument, and a `./run/sim-wires/` bind mount in `compose.yaml` (runtime state, kept out of version control).
- **`cmd_vel_watchdog` and the DiffDrive stand-in are retired** once `can_bridge` and the drive path work end to end. Until then `sim_drive:=gz_diff_drive` stays the default.
- Adding a sensor or actuator to a node means changing `ricebot-sim-wire`, the sim HAL and a plant module together. The shared crate keeps them in step at compile time.
- **Lockstep makes firmware runs repeatable and lets them run faster than real time.** The cost is that a node sim can't run without the plant. Each node sim waits for ticks, so starting a node sim on its own just idles. Bus-level tests without Gazebo need a small test driver that sends ticks.
- **The firmware has to take time as an input,** never read a clock itself. That's good practice on the ESP32 anyway, and it makes the logic unit-testable on the host.
- **Gazebo always starts paused** when `plant:=true`. Pressing play in the GUI would advance time without the firmware. Use the plant's `rtf` instead.
