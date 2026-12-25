# Rice-Bot carriers variant (R 258)

`rice-bot-carriers.FCStd` (document `rice_bot_carriers`) is the single-level body of `cad/alt-single-level/` re-laid-out for
ADR 0013 "carriers": the node electronics live on perfboard carriers instead of separate boards. The single-level model
and the master are unchanged. Every script here is an adapted copy in `scripts/`.

**Status:** updated 2026-12-17 to the perfboard carrier layouts (A / B / C, `carriers_layout.json`); owner has not reviewed it. 0 unintended
interferences, all design checks pass except the four open issues (below). See `checks-report.md` (section "Perfboard update") for the stack numbers.

## What changed against the single-level model

- **Turning radius 218 -> 258** (`Params.turn_radius`; body 308.0 long x 516.0 wide; front flat at X 42, front_offset 50).
- **Every part moved** to the layout-search position (battery, bin, fan chain, caster relationships kept; nozzle duct,
  riser duct C and fan box re-derived).
- **Carriers** (named parametric envelopes, the parts `Carrier*`, `Riser_*`, `CanHub*` in the Power / Electronics / Vacuum containers, built by `scripts/cb2_perfboard.py` from the hole-level layouts): carrier A
  111.8 x 86.4 (drive + sensor DevKits, 2 SN65, 14 plugs), carrier B 101.6 x 76.2 on 4 M2 risers of 23.5 mm (power DevKit, SN65, 8 plugs), vacuum
  carrier C 86.4 x 55.9 hung from the top plate (SuperMini, SN65, 5 plugs, transistor circuit), 5-port JST-GH CAN hub. No XT30 / XT60 plug on any
  carrier. The fan FET and INA180 modules are stand-alone hung parts (`FET_Fan`, `INA180_Fan`). Heights and sizes are ASSUMED (list below).
- **Stack height** 47.2 mm board to board column (A 1.6 + 20.5, 3 mm clearance, B 1.6 + 20.5): top 72.15 vs top-plate underside 71.6, so the plate has a
  1.5 mm `StackRelief` over the power DevKit (0.95 mm clearance). The 3 mm tail pocket under A leaves a 1 mm floor in the 4 mm deck.
- **Layout note:** `result_carriers_perfboard_R258.json` is a new annealing run: ALL its group states differ from `result_carriers_R258.json`, not only
  `stack` and `carvac` (the centres compared were the same except those two). Adopting it would mean re-laying out the whole robot, so this model keeps
  the verified R 258 positions of everything else, moves the stack centre-line 2.5 mm toward +X, puts carrier C in its old slot (it fits with 0.6 to 0.8 mm
  to the fan box and duct end: the duct was shortened by 1.8 mm) and re-plans the plates. Owner decision needed (see the report).
- **USB-C power feed** for the Pi and its keep-out; CAN stubs checked at <= 300 mm cable.
- **Printed parts: 35 -> 47 bodies (+12) to keep every piece inside the 220 x 220 bed:**
  - base plate 4 -> 6 tiles (`BasePlate_RR/RC/RL/FR/FC/FL`), top plate 4 -> 6 tiles (`TopPlate_*`);
  - seam straps 7 -> 11 (`SeamStrap_1..11`);
  - bumper 3 -> 7 (`Bumper_L/LO/R/RO`, `BumperSplice`, `_L`, `_R`);
  - changed in place: `RiserDuct` (re-route, bay for the D36 regulator), `Bin`, `FanBox`, `BinHatch`, `LidarCup`, `EStopPanel`.
- **Fastening rule kept:** heat-set inserts only on often-opened joints (31 M3: 9 pillars + 12 posts + 4 cup ears + 2 riser
  lugs + 4 shoulder seats); PT self-tapping screws elsewhere (M3 53, M2.5 8, M2 28 pilots). `insert-walls-report.txt` has the wall check.

## Layout (frame `base_footprint`, mm)

- Centre: nozzle (x -38..38), lidar cup, riser, battery (x -130..-60, y -50..80) under flat duct C, bin (x -186..-134, y 24..168).
- Fan box at the left rear (y 134..214), caster at x -227.
- Right bay: Pi 4B hanging (x -40..19, y -242..-149), Jetson Nano on posts, relay and fuse in cradles, CANable edge-on.
- Rear right: lower/upper carrier stack (x -234.6..-148.2, y -94.2..17.6, top Z 72.15), power switch and charge jack.
- Left: CAN hub and vacuum carrier hung under the top plate (x -131.7..-45.3, y 78.0..133.9), Qi board (8, 171), fuse block, e-stop in the wall; FET and INA180 modules hung at (-35, 170) and (-35, 190).

