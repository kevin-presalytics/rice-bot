# Software Architecture

Software on the Raspberry Pi (ROS 2), the Jetson Nano (detector, no ROS) and the ESP32 nodes, plus perception. This is a **Rust-first** project: see [rust.md](rust.md).
See [High-Level Design §5–6](../docs/high-level-design.md#5-software-architecture-jetson).

## Planned documents
| File | Purpose |
|---|---|
| ✅ [`rust.md`](rust.md) | Language allocation, r2r choice, ESP32 Rust stack, Cargo workspace layout, build/deploy, testing |
| [`ros2-architecture.md`](ros2-architecture.md) | Draft: every ROS node, process layout, topic contract, `can_bridge` design, custom messages |
| `docker-environment.md` | ROS 2 (Jazzy, per [ADR 0001](../docs/decisions/0001-robotics-framework.md)) container on JetPack 4.6, building and deploying |
| `perception.md` | Rice and hazard detector: classical baseline, dataset, training, TensorRT |
| `camera-calibration.md` | Intrinsics and floor homography procedure |
| [`firmware-requirements.md`](firmware-requirements.md) | Draft: numbered requirements for the four ESP32 nodes, derived from the CAN protocol |
| `firmware-design.md` | Per-node Rust firmware (esp-hal + embassy): pins, tasks, PID tuning, safe states |
| `interfaces.md` | Custom ROS messages and services |

## Key principles
- The Pi sends **setpoints** only; all hard real-time loops run on the nodes.
- Every node fails safe when it loses communication.
- The same code should run on the Nano or the Orin without changes.
- Shared `no_std` crates (`ricebot-can`, `ricebot-control`) are used by both the firmware and the Pi.
- ROS-specific code stays in a thin layer; core logic is pure Rust with unit tests.
