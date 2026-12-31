# Rice-Bot single-level alternative

`rice-bot-single-level.FCStd` is a separate copy of the master model `cad/rice-bot.FCStd`. Its document label is
`rice_bot_sl`, and the `Params` spreadsheet note A1 marks it as the single-level alternative. The master file and the
master scripts were not changed. Every script here is an adapted copy in `scripts/`.

**Status:** this is a complete phase-2 model. Every printed part is a PartDesign Body built from fully constrained
sketches and driven by `Params`, and every part is split to fit the 220 x 220 bed. All checks pass (see Checks below).
The owner has not reviewed it yet.

## Concept

The whole robot fits under a 101.6 x 101.6 mm (4 in) toe kick.

- **One level.** A base plate with an integrated outer wall carries the low parts. A 6.9 mm top plate closes the body.
  Its top face (Z 78.5) is the highest point of every part except the lidar.
- **Hanging boards.** Small boards hang upside-down on the underside of the top plate:
  - Pi 4B, on M2.5 standoffs;
  - Pololu regulators, on M2 standoffs;
  - DRV8874s, IMU, INA226, CAN boards, ESP32 nodes, Qi receiver and fan driver, in cradles with snap lips (the vacuum and
    sensor CAN boards in lip-less frames with foam tape, unchanged: owner decision pending).
- **Lidar.** The RPLIDAR C1 sits recessed in a printed cup. The cup floor (Z 49.7) sits 0.5 mm above the narrowed low
  vacuum duct, which runs between the motors. Laser plane is Z 83.5 and lidar top is Z 95.0, so there is 6.6 mm of
  clearance under the toe kick.
- **Scan plane.** Nothing except the lidar is above Z 78.5. That is 5.0 mm under the laser plane (`scan_clearance`).
- **D-shape.** The body stays inside the turning circle, with `front_offset` 50 and a flat front with a floating bumper.
- **Camera.** It mounts on the front wall of the lidar cup, looking through the bumper notch.
- **E-stop (proposal).** Mount it horizontally in the left wall, recessed. The head sits in a 42 mm wall window, with its
  face 3 mm inside the wall surface. It is mounted on `EStopPanel` (22.3 mm panel hole).
  - It cannot go flush in the top plate: head 20 + body 50 = 70 mm deep, against about 51 mm available.
  - A "lidar shadow" position does not exist: the C1 scans the full 360 degrees.

## Radius study (smallest R that fits everything with the usual margins)

The study started at R 178 (about 14 in wide), as asked, and grew R in the smallest steps that removed the blocking
items. Method:
- a 3D box/cylinder layout checker (`scratch lay_v4.py`, outline margin 5);
- envelopes kept inside R - 5;
- wall parts allowed up to R.

| R mm | Width 2R | Result | What forced the next step |
|---|---|---|---|
| 175 / 178 | 350 / 356 | does not fit | Behind the motors (x < -53), the 130 x 70 battery and the 100 x 79 Jetson Nano cannot both fit. A 2D search found 0 placements, even with only the drive units placed. |
| 181-185 | 362-370 | battery + Nano just fit | The fan box, bin, Pi and power bay no longer fit. |
| 200-210 | 400-420 | does not fit | Nano corner, Pi and power bay do not fit. The e-stop has no free radial column. |
| 214 | 428 | 1-3 mm short | Pi, Pi cable keep-out, fuse block, charger and Qi coil stick out by 1-3 mm. The e-stop overlaps the fan box. The relay overlaps the power switch. |
| 216 | 432 | 1 conflict left | The Pi cable keep-out sticks out by 1.2 mm. The relay overlaps the power-switch keep-out. |
| **218** | **436** | **fits** | Chosen. The smallest margin is the Pi port-cable keep-out, at 0.8 mm. |

After phase 2, the full solid model at R 218 has zero interferences. A few parts moved by 0.2-3 mm along the way (listed
in "What moved" below), but R did not have to grow.

## Layout (R 218, frame base_footprint)

- **Centre column, front to rear:**
  - nozzle (x 8-30) and low duct A between the motors (Z 24.95-49.2);
  - lidar cup at x -2;
  - riser at x -59..-37.6;
  - battery laid crosswise (x -130..-60, y -45..85), with the flat duct C above it (Z 60.45-71.6) leading into the bin;
  - bin (x -185..-133), which lifts out upward through `BinHatch`;
  - caster at x -185.
