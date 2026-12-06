# SLAM and map persistence

| | |
|---|---|
| **Status** | Draft (owner agreed 2026-12-03) |
| **Basis** | [High-Level Design §7–8](../docs/high-level-design.md#7-mapping--localization) |

## Summary
- **No separate mapping session.** The robot builds its map while it cleans. The first run starts from an empty map; every later run loads the saved map, keeps mapping on top of it, and saves it again on the dock.
- **SLAM:** `slam_toolbox`, 2D lidar scans plus the EKF odometry (`/odometry/filtered`: wheel encoders + IMU).
- **Mode:** start with slam_toolbox's normal **mapping mode, continuing from the saved pose graph**. Switch to **lifelong mode** (which also prunes old, redundant scans) only if the map gets cluttered with old furniture positions or the files grow too large. The slam_toolbox docs describe lifelong pruning as still experimental, and for one kitchen the graph stays small without it.
- **MAPPING** stays as an optional manual mode (gamepad or `explore_lite`), for example to map a new room in one go. It isn't a required first step.

## What is saved
slam_toolbox's map is a **pose graph**: every useful lidar scan, where the robot was when it took it, and the "these scans line up" constraints between them. The occupancy grid (the floor-plan picture) is drawn from it.

| File | Written by | Used for |
|---|---|---|
| `maps/home.posegraph` + `maps/home.data` | `/slam_toolbox/serialize_map` | Continuing SLAM on the next run. **SLAM can't resume from the picture, only from these.** |
| `maps/home.pgm` + `maps/home.yaml` | `/slam_toolbox/save_map` | Nav2 static layer, keep-out masks, viewing |
| `maps/hotspots.yaml` | `semantic_map` | Hotspots and hazard zones, in the same `map` frame |

All files live on the Pi's SD card. The map is a few MB.

## Save / load cycle
1. **Boot (on the dock):** slam_toolbox starts in mapping mode with `map_file_name: maps/home` and `map_start_at_dock: true`. The robot always boots on the dock, which is the first node of the graph, so slam_toolbox starts there and scan matching corrects small offsets. If there's no saved map yet, it starts empty with the dock as the origin.
2. **During the run:** new scans are added and loop closures keep the graph aligned. Moved chairs or a new bin end up in the map.
3. **Back on the dock (DOCKED):** `mission_manager` saves, in this order:
   1. serialize the pose graph;
   2. save the occupancy grid for Nav2;
   3. `semantic_map` saves `hotspots.yaml`;
   4. only then tell the power node the Pi may shut down.

## Safe saving rules
- **Atomic writes:** write each file to a temporary name, then rename it over the old one, so a power cut never leaves a half-written map. slam_toolbox writes the files itself, so the wrapper serializes to `maps/tmp/` and then renames.
- **Keep the last few versions** (e.g. `maps/history/<timestamp>/`, newest 5) so a bad run can be rolled back.
- **Don't save after a bad run:** a run that ended in FAULT, e-stop, or with localization lost doesn't save. The previous good map stays.
- **Shutdown order:** the save must finish before the power node cuts the Pi (DOCKED → deep standby). The power node waits for an "ok to power down" message, with a timeout.
- **Lost power mid-run:** that run's map updates are lost, and the last good map is used next time. That's acceptable.

## Lidar height (single-level design)
In the single-level design ([`cad/alt-single-level/`](../cad/alt-single-level/README.md)) the lidar scans at Z 83.5, below the 101.6 mm toe-kick. The map then shows the real floor-level outline: kick-plates instead of cabinet fronts, plus chair and table legs. Legs move from day to day, which is another reason to keep updating the map every run.

## To verify on the robot
- Parameter and service names (`map_file_name`, `map_start_at_dock`, `map_start_pose`, `serialize_map`, `deserialize_map`, `save_map`) against the slam_toolbox version in the `ricebot/ros` image (ROS 2 Jazzy).
- Time to serialize the map on the Pi 4B.
- Whether starting at the dock node relocalizes reliably if the robot was moved by hand while off. If it doesn't, fall back to `map_start_pose` or a relocalize-on-start behaviour.
