# 0013. Connectors and joints

Status: **Proposed** (2026-12-13): a draft for the owner's design review; nothing here is decided until the owner confirms each choice.

## Context

The wiring diagrams (`hardware/wiring/`) show about 300 pin-to-pin wires, but name a connector for only a few of them. The docs fix:

- the battery connector (XT60);
- the CAN and 5 V logic bus (JST-GH 4-pin, pre-crimped);
- the USB, Ethernet and CSI cables;
- rule E1 in `hardware/component-selection.md`: crimped, locking connectors, correct gauge, strain relief, and **no spring contacts anywhere in the power path**.

Everything else is open: motor and encoder leads, the module-to-board joints inside each node, the sensor and bumper leads, the fan and LED branches, and the power-distribution joints (star ground, converter in/out, relay, fuses, e-stop, switch).

A robot that vibrates, is opened for bin and nozzle service, and is built by hand once needs a rule, not a case-by-case choice.

## Ratings used

All ratings below are **recalled from the vendors' published series data and must be checked against the datasheet of the exact part and wire gauge before ordering** (project rule: do not estimate constants). Currents come from `docs/hardware-assumptions.md`.

| Load | Current | Source |
|---|---|---|
| Drive motor, each | 2.3 A stall (0.12 A no load) | A-M06, A-M04 |
| DRV8874 | ~2.1 A continuous, 6 A peak | component-selection §8 |
| Blower WS7040 | 4.8 A max; breaker CB1 trips at 5.0 A | A-V02, A-V15 |
| Vacuum rail fuse | 15 A (F2); LED strip on the rail side | bom 6.14 |
| 5 V converters | 5.5 A (Pi, Nano), 2.8 A (logic) | bom 6.8, 6.9 |
| Main pack path | well above 20 A (switch rated >= 20 A) | component-selection §9 |

| Connector family | Rating (verify) | Locking | Typical use here |
|---|---|---|---|
| XT60 | ~30 A | friction, polarised | battery, fan branch trunk |
| Molex Micro-Fit 3.0 | ~5-8 A per circuit, wire dependent | latch | motors, converter outputs |
| JST-XH 2.5 mm | ~3 A | friction, polarised | encoders, bumpers, small loads |
| JST-GH 1.25 mm | ~1 A | latch | CAN + 5 V bus (decided) |
| Screw terminal 5.08 mm | ~15 A | screw | star ground, fuse and relay joints |
| Ring lug on a stud | high | screw + washer | star ground alternative |
| Dupont / pin header | ~1 A, no lock | none | **bench only, not on the robot** |
| Lever nut (Wago 221) | ~32 A | **spring clamp** | **excluded by E1 in the power path** |

## The rule (proposed)

1. **Plug anything that leaves a board or an enclosure, or that gets serviced.** Motors, bumpers, cliff sensors, the fan, the bin side, the Qi coil, the battery, the switches. A cable that is soldered at both ends breaks at the joint under vibration and cannot be swapped.
2. **Socket every module that can fail or be replaced.** ESP32 boards, DRV8874 carriers, SN65HVD230, INA226, the charger click board: on female headers on a carrier board, not soldered in.
3. **Solder only permanent joints inside a node carrier board:** passives (dividers, pull-ups, gate resistors), the 2N7002 and AO3400 transistors, and wire-to-pad joints, always with strain relief (clamp, hot glue or tie-down point within 15 mm).
4. **Power path (pack, 12.8 V rails, star ground): crimped, locking connectors or screw terminals or ring lugs. No solder-only joints, no spring terminals (E1).**
5. **Connector is chosen by the current, with at least 2x margin on continuous current**, and by *polarisation*: no two connectors on one robot may be mateable with each other if they carry different things.
6. Every connector in the wiring generator gets a `conn` field so the diagram and `pins.md` show it.

## Proposed schedule