- **Left bay:**
  - WS7040 in `FanBox`, with the exhaust tube out of the rear-left wall;
  - the bin lobe with the filter window;
  - DC-DCs hanging over the battery's left strip;
  - e-stop in the left wall;
  - fuse block at the front left, with the sensor node hanging above it.
- **Right bay:**
  - Jetson Nano on 4 mm posts (ports facing -X), with a grille in the top plate over it;
  - CANable on its edge in a clip channel;
  - Qi receiver and fan driver hanging;
  - relay, charger, power switch and charge port at the rear right.
- **Front right, outboard of the wheel:** Pi hanging components-down, with the drive and power nodes in a double cradle
  under it.
- **Qi coil:** in a 2 mm pocket in the base plate under the bin (metal-free).

## Printed parts (35), all PartDesign Bodies

| Group | Bodies |
|---|---|
| Base plate | `BasePlate_FL/FR/RL/RR`, split at y 0, x -130 (left) and x -155 (right). Includes the outer wall, 8 wall pillars, 6 posts, wells, Nano posts, cradles, CANable channel, adapter slot, battery ribs, Qi pocket and wall openings. Each piece is 88-197 x 153-218 mm. |
| Joints | `SeamStrap_Y1-3`, `_L1-2`, `_R1-2`: under the base plate, with through pilot holes. Flush countersunk PT M3 x 10 self-tapping screws from the top. |
| Top plate | `TopPlate_FL/FR/RL/RR`, split at y 0, x -140 (left) and x -95 (right). Includes counterbored screws to the pillars, posts and cup ears; the lidar opening; the hatch rebate and opening; the Nano grille; wheel pockets; and every hanging mount. |
| Vacuum | `NozzleDuct`, `RiserDuct`, `Bin`, `FanBox`, `BinHatch`. Seals (bought EPDM foam, under `Envelopes/Seals`): `Seal_DuctBin`, `Seal_FilterLobe`, `Seal_BinRim` |
| Upper | `LidarCup` (with the camera mount), `Bumper_L/_R` (mirror), `BumperSplice` |
| Power | `EStopPanel` |
| Carried over from the master | `SwingArm_L/R`, `ArmBracket_L/R`, `ToFMount_L/R`, `BumperGuide_L/R`, `SwitchMount_L/R` |

### Fastening (owner rule 2026-12-02, `cad/design-brief.md` §4)

Heat-set inserts only where a joint is opened often; PT self-tapping screws for plastics everywhere else; snap-in cradles for
hole-less boards. Before: 85 inserts (M3 63, M2 14, M2.5 8). Now: **24 M3 inserts** and **65 PT pilot holes**.

| Kept insert (ruthex RX-M3x5.7) | Count | Why |
|---|---|---|
| Wall pillars + posts (`TopPlateInserts*` in the base plate) | 14 | The top plate comes off for every service job: all the hanging boards, the Nano, the fuse block. |
| Lidar-cup ears (`LidarCup` `EarInserts`) | 4 | The same top-plate screws go into them. |
| `RiserDuct` lugs (`LugsInserts`) | 2 | The riser has to come off to change the battery. |
| Swing-arm pivots (`ArmBracket` `PivotInsert`), bumper guide pins (`BumperGuide` `PinInsert`) | 4 | These take D4 shoulder screws, which have a machine thread (no PT shoulder screw exists); they carry the moving arm and bumper. |

- **Self-tapping screws:** PT-style thread-forming screws for thermoplastics (30° flank, EJOT PT / WN 1411 type), pan head
  (countersunk for the seam straps). Pilot hole, boss and engagement come from the screw maker's design guide (EJOT DELTA PT
  boss design: hole 0.8 d1, boss 2 d1, engagement 2 d1, hole 0.5 d1 past the tip) and live in Params: `st_k_*`,
  `st_m3/m25/m2_pilot` (2.4 / 2.0 / 1.6), `_boss`, `_wall`, `_engage`, `_hole`. The pocket features are labelled `...Pilots`.
  Pilots in thin lugs (old insert pocket + 1.2 floor) now go through the lug, so the screw engages the whole 6.9 mm.
- **Pilot counts:** M3 39 (seam straps 14, arm brackets 4, bumper guides 4, switch mounts 4, ToF mounts 4, fan box 3, nozzle duct 2,
  e-stop panel 2, bumper halves 2), M2.5 8 (Pi 4, Nano 4), M2 18 (Pololu regulators 8, bumper switches 4, caster 2, camera 4).
  `insert_walls.py` checks every pilot: wall >= `st_*_wall` and engagement >= `st_*_engage` (all pass).
