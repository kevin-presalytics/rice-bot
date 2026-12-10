# ADR 0012 — Compact single-level variant without the Jetson Nano

| | |
|---|---|
| **Status** | Not pursued (owner, 2026-12-09): removing the Nano only gets R 218 to about R 204, so the single-level design keeps the Nano. Study kept for reference |
| **Date** | 2026-12-09 |
| **Affects** | `cad/` (a new variant, copied from `cad/alt-single-level`), the camera path, the power tree. Builds on [ADR 0011](0011-remote-inference.md); amends [ADR 0002](0002-compute-architecture.md) and [ADR 0004](0004-chassis-layout.md) for this variant only |

## Context

ADR 0011 moves inference off the robot. If the Nano is never fitted, the robot loses a 100 × 79 × 28 mm board, its fan keep-out, its 5 V converter and the CSI ribbon run to it.

The single-level variant (`cad/alt-single-level`) needs **R 218 mm (436 mm wide)**. Its own radius study says the battery and the Nano were the pair that blocked a smaller radius, and that the Pi, the fuse block and the e-stop were pushed out to the sides because there was no room inboard. The two-level master is R 175 (350 mm).

## What removing the Nano frees

- The 100 × 79 mm right-bay footprint, plus its fan air keep-out and the top-plate grille.
- `D36V50F5_B`, the Nano's separate 5 V converter (ADR 0002, E3), and the Nano's load switch.
- About 150 g. Runtime and docked standby (ADR 0002, C3) also improve, but the Nano's power draw is not in the repo as a measured number; do not quote one until it is.

## What it adds

- **The camera has to go to a computer that remains: the Pi.** The Pi 4B has a CSI port, so the IMX219 can plug straight in. The Pi then JPEG-encodes frames and posts them to the Orin (the edge process of ADR 0011 moves to the Pi). **Unverified:** the Pi's CPU headroom next to Nav2 and slam_toolbox, and the Wi-Fi latency. Measure on the Pi before relying on it.
- The robot cannot detect anything when the network or the Orin is down. The stale-vision stop in `mission-manager` already handles this.
- The ribbon is shorter (the Pi is closer to the camera than the Nano was), which is good.

## How small can R get? (estimate, not a layout)

A coarse area check, calibrated against the existing study. Base-level footprints behind the wheels (battery 130 × 70, bin 52 × 144, blower 70 × 70, fuse block, charger, relay, e-stop, ducts, caster) add up to roughly 38 000 mm². The Nano adds about 8 000 mm². The existing study found fits only above R ≈ 214, which means about 87 % of the available area is usable in practice. Without the Nano the same rule gives **R ≈ 200 mm (400 mm wide)**. That is a 9 % cut, not the 20 % needed to reach the master's R 175.

Hard floors, from the existing model:
- The wheels reach y ±145 mm and x ±34, so no body can be smaller than R ≈ 150, plus a margin.
- R 175 needs about 20 % less base-level demand than this single-level layout has, even after the Nano goes.

## Options

| | Change | Expected R | Cost |
|---|---|---|---|
| **A** | Remove the Nano and re-lay the single level: Pi inboard where the Nano was, fuse block and e-stop pulled in | ~200 (400 mm) | Smallest change, keeps the 101.6 mm toe-kick fit |
| **B** | A, plus a smaller battery (for example 2 × 65 × 65 mm cells; capacity and runtime fall) | ~185–190 | Less runtime; needs a battery decision (ADR 0003) |
| **C** | A, plus a raised rear deck behind the axle only (two levels at the back, one in front) | ~175–180 | Taller rear; the toe-kick limit still applies to the front only; more parts |
| **D** | Start from the two-level master (R 175) and drop the Nano there | below 175 possible | Not single level; the master has no toe-kick fit |

## Owner constraints (2026-12-09)

- **Single level only.** A raised rear deck (C) or the two-level master (D) is rejected: the extra height behind the axle hurts manoeuvring around toe kicks. The robot's own height limit is not the issue, the shape is.
- Camera on the Pi's CSI port; option A chosen as the starting point.

> **Correction (2026-12-09).** The first searches let the e-stop jump to the right side with its head pointing inward and no outline test, so the numbers below (202, 200, 198) are not valid. After the fix (left wall only, head on the outline, body inside) the corrected results are: full battery and bin R 204 (best of 5 seeds; the others 206 or stuck at 218), flat boards allowed to hang or sit on the floor R 206 (best of 3). The battery/bin sweep was not rerun, so treat its numbers as unconfirmed; the conclusion that stacking does not help still holds.

## Layout search results (`cad/scripts/layout-search`, boxes only, no walls or ducts)

| Battery (Y length) | Bin | Smallest R that fit (best seed) |
|---|---|---|
| 130 mm (modelled pack) | 241 ml | 202 |
| 100 | 241 ml | 200 |
| 85 | about 154 ml | 198 |
| 70 | about 120 ml | 198 |

Seeds differ by about ±4 mm. A smaller battery and bin buy about 2 %, so option B is not worth its runtime loss. Capacity here is only a volume ratio (assumed proportional); no cell layout was checked. What sets the floor below R 198 was not identified: the extreme case (near-zero battery and bin) did not converge because of the search's own linking rules.

### Stacking flat boards (owner: a second level is allowed only if it stays under the toe kick)

The usable band between the base-plate top and the top-plate underside is about 46 mm (z 25 to 71, from the model). The battery, blower, relay, e-stop and bin are 35 to 45 mm tall and cannot be stacked. The flat boards (charger, drive and power nodes, CANable, fuse block, sensor node, Qi receiver) total about 70 cm² and were allowed to sit on the floor or hang from the top plate (`search.py --level-z`). Six seeds: best R 204, five stuck at 216-218. No gain over R 202, and the search is noisy. The blocker at R 202 was the fan box (a tall, wall-hugging part), not a flat board. Vertical stacking of boards is therefore not the lever; the tall vacuum parts are.

## Open questions for the owner

1. Which option, or what target radius? (14 in is R 178.)
2. Camera on the Pi's CSI port, or a USB camera on the Pi? (CSI is shorter and cheaper; USB is easier to reposition.)
3. Is a smaller battery acceptable (option B)?

## Next steps once the owner chooses

1. Copy `cad/alt-single-level` to `cad/alt-single-level-no-nano` and delete the Nano, its posts, grille, fan keep-out and `D36V50F5_B`.
2. Re-run the radius search with the real envelopes (the old scratch checker is not in the repo, so rebuild it as `cad/scripts/layout_search.py`), then lower `turn_radius`.
3. Rebuild the plates and walls with the `cad-modeler` agent; rerun interference, `t_checks`, mounts and insert-wall checks.
4. Update the BOM, the power tree, the PiCamera wiring and the sim's `robot.yaml` footprint for the variant.
