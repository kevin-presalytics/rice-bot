# ADR 0007 — Simulation End-to-End: Decisions Made While Building It

| | |
|---|---|
| **Status** | Proposed (made while building; needs owner review) |
| **Date** | 2026-12-05 |
| **Amends** | [ADR 0006](0006-sim-hardware-link.md) (timing, plant packaging) |
| **Affects** | `src/lib/ricebot-sim-wire`, `src/modules/firmware/*`, `src/modules/ros/crates/{can-bridge,ricebot-plant,mission-manager}`, `ros2_ws/src/{ricebot_description,ricebot_sim,ricebot_bringup}`, `compose.yaml` |

## Context

The goal was to run the robot end to end in the simulated kitchen. The chain is: firmware for each ESP32 node, then the Pi's ROS nodes, then a plant that connects Gazebo to the firmware sims. Building it forced several choices that the specifications (ADR 0006, `ros2-architecture.md`, `firmware-requirements.md`) didn't settle. They are listed here so the owner can accept or change each one.

## Decisions

### 1. Firmware: logic as a pure step function (the "IO snapshot" HAL)
Each node's logic is a `no_std` library implementing `node_common::NodeLogic`:
- `on_message(&Message, now)` for CAN input;
- `step(now_us, &Inputs) -> Outputs` once per tick.

`Inputs` and `Outputs` are plain structs of hardware values (PCNT counts, ADC mV, PWM duty, GPIO levels). They are defined once in `ricebot-sim-wire` and shared by the firmware and the plant.
- In the sim, `node_common::sim::run` fills `Inputs` from the plant socket.
- On the ESP32, the esp-hal entry point will fill them from the peripherals.

Time is an input: `now_us` comes from the tick. That makes the firmware deterministic under sim time, and it can be unit-tested on the host (25 tests).

**Not done yet:** the esp-hal/embassy entry points (`main` for riscv32). The libraries already build for `riscv32imac-unknown-none-elf` with `--no-default-features`.

### 2. The plant is a Rust binary in the ros workspace (`crates/ricebot-plant`), not a colcon package
ADR 0006 named a `ricebot_plant` package. It is a cargo crate next to `can-bridge` and is started from `sim.launch.py` by its path in `$CARGO_TARGET_DIR`. The Pi's Rust nodes (`can-bridge`, `mission-manager`) work the same way from `ricebot_bringup/launch/robot.launch.py`. Rust nodes don't need colcon, so wrapping them in packages can wait.

### 3. Timing: bounded lockstep through run-to-sim-time
ADR 0006 planned strict lockstep, with the plant stepping Gazebo through world control. Two approaches were tried:
- **Free-running (tried first):** Gazebo ran on its own at a 1 ms step, and each `/joint_states` message was one plant tick. It failed in the kitchen runs. Every ~25 s of wall time the Gazebo → ROS bridge delivered `/joint_states` late, in a burst. While it did, Gazebo's `ApplyJointForce` kept applying the last wheel torque. The robot drove blind for up to several seconds, 1.2 m in one run, and localisation and the mission never recovered.
- **Bounded lockstep (adopted):**
  - Gazebo starts paused.
  - The plant calls `/world/<name>/control` (`ControlWorld`, bridged by a separate `parameter_bridge`) with `run_to_sim_time = latest tick + horizon`. The horizon is 20 ms by default (`lockstep_horizon_ms`), and the call is renewed every half horizon.
  - A stall anywhere on the ROS side (bridge, plant, node sims) now stops the world within 20 ms of sim time, at most ~6 mm of travel at full speed.
  - The plant waits for all four node sims before starting the world, and resends the start request until ticks arrive.

Inside a tick, firmware and plant are in strict lockstep on sim time. The measured speed is unchanged (~0.9× real time on the dev machine), and localisation error dropped from metres to a 7 mm median.

### 4. Plant models (all constants from `ricebot-params`)
- **Drive motors (level 2):**
  - current i = (duty·Vbat − ke·ω)/R; brake shorts the terminals; coast gives 0 A;
  - Coulomb gearbox friction from the no-load current, smoothed near zero speed;
  - applied with Gazebo's `ApplyJointForce`.
