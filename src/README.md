# Source

```
src/
├── lib/                      shared crates used by more than one module (Cargo workspace)
│   ├── ricebot-can/          CAN codec generated from can-network/ricebot.dbc (dbc-codegen) · no_std
│   ├── ricebot-sim-wire/     node-sim ↔ plant socket messages + the nodes' hardware I/O structs (ADR 0006/0007) · no_std
│   └── ricebot-params/       hardware constants + assumptions (A-… IDs, docs/hardware-assumptions.md) · no_std, no deps
└── modules/                  one module per computer on the robot, each with its own Dockerfile
    ├── ros/                  Raspberry Pi 4B · ROS 2 Jazzy · Rust ROS nodes + Pi tools
    │   ├── Dockerfile
    │   ├── Cargo.toml        workspace: crates/*
    │   ├── crates/ricebot-tools/   canmon (decoded CAN monitor)
    │   ├── crates/can-bridge/      N1: CAN ↔ ROS topics
    │   ├── crates/mission-manager/ N10: arm, clean, return, dock, save map
    │   ├── crates/ricebot-plant/   sim only: the nodes' hardware models ↔ Gazebo (ADR 0007)
    │   └── ros2_ws/src/      ricebot_msgs, ricebot_description (URDF), ricebot_sim (world + bridge),
    │                         ricebot_bringup (EKF, slam_toolbox, Nav2, Rust nodes)
    ├── models/               Jetson Nano 2 GB · camera + detector · Python 3.6, no ROS
    │   └── Dockerfile
    └── firmware/             4× ESP32-C6 CAN nodes · Rust
        ├── Dockerfile
        ├── Cargo.toml        workspace: node-common + drive/sensor/vacuum/power-node
        ├── node-common/      no_std node core (NodeLogic, heartbeat, e-stop latch); `sim` feature = Linux runtime
        └── <node>-node/      no_std logic (step(now, Inputs) -> Outputs); bin = sim, talks to the plant
```

## Sharing crates between modules

Modules depend on shared crates by **relative path**, through their workspace:

```toml
# src/modules/firmware/Cargo.toml
[workspace.dependencies]
ricebot-can = { path = "../../lib/ricebot-can" }
```

Docker builds keep the same relative layout. Each module's build context is
its own folder, and `src/lib` arrives as a second, **named** build context
(`additional_contexts: lib: ./src/lib` in `compose.yaml`):

```dockerfile
COPY --from=lib . /workspace/src/lib                 # shared crates
COPY            . /workspace/src/modules/firmware     # this module
RUN cargo test && cargo build                         # path deps resolve as on the host
```

So a module image only sees its own folder plus `lib`, never the rest of the repo,
and a change that breaks a shared crate fails every image that uses it.

Every Dockerfile has two stages: **`dev`** (toolchains only) and **`build`**
(final: copies `lib` + the module in, then tests and compiles). Compose builds
the final stage and then bind-mounts `./src` over `/workspace/src`, so you
edit on the host and rebuild incrementally inside the container. The image
build uses BuildKit cache mounts for the cargo registry and `target/`, so the
named volumes (`cargo-registry`, `*-target`) start empty and the first
`cargo build` in a container downloads/compiles once.

## Services (`compose.yaml`, repo root)

| Service | Module / image | Stands in for |
|---|---|---|
| `sim` | `ros` → `ricebot/ros:jazzy` | the physical world: Gazebo Harmonic (GUI on your X display) |
| `pi` | `ros` → `ricebot/ros:jazzy` | Raspberry Pi 4B: ROS 2 Jazzy, Nav2 + docking, slam_toolbox, robot_localization, Rust (r2r-ready) |
| `jetson` | `models` → `ricebot/models:jp46` | Jetson Nano: Ubuntu 18.04 / Python 3.6 / GStreamer 1.14 / OpenCV (= JetPack 4.6 userland), mock inference |
| `drive-node`, `sensor-node`, `vacuum-node`, `power-node` | `firmware` → `ricebot/firmware` (shared) | the ESP32-C6 nodes, running node firmware as Linux binaries on `vcan0` |

