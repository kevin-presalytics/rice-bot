# ADR 0010 — Mission Planning: from "clean the kitchen" to a Step List

| | |
|---|---|
| **Status** | Proposed (owner asked for the capability 2026-12-06; every choice below needs review) |
| **Date** | 2026-12-06 |
| **Affects** | New: a planner crate (`identify_hotspots`, `plan_hotspot`, a cost model), a mission supervisor with an online hotspot queue. Changed: `mission-manager` (reports step outcomes, accepts steps while running, new `inspect` step), `ricebot-plant` (pickup probability). Depends on: [ADR 0009](0009-perception-and-object-map.md). Builds on: [ADR 0007 §5](0007-sim-end-to-end-build.md), [ADR 0008](0008-push-bowls.md), [missions-and-scenarios.md](../missions-and-scenarios.md) |

## Context

Today a mission is a plan file written by hand around known rice positions (`kitchen_mission_single_level.txt`). `mission_manager` runs it open loop: a failed step is skipped, and `MISSION COMPLETE` means "docked", not "clean". That is useful for hardware validation but has no way to turn a goal into steps, or to react to what happened.

The planner should also keep updating as new hotspots appear, and choose work to maximise area cleaned per battery used (§6).

The goal is a layer that takes a high-level objective such as "clean the kitchen" plus the object map (ADR 0009) and produces the step list the executor already understands. It then checks the result and fills gaps.

## Decision

### 1. Layers

```
 objective ("clean the kitchen")
        │
        ▼
 identify_hotspots(map, objects)  ──►  hotspots: list of rectangles (x, y, w, h, priority)
        │
        ▼
 plan_hotspot(hotspot, map, objects, footprint)  ──►  steps: nav / plunge / lane / push / inspect …
        │
        ▼
 mission_manager (executor)  ──►  Nav2, drive, vacuum    ──►  step outcomes, camera result
        │                                                          │
        └──────────── supervisor: replan the hotspot from what remains ◄─┘
```

- **The step vocabulary is the interface.** `plan_hotspot` emits the steps the executor already runs (`nav`, `clean`, `lane`, `plunge`, `poke`, `push`, `dock`), plus `inspect`. The plan text format stays as the serialised form, so every generated plan can be saved, read and replayed. The shipped hand-written plans become test fixtures for the planner.
- **The planner is a plain Rust crate** with no ROS dependency, so it can be unit-tested against synthetic maps. A thin ROS node wraps it.
- **Mission types sit above this.** "Clean the kitchen" is one objective; new capabilities (for example "patrol the hotspots", "check the dog's bowl") are new objectives over the same two functions.

### 2. `identify_hotspots`
- **Input:** the object layer and the geometry map for the named region.
- **Output:** rectangles in the map frame with a priority.
- **Sources of hotspots:**
  1. detected `objective` objects (rice patches), clustered and padded;
  2. remembered hotspots from earlier runs (for example around the dog's bowls), decayed over time;
  3. an optional coverage sweep of a region, for a full clean.
- **Region:** "the kitchen" needs a region definition. A named polygon in `maps/` is simplest. How rooms are named and drawn is open.

### 3. `plan_hotspot`
- **Input:** a hotspot, the geometry map, the objects and the robot footprint (`robot.yaml`).
- **Output:** an ordered step list that covers the hotspot.
- **Passes:** parallel strips spaced less than the capture width (70 mm, A-V12; the shipped plans use 60 mm), oriented to suit the obstacles. Plunges are used where the hotspot extends under a toe-kick.
- **Reachability** is computed with the footprint against the costmap and object footprints, using a margin. Cells the body can't reach are reported as *unreachable* rather than silently dropped. (The check from ADR 0007 §9 isn't checked in; this replaces it as a tested function.)
- **Moving objects.** If a `movable` object blocks reachable cleaning, the planner may add a **move**: a `push` to clear it, the passes over the freed area, and a push back. Rules, initially:
  - only `movable` objects are pushed;
  - push direction and distance are chosen from free space, and the object's `home_pose` is recorded first;
  - pushing a pair that touches is allowed (ADR 0008); a push can close a gap but not reopen it, so exact restoration is not promised. The owner has not decided whether touching-pair restoration is acceptable (open in ADR 0008).
  - never push toward `fixture`, `hazard` or `unknown` objects, or when a push would leave an object where it blocks the dock path.