- **Rotor inertia:** the motor's reflected rotor inertia (A-M10, a placeholder) is added to the wheel link. It goes on the spin axis, and half of it on each of the other two axes, because Gazebo rejects inertias that break ixx + iyy ≥ izz. This also keeps the delayed torque loop stable.
- **Fan:** first-order speed response (A-V11, τ 0.3 s). Power ∝ speed³, so full speed draws A-V03. Two fault injections:
  - clog: power drops to 15 %;
  - jam: current goes to the driver limit.
- **Battery and charger:**
  - LiFePO4 open-circuit-voltage table plus internal resistance;
  - BQ25792-style charging: constant current from A-P18 (10 W), then constant voltage, then DONE below A-P19.
- **Loads:** Pi, Nano, lidar and nodes (A-P14…17) plus the motors and the fan.
- **Sensors:**
  - IMU: Gazebo's, quantised to the ICM-42688 LSB scales.
  - Cliff ToFs: one-ray downward `gpu_lidar`s at the CAD positions (A-C07/A-C08), with noise.
  - Bumpers: two contact sensors on the two bumper halves.
  - Wheel drop: not simulated (always false).
- **Dock contact:** the charger reports power-good when the ground-truth pose is within A-P20 (new, a placeholder, ±4 cm) of the dock pose.
- **Rice pickup:** a grain is collected when it passes under the nozzle line (A-V14, 20 mm ahead of the axle), within half of the capture width (A-V12, 70 mm), with the fan at ≥ A-V13 (50 %). The grain is then removed from the world with the `/world/<name>/remove` service.

The plant uses Gazebo ground truth (`OdometryPublisher` → `/sim/ground_truth`) only for these two physical effects. The robot software never sees it.

### 5. Mission plan from a file (no vision pipeline in the sim yet)
The Nano detection → `semantic_map` → `/hotspots` chain doesn't exist yet. For now, `mission_manager` reads a plan file (`ricebot_bringup/config/kitchen_mission.txt`). The file lists `nav`, `clean`, `plunge` and `dock` steps in world coordinates, plus the dock pose (`origin`), which is converted to the map frame. The map frame starts at the dock, following [slam.md](../../planning-stack/slam.md).

Some short moves are driven directly on `/cmd_vel` while Nav2 is idle:
- **Undock:** reverse 0.35 m.
- **Toe-kick plunge:** forward at 0.06 m/s with `toe_kick_approach` set, stop on the bumper, then back out.
- **Final dock approach:** follow the dock centre line from 0.40 m out, with `docking` set.

Cleaning lanes are `lane` steps. Nav2 takes the robot to the lane start, then the robot follows the exact straight line with Nav2's controller (the `follow_path` action), which keeps its collision checking. The planner (`navigate_to_pose`) isn't used for the lanes because its inflation cost pulls the path away from obstacles, which opened gaps between 5 cm lanes.