## Subassemblies and drawing packages (added 2026-12-20)

The model is split into six subsystems: **Chassis, Drivetrain, Vacuum, Power, Electronics, Sensing**. In `rice-bot-carriers.FCStd` they are
`Subassemblies/Sub_<name>` (one `App::Part` each, identity placement) and **hold the real parts** (ADR 0015); there are no links and no
`Envelopes/` or `Printed/` groups any more. No position, shape, export or check changed. See "Model tree" below.
`subassemblies.json` assigns every solid (193) and every BOM item (P, B, H) to exactly one
subsystem (shared items such as screw kits, perfboard parts and connectors carry a split by quantity); guessed assignments are flagged there.
Each subsystem has an independent drawing package in [`packages/<name>/`](packages/README.md): images (iso with the rest ghosted, orthographic,
exploded), three drawing sheets with their own drawing number (RB-CHS / DRV / VAC / PWR / ELE / SEN -001..003), a subsystem BOM and
`interfaces.md` (neighbours, mounting faces, fasteners, connectors, cables). Scripts: `scripts/sub_*.py`, `scripts/sub_package.sh`. The sheet
date is the day the sheets are generated (`z_pages.py`).

**Generated images and sheets are not in git.** Every PNG, PDF and SVG (views, the six full-model sheets, the per-subsystem packages) is written to the
gitignored `cad/out/alt-carriers/` and rebuilt from the model by `python3 cad/scripts/regen.py carriers` (see that file for the steps and what each needs).
The BOM / interface text files in `packages/<name>/` stay in git.

## Model tree (ADR 0015, 2026-12-25)

```
Subassemblies/            (plain group)
  Sub_Chassis  Sub_Drivetrain  Sub_Vacuum  Sub_Power  Sub_Electronics  Sub_Sensing     (App::Part, identity placement)
    <part>  <part> ...    printed bodies, bought-part envelopes, hardware; a drive unit / the camera is one holder with its children
Reference/  KeepOuts/  Construction/  SL_Drawings/  CA_Drawings/  BOM_Print  Exploded_PartsList     (not parts, unchanged)
```

- **Six containers = six subsystems.** Select a `Sub_*` container and press `Space` (or click the eye) to show or hide exactly that
  subsystem; the others stay. Each container is shown in the saved file. Moving a part between subsystems = change its `Subsystem`
  property and run `scripts/sub_build.py` (it moves the part and what its shape depends on; a link may not cross an `App::Part`).
- **Every solid carries three properties** (property group `Part`; select the part, open the Data tab):

  | Property | Values | Meaning |
  |---|---|---|
  | `PartSource` | `printed`, `bought`, `hardware`, `assumed-envelope` | where the part comes from; `assumed-envelope` = a stand-in whose size is only assumed |
  | `Subsystem` | `CHS` `DRV` `VAC` `PWR` `ELE` `SEN` | the container it belongs to |
  | `Verified` | true / false | true only if the size comes from a datasheet or a vendor model (always false on printed parts: their size is our own design) |

  The source property is called **`PartSource` on every part**, not `Source`: `Part::Mirroring` (the right-hand mirrored parts) already owns a
  property `Source` (the object it mirrors), so one name for all keeps `obj.PartSource` independent of the object type.
- **Select parts by property, never by group name.** `scripts/sub_lib.py`: `parts(doc, source=None, subsystem=None, verified=None)` returns the
  tagged solid objects (183 objects behind the 193 solids; a filter takes one value or a list), `part_shapes(doc)` / `comps(doc)` add their
  global shapes (the right-hand drive unit is seen through `DriveUnit_R`, key `Name@DriveUnit_R`). `scripts/ca_lib.py`: `part_solids(doc, source=,
  subsystem=)` gives `(name, shape)`. Examples: every bought part of the Power subsystem that is not verified:
  `[o.Name for o in parts(doc, source=["bought", "assumed-envelope"], subsystem="PWR", verified=False)]`; every printed part: `parts(doc, source="printed")`.
