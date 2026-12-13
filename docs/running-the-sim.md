# Running the Simulation

The full simulated robot runs in the mock kitchen:
- Gazebo with the plant (ADR 0006/0007);
- the four ESP32 firmware builds as node sims on a virtual CAN bus;
- the Pi stack (can_bridge, EKF, slam_toolbox, Nav2, mission_manager).

Everything runs in the compose containers. One host script drives it.

## Once per boot

```bash
scripts/vcan-up.sh          # creates vcan0 (needs sudo)
```

## On a Jetson Orin (arm64), once

Put these in `.env` at the repository root, then `docker compose build`:

```bash
ROS_BASE=ros:jazzy              # the default base image is amd64 only
RENDER_GID=104                  # `getent group render | cut -d: -f3`
NVIDIA_VISIBLE_DEVICES=all      # without it Gazebo cannot render the camera (--auto)
```

## Run a mission

```bash
scripts/sim.sh              # single-level robot, real time; follows the mission and prints the result
scripts/sim.sh --gui        # the same, plus a Gazebo window
```

What it does:
1. Restarts the `sim` and `pi` containers, so nothing is left over from a previous run.
2. Builds the ROS workspace and the Rust nodes.
3. Starts Gazebo and the plant with the robot on the dock, and waits for the four node sims to connect.
4. Starts the run recorder and the Pi stack.
5. Follows `mission_manager`'s state until `MISSION COMPLETE` or a `FAULT`.

At the end it prints:
- how many grains were collected;
- the plant's last status line;
- localisation error against ground truth;
- recent warnings.

It exits 0 on `MISSION COMPLETE`.

| Command | What it does |
|---|---|
| `scripts/sim.sh gui` | Open a Gazebo window on a sim that is already running (close it any time) |
| `scripts/sim.sh status` | Current mission state and the plant's status line |
| `scripts/sim.sh stop` | Stop everything (restarts the `sim` and `pi` containers) |
| `scripts/sim.sh --help` | All options |

### Options

| Option | Default | Meaning |
|---|---|---|
| `--variant single_level\|master` | `single_level` | Which robot design. `single_level` is `cad/alt-single-level`: the whole body is under the 101.6 mm toe-kick, R 218. `master` is the two-level design in `cad/rice-bot.FCStd`. Each variant has its own Nav2 footprint (`config/nav2[_single_level].yaml`) and kitchen plan (`config/kitchen_mission[_single_level].txt`). |
| `--rtf N` | 1 | Target sim seconds per wall second; 0 = no limit. See "Faster than real time" below. |
| `--fast` | | Shorthand for `--rtf 10 --lockstep-ms 100 --no-camera --release` |
| `--lockstep-ms N` | 20 | How far Gazebo may run ahead of the plant |
| `--no-camera` | | Don't render the robot camera; nothing in the sim uses it yet |
| `--release` | | Run the release builds of the Rust nodes |
| `--gui` | | Also open a Gazebo window |
| `--no-mission` | | Start the stack without `mission_manager` (see "Driving it yourself") |
| `--mission FILE` | the variant's plan | Plan file, as a path inside the containers, e.g. `/workspace/src/modules/ros/ros2_ws/src/ricebot_bringup/config/kitchen_mission.txt` |
| `--soc X` | 0.8 | Starting battery state of charge |
| `--timeout S` | 1800 | Wall-clock seconds to wait for the mission |
| `--no-wait` | | Start everything and return; check later with `status` |

`scripts/sim-e2e.sh [timeout]` still works: it calls `scripts/sim.sh --timeout <timeout>`.

### Logs and results

| Where | What |
|---|---|
| `sim` container, `/tmp/sim.log` | Gazebo, the bridges and the plant. Every 5 s the plant logs ticks/s, real-time factor, battery, fan and rice count. Pickups are logged as `picked up rice_NNN`. |
| `pi` container, `/tmp/pi.log` | The Pi stack. `mission_manager` logs every state change, plunge and push. |
| `sim` container, `/tmp/run.csv` | Recorded at 10 Hz: ground truth vs SLAM pose, bumpers, rice, battery, mission state |
| `analyze_run.py` | `docker compose exec sim python3 /workspace/src/modules/ros/ros2_ws/src/ricebot_sim/scripts/analyze_run.py /tmp/run.csv -1.825 -1.0 180 40` prints the localisation error every 40 s |

