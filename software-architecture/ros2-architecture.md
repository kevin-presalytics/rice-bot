# ROS 2 Architecture

| | |
|---|---|
| **Status** | Draft v0.1 (2026-12-04). Node list from [HLD §5.2](../docs/high-level-design.md#52-ros-2-nodes); topic names and custom messages are **proposals** until the owner confirms them. |
| **Related** | [CAN nodes](../can-network/nodes.md) · [CAN protocol](../can-network/can-protocol.md) · [SLAM](../planning-stack/slam.md) · [ADR 0006](../docs/decisions/0006-sim-hardware-link.md) (simulation) |

Everything below runs on the **Raspberry Pi 4B** (Ubuntu 24.04, ROS 2 Jazzy) unless noted. The Jetson Nano runs the detector **without ROS** and sends UDP.

## 1. Node catalogue

| # | Node | Package | Lang | Process | Subscribes | Publishes | Rate |
|---|---|---|---|---|---|---|---|
| N1 | `can_bridge` | custom (`r2r` + `socketcan` + `ricebot-can`) | Rust | own | `can0` frames, `/cmd_vel`, `/vacuum/cmd`, `/indicator/cmd`, `/system/state` | `/odom`, `/imu`, `/bumpers`, `/cliff`, `/battery`, `/power/status`, `/vacuum/status`, `/drive/status`, `/diagnostics`, `/estop` | CAN-driven; sends `DRIVE_CMD` at 50 Hz |
| N2 | `ekf` | `robot_localization` | C++ | own | `/odom`, `/imu` | `/odometry/filtered`, TF `odom→base_link` | 50 Hz |
| N3 | `lidar_driver` | `sllidar_ros2` | C++ | own | USB | `/scan` | 10 Hz |
| N4 | `slam` | `slam_toolbox` | C++ | own | `/scan`, TF | `/map`, TF `map→odom` | ~1–5 Hz map, scan rate TF |
| N5 | `nav2` (≈ 9 nodes) | `nav2_bringup` (composed) | C++ | **one component container** | map, TF, `/scan`, `/odometry/filtered`, keep-out mask, `/bumpers` | `/cmd_vel` (via velocity smoother) | controller 10–20 Hz |
| N6 | `camera` | `gscam` / `v4l2_camera` | C++ | own | CSI/USB | `/camera/image_raw` | **Debug only:** the camera is wired to the Nano |
| N7 | `vision_bridge` | custom (`r2r` + `tokio` UDP) | Rust | own | UDP from the Nano | `/detections` | 5–10 Hz |
| N8 | `floor_projector` | custom (`r2r` + `nalgebra`) | Rust | own | `/detections`, TF, homography file | `/debris` (map-frame points) | 5–10 Hz |
| N9 | `semantic_map` | custom | Rust | own | `/debris`, TF | `/hotspots`, keep-out mask (for Nav2's Keepout Filter), saves `maps/hotspots.yaml` | 1 Hz + events |
| N10 | `mission_manager` | custom (state machine, Nav2 action client) | Rust | own | everything above, `/estop`, `/battery`, `/power/status` | Nav2 goals, `/vacuum/cmd`, `/indicator/cmd`, `/system/state`, `/power/cmd`; calls the slam_toolbox save services | 10 Hz + events |
| N11 | `can_raw_tap` (optional) | `ros2_socketcan` | C++ | own | `can0` | `/can/raw` (`can_msgs/Frame`), for rosbag | bus rate |
| N12 | `robot_state_publisher` | standard | C++ | own | URDF | static TF (`base_link→laser`, `→imu`, `→camera`) | static |
| — | `rice_detector` | custom (jetson-inference / OpenCV) | Python (v1) | **on the Nano, not ROS** | CSI camera | UDP detection packets | 5–10 Hz |

Nav2's composed container holds: `controller_server`, `planner_server`, `behavior_server`, `bt_navigator`, `velocity_smoother`, `collision_monitor` (optional), `docking_server` (`opennav_docking`), the costmap filter servers (Keepout), and `lifecycle_manager`.

### Simulation-only nodes (ADR 0006)
| Node | Role |
|---|---|
| `ricebot_plant` (Rust, `crates/ricebot-plant`) | Ticks once per Gazebo step (`/joint_states`), runs the four firmware sims over their sockets, models motors, fan, battery/charger, ToF/IMU/bumpers, rice pickup (ADR 0007) |
| `ros_gz_bridge` | Gazebo ↔ ROS topics (`/clock`, `/scan`, camera, …) |
| `cmd_vel_watchdog` | Only with `sim_drive:=gz_diff_drive` (the Gazebo DiffDrive stand-in); not used in `sim_drive:=plant` |

## 2. Process layout (Pi 4B)
- **Nav2 runs composed** (one container, intra-process messages).
- slam_toolbox, ekf, the lidar driver and `can_bridge` stay as their own processes: they're easy to restart and debug on their own.
- Rust nodes can't load into a C++ container. Keep them as separate programs at first. If memory gets tight, `floor_projector` + `semantic_map` + `mission_manager` can share one Rust process (several `r2r` nodes in one binary).
- Expected: about 7–9 processes. slam_toolbox and the Nav2 controller use the most CPU.

## 3. Topic contract (proposed names and types)

| Topic | Type | Producer → consumers | Notes |
|---|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` (Jazzy: `TwistStamped` optional) | Nav2 → `can_bridge` | Converted to wheel speeds (§4) |
| `/odom` | `nav_msgs/Odometry` | `can_bridge` → `ekf` | Integrated from `WHEEL_ODOM` ticks; **no TF** (the EKF owns `odom→base_link`) |
| `/imu` | `sensor_msgs/Imu` | `can_bridge` → `ekf` | Gyro + accel paired by `sample_seq`; no orientation |
| `/bumpers` | `ricebot_msgs/Bumpers` | `can_bridge` → Nav2 (collision), `mission_manager` | Left/right bumper, wheel-drop L/R |
| `/cliff` | `ricebot_msgs/Cliff` | `can_bridge` → `mission_manager` | Two floor distances (mm) + cliff flags |
| `/battery` | `sensor_msgs/BatteryState` | `can_bridge` → `mission_manager` | Voltage, current, SoC, temperature |
| `/power/status` | `ricebot_msgs/PowerStatus` | `can_bridge` → `mission_manager` | Docked, charging state, rails, e-stop, wake reason |
| `/power/cmd` | `ricebot_msgs/PowerCmd` (or a service) | `mission_manager` → `can_bridge` | "Map saved, OK to power down", Nano rail, wake time |
| `/vacuum/cmd` | `ricebot_msgs/VacuumCmd` | `mission_manager` → `can_bridge` | `run` on/off, fan %, floor-light %. Latest value re-sent on CAN at 10 Hz |
| `/vacuum/status` | `ricebot_msgs/VacuumStatus` | `can_bridge` → `mission_manager` | Running state (OFF/STARTING/RUNNING/STOPPING/JAM/FAULT), applied %, current, rpm, acknowledged command, faults |
| `/drive/status` | `ricebot_msgs/DriveStatus` | `can_bridge` → `mission_manager`, logging | Measured speeds, motor currents, faults |
| `/indicator/cmd` | `ricebot_msgs/IndicatorCmd` | `mission_manager` → `can_bridge` | RGB LED pattern + buzzer tone |
| `/system/state` | `ricebot_msgs/SystemState` | `mission_manager` → `can_bridge` | Mode + armed flag, forwarded as `SYSTEM_STATE` |
| `/estop` | `ricebot_msgs/Estop` | `can_bridge` → `mission_manager` | Latched e-stop with source and reason |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | `can_bridge` | One status per CAN node (heartbeat, error counters, firmware version) |
| `/detections` | `ricebot_msgs/Detections` | `vision_bridge` → `floor_projector` | Image coordinates + class + score |
| `/debris` | `ricebot_msgs/DebrisArray` | `floor_projector` → `semantic_map`, `mission_manager` | Map-frame points |
| `/hotspots` | `ricebot_msgs/Hotspots` | `semantic_map` → `mission_manager` | |

**Topic names (owner, 2026-12-05):** `/bumpers` and `/imu`. In the sim, the raw Gazebo contact sensor is bridged to `/sim/bumper` (a plant input); the gz IMU is bridged straight to `/imu` as a stand-in until the plant and `can_bridge` exist, then moves to `/sim/imu`.

### Custom messages (`ricebot_msgs`, to be created)
`Bumpers`, `Cliff`, `PowerStatus`, `PowerCmd`, `VacuumCmd`, `VacuumStatus`, `DriveStatus`, `IndicatorCmd`, `SystemState`, `Estop`, `Detections`, `DebrisArray`, `Hotspots`. Their fields mirror the CAN signals in [can-protocol.md](../can-network/can-protocol.md), but in SI units.

## 4. `can_bridge` in detail
The only node that knows the CAN layout. It uses `ricebot-can` (generated from `ricebot.dbc`), the same codec as the firmware.

**Bus → ROS:** decode, convert to SI units, publish.
- `WHEEL_ODOM` → `/odom`: tick deltas (cumulative counters, wrap-safe) → metres and radians with `wheel_radius`, `track` and `counts_per_rev`; integrate the pose. Follow `diff_drive_controller`'s maths and covariance conventions.
- `IMU_GYRO` + `IMU_ACCEL` → one `/imu` per matching `sample_seq`.
- Every `HEARTBEAT` → `/diagnostics`. A node silent for > 300 ms (3 missed heartbeats) is reported as an ERROR and raised to `mission_manager`.

**ROS → bus:** subscribe, convert, send at a fixed rate.
- `/cmd_vel` → `DRIVE_CMD` at **50 Hz**: v, ω → left/right mm/s, clamped to the speed limit. If `/cmd_vel` is older than 200 ms, send zero speed. The rolling counter `seq` lets the drive node detect a stuck sender.
- `/vacuum/cmd` → `VACUUM_CMD` at 10 Hz. `/system/state` → `SYSTEM_STATE` at 10 Hz.
- **Stamping:** messages are stamped when the frame is received (SocketCAN timestamp). CAN latency is < 1 ms, which is fine for 50 Hz odometry.

## 5. Why a custom bridge, not a library
No standard ROS 2 package turns a DBC file into meaningful topics, as of 2026-12. What exists:
- **`ros2_socketcan`:** raw frames ↔ `can_msgs/Frame` (transport only). Used as the optional raw tap N11.
- **`ros2_canopen`:** CANopen devices only. Our nodes speak a custom DBC protocol.
- **ros2_control + `diff_drive_controller`:** the standard wheeled-base stack. It needs a C++ hardware plugin and its own Pi-side control loop, and in simulation `gz_ros2_control` skips the firmware (against ADR 0006). Battery, vacuum, bumpers and heartbeats don't fit it, so a bridge is needed anyway.

The robot-specific part (units, kinematics, watchdog re-send) has to be written whichever library is used. The DBC-generated `ricebot-can` crate already does the generic part. We reuse `diff_drive_controller`'s odometry maths and conventions as the reference.

## 6. Open decisions
- [x] Topic names: `/bumpers` and `/imu` (owner, 2026-12-05)
- [ ] `/power/cmd` as a topic or a service (the "OK to power down" handshake suits a service)
- [ ] Merge the three Rust planning nodes into one process now or later
- [ ] `cmd_vel` as `Twist` or `TwistStamped` (Nav2 Jazzy supports both)