- The order of `parts()` (printed first, then the others) is fixed by `part-order.json`, not by the tree, so the printed-part numbers P01.. of the BOM
  and the row order of the reports do not depend on the container; a new part not listed there follows the listed ones.
- A new part: build it, give it the three properties (`scripts/mt_props.py` shows how), run `scripts/sub_build.py`. The one-off builder scripts
  (`ca_base.py`, `ca_top.py`, ... `w_seals.py`) target the old tree and are a record, not rerunnable as is.
- Supporting objects of a part (the operands of a seal cut, a mirrored part's source) sit in the same container: FreeCAD does not allow a link
  to cross the scope of an `App::Part`, so a mirrored pair (`Bumper_L` / `Bumper_R`, `SwingArm_L` / `_R`, ...) is always in one container.

## Checks (saved file, re-run 2026-12-17)

| Check | Result |
|---|---|
| Interference (193 solids, 558 boolean pairs) | **0 unintended**, 2 intentional contacts (e-stop bushing, blower + outlet), 3 keep-out violations = open issues 1 and 2 |
| Height / scan plane | top plate Z 78.5; lidar top 95.0 under toe kick 101.6 (clearance 6.6); scan-plane clearance 5.00 mm |
| Turning circle | max radius 258.00 (inside `turn_radius`) |
| Mass / CoM / tip | 3189 g (physics), CoM (-77.6, 0.2, 48.2), 65.9 % on the wheels, tip-over 57-58 deg |
| Bin | 241 ml |
| Board mounts | 34 boards, pilot holes within 0.1 mm |
| Bed fit | 47 parts, largest `BasePlate_FC` 178 x 218 |
| validate_parts | 47 / 48 pass (`BasePlate_FC` two solids, open issue 4) |
| CAN stubs | 229 / 275 / 243 / 87 / 261 mm (all <= 300; worst margin 25 mm) |
| Airflow minimum | **FAIL** 304 mm2 at the bin inlet window vs 350 (open issue 3, 12 mm2 worse after the duct was shortened for carrier C) |

Full table, mass and mounts in `checks-report.md`; overlaps in `interference-report.md`.

## Open issues (decisions needed)

See the end of `checks-report.md`: (1) Pi port-cable keep-out hits the wall and bumper (the Pi has 105 mm, needs about
113; options: wall/bumper cable notch, rotate the Pi, smaller cable keep-out, or R about 266); (2) the USB-C keep-out, same
cause; (3) bin inlet window 304 mm2 < 350 mm2; (4) `BasePlate_FC` front deck strip is a separate island that cannot be
strapped (the wheels are in the way).

## ASSUMED values

All listed at the end of `checks-report.md`: carrier and hub sizes, all carrier part heights and masses, antenna / USB ends, USB-C
keep-out (11.2 / 14 / 20), CAN stub routing, hang height 69.1, stack height, riser 23.5 mm, relief depth, fan-module positions, caster
and stack screw lengths, hand-placed power switch and charge jack, plus the placeholders inherited from the single-level model.

## Files

- Images (1600 px, white; generated into `cad/out/alt-carriers/images/`, not in git): `iso.png`, `top-plate-hidden.png`, `top-plate-hidden-top.png`,
  `top-plate-underside.png`, `stack-closeup.png`, `stack-closeup-top.png`, `vac-carrier-closeup.png`, `hub-closeup.png`,
  `side-right.png`, `front.png`. Exploded: `exploded-main.png` (+ `-side`), `exploded-stack.png` (+ `-side`, `-top`).
- Drawings (PDF + PNG + SVG, titled R258 / 516 mm; generated into `cad/out/alt-carriers/drawings/`, not in git): `envelope-drawing`, `exploded-drawing`, `bom-sheet-1..4`.
- BOM: `exports/bom.csv`, `exports/bom.md`. Exports: `exports/stl/` (print orientation), `exports/step/`.
- Re-plan the plates after any layout change: `scripts/rebuild_plates.sh`. Shots: `scripts/ca_shots.py`; exploded views:
  `scripts/ce_explode.py`; drawings: `scripts/y_drawings.py` then `scripts/z_pages.py` (one page per call).
- Backups: `cad/backup/` (gitignored, timestamped, not deleted).