`poke` steps aim the nozzle head-on at a point. If Nav2 rejects a goal (for example while it's still activating), `mission_manager` resends it, once per second up to 10 times, rather than skipping the step.

### 6. Navigation stack configuration
- **EKF:** fuses wheel vx and vyaw with gyro vyaw (2D) and publishes the TF `odom → base_footprint`. `can_bridge` publishes `/odom` without TF.
- **slam_toolbox:** online async mapping at 0.025 m resolution.
- **Nav2:** the Regulated Pure Pursuit controller and the stock Jazzy servers.
  - Footprint: the real D-shape from `robot.yaml`.
  - Limits: 0.30 m/s and 0.5 m/s² (A-D rows).
  - The params are generated by `scripts/make_nav2_params.py` from the stock file, so Nav2 upgrades stay easy to apply.
- **Collision monitor:** its `min_height` is set to 0 because the lidar scans at 83.5 mm.
- **Process layout:** Nav2 runs as separate processes for now, not one container (`ros2-architecture.md` §2).

### 7. Power found in the sim: the Qi charger can't carry the running robot
Using the assumed numbers, the Pi + Nano + lidar + nodes draw about 14 W, but the Qi path delivers 10 W. With everything on, the pack *discharges* on the dock (−0.36 A). `mission_manager` therefore turns the Nano rail off once docked. Deep standby (ADR 0003) is what actually lets the pack charge. This needs checking against the real numbers (HV-12).

### 8. Dev-environment wiring
- **Sockets:** `compose.yaml` bind-mounts `./run/sim-wires` into `sim` and all four firmware containers at `/run/ricebot/sim-wires`, the socket directory from ADR 0006.
- **Firmware containers:** they now `cargo run --release -p $NODE-node` on `up`. They wait for the plant's socket and reconnect if it restarts.
- **Detached bus:** `CAN_IFACE=none` runs a node sim with no bus attached (cable unplugged), to test the plant link alone. With all four nodes detached the plant ran in lockstep at about 950 ticks/s.
- **Drive modes:** the Gazebo bridge config is split into `bridge.yaml` (common), `bridge_diff_drive.yaml` (stand-ins) and `bridge_plant.yaml` (full chain). It's selected with `sim.launch.py sim_drive:=plant|gz_diff_drive`.

### 9. The mock kitchen's rice is mostly out of reach (finding)
I checked every grain in `kitchen.sdf` against the D-shaped footprint, the nozzle line and the bowls/toe-kick geometry, with 1.5 cm clearance. Only about 12 of the 38 grains can get under the nozzle, plus a few under the toe-kick; the script is in the ADR's run notes.

The generator scatters rice 0.10–0.40 m from the bowls, and the bowls sit 7 cm from the toe-kick. The robot body is 0.35 m wide and the nozzle is centred, so the robot can't get between the bowls or between a bowl and the cabinet.

So "rice collected / 38" understates how well the cleaning plan works. The figure to judge it by is collected / reachable. A design question for the owner: should the nozzle be wider, or reach closer to the side edges?

### 10. Bumper: sprung prismatic joints, not contact sensors
A contact sensor on a fixed-joint bumper link never reported anything: gz-sim welds fixed-joint links into the parent. The bumper is now modelled as it will be built: two halves on prismatic joints with a return spring. The plant closes each microswitch at A-B03 of travel, read from `/joint_states`. New placeholders: A-B02 travel, A-B03 switch actuation point, A-B04 spring rate.

### 11. Toe-kick approach: the body, not the bumper, hits the cabinet (finding)
Under a 100 mm toe-kick, the plunge stops with the axle 25 mm from the cabinet face. That's where the taller rear zone (body above 90 mm, starting 25 mm behind the axle) meets the cabinet face. At that point the bumper only just touches the plinth and doesn't close its switch. On the real robot as designed, nothing senses that contact; only the drive node's stall detection does. `mission_manager` therefore ends a plunge on the bumper, on a reported stall, or on distance.

A design question for the owner: put a switch on the upper body's front edge, or move the 90 mm front zone back so the bumper reaches the plinth first?

### 12. Nav2 bringup details
- **Own launch file:** `ricebot_bringup/launch/nav2.launch.py` starts only the servers in use (controller, planner, smoother, behaviours, velocity smoother, collision monitor, BT navigator). The stock `navigation_launch.py` also starts `docking_server`, and its configure step sometimes failed at startup, which aborts all of Nav2.
- **Bonds off in the sim:** `bond_timeout:=0` in `scripts/sim.sh`. Bonds run on wall time, and a loaded sim host stalled `collision_monitor` past the 4 s default, which took all of Nav2 down. The real robot keeps the 4 s default.
- **Plunges steer:** after Nav2 reaches a plunge's start (goal tolerance 4 cm / 0.1 rad), the plunge steers onto the step's line rather than driving open-loop.

### 13. Test harness
- `scripts/sim.sh` runs the whole thing from the host ([how-to](../running-the-sim.md); `scripts/sim-e2e.sh` is a wrapper kept for old habits). It restarts the `sim` and `pi` containers (leftover launch trees caused bad runs) and exits 0 on `MISSION COMPLETE`.
- `ricebot_sim/scripts/record_run.py` records ground truth vs map pose, bumpers, rice and the mission state.
- `analyze_run.py` summarises a recording.

### 14. Validation result (kitchen, 2026-12-05)
`scripts/sim-e2e.sh` ran end to end: undock, all 10 plan steps, docked on the first approach, charging at +0.09 A, `MISSION COMPLETE`, battery 77 %. It collected 10 of the 38 grains (about 12 are reachable for this body, §9). Localisation error against ground truth: 9 mm median, 5 cm at the 95th percentile, 6 cm max. The sim ran at about 0.9× real time.

### 15. Design variants and running faster than real time (2026-12-05)
- **Variant selection:** `variant:=single_level` selects `cad/alt-single-level` in the URDF, Nav2 and plan files. The robot is R 218, and its whole body (lidar top 95 mm) clears the toe-kick. `scripts/sim.sh` defaults to it, at the owner's request. The master design stays the default for the launch files.
  - `robot_single_level.yaml` comes from that file's Params sheet and checks report.
  - The variant's own Nav2 params use 0.5 cm footprint padding and a 1 cm local costmap, so Nav2 can bring the robot within 0.5 cm of the kick plate (owner).
  - Its own kitchen plan runs strips until the bumper meets the kick plate.
- **Firmware params not split:** `ricebot-params` still mirrors the master design. The variant differs only in the cliff-sensor mount (32, ±155.5 vs 33, ±156 mm), which the firmware doesn't use. The wheels, nozzle, motors and drive geometry are carried over unchanged.
- **Measured toe-kick:** the kitchen world now uses the measured 101.6 × 101.6 mm (was assumed 100 × 75).
- **`can_bridge` paces on the ROS clock**, not `Instant`. This is required once sim time runs faster than wall time: the firmware's command timeouts run on sim time. The robot is unaffected (ROS time = wall time).
- **Speed controls:** `sim.launch.py` writes the real-time factor (`rtf`) into a copy of the world file. A runtime `set_physics` call was tried first and made the robot tumble at undock (reproducible, single-level and master). The lockstep horizon (`lockstep_ms`) and the camera (`camera:=false`) are launch arguments. Measured limits are in [running-the-sim.md](../running-the-sim.md): about 2× on the dev machine.
- **Lockstep also gates on the lidar (found in the single-level runs):** the plant doesn't let Gazebo run more than `lockstep_sensor_lag_ms` (default 500) of sim time past the latest `/scan` that reached ROS. Without it, a stall of the sensor bridge (every ~25 s) left Gazebo running on joint-state ticks alone. Nav2 had no fresh scan or odometry and kept repeating its last command, so the robot drove 0.7 m into the kick plate in ~4 s of sim time. The mission then skipped three strips and the return trip. It looked like a teleport in the recorded ground truth and like a localisation failure afterwards, but bumping was not the cause: the error stayed under 3 cm through every plunge and push. This probably also explains the earlier one-off "jump" (§14).
- **Single-level result (2026-12-05, `scripts/sim.sh --fast`):** all 31 steps ran, docked, battery 69 %, no bumper back-offs. 37 of 38 grains collected. Localisation error against ground truth: median 12 mm, 95th percentile 26 mm, max 35 mm. The one miss, rice_028 at (0.519, 1.142), was 41 mm from the nozzle on the last strip (x 0.50); a strip at x 0.56 would get it. The sim ran at 0.88× real time with the lidar gate on.

## Consequences
- **One chain:** the sim exercises the real DBC, the real firmware logic, `can_bridge`, EKF, SLAM, Nav2 and the mission state machine. Only the hardware is modelled.
- **Placeholder numbers:** results that depend on PLACEHOLDER rows (A-M10, A-P20) aren't meaningful until they are measured.
- **Not reproducible yet:** runs aren't bit-for-bit reproducible, because the ROS side (Nav2, SLAM) runs on its own threads. Faster-than-real-time runs are possible in principle (the plant sets the pace) but untested.
