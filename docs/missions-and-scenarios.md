# Missions and Scenarios

How a simulated mission is defined, how to change it, and how far the result can be trusted as a stand-in for a real home.

Terms used here:
- **Mission** (or **plan**): the ordered list of steps `mission_manager` executes: where to drive, when to vacuum, when to push, when to dock.
- **Scenario**: the world the mission runs in: the room, the furniture, the bowls, the rice, the dock.

Read alongside [running-the-sim.md](running-the-sim.md) (how to run it) and ADRs [0007](decisions/0007-sim-end-to-end-build.md) and [0008](decisions/0008-push-bowls.md).

## 1. The two halves

| Half | Defined by | Edited by |
|---|---|---|
| Mission | A plain-text plan file read by `mission_manager` | Hand |
| Scenario | `worlds/kitchen.sdf`, **generated** by `generate_world.py` | Edit the script, re-run it |

The plan and the world are **not linked by any code**. The plan holds world coordinates typed in by hand; if you move something in the world, nothing tells the plan. Keeping them consistent is your job (see §5).

| File | Purpose |
|---|---|
| `src/modules/ros/ros2_ws/src/ricebot_bringup/config/kitchen_mission_single_level.txt` | Plan for the single-level robot (the `sim.sh` default) |
| `src/modules/ros/ros2_ws/src/ricebot_bringup/config/kitchen_mission.txt` | Plan for the `master` two-level robot; also holds the step reference |
| `src/modules/ros/crates/mission-manager/src/main.rs` | Plan parser (`load_plan`) and the state machine |
| `src/modules/ros/ros2_ws/src/ricebot_sim/scripts/generate_world.py` | Room, cabinets, toe-kick, bowls, rice, dock |
| `src/modules/ros/ros2_ws/src/ricebot_sim/worlds/kitchen.sdf` | Generated output. Don't hand-edit |
| `scripts/sim.sh` | Spawns the robot on the dock, picks the plan, runs everything |

## 2. How a mission is defined: the plan file

One step per line. `#` starts a comment. Blank lines are ignored. The first step must be `origin`.

**Frames and units.** Coordinates are **world (Gazebo) metres**, yaw in **degrees** (0 = +X/east, 90 = +Y/north). `mission_manager` converts every pose to the SLAM map frame using `origin`, because the map frame starts at the dock ([slam.md](../planning-stack/slam.md)).

| Step | Arguments | What the robot does | Vacuum |
|---|---|---|---|
| `origin` | `x y yaw` | Declares the dock pose in the world (robot on the pad, front against it). Not an action | n/a |
| `nav` | `x y yaw` | Nav2 `navigate_to_pose` to the pose | off |
| `clean` | `x y yaw` | Same, but with the vacuum running | on |
| `lane` | `x1 y1 x2 y2` | Nav2 to the lane start, then the Nav2 controller follows the exact straight line (`follow_path`) | off, then on |
| `plunge` | `x y yaw dist` | Nav2 to the pose, then drive straight ahead at 0.06 m/s, steering onto the line, until the bumper, a wheel stall or `dist` m. Then reverse out. Sets `toe_kick_approach` | on |
| `poke` | `x y yaw back` | A `plunge` computed so the nozzle line passes over point `(x, y)`: starts `back` m short, drives `back + 0.03` m | on |
| `push` | `x y yaw dist` | Nav2 to the pose, then drive `dist` m at 0.05 m/s ignoring the bumper (a bowl is pressed against it), then back off 0.30 m | off |
| `dock` | | Return to the dock and charge. If the file ends without it, the robot docks anyway | off |

### The shipped single-level plan, in outline

1. `origin -1.825 -1.0 180`: dock on the west wall.
2. Two `nav`/`plunge` strips west of the bowls, going north under the toe-kick.
3. `push` the bowl pair 0.82 m west, over the strips just cleaned. This frees the band the body couldn't reach.
4. Eleven `nav`/`plunge` strips, 6 cm apart (nozzle capture width 70 mm, A-V12), through the freed band.
5. `push` the bowls back east from the west side.
6. `dock`.

