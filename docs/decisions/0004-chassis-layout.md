# ADR 0004 — Chassis Layout: D-Shape, Front Drive Axle, Nozzle Just Ahead of the Axle

| | |
|---|---|
| **Status** | Accepted (dimensions to be finalized in CAD) |
| **Date** | 2026-11-29 |
| **Affects** | [High-Level Design](../high-level-design.md) §3.1, §9; [Component Selection](../../hardware/component-selection.md) §5, §10, §13; `cad/`, `planning-stack/` |

## Context

Requirements from the owner:
- A cheap vacuum: a narrow (~60 mm) nozzle, no brush roll, no side brush.
- **Nothing protrudes from the body.**
- **The front of the robot reaches under a cabinet toe-kick**, and the nozzle gets close to the kick-plate. Suction only reaches debris within a few mm of the nozzle opening, so the *nozzle* itself must get there, not just the body.
- **No stairs** on any floor the robot runs on.

## Options considered

| Option | Result |
|---|---|
| Round body, axle at center, nozzle protruding ~100 mm | Rejected by the owner (protrusion) |
| Round body, axle at center, nozzle just ahead of the axle | The nozzle stops ~105–125 mm from a kick-plate and never gets under the toe-kick |
| Round body, axle at center, nozzle in a low front nose next to a front caster | Reaches, but aims less precisely, and needs a front caster with the weight shifted forward |
| **D-shape, drive axle at the front, nozzle just ahead of the axle** ✅ | Reach, a stable floor gap and precise aiming at the same time |

## Decision

- **Drive axle near the front**, ~40–60 mm behind a **flat front face**.
- **Body shape: a "D".** The rear is an arc **centered on the drive axle**, and the flat front's corners are also within that radius. The robot rotates about the middle of its axle, so this makes **the whole body fit inside its own turning circle**: it can turn in place anywhere, including next to walls.
- **The nozzle** (~60 mm wide) sits on the centerline **just ahead of the axle**, ~25–40 mm behind the front face. The **duct passes between the inner ends of the two motors** to the fan and bin behind the axle.
- **Rear ball caster** (trails stably when driving forward).
- **Center of mass just behind the axle** (the battery right behind it), putting ~60–70% of the weight on the drive wheels for traction.
- **Low front section:** everything within ~75 mm of the front face (wheels, motors, nozzle, bumper) stays under the toe-kick height. The lidar, camera mast, e-stop and tall parts sit further back. Measure the toe-kick to set this.

### Size

The parameters are the turning radius *r* (axle center to the rear arc) and the front offset *d* (axle to front face, ~50 mm):

- length ≈ *d* + *r*
- maximum width ≈ 2*r*, with front corners at ±√(*r*² − *d*²)

A starting point of *r* ≈ 175 mm gives **~225 mm long × ~340 mm wide**. That's less floor area than a Ø330 mm round body, so the rear stacks vertically on two decks. Final values come from the CAD layout.

## Consequences

- **Reach:** head-on to a cabinet, the nozzle ends up ~25–40 mm from the kick-plate, under the toe-kick. Debris touching the kick-plate itself is still out of reach, because of the bumper and the nozzle's wall thickness.
- **Floor gap:** with an axle-to-caster wheelbase of ~150 mm, a 10 mm threshold under the caster tips the nozzle down by ~2–3 mm. **Check the gap (target 3–5 mm) on the bench.**
- **Navigation:**
  - `base_link` is at the axle center (the rotation center), with a D-shaped polygon footprint.
  - Because the body fits inside its turning circle, a circular footprint of radius *r* is a safe, conservative alternative.
- **Toe-kick approach:** the lidar scans above toe-kick height and sees the cabinet face ~75 mm before the kick-plate, so getting under needs a special slow approach that relies on the bumper (`planning-stack/README.md`).
- **Cliff sensing:** there are no stairs, and the wheels are only ~50 mm behind the front, which leaves little stopping distance. The owner confirmed there are no small drops either, so the robot keeps **two front-corner cliff sensors** as cheap insurance. Wheel-drop switches stay, to detect when the robot is lifted.
