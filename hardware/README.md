# Hardware Selection

Choosing components, the bill of materials (BOM), and the electrical and power design.
See [High-Level Design §3](../docs/high-level-design.md#3-hardware).

## Planned documents
| File | Purpose |
|---|---|
| ✅ [`component-selection.md`](component-selection.md) | Trade studies: lidar, camera, motors, motor driver, vacuum motor, battery, MCU |
| [`battery-and-charging.md`](battery-and-charging.md) | Battery, charging and home-station (wireless charging) requirements |
| ✅ [`bom.md`](bom.md) | Parts list with quantities, links and costs |
| `power-budget.md` | Current draw per rail, battery runtime estimate, fuse sizing |
| `electrical.md` | Wiring diagram, connectors, grounding, e-stop circuit |
| [`wiring/`](wiring/) | **Wiring diagrams (draw.io, 9 pages, with a code-module index) + pin map** for every node, transceiver, the Pi and the Jetson. Proposed 2026-12-01. |
| `datasheets/` | Datasheets for selected parts (or links to them) |

## Open decisions
Proposed answers are in [component-selection.md](component-selection.md) (draft v0.1).
- [x] Compute: Pi 4B as the main ROS 2 computer + Jetson Nano **2 GB** for detection only ([ADR 0002](../docs/decisions/0002-compute-architecture.md))
- [x] Build a custom differential-drive base, not a hacked Roomba (decided by the "CAD from scratch" goal)
- [x] Drive: JGB37-520 + custom sprung mount
- [x] Lidar: RPLIDAR C1, on top ~60 mm behind the axle; no under-sofa requirement
- [ ] Camera: IMX219 CSI, ~100–120° FOV, on the Nano (proposed)
- [ ] Vacuum motor: BLDC blower or brushed 12 V (bench test in Phase 4)
- [x] Battery and charging: ready-made 4S LiFePO4 pack, Qi pad at a home station, power node ([ADR 0003](../docs/decisions/0003-power-system.md))
- [ ] Home station build phase: v1 or later
- [x] CAN transceivers: TI SN65HVD230 breakouts (3.3 V); remove the 120 Ω resistor except at the bus end
- [x] CAN node MCU: **ESP32-C6 on all four nodes** (DevKitC-1 ×3, a small C6 board for vacuum); the C3 lacks a pulse counter, and STM32 was considered ([ADR 0005](../docs/decisions/0005-node-microcontrollers.md))
