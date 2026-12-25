# Architecture Decision Records

Each significant design decision gets a short, numbered record: the context, the options considered, the decision, and its consequences. Records are not rewritten after they're accepted. When a decision changes, a new record replaces the old one.

| # | Decision | Status |
|---|---|---|
| [0001](0001-robotics-framework.md) | Robotics framework: ROS 2 (not Copper); distro Jazzy | Accepted |
| [0002](0002-compute-architecture.md) | Compute: Pi 4B runs ROS 2 Jazzy natively; Nano 2 GB does detection only (no ROS), over Ethernet/UDP | Accepted |
| [0003](0003-power-system.md) | Power: ready-made 4S LiFePO4 pack, Qi pad at a home station, deep standby, power node with Wi-Fi wake | Accepted (dock phase open) |
| [0004](0004-chassis-layout.md) | Chassis: D-shape, front drive axle, nozzle just ahead of the axle, rear ball caster | Accepted (dimensions from CAD) |
| [0005](0005-node-microcontrollers.md) | Node MCUs: ESP32-C6 on all four nodes (DevKitC-1 ×3, a small C6 board for vacuum) | Accepted |
| [0006](0006-sim-hardware-link.md) | Sim: one Rust (r2r) plant ROS node in `sim` holds the hardware models; per-node Unix sockets to the firmware sims; shared `ricebot-sim-wire` crate; lockstep with `rtf` (1× = wall clock); postcard encoding | Accepted (tick rate open) |
| [0007](0007-sim-end-to-end-build.md) | Sim end to end: IO-snapshot firmware HAL; plant ticks per free-running Gazebo step; plant models; mission plan file; Nav2 (RPP) config; Qi charger < docked load | Proposed |
| [0008](0008-push-bowls.md) | Push dog bowls out of the way: explicit `push` plan step (bumper ignored, stops on distance/stall/time); bowls pushed as a pair and put back; dynamic sim bowls | Proposed |
| [0009](0009-perception-and-object-map.md) | Perception and the object map: a second map layer for tracked objects (fixture / semi-static / movable / objective / hazard / unknown); sim detector behind the Nano's UDP packet format (oracle first, CNN later); unknown-object snapshots saved | Proposed |
| [0010](0010-mission-planning.md) | Mission planning: `identify_hotspots` and `plan_hotspot` emit the existing step list; `inspect` + replan loop; online hotspot queue scored by m² cleaned per % battery; executor reports step outcomes; probabilistic rice pickup in the sim | Proposed |
| [0011](0011-remote-inference.md) | Pluggable inference: an edge detector with swappable frame source and backend (oracle, remote, cnn, jetson); remote GPU server over HTTP; detections projected at capture time; a lost link is never "floor is clean" | Proposed |
| [0013](0013-connectors-and-joints.md) | Connectors and joints: plug anything serviced or leaving a board, sockets for modules, solder only inside carrier boards, no spring terminals in the power path | Proposed |
| [0014](0014-firmware-update-over-can.md) | Firmware update over CAN: UDS on ISO-TP from the Pi, two app slots with rollback, USB on the bench for first flash and recovery; procedure in `docs/flashing-over-can.md` | Proposed |
| [0015](0015-model-tree-by-subsystem.md) | CAD model tree by subsystem: real parts inside the six `Sub_*` containers; `Source`, `Subsystem` and `Verified` as properties on every solid; scripts filter by property, not by group name | Accepted |