### What `mission_manager` does with it

A 10 Hz state machine:

```
WAIT_READY → ARM → UNDOCK (reverse 0.35 m) → NEXT_STEP ⇄ {NAVIGATING, VACUUM_SPIN_UP, PLUNGE, PUSH, BACK_OFF}
          → RETURN (Nav2 to 0.40 m in front of the dock) → DOCK_APPROACH → DOCKED → DONE
          any state: e-stop → FAULT;  battery < 20 % → RETURN
```

Behaviour worth knowing before you write a plan:
- **A failed step is skipped, not fatal.** If Nav2 fails a goal, the log says `Nav2 failed on step N … skipping` and the plan carries on. A rejected goal (Nav2 still activating) is resent once a second, up to 10 times.
- **A bumper hit while navigating** backs off 8 cm and skips the step.
- **Docking** retries up to 3 times, then `FAULT: could not dock`.
- **Low battery** (default 20 %, parameter `low_battery`) abandons the rest of the plan and returns to the dock.
- **On the dock** it waits for charging, saves the SLAM pose graph and occupancy grid, then logs `MISSION COMPLETE`. That line means "docked and map saved". It does **not** mean "the rice is gone".

## 3. How the scenario is defined: the world generator

`generate_world.py` writes `kitchen.sdf`. All constants are at the top of the file.

| What | Where in the script | Current value |
|---|---|---|
| Room | `ROOM_X, ROOM_Y` | 4.0 × 3.5 m, origin at room centre, +X east, +Y north |
| Toe-kick | `TOE_KICK_H`, `TOE_KICK_D` | 101.6 × 101.6 mm (measured, owner) |
| Cabinets | `cabinet_run(...)` calls in `main()` | North run (front faces south), short east run |
| Table | `tx, ty, tw, td, th` in `main()` | 1.2 × 0.8 m, four 50 mm legs (thin lidar targets) |
| Dog bowls | `bowls = [...]`, `BOWL_R/H/MASS/MU` | Two, r 90 mm, 1 kg, μ 0.6, at (0.15, 0.99) and (0.40, 0.99). **Dynamic**, so they can be pushed. Mass and friction are ASSUMED |
| Rice | `RICE_AROUND_BOWLS`, `RICE_UNDER_TOE_KICK`, `SEED` | 30 grains 0.10–0.40 m from the bowls, 8 under the toe-kick, seed 7. Visual only (no collision) |
| Dock | one `box("dock", ...)` line | West wall, (−1.94, −1.0) |

The robot is **not** placed by the world file. `scripts/sim.sh` spawns it with `x:=-1.825 y:=-1.0 yaw:=3.14159`, which is the plan's `origin`.

### How "rice collected" is decided

`ricebot_plant` reads the grain positions out of the SDF at start-up. A grain counts as picked up when all of these hold:
- the fan is at ≥ A-V13 (50 %);
- the grain is within ±12 mm of the nozzle line (A-V14, 20 mm ahead of the axle) along the robot's heading;
- it is within half the capture width (A-V12, 70 mm) sideways.

The grain is then removed from Gazebo. There is no suction physics, no bounce or scatter, and no misses inside the capture box.

## 4. Running a different mission

```bash
scripts/sim.sh --mission /workspace/src/modules/ros/ros2_ws/src/ricebot_bringup/config/my_plan.txt
```

The path is **inside the container**. Check that a plan parses without starting the sim:

```bash
cd src/modules/ros && cargo test -p mission-manager shipped_plans_parse   # extend the test to cover a new file
```

## 5. Modifying the scenario: recipes