### How they talk

```
                 host network namespace (all containers)
 ┌──────────┐  vcan0 (virtual CAN bus)  ┌──────┐  ROS 2 / DDS  ┌─────┐
 │ 4× nodes │◄────────────────────────►│  pi  │◄────────────►│ sim │
 └──────────┘                          └──────┘   (+ ipc:host) └─────┘
                                           ▲ UDP :5600 (detections)
                                       ┌────────┐
                                       │ jetson │
                                       └────────┘
```

- **CAN:** one host `vcan0`, the same SocketCAN API the Pi uses with the real
  CANable (`can0`); only the interface name changes.
- **ROS 2:** DDS over localhost (`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, domain 42).
- **Jetson → Pi:** UDP, as on the real direct Ethernet link.

## First-time setup (host)

```bash
sudo apt install docker.io docker-compose-v2 docker-buildx
sudo usermod -aG docker $USER        # then log out/in (or `newgrp docker`)
scripts/vcan-up.sh                   # virtual CAN bus, once per boot
xhost +SI:localuser:$USER            # let containers use your X display, once per login
docker compose build                 # ~10–15 min first time; the ros image is ~5 GB
```

## Daily use

```bash
docker compose up -d                 # start all dev containers (idle)
docker compose exec pi bash          # shell on the "Pi"
docker compose exec drive-node bash  # shell on the drive node
scripts/smoke-test.sh                # end-to-end check
docker compose down
```

Inside the containers:

```bash
candump vcan0                                   # raw CAN traffic (any container)
cargo run --bin canmon                          # decoded CAN traffic (pi)
cargo run -p drive-node                         # drive node sim (drive-node)
cd /workspace/src/lib && cargo test             # shared crates (pi or firmware)
cargo build --target riscv32imac-unknown-none-elf   # in src/lib: prove no_std still builds
ros2 launch ricebot_sim sim.launch.py          # robot in the kitchen world (sim; see modules/ros/README.md)
```

### Full chain in the kitchen (ADR 0007)

The easy way, from the host: [`docs/running-the-sim.md`](../docs/running-the-sim.md).

```bash
scripts/vcan-up.sh          # once per boot (sudo)
scripts/sim.sh --gui        # whole run with a Gazebo window; --help for options (variant, --fast, ...)
```

By hand, what the script does:

```bash
docker compose up -d sim pi drive-node sensor-node vacuum-node power-node   # node sims build + wait for the plant
docker compose exec sim bash -lc 'scripts/build.sh && source ros2_ws/install/setup.bash && \
  ros2 launch ricebot_sim sim.launch.py sim_drive:=plant gui:=false x:=-1.825 y:=-1.0 yaw:=3.14159'
docker compose exec pi bash -lc 'source ros2_ws/install/setup.bash && \
  ros2 launch ricebot_bringup robot.launch.py use_sim_time:=true can_iface:=vcan0'
```
The robot starts on the dock, undocks, cleans the plan in
`ricebot_bringup/config/kitchen_mission.txt`, returns and docks. Watch
`/mission/state`, `/sim/rice_collected`, `/sim/battery`.

## Notes and limits

- **Host networking** means one shared bus with no per-node "cable". To
  simulate pulling one node's cable, a later upgrade is a `vxcan` pair per
  container joined by `cangw` (both kernel modules are present).
- **Images are amd64** for simulation. Pi deploy builds (arm64) are a separate
  `docker buildx --platform linux/arm64` step, added later (rust.md §8.1).
- **UID/GID:** images create a `dev` user with your UID (default 1000), so files
  built in the bind mount are yours. Override with `UID=$(id -u) GID=$(id -g) docker compose build`.
- **Toolchains:** `ros` and `firmware` each pin Rust in their own
  `rust-toolchain.toml` (currently the same version); `src/lib` builds with
  whichever module is building it.
- **Flashing real boards** from a firmware container: add
  `devices: ["/dev/ttyACM0:/dev/ttyACM0"]` to that service.
