# Planning Stack

Mapping, localization, navigation and mission logic: how the robot decides where to go and what to do.
See [High-Level Design §7–8](../docs/high-level-design.md#7-mapping--localization).

## Planned documents
| File | Purpose |
|---|---|
| [`slam.md`](slam.md) | slam_toolbox configuration, map persistence across reboots (draft), and an RTAB-Map evaluation |
| `localization.md` | EKF (robot_localization) setup: wheel odometry + IMU fusion |
| `navigation.md` | Nav2 configuration: costmaps, planners, controller, speed limits |
| `semantic-map.md` | Debris and hazard layer, hotspot persistence, keep-out zones |
| `mission-manager.md` | Mode state machine (IDLE / MAPPING / PATROL / SPOT_CLEAN / RETURN / FAULT) |
| `spot-clean.md` | Approach planning and the vacuum on/off logic |
| `coverage.md` | (Stretch) Coverage path planning |

## Open decisions
- [ ] Mission logic: simple state machine or BehaviorTree.CPP?
- [x] Mapping mode (2026-12-03): no separate mapping session; the robot maps while cleaning and continues from the saved pose graph each run ([`slam.md`](slam.md)). MAPPING (teleop or `explore_lite`) stays as an optional manual mode.
- [ ] Nav2 controller choice for slow, precise approaches (DWB / Regulated Pure Pursuit / MPPI)
- [ ] **Toe-kick approach:** the lidar scans above the toe-kick, so it sees the cabinet face ~75 mm before the kick-plate, and the costmap would stop the robot short. It needs a special slow approach behavior using bumper contact.
- [ ] Docking direction: front-first (camera sees the dock) or reverse-in (lidar only)
- [ ] Footprint: `base_link` at the front axle center (the rotation center); a D-shaped polygon footprint, or a conservative circle of radius *r* ([ADR 0004](../docs/decisions/0004-chassis-layout.md))
