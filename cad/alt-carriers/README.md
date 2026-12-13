# Rice-Bot carriers variant (R 258)

`rice-bot-carriers.FCStd` (document `rice_bot_carriers`) is the single-level body of `cad/alt-single-level/` re-laid-out for
ADR 0013 "carriers": the node electronics live on perfboard carriers instead of separate boards. The single-level model
and the master are unchanged. Every script here is an adapted copy in `scripts/`.

**Status:** complete model, owner has not reviewed it. 0 unintended interferences, all design checks pass except four
open issues (below) that need a decision.

## What changed against the single-level model

- **Turning radius 218 -> 258** (`Params.turn_radius`; body 308.0 long x 516.0 wide; front flat at X 42, front_offset 50).
- **Every part moved** to the layout-search position (battery, bin, fan chain, caster relationships kept; nozzle duct,
  riser duct C and fan box re-derived).
- **Carriers** (named parametric envelopes under `Envelopes/Carriers`): lower and upper stack (111 x 81 perfboards on
  4 risers, modules and connectors on both), vacuum carrier hung from the top plate (69 x 51), 5-port JST-GH CAN hub,
  connectors per the ADR 0013 schedule. Their dimensions are ASSUMED (list below).
- **USB-C power feed** for the Pi and its keep-out; CAN stubs checked at <= 300 mm cable.
- **Printed parts: 35 -> 48 bodies (+13) to keep every piece inside the 220 x 220 bed:**
  - base plate 4 -> 6 tiles (`BasePlate_RR/RC/RL/FR/FC/FL`), top plate 4 -> 6 tiles (`TopPlate_*`);
  - seam straps 7 -> 12 (`SeamStrap_1..12`);
  - bumper 3 -> 7 (`Bumper_L/LO/R/RO`, `BumperSplice`, `_L`, `_R`);
  - changed in place: `RiserDuct` (re-route, bay for the D36 regulator), `Bin`, `FanBox`, `BinHatch`, `LidarCup`, `EStopPanel`.
- **Fastening rule kept:** heat-set inserts only on often-opened joints (31 M3: 9 pillars + 12 posts + 4 cup ears + 2 riser
  lugs + 4 shoulder seats); PT self-tapping screws elsewhere (M3 53, M2.5 8, M2 28 pilots). `insert-walls-report.txt` has the wall check.

## Layout (frame `base_footprint`, mm)

- Centre: nozzle (x -38..38), lidar cup, riser, battery (x -130..-60, y -50..80) under flat duct C, bin (x -186..-134, y 24..168).
- Fan box at the left rear (y 134..214), caster at x -227.
- Right bay: Pi 4B hanging (x -40..19, y -242..-149), Jetson Nano on posts, relay and fuse in cradles, CANable edge-on.
- Rear right: lower/upper carrier stack (x -234..-153, y -94..17, top Z 71.15), power switch and charge jack.
- Left: CAN hub and vacuum carrier hung under the top plate (y 80..131), Qi board (8, 171), fuse block, e-stop in the wall.

## Checks (saved file, headless re-run 2026-12-13)

| Check | Result |
|---|---|
| Interference (190 solids, 544 boolean pairs) | **0 unintended**, 2 intentional contacts (e-stop bushing, blower + outlet), 4 keep-out violations = open issues 1 and 2 |
| Height / scan plane | top plate Z 78.5; lidar top 95.0 under toe kick 101.6 (clearance 6.6); scan-plane clearance 5.00 mm |
| Turning circle | max radius 258.00 (inside `turn_radius`) |
| Mass / CoM / tip | 3187 g (BOM) / 3205 g (physics), CoM (-78.3, -0.4, 48.1), 65.6 % on the wheels, tip-over 57-58 deg |
| Bin | 241 ml |
| Board mounts | 30 boards, pilot holes within 0.1 mm |
| Bed fit | 48 parts, largest `BasePlate_FC` 178 x 218 |
| validate_parts | 47 / 48 pass (`BasePlate_FC` two solids, open issue 4) |
| Airflow minimum | **FAIL** 316 mm2 at the bin inlet window vs 350 (open issue 3) |

Full table, mass and mounts in `checks-report.md`; overlaps in `interference-report.md`.

## Open issues (decisions needed)

See the end of `checks-report.md`: (1) Pi port-cable keep-out hits the wall and bumper (the Pi has 105 mm, needs about
113; options: wall/bumper cable notch, rotate the Pi, smaller cable keep-out, or R about 266); (2) the USB-C keep-out, same
cause; (3) bin inlet window 316 mm2 < 350 mm2; (4) `BasePlate_FC` front deck strip is a separate island that cannot be
strapped (the wheels are in the way).

## ASSUMED values

All listed at the end of `checks-report.md`: carrier and hub sizes, connector and module envelopes and masses, USB-C
keep-out (11.2 / 14 / 20), CAN stub routing, hang height 69.1, stack height, riser 22.5 mm and screw hardware, caster
and stack screw lengths, hand-placed power switch and charge jack, plus the placeholders inherited from the single-level model.

## Files

- Images (1600 px, white): `images/iso.png`, `top-plate-hidden.png`, `top-plate-hidden-top.png`,
  `top-plate-underside.png`, `stack-closeup.png`, `stack-closeup-top.png`, `vac-carrier-closeup.png`, `hub-closeup.png`,
  `side-right.png`, `front.png`. Exploded: `exploded-main.png` (+ `-side`), `exploded-stack.png` (+ `-side`, `-top`).
- Drawings (PDF + PNG + SVG, titled R258 / 516 mm): `drawings/envelope-drawing`, `exploded-drawing`, `bom-sheet-1..4`.
- BOM: `exports/bom.csv`, `exports/bom.md`. Exports: `exports/stl/` (print orientation), `exports/step/`.
- Re-plan the plates after any layout change: `scripts/rebuild_plates.sh`. Shots: `scripts/ca_shots.py`; exploded views:
  `scripts/ce_explode.py`; drawings: `scripts/y_drawings.py` then `scripts/z_pages.py` (one page per call).
- Backups: `cad/backup/` (gitignored, timestamped, not deleted).
