# CAD / Mechanical Design

Chassis, mounts and the vacuum mechanism.
See [High-Level Design §3.1](../docs/high-level-design.md#31-platform).

## Planned contents
| Item | Purpose |
|---|---|
| `chassis/` | Base plate(s), wheel and caster mounts, layout of components |
| `vacuum/` | Nozzle, ducting, debris bin, optional side brush |
| `mounts/` | Lidar mast, camera bracket (fixed height and tilt for the homography), Jetson and PCB mounts |
| `bumper/` | Front bumper and microswitch mounting |
| `exports/` | STL and STEP files for printing or sharing |
| `drawings/` | TechDraw page templates only. Generated sheets and views go to the gitignored `out/` (`python3 scripts/regen.py main`) |

## Design constraints (from the HLD)
- **D-shaped body** ([ADR 0004](../docs/decisions/0004-chassis-layout.md)): a flat front ~40–60 mm ahead of the drive axle, and a rear arc centered on the axle (the body fits inside its turning circle). Start at ~225 mm long × ~340 mm wide
- Narrow (~60 mm) nozzle on the centerline **just ahead of the axle**, ~25–40 mm behind the front face; 3–5 mm floor gap; nothing protrudes. The duct runs between the inner ends of the motors to the fan/bin behind the axle.
- Rear ball caster; center of mass just behind the axle (~60–70% of the weight on the drive wheels)
- **The front section must fit under a cabinet toe-kick** (measure: typically ~100 mm high × 75 mm deep), so the lidar, camera mast and e-stop sit further back
- The lidar needs an unobstructed 360° view above the highest component
- The camera is **rigidly** mounted, angled down at the floor 20–60 cm ahead
- Easy access to the battery, e-stop and debris bin

## Tooling
- [x] **FreeCAD 1.1.3**, driven by hand and through the FreeCAD MCP server (`tools/freecad-mcp`, used by the `cad-modeler` subagent). Conventions (mm, ROS `base_footprint` frame, `Params` spreadsheet, PartDesign bodies for printed parts, envelope solids for bought parts) are in `.claude/agents/cad-modeler.md`.
- Master layout file: `cad/rice-bot.FCStd`; backups in `cad/backup/` (not committed): one is made before every scripting operation, and backups are deleted only after the owner reviews and confirms the change
- Commit native files plus STEP/STL exports; keep large binaries under Git LFS

## Fastening (owner rule 2026-12-02, `design-brief.md` §4)
- **Heat-set inserts (ruthex RX-M3x5.7) only on joints opened often:** shell lugs and posts (16: the shell comes off for any service), upper-deck pillars (10: the deck lifts off to reach the electronics), swing-arm pivots and bumper guide pins (4: shoulder screws, removed to change springs). 30 in total (was 102: M3 83, M2.5 8, M2 11).
- **Everything else: PT-style self-tapping screws for plastics** (30° thread, EJOT PT / WN 1411 type) in printed pilot holes. Pilot 0.8 d1, boss 2 d1, engagement 2 d1, hole 0.5 d1 deeper than the screw tip, from the EJOT DELTA PT boss design ([flyer, archived](https://web.archive.org/web/20180107215627/http://www.ejot.co.uk:80/medias/sys_master/images/h61/hae/8882564104222/EJOT-DELTA-PT-english-Flyer.pdf)). Params `st_k_*` (factors) and `st_m3_* / st_m25_* / st_m2_*` (pilot 2.4 / 2.0 / 1.6). Pocket features are labelled `...Pilots`. 71 screws: M3 45, M2.5 8, M2 18, plus 10 for the drill-to-suit pads. Print a pilot test coupon first (FDM holes come out undersize).
- **Hole-less boards snap in:** two snap arms (`cradle_wall` thick, `clip_w` wide, 0.3 `fit_clear` from the board) with a `clip_hook_t` lip `clip_hook` 0.5 over the board top (features `<Board>SnapArms` / `<Board>SnapLips`). Tie slots stay as an optional backup.
- Scripts: `scripts/selftap-build/` (shared with the single-level model). Checks: `insert_walls.py` (insert walls + pilot wall and engagement), `validate_mounts.py` (pilot sizes, snap lips).

## Status (2026-12-01): first-pass assembly complete
- `rice-bot.FCStd`: full assembly, Params-driven, 32 printed parts. All parts pass `scripts/validate_parts.py`, and the full check suite passes (`scripts/README.md`).
- Exports in `exports/`: print-oriented STLs, STEP files for each part and the whole assembly, `physics/components.json` (simulation handoff: links, joints, inertias), and `print-list.md` (parts + hardware).
- Notes, check results and open issues: `layout-notes.md` (see "Stage 3 / Final").
- Spec: `design-brief.md`. Vendor models: `vendor/`.
