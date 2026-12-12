# ADR 0009 — Perception and the Object Map

| | |
|---|---|
| **Status** | Proposed (owner asked for the capability 2026-12-06; every choice below needs review) |
| **Date** | 2026-12-06 |
| **Affects** | New: a sim detector ("Nano sim"), `semantic_map` (Rust, Pi), an unknown-object image store. Changed: `generate_world.py` (more object types, rice patches), `ricebot-plant` (pickup probability, see ADR 0010). Related: [ADR 0002](0002-compute-architecture.md), [slam.md](../../planning-stack/slam.md), [high-level-design §7, §9](../high-level-design.md) |

## Context

The sim mission (see [missions-and-scenarios.md](../missions-and-scenarios.md)) assumes the robot knows where everything is and where the rice is. The plan file is hand-written in world coordinates. That is good for hardware validation but skips two things the real robot needs:
- It must start with no map, and keep improving the map on later runs.
- It must know what the objects in the map are, because the right behaviour differs: a wall can be driven along, a chair may be elsewhere next run, a dog bowl can be pushed, and rice is the goal.

What already exists:
- **Geometry:** `slam_toolbox` can build a map from nothing, save and reload its pose graph, and keep extending it on later runs (slam.md). It has no object knowledge. Stale obstacles can linger in the occupancy grid after furniture moves; lifelong mode prunes them but is documented as experimental, and I have not tested it here.
- **Sim camera:** mounted and bridged to `/camera/image_raw` (single-level: 120° horizontal FOV, 1280×720, 15 Hz, 58 mm high, 10° down). Nothing consumes it.
- **Interface:** ADR 0002 puts detection on the Jetson Nano, which runs no ROS. It sends small detection packets (class, confidence, pixel box, timestamp) over UDP; `vision_bridge` on the Pi publishes `/detections`. Raw images never leave the Nano.

Constraints found by reading the sim's camera parameters (my arithmetic, not measured):
- A 7 mm grain at 0.3 m is about 9×3 px. The design doc says the detector is trained on **patches** of rice, so the sim must render patches.
- The nearest visible floor is about 4 cm ahead of the camera (about 7.6 cm ahead of the axle). The nozzle line (2 cm ahead of the axle) is outside the view. A strip can only be checked after the robot has passed it.
- The lidar scans at 83.5 mm, so it sees legs and kick plates but not 60 mm bowls (ADR 0008).

## Decision

### 1. Two map layers in one frame

| Layer | Owner | Holds | Persisted as |
|---|---|---|---|
| **Geometry** | `slam_toolbox` | Pose graph, occupancy grid | `maps/home.posegraph/.data`, `home.pgm/.yaml` (slam.md) |
| **Objects** | `semantic_map` | Tracked objects with category, pose and history | `maps/objects.yaml`, plus image files |

Both are in the `map` frame, which starts at the dock. `slam_toolbox` stays the source of truth for localisation. Objects never feed back into SLAM.

### 2. Object categories

| Category | Meaning | Examples | Planner treatment |
|---|---|---|---|
| `fixture` | Permanent | Walls, cabinets, kick plates, the dock | Obstacle; part of the costmap |
| `semi_static` | Moves between runs, not during one | Chairs, table, bins | Obstacle; position expected to drift, so confirm by lidar on each run |
| `movable` | The robot may re-position it | Dog bowls, balls, toys | Obstacle by default; may be pushed (ADR 0010) |
| `objective` | What the mission removes | Rice, kibble, crumbs | Hotspot source |
| `hazard` | Never touch | Dog poop, cables, socks | Keep-out zone |
| `unknown` | Not classified with enough confidence | Anything under the threshold | Treated as an obstacle; images saved |

- **A class table gives the initial category.** Observed behaviour then overrides it. An object that was in the same place for N runs and then moves is demoted from `fixture` to `semi_static`.
- **Unknown beats wrong.** A low-confidence detection stays `unknown` rather than taking its best-guess class.
- **Thresholds** (accept, review, ignore) are tunables. Initial values are ASSUMED and need tuning against the detector.

### 3. Object record

| Field | Notes |
|---|---|
| `id` | Stable across observations and runs |
| `class`, `category`, `confidence` | Best class so far; category per §2 |
| `pose`, `covariance` | Map frame; for a footprint rectangle, centre and extent |
| `first_seen`, `last_seen`, `n_obs` | Run and time |
| `moves` | Count of confirmed position changes between runs |
| `images` | References to saved frames (unknowns only for now) |
| `home_pose` | For `movable` objects: where they were at the start of the run, so they can be restored (ADR 0010) |

