# ADR 0008 — Pushing Dog Bowls Out of the Way

| | |
|---|---|
| **Status** | Proposed (owner asked for the behaviour; details need review) |
| **Date** | 2026-12-05 |
| **Affects** | `mission-manager` (`push` plan step, `Push` state), `ricebot_sim/scripts/generate_world.py` (dynamic bowls), `ricebot_bringup/config/kitchen_mission.txt` |

## Context

The rice-grain analysis of the kitchen runs (ADR 0007 §9) found that 23 of the 38 grains can't get under the nozzle with the bowls in place:
- The bowls are 7 cm apart and 7 cm from the cabinet front.
- The body is 35 cm wide.

About 15 of those 23 sit between or behind the bowls. The owner asked for the robot to push the bowls out of the way.

## Decision

1. **The robot moves objects only through an explicit `push` step.**
   - `push x y yaw dist`: Nav2 takes the robot to the pose with the vacuum off. The robot then drives straight ahead `dist` m at 0.05 m/s, steering onto the step's line, and backs off 0.30 m (enough to turn on the spot clear of the pushed bowl: the first single-level run wedged itself between a bowl and the kick plate at 0.10 m).
   - While pushing, the bumper is ignored, because the bowl keeps it pressed.
   - The push stops on distance, on a wheel stall reported by the drive node (the bowl is stuck or something is behind it) or on a timeout.
   - The drive firmware needs no change: it never stopped on the bumper; only the mission manager reacts to the bumper.
2. **The bowls are pushed as a pair, then put back.**
   - The robot can't fit between the bowls, so it pushes bowl 1 sideways into bowl 0 and moves both 0.70 m west.
   - It then cleans the freed band with north–south strips 6 cm apart, up to and under the toe-kick.
   - It then pushes them back east from the other side.
   - A push can close the gap between the bowls but can't reopen it. Bowl 0 returns to its spot, and bowl 1 ends up 7 cm west of where it started, touching bowl 0.
3. **The cleaning before the push covers the strips the bowls will be pushed over.** The west-side strips run first, then the bowls are pushed onto them.
4. **Sim bowls are dynamic models.**
   - Mass is 1 kg, ASSUMED: a steel bowl plus food or water.
   - Bowl–floor friction is 0.6, ASSUMED: a rubber rim on vinyl or wood.
   - Pushing both takes about 12 N, well within the drive's traction and stall torque (~58 N at stall, A-M05/A-W01).
   - These values are environment assumptions, not robot hardware, so they live in `generate_world.py` and not in `ricebot-params`.

## Not done / open

- **No perception of the bowls.** The lidar scans at 12.9 cm and the bowls are 6 cm tall, so the lidar can't see them; the push poses are hand-written in the plan. On the robot, the poses would come from the Nano's detections (semantic map). Re-finding a bowl after a push needs that too.
- **Restoring the bowls exactly** needs a separate push to reopen the gap, or the owner accepting the touching pair.
- **Spills and tipping** of a full water bowl aren't modelled (Gazebo has no liquid). The slow 0.05 m/s push and the low contact point (the bumper at 2–6 cm on a 6 cm bowl) are the mitigation.
- **When not to push:** pushing should be skipped when the dog is at the bowl. That needs perception and a rule.
- **Owner choices:** whether pushing is acceptable at all, how far bowls may be moved, and whether they must be restored exactly.
