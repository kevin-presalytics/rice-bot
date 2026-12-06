# ADR 0001 — Robotics Framework: ROS 2 (not Copper)

| | |
|---|---|
| **Status** | Accepted. The distro (Jazzy) was confirmed by [ADR 0002](0002-compute-architecture.md): the robot computer is a Pi 4B running Jazzy natively, and the Nano no longer runs ROS. |
| **Date** | 2026-11-29 |
| **Affects** | [High-Level Design](../high-level-design.md) §5, [Rust Software Architecture](../../software-architecture/rust.md) §3 |

---

## Context

The owner has worked with ROS 1 and found its catkin/CMake build system cumbersome. Rice-Bot is Rust-first, and its learning goals are:

1. CAN networking
2. Modern robotics simulation
3. Working with ESP32s
4. CAD from scratch

So the question was whether a Rust-native framework would serve the project better than ROS 2, while still offering simulation and tooling comparable to Gazebo and RViz.

### Options considered

| Option | Summary |
|---|---|
| **ROS 2** | Separate programs (nodes) that exchange messages over DDS or Zenoh. Ecosystem: Gazebo (`ros_gz`), slam_toolbox, Nav2, robot_localization, RViz, rosbag2. Rust support comes from community libraries (`r2r`, `rclrs`). |
| **Copper (copper-rs)** | A Rust-native runtime. The task graph is fixed at compile time, scheduling is deterministic, and recorded runs replay exactly. It builds with plain cargo and has a bare-metal mode and Zenoh bridges. It reached the 1.0 series in 2026. |
| dora-rs | A Rust-core dataflow framework with a ROS 2 bridge. Not evaluated in depth: it has no SLAM or navigation of its own, so it would still need ROS 2 for those. |

### Does ROS 2 fix the ROS 1 build complaint?

Mostly, for this project:

- **colcon** replaces catkin and builds each package in isolation.
- Python packages need no CMake at all.
- **Rust nodes using `r2r` build with plain `cargo`**, so the custom code stays a normal Cargo workspace.
- C++ packages and **custom message packages still use CMake** (`ament_cmake`, `rosidl_generate_interfaces`). Rice-Bot only writes one of these (`ricebot_msgs`, about 15 lines of boilerplate), and avoids even that by using standard message types where it can.

## Comparison against the project goals

| Goal | ROS 2 | Copper |
|---|---|---|
| CAN networking | Even. The CAN work lives in the ESP32 firmware and the `ricebot-can` crate either way. | Even |
| **Modern robotics simulation** | **Much stronger.** Gazebo Harmonic is the industry-standard simulator, with simulated lidar, camera and IMU and support for CAD-derived models. | A Bevy + Avian simulator that you build yourself, sensors included |
| ESP32s | embassy on the nodes, no framework needed | Slight edge: in principle the same runtime could run on the nodes |
| CAD from scratch | Gazebo uses mass, inertia and collision shapes from the CAD, so the model has to be accurate | Can load meshes |

### What ROS 2 provides that Copper does not (today)

- slam_toolbox (2D SLAM and map saving)
- Nav2 (planners, controllers, costmaps, the Keepout Filter)
- robot_localization (EKF fusion of wheel odometry and the IMU)
- Lidar and camera drivers
- RViz, rosbag2, and support for Foxglove

With Copper, every one of these would have to be written or ported, which would turn Rice-Bot into a framework-building project.

### What Copper offers that ROS 2 does not

- Pure-cargo builds and a single static binary that cross-compiles easily to the Nano, with no ROS in Docker on JetPack 4.6
- Deterministic scheduling, and exact replay of recorded runs for debugging
- One runtime model that could cover both the robot computer and the microcontrollers

## Decision

1. **ROS 2 is the robotics framework for Rice-Bot v1.** Off-the-shelf C++ packages (Gazebo, slam_toolbox, Nav2, robot_localization, drivers) are used as they are.
2. **All custom code stays Rust-first and cargo-native.** Core logic lives in pure Rust crates, and `r2r` is only a thin layer around it (see [rust.md](../../software-architecture/rust.md) §5.3). CMake is limited to `ricebot_msgs`.
3. **Distro: ROS 2 Jazzy (proposed).**
   - Jazzy installs natively on the Ubuntu 24.04 dev machine together with Gazebo Harmonic, is supported until May 2029, and supports `rmw_zenoh`. Humble reaches end of life in May 2027.
   - **One distro across simulation and the robot.** ROS 2 nodes on different releases are not guaranteed to talk to each other.
   - **Check in Phase 0:** does a Jazzy container run on the Jetson Nano (JetPack 4.6 / L4T r32)?
     - If not, either use Humble everywhere (in Docker on the dev machine) or move the robot computer to the Orin (JetPack 6, Ubuntu 22.04).
4. **Visualization:** RViz, plus Foxglove and/or Rerun where they help.
5. **Copper stays an optional experiment for later.** For example, run the drive-node control loop (`ricebot-control`) as a Copper task graph against `vcan0`, and use replay to debug it. Revisit after v1 if Copper gains a ROS 2 bridge and some navigation support.

## Consequences

- **Positive:**
  - Gazebo-based simulation directly serves goal 2.
  - SLAM, navigation and localization come off the shelf, so effort goes into CAN, the ESP32 nodes, CAD and simulation.
  - The skills transfer to industry practice.
- **Negative:**
  - ROS 2 on the original Nano still needs Docker, which remains a risk (HLD R4, rust.md R1).
  - r2r needs a sourced ROS environment and `libclang` at build time.
  - ROS 2 doesn't schedule deterministically. That's acceptable, because hard real-time loops run on the ESP32 nodes anyway.
- **Keeps options open:** because ROS code is a thin layer, the core crates could later be wrapped as Copper tasks (or rclrs nodes) without being rewritten.
- **Follow-ups:**
  - Add a simulation phase to the HLD roadmap.
  - Write `software-architecture/docker-environment.md` around the chosen distro.

## References

- [Copper release notes](https://copper-project.github.io/copper-rs/Copper-Release-Notes)
- [cu29 README (docs.rs)](https://docs.rs/crate/cu29/1.0.1/source/README.md)
- [FOSDEM 2026 Copper talk](https://fosdem.org/2026/schedule/event/copper-rust-robotics-runtime)
- [Codethink: copper-rs real-time robotics](https://www.codethink.co.uk/articles/2026/copper-rs-real-time-robotics.html)
