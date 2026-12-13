# 0013. Connectors and joints

Status: **Proposed** (2026-12-13), revised after the owner's first review. The owner chose option A (plug everything), XT30 for motors and fan, and perfboard carriers (no printed PCBs for now). Open: the central CAN board and the Pi's 5 V feed (see the end). Not Accepted until the owner confirms the final schedule.

### Owner decisions so far (2026-12-13)

1. **Option A: plug everything.** Every wire between two boards or parts ends in a connector or a socket. Interpretation to confirm: only *components* (resistors, transistors, capacitors) and the wiring between them on a carrier board are soldered, since they are not wires between parts.
2. **Motors and fan: the most common choice.** Proposed: **XT30** (2-pin, solder cups, no crimper needed), the same family as the battery's XT60. Both motors use the same plug, so left and right can be swapped by mistake: label them and colour the cable.
3. **Carrier boards: perfboard.** No printed PCBs at this stage.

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
| 6 | 12 V motor rail to the two DRV8874 | 2.3 A each | **XT30** to the drive node | the DRV8874 VIN has a screw terminal on some carriers: use it if present |
| 7 | DRV8874 to motor | 2.3 A stall | **XT30** (owner: most common choice) | the motors are in the swing arm, so this is a flexing cable: strain relief |
| 8 | Encoder (A, B, 3V3, GND per motor) | mA | **JST-XH 4-pin** | separate from the motor power connector. If the motor comes with its own 6-pin harness (to verify against the purchased part), use the mating plug instead |
| 9 | Blower trunk (VAC + GND) | 4.8 A | **XT30** (owner: most common choice) | removable with the bin |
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
| **A. Plug everything (owner's choice)** | Most serviceable. Costs dozens of connectors (each one a possible failure point) and space; the central board below is the way to reduce the count |
| B. The rule above: plug at boundaries and for anything serviced; sockets for modules; solder only inside the carrier boards | Was the recommendation; the owner went further to A |
| C. Solder everything, plug only the battery and the bus | Cheapest and smallest, but no way to swap a motor, the fan or a sensor without a soldering iron; flexing cables break at solder joints |

## Central CAN board (owner asked 2026-12-13)

Today each of the four nodes is a separate ESP32 + SN65HVD230 pair placed near its loads, joined by a JST-GH daisy chain: 4 bus cables and 8 bus connectors (an IN and an OUT on each node), plus a 5 V and ground tap on each node.

**Idea:** put the four ESP32 sockets, four transceivers, the 5 V logic input and the bus termination on one perfboard ("main board"). The CAN bus becomes copper on that board. Loads connect with the connectors in the schedule, brought to the board edge.

| | Separate nodes (today) | Central main board |
|---|---|---|
| Bus connectors | 8 JST-GH + 4 cables | 0 on the bus. One JST-GH to the CANable |
| Termination, 5 V, ground | touched on 4 boards, 120 ohm removed on 2 | once, on one board |
| Servicing | swap a node, re-plug 2 bus cables | swap a module in its socket; one board to unscrew |
| Load wiring | short, each node beside its loads | longer: every load cable runs to one place |
| Noise | motor and fan current stay near their own node | motor and fan cables run beside logic and the IMU's SPI lines |
| Failure | one node dies: the others keep talking | one board hit by a short or a spill: everything is lost |
| Build effort | four small perfboards | one large perfboard, harder to hand-wire |
| Fits ADR 0006 and firmware | yes | yes (each MCU is still its own CAN node, so firmware is unchanged) |

**Recommendation:** use a central board for the **three DevKit nodes (drive, sensor, power) and the vacuum SuperMini if the CAD layout allows**, with the bus on the board. Keep the *IMU breakout off the board*, rigid on its own mount near the centre of rotation, connected by a short cable. Keep the motor drivers (DRV8874) as sockets on the same board only if the XT30 motor cables are short; otherwise put them beside the motors. This removes the whole bus daisy chain and makes the board the single place for termination, 5 V and ground.

**Not yet checked:** whether the four DevKits (about 51 x 25 mm each, to verify) plus sockets and connectors fit a perfboard that fits the single-level CAD, and how long the cables to the front sensors and the rear fan become. That needs the CAD layout; I have not looked.

## Open questions for the owner

1. Central main board as recommended (needs a CAD fit check), or keep four separate nodes?
2. Pi 5 V feed: GPIO pins or USB-C (see below). Recommendation: USB-C.
3. Crimper purchase: the XT30 needs none (solder cups), JST-XH and JST-GH need their crimpers (the BOM budgets pre-crimped GH cables only).

## GPIO or USB-C for the Pi's power (owner asked)

USB-C is more reliable. It is the Pi's intended input, a polarised connector rated for the 3 A the Pi 4 is specified for, and it seats firmly. The GPIO route uses 0.1 inch header pins and Dupont-style crimps (about 1 A each, from memory, no lock), which can work loose under vibration, are not polarised (a reversed plug on pin 2/4 can destroy the Pi), and bypass the Pi's own input protection. Cost of USB-C: a USB-C plug cable from the converter's output (cut-and-solder pigtail, or a plug-to-bare-wire cable), and a check that the voltage at the Pi stays above its under-voltage limit with the cable's drop (to verify on the bench, HV-series test). Recommendation: **USB-C**, with the converter output on a screw terminal feeding a short cable.

## Consequences if accepted

- `hardware/wiring/generate_wiring.py` gets a connector field on every wire group; the diagrams and `pins.md` show it.
- `hardware/bom.md` gets the connector families, crimp tools and a spare-pin kit (section 6.13 and 3.5).
- `hardware/component-selection.md` §3.3 E1 is extended by rules 1-6.
- Ratings above are replaced by datasheet values before ordering.