- **Pre-cleaning of the push path** is planned as in the shipped plan: clean the strips a bowl will be pushed over before pushing it onto them.

### 4. Verification and adaptation
- **New step `inspect x y yaw`:** go to a pose with the vacuum off, look at the hotspot with the camera, and return the remaining `objective` detections.
- **Where to look from:** the camera cannot see the nozzle line, and the nearest visible floor is about 7.6 cm ahead of the axle (ADR 0009). An `inspect` pose must be far enough back to see the strip. Backing out of a plunge already faces the strip just cleaned.
- **Loop:** after the passes, `inspect`. If objective detections remain in the hotspot, the supervisor calls `plan_hotspot` again on the remaining area, up to a retry limit, then marks the hotspot *incomplete* with the leftover recorded.
- **Order of operations at a hotspot:** clean → inspect → (replan and clean again) → restore moved objects → inspect again if a restore crossed a cleaned strip → done.
- **Executor reporting:** each step returns *succeeded*, *skipped* (with the reason: Nav2 failed, bumper hit, stall) or *failed*. Today skips are only logged. The supervisor must see them to replan. The executor also needs to accept new steps while running rather than loading one file at start.
- **Mission result** becomes more than "docked": hotspots completed, incomplete and unreachable, and objects moved and restored.

### 5. Sim support
- **Imperfect pickup:** the plant gives each grain in the capture box a pickup probability **per pass**, drawn once when the grain enters the box and again only on a later pass, with a seeded random number generator. A failed grain stays in the world, so the camera still sees it.
  - Default probability is ASSUMED (for example 0.85 per pass); it should depend on speed and fan once those are measured.
  - The seed is recorded with the run, so a failure can be replayed.
- **Scoring changes:** `sim.sh` should report collected ÷ reachable, skipped steps, and hotspots left incomplete, and fail the run when a threshold is missed, rather than relying on `MISSION COMPLETE`.
- **Repeat runs:** randomised scenario seeds (ADR 0009 §7), with the spread reported over several runs, not a single result.

### 6. Replanning on the fly, and what the planner optimises

**Objective (owner, 2026-12-06):** maximise **hotspot area cleaned (m²) per % of battery consumed**.

How I propose to apply it (not yet confirmed):
- **A ratio picks the next job; a budget decides when to stop.** Taken alone, a ratio is maximised by doing one small, dense hotspot beside the dock and nothing else. So the mission goal is: *maximise total area cleaned, subject to the battery budget* (capacity minus the reserve in A-P08 minus the cost of getting home). Ranking candidates by area per battery % is then the standard greedy choice for that budget problem.
- **What counts as area:** each candidate's value is `area × P(success) × priority`, where `P(success)` comes from the pickup probability and past results. Area is credited as *cleaned* only once `inspect` confirms it (§4). Area that was attempted but not confirmed doesn't count when scoring a run.
- **Cost:** expected battery % to reach the hotspot, clean it, inspect it, and get home afterwards. A candidate is only eligible if `cost + return-to-dock cost ≤ remaining − reserve`.
- **Choice rule:** the next job is the eligible candidate with the highest `value / cost`. If none is eligible, return to the dock.

**Cost model.** Battery use is estimated as energy divided by pack energy, using the assumed rows in [hardware-assumptions.md](../hardware-assumptions.md):

| Term | Source | Note |
|---|---|---|
| Pack energy | A-P01 × A-P02 = 12.8 V × 6 Ah = 76.8 Wh | 1 % ≈ 0.77 Wh. Both ASSUMED |
| Always-on load | A-P14…A-P17: 5 + 6 + 1 + 2 = 14 W | Paid for every second, so slow plans cost battery even with the vacuum off |
| Fan | A-V03: 58 W at full speed; A-V10 default 70 % | Power at 70 % isn't in the table. Take it from the plant model, and from HV-10 later |
| Drive | Plant motor model | Not stated in the assumptions table; read from sim logs |
| Time | Path length ÷ speed (0.30 m/s travel, 0.06 m/s plunge, 0.05 m/s push) | Plus spin-up, inspect and recovery allowances |

- **The estimate is calibrated, not trusted.** The planner logs predicted vs. actual battery % per hotspot (extending `run.csv`), and the coefficients are fitted from sim runs and later from real ones.
- **Use energy, not the battery readout, as the meter.** An LFP pack's voltage curve is flat, so a % from voltage is coarse. The sim plant counts charge exactly, which is optimistic. The real robot's SoC estimate is unknown until HV-11/HV-12; the planner's own energy estimate is reconciled with it.