- **Snap-in cradles:** the base-plate cradles of the drive/power CAN boards, the two ESP32 nodes and the Charger 25 Click got
  snap clips (`*SnapArms` + `*SnapLips`: two arms at the ends of the long axis, a 1.2 lip `clip_over` 0.5 over the board top,
  `aa_cradle_snaps.py`). The hanging cradles already had lips. Relay and fuse block keep locating cradles (products not chosen).
- **Print a pilot test coupon first:** FDM holes come out slightly small; adjust `st_k_pilot` (the guide allows up to 0.88 d1).

## Params that differ from the master

These are aliases in `Params`. Each row has a note in column D (or J for parts-table rows).

- **Size and height:**
  - `turn_radius` 218 (master 175); `toe_kick_height` and `toe_kick_depth` 101.6.
  - `sl_toe_kick_clear` 6.6; `lidar_top_z` = toe kick - clearance = 95.
  - `top_plate_t` 6.9 (= insert_len + insert_floor); `top_plate_top` 78.5; `top_plate_bot` 71.6.
  - `hang_standoff` 2.5; `hang_z` 69.1; `pi_hang_standoff` 3.
- **Vacuum path:**
  - `duct_a_top` 49.2, `duct_a_x0`, `duct_b_x0` (= battery front + 1), `duct_c_w` 90, `duct_c_bot` 60.45.
  - `bin_*_sl`, `bin_lobe_*`, `filter_win_*`, `fanbox_lobe_*`, `exh_wall`.
- **Lidar and camera:** `lidar_cup_*`, `cup_ear_*`, `cup_cable_*` (PLACEHOLDER), `m25_cbore_*`, `cam_plate_z0` -8,
  `bumper_notch_z` 43.
- **Plate splits and joints:** `seam_x_sl` (base left), `seam_x_base_r`, `seam_x_top_l`, `seam_x_top_r`, `strap_*`, `csk_d`.
- **Supports:** `pillar_1..8` (polar angles), `pillar_d`, `post_*_x/y`.
- **Mounts:** `chan_h`, `clip_t` 1.2, `clip_over`, `clip_dx`, `clip_w`, `ledge_w`, `cradle_wall`, `cradle_h`, `frame_short`,
  `batt_rib_*`, `estop_panel_*`, `estop_foot_dx`.
- **Plate details:** `wheel_top_clear`, `hatch_t`, `hatch_lip`, `gasket_t` 1.0 (installed seal = every seal gap), `gasket_free_t` 1.5, `seal_density`, `finger_d`, `nano_grille_*`.
- **Positions:** every board's `_x/_y/_z` in the parts table (e.g. `nano_org_*`, `pi_org_*`, `qi_board_*`, `ina226_y`,
  `dcdc*_x`, `estop_x` -51, `estop_axis_z` 51, `estop_face_y`).

## What moved compared with the master

| Item | Master | Single level |
|---|---|---|
| Upper deck + shell | 2 levels, shell to Z 116 | One top plate, Z 71.6-78.5. No shell: the base-plate wall is the side skin. |
| Lidar | on the deck, scan plane Z 129.2 | recessed in the cup, Z 83.5 |
| Pi, DC-DCs, DRVs, CAN boards, IMU, INA226, Qi board, fan driver | on decks and shelf | hanging under the top plate |
| Nano | under the deck | on base-plate posts in the right bay, grille above it |
| Duct | one duct over the motors | Low duct A between the motors (under the lidar), then riser, then flat duct C over the battery |
| Bin | lid on top, 154 ml | Lifts out through the top-plate hatch, 241 ml. Filter in its lobe wall. |
| Qi coil | rear | under the bin |
| Camera | own bracket on the deck | on the lidar cup's front wall |
| E-stop | in the shell top | horizontal in the left wall, recessed |
| Battery | tray with strap | Boxed in by the riser, a rear rib, a side rib, the fan shroud and duct C (foam pads). No strap. |

## Checks (all pass; last full re-run 2026-12-02 on the saved file, after the fastening change)

