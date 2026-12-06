# CAN Network

Physical bus design, message protocol and tools.
See [High-Level Design §4](../docs/high-level-design.md#4-can-network-design).

## Planned contents
| File | Purpose |
|---|---|
| `physical-layer.md` | Topology, cabling, connectors, termination, transceivers, bit timing |
| [`nodes.md`](nodes.md) | Draft: every device on the bus, its hardware, what it sends and receives, safe states |
| [`can-protocol.md`](can-protocol.md) | Message catalogue in readable form: IDs, byte layouts, scaling, units, rates, timeouts, bus load, decisions |
| [`ricebot.dbc`](ricebot.dbc) | **Single source of truth** for all messages (written 2026-12-05) |
| `safety.md` | Watchdog, heartbeat, e-stop and bus-off recovery behavior |
| `tools/` | DBC → Rust codegen (`dbc-codegen` → `crates/ricebot-can`); bus-load estimate, monitors and test senders live in `crates/ricebot-tools` |
| `captures/` | Sample `candump` logs for testing and debugging |

## Baseline
- CAN 2.0B, 11-bit IDs, 500 kbit/s
- Pi 4B: USB CANable 2.0 (candleLight) → SocketCAN `can0`; `can_bridge` is the only ROS node that touches CAN ([why no library](../software-architecture/ros2-architecture.md#5-why-a-custom-bridge-not-a-library))
- Nodes: 4× ESP32-C6 (drive, sensor, vacuum, power) TWAI + SN65HVD230, with Rust firmware ([ADR 0005](../docs/decisions/0005-node-microcontrollers.md))
- Codec: shared `no_std` crate `ricebot-can`, generated from `ricebot.dbc`
- Lower ID = higher priority (`ESTOP` = `0x010`)