For example, `docker compose exec sim tail -f /tmp/sim.log`.

### Driving it yourself

```bash
scripts/sim.sh --no-mission --gui
docker compose exec pi bash -lc 'source ros2_ws/install/setup.bash
  # the drive node only moves when armed: send SYSTEM_STATE at 10 Hz, as mission_manager does
  ros2 topic pub -r 10 /system/state ricebot_msgs/msg/SystemState "{mode: 2, armed: true}" &
  ros2 run teleop_twist_keyboard teleop_twist_keyboard'
```

Nav2 is up too, so you can send goals from RViz instead:

```bash
docker compose exec sim bash -lc 'source ros2_ws/install/setup.bash
  rviz2 -d ros2_ws/install/ricebot_description/share/ricebot_description/rviz/ricebot.rviz --ros-args -p use_sim_time:=true'
```

## Faster than real time (sim clock > wall clock)

```bash
scripts/sim.sh --fast                      # all speed settings at once
scripts/sim.sh --rtf 3 --no-camera         # or pick them
```

### How the timing works

- **Gazebo runs paused.** The plant keeps it running in short chunks with `run_to_sim_time`: at most `lockstep_ms` ahead of the last tick it processed. One tick per Gazebo step (1 ms) is one exchange with every firmware sim (ADR 0007 §3).
- **Firmware and plant run on sim time only**, so they're correct at any speed.
- **`can_bridge` uses the ROS clock** for its send rates and timeouts (50 Hz drive commands, 10 Hz vacuum/system/heartbeat): sim time with `use_sim_time`, wall time on the robot. This is required above about 1.5×. The firmware stops the fan after 200 ms of sim time without a command, and wall-clock pacing would leave longer gaps than that.
- **`mission_manager`, the EKF, slam_toolbox and Nav2 run on `/clock`.** Nav2's bonds are wall-clock heartbeats, so the script turns them off (`bond_timeout:=0`).
- **The lidar gates Gazebo too.** The world also never runs more than `lockstep_sensor_lag_ms` (default 500) of sim time past the latest scan that reached ROS, so a stall in the sensor bridge pauses the world instead of leaving the robot on stale commands.
- **`--rtf` sets Gazebo's target real-time factor.** `sim.launch.py` writes it into a copy of the world file (`/tmp/kitchen_rtf<N>.sdf`). It is an upper limit: the slowest part of the loop sets the actual speed. It isn't set at run time: a `gz set_physics` call made the robot tumble at undock.

### What limits the speed

Measured on the dev machine (i5-1335U, 12 threads), robot idle on the dock:

| Setting | Real-time factor reached |
|---|---|
| default (`--rtf 1`) | 0.93 |
| `--rtf 5` | 1.45 (Gazebo waits for the next lockstep request) |
| `--rtf 5 --lockstep-ms 100` | 1.6 |
| `--fast` (rtf 10, 100 ms, no camera, release) | 1.6–2.1 |

With `--fast`, Gazebo uses about 2 cores and the two ROS bridges plus the plant about 1.5 more. What's left is the 1 ms physics step, the 1 kHz joint-state stream the plant ticks on, and the lidar and cliff-sensor rendering. A full mission adds Nav2 and SLAM on top, so expect less than the idle figure. Every 25–30 s the Gazebo→ROS bridge also stalls briefly. Lockstep makes the world wait out the stall instead of driving blind, but it costs time.

### Trade-offs

- **A longer `--lockstep-ms` means fewer round trips, but more coasting.** If the ROS side stalls, the robot coasts on its last wheel torque for up to that long: at 0.3 m/s, 100 ms is 3 cm. Keep 20 ms when you're judging cleaning precision.
- **`--no-camera` is safe for now:** no sim node uses the camera image until the Nano's vision pipeline is simulated.
- **Not reproducible yet:** runs aren't bit-for-bit reproducible at any speed, because Nav2 and SLAM run on their own threads.

### Going much faster (not done)

- **Tick every 2–5 ms instead of every 1 ms.** The firmware control loops would then run at a coarser step than on the hardware.
- **Run the plant as a Gazebo system plugin** instead of a ROS node behind two bridges. That removes most of the per-tick overhead, but it is a different architecture from ADR 0006's.
- **A machine with faster single-thread performance.** Gazebo's physics step is single-threaded.