### A. Add or move cleaning strips
Edit the plan only. Add a `nav` to a staging point 0.2 m south of the strip, then a `plunge` along it. Keep strips ≤ 6 cm apart so the 70 mm capture width overlaps. Re-run `scripts/sim.sh`; no rebuild of the world is needed.

### B. Change the rice
1. Edit `RICE_AROUND_BOWLS`, `RICE_UNDER_TOE_KICK` or `SEED` in `generate_world.py`.
2. `python3 src/modules/ros/ros2_ws/src/ricebot_sim/scripts/generate_world.py`
3. Run `scripts/sim.sh` (it rebuilds the workspace; I did not check how the world file is installed, so confirm the run picked up the new one). The plant reads the new grain list itself.
4. **Re-plan.** The shipped plans were laid out around the seed-7 grains. A new layout needs new strip positions, or the score will drop for reasons that have nothing to do with the robot. Use grains collected ÷ *reachable* grains, not ÷ total (ADR 0007 §9: most of the mock kitchen's rice was out of reach for the body).

### C. Move the bowls, cabinets or toe-kick
1. Edit the geometry in `generate_world.py` and regenerate.
2. In the plan, update every hand-typed number that depended on it: the strip start/stop `y`, the `push` poses and distances, and the comments. Examples in the single-level plan: kick plate at y 1.2516, bowl centres at y 0.99, push distances computed from the 7 cm bowl gap.
3. Bowl pushing is sensitive: a push can close the gap between bowls but not reopen it.

### D. Move the dock
Change the `dock` box in `generate_world.py`, the spawn in `scripts/sim.sh` (`x:= y:= yaw:=`), **and** the plan's `origin`. All three must agree. The charger reports power-good only within ±4 cm of the dock pose (A-P20, placeholder). The `analyze_run.py` example in running-the-sim.md also takes the origin as arguments.

### E. Add a new room
Copy `generate_world.py` to a new script that writes a different `.sdf`. Pass it with the `world` launch argument (`sim.launch.py`, default `kitchen.sdf`), and write a new plan for it. There is a house-floor-section prototype under `scripts/house/` (work in progress, not usable yet).

### F. Change what the robot is
`--variant single_level|master` picks the footprint, Nav2 params and default plan together. A new variant needs its own plan: the body size decides which gaps are reachable.

### Checks after any change
- `MISSION COMPLETE` and exit code 0.
- The `rice N/M` count in the plant line (`scripts/sim.sh status`).
- Warnings: `grep -E 'WARN|ERROR' /tmp/pi.log` in the `pi` container. Look for `Nav2 failed … skipping` and `bumper hit`, which mean a step was silently dropped.
- Localisation error against ground truth (`analyze_run.py`).

## 6. Is the sim mission a good proxy for a real environment?

**Short answer: it is a good proxy for the robot's plumbing and geometry, and a weak one for the real task.** The headline result (37 of 38 grains, docked, 12 mm median localisation error) shows that the integrated stack works in a clean, known room. It does not predict how well the robot will find and clean rice in a real kitchen.

### What it does validate

- **One real chain:** the real CAN DBC, the real firmware logic, `can_bridge`, EKF, slam_toolbox, Nav2 and the mission state machine run together. Only the hardware is modelled (ADR 0007).
- **Geometry and reachability:** the D-shaped body against bowls and a 101.6 mm toe-kick. This found that 23 of 38 grains were unreachable (ADR 0007 §9) and led to the push-the-bowls design.
- **Integration bugs:** lockstep and stall handling, dock approach, Nav2 bond timeouts, the Qi charger that can't carry the running robot (ADR 0007 §7), the bumper not closing under the toe-kick (§11).
- **Control and docking logic** under a consistent set of assumed hardware numbers.

### Why the result is optimistic

| Gap | Effect on the proxy |
|---|---|
| **The plan is written with knowledge of where the rice is.** Strip positions were chosen from the known grain coordinates, and the one missed grain is explained as "a strip at x 0.56 would get it". | The 37/38 score is a fit to this seed, not a measure of cleaning. On a real floor the robot doesn't know where the rice is |
| **No perception.** The Nano → `/debris` → `semantic_map` → `/hotspots` chain doesn't exist in the sim (ADR 0007 §5). The vacuum turns on because the plan says so, not because rice was seen. | The hardest real problem (detecting 6 mm grains on a floor, false positives, misses, hazards like poop and socks) is not tested at all. The plan also can't re-check a spot |
| **Rice is ideal.** Grains don't move or stick, have no collision, and are removed with 100 % certainty inside a 70 × 24 mm box. | Real pickup depends on suction, nozzle gap, floor texture, grains skittering ahead of the nozzle. Capture-rate is untested |
| **The world is static, tidy and fits the plan.** One 4 × 3.5 m room, no dog, no people, no rugs, thresholds, cables, chairs moving, doors, or changing light. One flat floor with friction 1.0. | Real homes break assumptions that the plan and Nav2 make. SLAM and localisation are easy in a clean room with a few distinct features |
| **Open-loop scripted route.** A skipped step is silent, and `MISSION COMPLETE` doesn't check cleaning. | The sim can "succeed" while leaving rice behind. Check the rice count yourself |
| **Hardware numbers are assumed** (the `A-…` rows, some marked PLACEHOLDER: A-M10, A-P20, A-B02..04). Bowl mass and friction are assumed. | Results that depend on them are not meaningful until measured (ADR 0007, Consequences) |
| **Sim-specific machinery.** Lockstep gating, Nav2 bonds off, `--fast` at 2× real time. | Timing faults, CPU limits on the Pi 4 and network delays aren't represented. Runs aren't reproducible: Nav2 and SLAM threads |
| **Single runs.** Results quote one run each. | No variance. A 37/38 could be 33/38 on the next run, and no one has measured |
| **Sensor realism: not checked.** I did not review the lidar, IMU or encoder noise models in `ricebot-plant` and the Gazebo sensors for this document. | The 12 mm localisation figure shouldn't be read as a real-world number until that is checked |

### What to do to make it a better proxy

Roughly in order of value for effort:
1. **Randomise the scenario.** Generate rice from several seeds and a few bowl positions per run, and report collected ÷ reachable as a distribution. Today the plan is tuned to one layout.
2. **Stop giving the plan the answer.** Have the sim publish noisy `/hotspots` (with misses and false positives, and a detection range) and have `mission_manager` plan from those. This is the planned design (PATROL → SPOT_CLEAN) and the plan file is the placeholder for it.
3. **Make `MISSION COMPLETE` mean something.** Have `sim.sh` fail when fewer than a threshold of reachable grains were collected, or when steps were skipped.
4. **Add clutter and a moving obstacle.** A chair, a rug edge, a "dog" model that crosses the path. These test Nav2 recovery and the safety stops.
5. **Add a second world.** The house floor plan in `scripts/house/` is the intended next step: more rooms, doors and loop closure.
6. **Repeat runs and report spread.** At least 5 runs per change.
7. **Replace PLACEHOLDER rows with measurements** (see `hardware-assumptions.md`), starting with the ones the sim results hinge on.
8. **Calibrate against the real robot.** When the hardware exists, replay a simple real run (drive a lane, dock) and compare localisation error, slip and power draw with the sim.

## 7. Known gaps in the docs and code

- There is no `planning-stack/mission-manager.md` yet (listed as a planned document in high-level-design.md). This file covers the sim plan format only.
- ADR 0007 §5 names `nav`, `clean`, `plunge` and `dock`; `lane`, `poke` and `push` came later and are described in the next paragraphs and ADR 0008.
- `kitchen_mission.txt` (master variant) and the single-level plan duplicate the step reference; the reference lives in the master file's header.
- The grain-reachability script from ADR 0007 §9 is not checked in, so the reachable-grain count can't be recomputed after a world change.