| Check | Result | Report |
|---|---|---|
| Height | Highest non-lidar part Z 78.50 = top plate. Lidar 95.0, which is 6.6 under the 101.6 toe kick. | `checks-report.md` |
| Scan plane | 5.0 mm between the laser plane (83.5) and the highest other part. The `ScanPlane` keep-out is empty. | `checks-report.md`, `interference-report.md` |
| Turning circle | Max radius 218.00 (wall, top plate) = turn_radius | `checks-report.md` |
| Mass / CoM / tip-over | 2776 g, CoM (-66.7, -1.4, 47.3). 64.0 % of the weight on the wheels. Tipping margin 54.6 deg (1.41 g) or more on every edge. | `checks-report.md` |
| Airflow minimum area | 541 mm² (flat duct C) vs 350 mm² in the master. Nozzle slot 300, fan outlet 400. Bin 241 ml. | `checks-report.md` |
| validate_parts | 35 / 35 pass: valid single solid, sketches fully constrained, bed fit, wall >= 1.2, holes, physics. 12 parts need supports. | `validate-parts-report.txt` |
| validate_mounts equivalent | 27 boards: PT pilot hole in a printed post at every board hole within 0.1 mm; cradle gap 0.30 on every side; snap lips at both ends of 13 hole-less boards | `checks-report.md` |
| insert_walls | 24 insert pockets, 0 below the ruthex minimum wall; 65 PT pilot holes, 0 below the EJOT minimum wall, 0 with short engagement | `insert-walls-report.txt` |
| full_interference | Every solid in the document is checked: Envelopes/ and Printed/, plus a sweep for stray objects outside them (only KeepOuts/, Reference/, Construction/, drawings and feature inputs are excluded). 105 components, 332 pairs: **0 stray solids, 0 unintended interferences**, 2 intentional contacts (see below), 0 keep-out violations (23 keep-outs). The 3 foam seals touch the parts they seal with 0 overlap. | `interference-report.md` / `.csv` |

Intentional contacts:
- **WS7040 blower and outlet stub:** they are the same bought part.
- **E-stop body and `EStopPanel`:** the 22 mm bushing passes through the panel hole; the envelope is a plain cylinder.

Keep-out pass rules: PETG may sit in the antenna and Qi metal-free keep-outs (it is RF-transparent and non-metallic).