**Online replanning.** The plan is a queue of candidate hotspots that is rescored as the map changes, rather than a list fixed at the start.
- **Triggers:**
  - a new `objective` detection (ADR 0009), including while travelling between hotspots with the vacuum off;
  - a hotspot finishing, or a step being skipped or failing;
  - `inspect` finding leftovers;
  - a `movable` or `semi_static` object found in a new place;
  - the battery estimate dropping below plan.
- **New hotspots are merged** with overlapping or adjacent ones. A hotspot detected near the current path costs little and can be inserted at once.
- **Decision points, not mid-motion.** The executor exposes safe points (between steps, and at the start of a hotspot). Plunges are atomic. **A push is never interrupted:** the planner either finishes it, or restores the object first, because abandoning a displaced bowl leaves the room changed.
- **Pre-empting a hotspot in progress** happens only when a candidate's ratio beats the remaining part of the current one by a margin, after a switching cost. Without that, the robot can thrash between two similar hotspots.
- **Executor interface:** it takes a queue it can reorder, cancels the active Nav2 goal at a decision point on request, and reports where it is. This extends the step-outcome change in §4.
- **Exploration** (going to look at unseen areas) is not scored by this ratio, because unseen rice has no known area. See Not done.

**Sim scoring** reports m²/% per run next to total area cleaned and area left. To show the optimiser helps, compare it with two baselines on the same seeds: the fixed-order plan, and nearest-first.

### 7. Build order (each step runnable in the sim)

| Step | Deliverable | Depends on |
|---|---|---|
| 1 | Pickup probability and executor step outcomes | none |
| 2 | Planner crate: `plan_hotspot` for a rectangle with fixed obstacles; reproduces the shipped strips as a test | none |
| 3 | `identify_hotspots` from a hand-fed object list | 2 |
| 4 | Sim detector A, `semantic_map`, object layer (ADR 0009) | 1 |
| 5 | `inspect` and the replan loop | 1, 2, 4 |
| 6 | Move-object planning (push and restore) | 2, 4 |
| 7 | Cost model, logging of predicted vs. actual battery %, and m²/% scoring in `sim.sh` | 1, 2 |
| 8 | Online queue: rescoring, merging, decision points, pre-emption | 5, 7 |
| 9 | First run from an empty map with exploration | 4 |
| 10 | Sim detector B (CNN) and snapshot flow | 4 |

Steps 1–3 and 7 need no perception and can be built first. The cost model (7) comes before the online queue (8) so that the queue has something to optimise.

## Not done / open

- **Objective details:** the ratio is the owner's choice; the budget constraint, verified-area credit, priority weighting and switching margin in §6 are my additions and need review.
- **Exploration vs. exploitation:** when to leave known hotspots to look for new ones. The ratio can't value unseen area. A simple rule (explore when the queue is empty and battery remains) is the first candidate.
- **Cost coefficients** are ASSUMED until calibrated against sim runs, and then against the real robot (HV-10, HV-11, HV-12).
- **Hotspot region definition** and how rooms are named.
- **Coverage vs. hotspot cleaning:** whether a full sweep is ever scheduled, and how it relates to priorities.
- **Planner optimality:** ordering hotspots (travel time), battery budget and a stop-and-resume rule when the battery is low. First version: nearest-first, with the existing low-battery return.
- **Replan limits:** the retry count per hotspot and what "incomplete" does to the next run's priority.
- **Pushing:** owner choices carried over from ADR 0008 (whether pushing is acceptable, how far, whether to restore exactly) and the rule for not pushing when the dog is at the bowl.
- **Behaviour trees:** the high-level design suggests a state machine first and possibly BehaviorTree.CPP later. This ADR keeps the state machine as the executor and does not decide that.
- **Real-robot accuracy:** how well strips line up on the real floor will decide the strip spacing; the 60 mm spacing comes from the sim and an assumed capture width.

## Consequences
- The planner needs a battery cost model, and its calibration against sim and real runs becomes part of the work.
- The plan file stops being the source of the mission and becomes its output. Hand-written plans remain useful as regression tests.
- The executor gains an interface (step outcomes, incoming steps) that the supervisor depends on. That is the one change to `mission_manager` that everything else relies on.
- The sim can finally score cleaning quality, not just whether the stack runs.
