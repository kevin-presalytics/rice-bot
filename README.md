# Rice-Bot

A small autonomous robot that finds and vacuums up the rice the dog leaves on the floor. It's a learning project covering CAN, ROS 2, SLAM, embedded control and computer vision, written **Rust-first** (firmware and custom ROS 2 nodes).

| | |
|---|---|
| ![Exploded view of the robot, Rice-Bot R258](docs/assets/design-exploded-drawing.png) | ![The robot with the top plate lifted off](docs/assets/design-iso.png) |
| **Design:** exploded-assembly drawing from the CAD model ([`cad/`](cad/alt-carriers/README.md)) | **Design:** inside the robot, top plate lifted off |
| ![The simulated kitchen from above](docs/assets/sim-kitchen-overhead.png) | ![The robot's camera in the simulated kitchen](docs/assets/sim-robot-camera.png) |
| **Simulation:** the Gazebo kitchen from above ([`docs/running-the-sim.md`](docs/running-the-sim.md)) | **Simulation:** what the robot's camera sees |

<sub>These four pictures are regenerated from the current design and sim by `scripts/update-readme-assets.py` (see [`AGENTS.md`](AGENTS.md)).</sub>

Start with the [High-Level Design](docs/high-level-design.md), then the [Rust Software Architecture](software-architecture/rust.md).

| Folder | Contents |
|---|---|
| [`docs/`](docs/) | System-wide design docs (the high-level design) and [decision records](docs/decisions/) |
| [`hardware/`](hardware/) | Component selection, BOM, electrical and power design |
| [`cad/`](cad/) | Mechanical design: chassis, mounts, vacuum nozzle, enclosures |
| [`software-architecture/`](software-architecture/) | Jetson/ROS 2 software design, perception, firmware structure |
| [`planning-stack/`](planning-stack/) | Mapping, localization, navigation, mission/behavior logic |
| [`can-network/`](can-network/) | CAN bus physical layer, message protocol, DBC file, tools |
| [`docs/running-the-sim.md`](docs/running-the-sim.md) | How to run the simulated robot in the kitchen (`scripts/sim.sh`), including faster than real time |
| [`src/`](src/) | All source code: shared crates in `src/lib`, one module per computer in `src/modules` (`ros`, `models`, `firmware`), each with its own Dockerfile. Dev/sim containers: `compose.yaml` |