To re-run every check headless:
`interference.py`, `t_checks.py`, `vp_headless.py`, `iw_headless.py` (see each script's header).

## Comparison with the master

| | Master (two-level) | Single level |
|---|---|---|
| Turning radius / width | 175 / 349.9 mm | 218 / 436.0 mm (front flat 424.4) |
| Length (X) | 225.0 mm | 268.0 mm |
| Height | 140.7 mm (lidar) | 95.0 mm (lidar); 78.5 for everything else |
| Fits a 101.6 mm toe kick | no | yes, 6.6 mm clearance |
| Laser plane | Z 129.2 | Z 83.5 |
| Mass | 2475 g | 2776 g (more plate and wall area) |
| CoM | (-55.5, 1.1, 54.7) | (-66.7, -1.4, 47.3): lower, further back |
| Wheel load share | 64.2 % | 64.0 % |
| Nozzle reach | 60 mm nozzle at x 20; 145 mm uncleaned to each side of the nozzle, measured to the body side | same nozzle, but 188 mm to each side (the body is 86 mm wider) |
| Airflow minimum section | 350 mm² | 541 mm² (flat duct C over the battery) |
| Bin | 154 ml, lid on top | 241 ml, lifts out through the top hatch (no tools) |
| Printed parts | 32 | 35 (4 base + 4 top plate pieces, 7 seam straps); 974 g of PETG. All fit 220 x 220. Largest: BasePlate_FR 197 x 218. |
| Pi microSD | reachable on the deck | Under `TopPlate_FR`: 6 screws, then lift the plate with the Pi on it. The card is at the plate's front-right end. |
| Nano microSD | under the deck | Remove `TopPlate_FR` + `TopPlate_RR`. The card slot is on the module, beside the heatsink. |
| CAN terminal (CANable) | deck lifted | Remove `TopPlate_RR` (4 screws). The terminal faces -X. |
| Battery | tray + strap | **Poor:** remove the top plates FL + FR, then unscrew `RiserDuct` (2 lugs, screws from below), then lift the battery. See open issues. |
| Bin | lid | Best of both: hatch, then lift out. |

## Open issues / placeholders

1. **Width.** 436 mm (R 218) is well beyond the 14 in (356 mm) wish. The battery + Nano pair alone needs R of about
   181-185. Options to bring R down:
   - a smaller battery (e.g. 2 x 65 x 65), or Nano and battery stacked by moving the battery under the top plate;
   - the Pi or the Nano removed or replaced (one computer);
   - a 2-level layout only behind the axle.
2. **Battery serviceability.** The `RiserDuct` lugs are screwed from below. A version with top-side inserts in the riser,
   or a lift-off duct C lid, would let the battery come out with only the top plates removed.
3. **PLACEHOLDER / approx values:**
   - lidar USB adapter (40 x 25 x 10 on edge);
   - C1 cable notch position;
   - charger size; Qi board; relay; fuse block;
   - SN65 / IMU / INA226 boards (unpublished hole patterns, so they use cradles);
   - camera hole pattern 21 x 12.5;
   - wheel 68 mm; springs; M2.5 ruthex dimensions.
4. **Hanging CAN boards.** `VacCAN` and `SensorCAN` hang over the motor-travel keep-out, so they have lip-less frames and
   are held by foam tape (VHB). Measure the real boards; a 3 mm thinner board would allow lips.
5. **Floor clearance.** 20.95 mm under the plate but 14.05 mm under the seam straps. Check that this is acceptable on
   rugs and thresholds.
6. **Air seals.** Three EPDM foam seals are modeled (`Envelopes/Seals`): duct C to bin, fan-box lobe to the bin filter
   window, and bin rim to hatch. Each is cut from 1.5 mm tape (`gasket_free_t`) and installed at `gasket_t` 1.0, a 33 %
   squeeze; all three gaps follow `gasket_t`. The masses are estimates (0.2 g/cm³, product not chosen). Still open:
   - The fan-box, riser and duct C tops bear directly on the top plate, with no foam gap. They need thin tape or sealant,
     or a `gasket_t` step.
   - The top-plate seam at x -140 crosses the fan-box roof.
   - The `Seal_FilterLobe` strip on the right of the window is only 1.4 mm wide.
9. **Bin wall fix (2026-12-02).** The bin's main cavity used to run to `bin_y1_sl`, which left two full-height openings in
   its +Y wall beside the lobe. Closed in `w2_binwall.py`: the bin is now 241 ml, with walls of 1.9 mm or more.
7. **Lidar scan plane.** Z 83.5 is low. Check the lidar mapping range on furniture legs and toe kicks with the owner.
8. The **e-stop recess** (head 3 mm inside the wall, in a 42 mm window) needs a usability check.

## Files

- `rice-bot-single-level.FCStd`: the model. Groups: `Printed/`, `Envelopes/`, `KeepOuts/`, `Drawings/`.
- `drawings/` (generated into `cad/out/alt-single-level/drawings/`, not in git; rebuild with `python3 cad/scripts/regen.py single-level`): each page as `.pdf`, `.svg` and `.png`:
  - `exploded-drawing` (RB-SL-DRW-001): isometric exploded view, 63 balloons (every printed part P01-P35 and the main
    bought parts), plus an item table with all 99 BOM rows. The top plate is shown **flipped** (underside up), so the
    hanging boards are visible. Every balloon arrow lands on a visible face of its own part; `y_drawings.py` checks this
    with a ray test.
  - `envelope-drawing` (RB-SL-DRW-002): top, front and right views plus an iso. It shows width, length and height, the
    lidar scan plane, the toe-kick line, the R218 turning circle, the CoM, track, wheelbase and ground clearances. Every
    value is measured on the model.
  - `bom-sheet-1..3` (RB-SL-DRW-003).

  Page contents are built headless by `scripts/y_drawings.py` (hidden-line SVG, the master's approach; no cosmetic
  vertices) and placed on the A3 TechDraw pages under `Drawings/` by `scripts/z_pages.py`. The PNGs are made with
  `pdftoppm -r 110`.
- `exports/`: `bom.csv`, `bom.md`, `print-list.md`, `stl/` (35, in print orientation), `step/` (35 parts + assembly).
- `images/` (generated into `cad/out/alt-single-level/images/`, not in git): `iso.png`, `iso-top-plate-hidden.png`, `top-plate-hidden.png`, `top-plate-underside.png`.
- `scripts/`, in build order:
  1. `a_prune`, `b_params`, `c_layout`, `d_params2`, `e_params3`;
  2. `f_vacuum`, `g_params4`, `h_params5`, `i_params6`, `j_baseplate`, `k_params7`, `l_topplate`, `m_params8`;
  3. `n_parts`, `o_params9`, `p_bumper`, `q_params10`, `r_params11`, `s_print_props`, `u_params12`, `w_seals` (seals, leftover gaskets removed), `w2_binwall`, `w3_refresh`;
  4. checks: `interference`, `t_checks`, `validate_parts` / `vp_headless`, `insert_walls` / `iw_headless`, `physics_report`;
  5. outputs: `x_bom`, `y_drawings`, `z_pages`, `e_export`, `v_vis`, `v_shots`.

  Helpers: `sl_lib.py` (loads the master sketch helpers), `bk.sh` (backup, then run).