| # | Wire group | Current | Proposed joint | Why / notes |
|---|---|---|---|---|
| 1 | Pack to main wiring | pack | **XT60** (decided) | |
| 2 | Pack sense/NTC leads | mA | **JST-XH 2-pin** | pack-side lead, serviceable |
| 3 | Main switch, e-stop, relay | up to 20 A | **crimped quick-connect or ring lug** on the part's tabs, locking | the parts come with tabs. Not Dupont |
| 4 | Fuse block | per branch | **blade fuse block with screw terminals** | |
| 5 | Star ground point | sum of returns | **screw-terminal bus bar or a ring-lug stud** | lever nuts are excluded by E1 |
| 6 | 12 V motor rail to the two DRV8874 | 2.3 A each | **Micro-Fit 2-pin** to the drive node | the DRV8874 VIN has a screw terminal on some carriers: use it if present |
| 7 | DRV8874 to motor | 2.3 A stall | **Micro-Fit 2-pin or JST-XH 2-pin** (XH if the leads are <= 22 AWG) | the motors are in the swing arm, so this is a flexing cable: strain relief |
| 8 | Encoder (A, B, 3V3, GND per motor) | mA | **JST-XH 4-pin** | separate from the motor power connector. If the motor comes with its own 6-pin harness (to verify against the purchased part), use the mating plug instead |
| 9 | Blower trunk (VAC + GND) | 4.8 A | **XT60 or Micro-Fit 2-pin** | removable with the bin. Decide with CAD |
| 10 | Blower U/V/W (3-phase) | 4.8 A | **keep the driver board's own connector**; extend with the matching plug | the blower and driver board come as a pair: verify |
| 11 | Blower PWM, tach, EN | mA | **JST-XH 3-pin** | |
| 12 | LED floor light | < 1 A | **JST-XH 2-pin** | |
| 13 | Buck converters, in and out | 5.5 A | **screw terminals on the board, or a Micro-Fit pigtail** | the Pi's 5 V feed is a separate open question (see below) |
| 14 | CAN bus (5 V, H, L, GND) | < 1 A | **JST-GH 4-pin** (decided) | |
| 15 | Sensors: IMU (SPI, 7 wires), ToF x2 (I2C+XSHUT) | mA | **JST-SH or JST-GH** (Qwiic/Stemma-style) cables, one per sensor | the IMU is rigid-mounted: its cable must not pull on it |
| 16 | Bumper switches, wheel-drop, wake button | mA | **JST-XH 2-pin** | |
| 17 | Qi receiver | up to ~1.5 A | **JST-XH 2-pin or Micro-Fit** | |
| 18 | Pi to CANable, lidar, gamepad | USB | **USB cables** (decided by the parts) | add strain relief and a retention clip for the CANable |
| 19 | Pi to Nano | Ethernet | **short patch cable** | |
| 20 | Nano camera | CSI | **FFC with the latch** | fix the ribbon so it cannot pull on the latch |
| 21 | Inside a node: module to carrier | signal | **female headers** (rule 2) | |
| 22 | Inside a node: dividers, pull-ups, gates | signal | **solder** (rule 3) | |

## Options considered

| Option | Verdict |
|---|---|
| A. Plug everything (including module-to-carrier signal wiring) | Most serviceable, but dozens of connectors, each a failure point, and needs space the chassis does not have |
| **B. The rule above: plug at boundaries and for anything serviced; sockets for modules; solder only inside the carrier boards** | **Recommended.** Matches E1 and the CAD fastening rule (serviced joints are removable, the rest is fixed) |
| C. Solder everything, plug only the battery and the bus | Cheapest and smallest, but no way to swap a motor, the fan or a sensor without a soldering iron; flexing cables break at solder joints |

## Open questions for the owner

1. Option B (recommended), A, or C?
2. Motor and fan: Micro-Fit (more current, bulky) or XT60 (the trunk) or XH (small)? This depends on the motor lead gauge and CAD space.
3. Carrier boards: custom perfboard, a printed PCB, or screw-terminal shield boards? A PCB fixes row 13 and 21 and removes hand-wiring errors, at a cost.
4. Pi 5 V feed: GPIO pins 2/4 carry 5 A in the current diagram. This is a known weak path (no polyfuse). Use a USB-C feed instead?
5. Crimper purchase (Micro-Fit, XH, GH): the BOM currently budgets only an XT60 crimp and pre-crimped GH cables.

## Consequences if accepted

- `hardware/wiring/generate_wiring.py` gets a connector field on every wire group; the diagrams and `pins.md` show it.
- `hardware/bom.md` gets the connector families, crimp tools and a spare-pin kit (section 6.13 and 3.5).
- `hardware/component-selection.md` §3.3 E1 is extended by rules 1-6.
- Ratings above are replaced by datasheet values before ordering.