### 4. Projecting detections onto the map
- A detection's floor position comes from the **bottom centre of its pixel box**, with the camera mount (from `robot.yaml`) and a flat-floor assumption. Height is not recovered.
- The robot pose at the frame's timestamp is `map→odom` ∘ `odom→base_footprint`. Time-stamped detections need chrony sync between the Pi and Nano (ADR 0002).
- **Association:** all of a frame's detections are assigned to tracks at once (Hungarian algorithm), gated by category, Mahalanobis distance (99 %) and a maximum reach. Each track takes at most one detection per frame. Unmatched detections start new tracks; confirmed rice and movable tracks missed repeatedly while in view are dropped.
- **Position:** a Kalman filter per track (static object, small random walk). One sighting's uncertainty grows steeply with range, mostly along the line of sight, so close views dominate. The pixel, tilt and heading noise figures are ASSUMED.
- **Reconciliation** (about once a second): tracks that cannot be told apart and were never seen together are merged. A movable object that vanishes and a new one of the same class that appears within 1.5 m are treated as one, keeping its id and home. Objects reloaded from an earlier run start with raised uncertainty and are retired if looked at and not found. Not done: moving stored objects when SLAM corrects the map.
- **Lidar confirmation** applies to `fixture` and `semi_static` objects tall enough to be scanned. Bowls and rice are below the scan height and are camera-only.

### 5. Unknown-object snapshots
- **Trigger:** a detection with confidence between the *ignore* and *accept* thresholds, or a track that stays `unknown`.
- **Saved:** the full frame, the crop, and a metadata file (time, pose, camera pose, box, scores, track id). One save per track per N seconds, with a disk cap that evicts the oldest.
- **Where:** on the Nano in the real robot (raw images never cross the network). In the sim, the sim detector writes to a mounted folder.
- **Not done now:** upload to a cloud service, cloud labelling, and retraining. The metadata keeps what that pipeline will need, so adding it later needs no change to what is saved.

### 6. The sim detector ("Nano sim")
A separate process, outside ROS in spirit, that reads `/camera/image_raw` and the Gazebo scene and emits **the same UDP packets** as the real Nano. In two stages, behind the same packet format:

| Stage | What it does | Why |
|---|---|---|
| **A. Oracle with noise** | Projects true object poses into the camera, applies field of view, range, occlusion and a confidence model with misses and false positives | Lets everything downstream (`semantic_map`, ADR 0010) be built now, without training anything |
| **B. CNN** | A model trained on labelled Gazebo frames | Exercises the real detection path and the low-confidence/unknown flow |

- **Recommended:** A first, then B. The owner has not yet confirmed this.
- **Training data for B is free:** Gazebo knows each model's name and pose, so labelled boxes come from projection with no hand labelling. The world needs more object types first (§7).
- **Sim-to-real gap:** a model trained on Gazebo images tests the pipeline, not real-world accuracy. Real detection quality needs real photos; the unknown-image store is the start of that dataset.

### 7. Changes to the scenario
- **Rice as patches**, not single 7 mm boxes: grain clusters of a size the camera can resolve, rendered as one visual per patch and tracked per grain by the plant as now. Patch size and grain count per patch are ASSUMED.
- **More objects:** chairs, a ball, a toy, a rug edge, a bin. Categories assigned per §2.
- **Object states per run** can be randomised from a seed (positions of semi-static and movable objects), so a second run in the same world shows what changed.

### 8. First run from an empty map
- **Exploration is required.** The robot undocks with an empty map and needs a frontier explorer (`explore_lite` or a small Rust one; open question) before it can find hotspots.
- **Later runs** load both layers, localise at the dock (slam.md), and use the object layer to decide where to go (ADR 0010).

## Not done / open

- **Detector choice:** A then B is recommended but not confirmed.
- **Persistence format** for `objects.yaml` (YAML vs SQLite) and history depth.
- **Moved-object handling:** how long to keep an unseen `semi_static` object before dropping it from the costmap.
- **Dynamic objects** (the dog, people): not tracked as objects. They need a stop-and-wait rule in the safety layer.
- **Cloud upload and retraining:** deferred by the owner.
- **Lidar and sim noise models:** not reviewed for this ADR.
- **Camera blind spot at the nozzle:** accepted for now; verification happens after the pass (ADR 0010).
- **Compute on the real Nano 2 GB:** detection, snapshot saving and the UDP link all have to fit; not measured.

## Consequences
- `semantic_map` becomes a real component, not a hotspot list. It is the one new always-on node.
- The Nano-facing packet format must be specified before either stage is built (`software-architecture/interfaces.md`, per ADR 0002).
- The sim gains an object-and-image pipeline that stays useful on the real robot: only the detector behind it changes.
