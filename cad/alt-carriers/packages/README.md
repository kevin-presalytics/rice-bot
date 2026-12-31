# Subsystem drawing packages (carriers variant R 258)

The carriers model is split into six functional subsystems. Each has its own package here, so a subsystem can be reviewed, printed,
bought and assembled on its own. **The model geometry is unchanged**: the subassemblies are the six `App::Part` containers `Subassemblies/Sub_<name>` in
`rice-bot-carriers.FCStd`, which hold the real parts (ADR 0015; no links), every part keeps its position, and the exports, interference check and physics are the same.

| Subsystem | Folder | Drawing numbers | Solids | Printed | Mass (BOM) | What is in it |
|---|---|---|---|---|---|---|
| Chassis | [`chassis/`](chassis/) | RB-CHS-001..003 | 36 | 34 | 1045 g | base plate (6 tiles), top plate (6 tiles), 11 seam straps, bumper (7 pieces) + guides + springs, switch mounts, their fasteners |
| Drivetrain | [`drivetrain/`](drivetrain/) | RB-DRV-001..003 | 29 | 4 | 498 g | 2 drive units (motor, gearbox, hub, wheel), swing arms, springs, arm brackets, caster, DRV8874 modules |
| Vacuum | [`vacuum/`](vacuum/) | RB-VAC-001..003 | 30 | 5 | 391 g | nozzle duct, riser duct, bin, hatch, fan box, blower + outlet + driver, filter, seals, carrier C, fan FET and current sense |
| Power | [`power/`](power/) | RB-PWR-001..003 | 42 | 1 | 796 g | battery, charger, Qi coil + board, relay, fuse block, e-stop + panel, INA226, 5 V regulators, carrier B + risers |
| Electronics | [`electronics/`](electronics/) | RB-ELE-001..003 | 40 | 0 | 296 g | Raspberry Pi, Jetson Nano, CANable, carrier A, CAN hub, harness / cables |
| Sensing | [`sensing/`](sensing/) | RB-SEN-001..003 | 16 | 3 | 161 g | lidar + adapter + cup, camera, IMU, 2 ToF + mounts, bumper and wheel-drop microswitches |

Totals: 193 solids, 47 printed parts, 3188 g in the six packages (physics report: 3189 g). The full BOM (`exports/bom.csv`, 3171 g) lists the
lot items (header strips, perfboard discretes, connectors) as quantity 1 with the mass of one piece; the packages count every modeled piece, which
accounts for the 17 g difference. Items that are not modeled (cables, wire, fuses, tape) are counted in the subsystem that uses them.

## The model tree and the properties

Each part carries three properties (property group `Part`): `PartSource` (`printed` / `bought` / `hardware` / `assumed-envelope`; named `PartSource`
and not `Source` because `Part::Mirroring` already owns a property `Source`), `Subsystem` (`CHS` `DRV` `VAC` `PWR` `ELE` `SEN`) and `Verified`
(true only for a datasheet or vendor-model size). The container of a part is the one of its `Subsystem`.

- **Toggle a subsystem in the GUI:** select `Sub_<name>` in the tree and press `Space`; exactly that subsystem disappears or appears, the others stay.
- **Filter in a script:** `exec(open("cad/alt-carriers/scripts/sub_lib.py").read())`, then `parts(doc, source="printed", subsystem="VAC")` (any combination;
  values or lists; `verified=False` for the stand-ins that still need a real size). `part_shapes(doc)` gives the global shapes.
- Full description: `../README.md`, section "Model tree".

## Contents of a package (`packages/<subsystem>/`)

`bom.*` and `interfaces.*` are in git here. The images and sheets are **generated, not committed**: they are written to `cad/out/alt-carriers/packages/<subsystem>/{images,drawings}/` by `python3 cad/scripts/regen.py carriers`, so they always show the current model.

| File | What |
|---|---|
| `images/iso-highlight.png` | isometric, this subsystem coloured, the rest of the robot ghosted |
| `images/iso-only.png`, `top.png`, `side-right.png`, `front.png` | the subsystem alone, isometric and orthographic (top; side from -Y; front from +X), fitted to the part |
| `images/exploded.png`, `exploded-side.png` | exploded view of this subsystem |
| `drawings/views-drawing.*` | sheet RB-xxx-001: third-angle views + iso with the bounding box dimensions (PDF, PNG, SVG) |
| `drawings/exploded-drawing.*` | sheet RB-xxx-002: exploded isometric with balloons and the item table |
| `drawings/bom-sheet-N.*` | sheet RB-xxx-003: the subsystem BOM |
| `bom.csv`, `bom.md` | the subsystem BOM (item numbers are those of the full BOM in `exports/bom.csv`; shared items give this subsystem's share) |
| `interfaces.md`, `interfaces-contacts.csv` | the neighbouring subsystems: mounting faces and close fits measured on the model, fasteners across the joint, connectors, cables, keep-out hits |

Title block of every sheet: subsystem name, drawing number, date of issue 2026-12-20, revision A.

## Where the assignment comes from

`../subassemblies.json` maps **every solid and every BOM item (P, B, H)** to exactly one subsystem (items shared by several, such as the screw
kits, the perfboard parts and the connectors, carry a split by quantity). `scripts/sub_manifest.py` writes it and asserts that nothing is
unassigned or duplicated; the rules are in `scripts/sub_lib.py` (each guessed assignment is marked there and in the JSON as `guessed`).
Parts the owner's list did not name, and so a judgement call to confirm: bumper return springs (Chassis), wheel-drop microswitches (Sensing),
lidar USB adapter (Sensing), DRV8874 motor drivers and swing-arm springs (Drivetrain), e-stop panel (Power: a mount, not structural),
foam tape (Chassis), floor-light LED strip (Sensing), buzzer + LED (Electronics), NTC thermistors and bulk capacitors (Power), the wire set
(Electronics), the carrier A-B joint screws (Power).

## Rebuild

All scripts are in `../scripts/`; run them from the worktree root with FreeCAD (MCP RPC server) open on this worktree's `rice-bot-carriers.FCStd`.

```bash
python3 tools/fc.py cad/alt-carriers/scripts/x_bom.py              # full BOM data (or headless freecadcmd)
python3 tools/fc.py cad/alt-carriers/scripts/sub_manifest.py       # subassemblies.json (asserts)
python3 tools/fc.py cad/alt-carriers/scripts/sub_build.py          # the six App::Part in the model (then save)
freecadcmd cad/alt-carriers/scripts/sub_geom.py                     # contacts between subsystems (about 2 min, headless)
cad/alt-carriers/scripts/sub_package.sh all                        # images, sheets, BOMs, interfaces.md (or one code: DRV)
```

If the document open in FreeCAD is not named `rice_bot_carriers` (another worktree's copy is open under that name), set the name once in the
FreeCAD Python console: `import builtins; builtins.RB_DOC = App.ActiveDocument.Name`; the scripts read `RB_DOC`.
