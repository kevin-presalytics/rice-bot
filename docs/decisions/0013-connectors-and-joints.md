# 0013. Connectors and joints

Status: **Proposed** (2026-12-13), revised after the owner's first review. The owner chose option A (plug everything), XT30 for motors and fan, and perfboard carriers (no printed PCBs for now). The owner then chose an off-the-shelf CAN hub and USB-C for the Pi's 5 V. Not Accepted until the owner confirms the final schedule and the hub checks below.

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
| 14 | CAN bus (5 V, H, L, GND) | < 1 A | **JST-GH 4-pin** (decided). Proposed: via an off-the-shelf 4-5 port hub (star) instead of IN/OUT daisy-chaining | see hub section |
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

## Central CAN hub (owner asked 2026-12-13: "you should be able to get one off the shelf")

Yes, for the **bus wiring**. Off-the-shelf JST-GH CAN hubs exist (found 2026-12-13; specs to verify on the vendor page before ordering):

| Hub | Ports | Per-port / total | Input | Notes |
|---|---|---|---|---|
| Holybro 4-Port Powered CAN Hub | 4 x JST-GH | 1.0 A at 5.2 V per port, 3 A total | 2S-12S on an XT30 | has its own step-down supply; not a terminator |
| TBS Lucid DroneCAN Splitter | 5 x JST-GH | 1.5 A per port, 4 A total | 3S-12S | BEC |
| Matek CANPDB | 4 x JST-GH | 1 A per port, 4 A total | BEC | |
| Arbutus I2C/CAN breakout hub | 5 x JST-GH + pad | not stated | none | passive, assembled |

Our bus already uses the DroneCAN pinout (5 V, CAN_H, CAN_L, GND), so these fit without rewiring. Each ESP32 draws well under 1 A (to verify for the power node with Wi-Fi on).

**What it changes.** Each node needs one JST-GH connector instead of an IN and an OUT, and the 4 daisy-chain cables become 5 short cables to the hub (4 nodes + the CANable). Topology goes from a daisy-chained line to a star. A powered hub could also replace the separate 5 V logic converter (Pololu D36V28F5, BOM 6.9), if its input range accepts the 10-14.6 V LiFePO4 pack (to verify).

**What it does not do.** It does not host the ESP32s or transceivers (I found no off-the-shelf board that does), so each node still has its own carrier board with the ESP32 and SN65HVD230 on sockets. The earlier idea of one big main board stays an option but is no longer needed to remove the daisy-chain connectors.

**DroneCAN hardware recommendations, as read 2026-12-13** (https://dronecan.github.io/Specification/8._Hardware_design_recommendations):
- Maximum **stub length 0.3 m** at every listed bit rate; maximum bus length 100 m at 500 kbit/s; sample point 87.5 % recommended.
- The page **recommends daisy-chaining** with two parallel connectors per device and says T-connectors "should be avoided when possible" (extra failure point, longer stubs). It does not rule out a hub, and does not say how to terminate one. It says nothing about 120 ohm termination or cable impedance.
- Micro (JST-GH) connector: 5 V, up to 1 A per connector; recommended draw from the bus **500 mA per device**; cable #30 to #26 AWG, twisted pair preferred (flat only in very small, low-EMI builds).

**What this means for the hub choice (the owner chose the hub; these are conditions on it):**
1. **Every hub-to-node cable must be 0.3 m or shorter,** including the CANable. The hub therefore sits near the middle of the chassis, and the sensor and vacuum nodes must be placed within 0.3 m of it. Check against the CAD layout.
2. The standard recommends against what a hub is (a T-connector). Accepted trade-off: fewer connectors and a simpler bus, at a short-stub constraint. The daisy chain remains the fallback if the layout cannot meet 0.3 m.
3. **Termination is not specified for a star.** Proposal to verify on the bench: terminate at the two electrically farthest ends and keep the other stubs unterminated; measure the bus resistance (about 60 ohm between CAN_H and CAN_L with power off) and check the eye on a scope or error counters under load.
4. **500 mA per node.** The power node with Wi-Fi may exceed it: measure (HV-series test). A node can draw from the logic converter directly instead.
5. A hub is one more point of failure: if it dies, the whole bus is down.
6. Hub power: use the hub's built-in supply or keep our own 5 V converter feeding the bus. Needs the hub's input range checked against the 10-14.6 V pack.

## Open questions for the owner

1. Which hub (Holybro powered, TBS Lucid, Matek, passive Arbutus), and its power source? Decide after checking the CAD layout for the 0.3 m stub limit.
2. Crimper purchase: XT30 needs none (solder cups); JST-XH and JST-GH need their crimpers (the BOM budgets pre-crimped GH cables only).

## Sizing pass (2026-12-13, `hardware/wiring/carrier_sizing.py`)

Part sizes for the ESP32 boards, CAN boards, DRV8874, INA226 and charger come from the CAD envelopes. Connector sizes, the INA180 and fan-FET boards, the 8.5 mm socket height and the 1.8x packing factor (keep-outs, routing, solder tails) are **assumed** and must be verified before ordering.

| Node | Part area | Carrier needed | Nearest stock perfboard | Height above carrier (sockets) |
|---|---|---|---|---|
| Drive | 27.6 cm2 | ~89 x 66 | 70 x 90 | ~22 mm |
| Sensor | 21.9 cm2 | ~80 x 59 | 70 x 90 | ~22 mm |
| Power | 44.3 cm2 | ~112 x 81 | 100 x 160 | ~22 mm |
| Vacuum | 15.7 cm2 | ~69 x 51 | 70 x 90 | ~18 mm |

**Total about 349 cm2 on stock boards (about 270 cm2 if cut to the sizes above), against about 85 cm2 for the bare boards in the single-level CAD today (4x), and 18-22 mm tall against about 12 mm available for the boards that hang under the top plate (z 57-69).**

Verdict: the carriers do **not** drop into the R 218 single-level body. Adding them will either grow R or require re-planning where the boards sit. The CAD has not been changed. Owner choices that would reduce the problem:
1. Accept a larger R (the earlier radius study found R 218 is set by the tall vacuum parts and a few millimetres of margin, so any real area addition grows it).
2. Merge the drive and sensor carriers into one board (shares edge margin, ground and 3.3 V rails and connectors; **each ESP32 still needs its own CAN transceiver**, because every MCU is its own CAN node. An earlier draft of this line said the transceiver is shared: that was wrong).
3. Do not put DRV8874s and the INA226/charger on the carrier: mount them on their own screw-terminal breakouts beside the motors.
4. Use off-the-shelf ESP32 screw-terminal breakout boards in place of perfboard: they plug the DevKit in and expose every pin on a terminal block (smaller and fewer joints).
5. Drop "plug everything" for the discrete circuits and solder those parts on a small board.

### Scenarios tried (owner, 2026-12-13: options 2+3, and a no-hub merged board)

Same assumptions as above (1.8x packing, 8.5 mm sockets, 3 mm edge). Off-carrier modules count at 1.3x their own area. The bare boards in today's CAD total about 85 cm2.

| Scenario | Carriers (cut to size) | Off-carrier modules and hub | Total | Tallest |
|---|---|---|---|---|
| S0 four carriers, hub, everything on board | 238 cm2 | 12 | 250 cm2 | 22 mm |
| S1 drive+sensor merged; drivers, INA226, charger off the board; hub | 180 cm2 (111x81, 87x64, 69x51) | 44 | 225 cm2 | 22 mm |
| S2 one merged board, no hub; drivers, INA226, charger off | 159 cm2 (148x107) | 32 | 191 cm2 | 22 mm |
| S3 one merged board, no hub, everything on board | 218 cm2 (174x126) | 0 | 218 cm2 | 22 mm |

Reading: merging and moving modules off saves 10-24 % against S0, but every scenario is still **2.2-2.9x the bare-board area in the CAD, and all stay about 22 mm tall** (the DevKit on its socket sets the height, not the layout). S2 is the smallest: it drops the hub and its connectors (the bus is copper on the board) and the largest-area modules. It also gives up the owner's hub decision and is one 148 x 107 mm board, which is the hardest to hand-wire and to fit in the body. None of the scenarios removes the height problem.

### Layout search with the carriers (2026-12-13)

`search_carriers.py` (branch `no-nano-variant`, `cad/scripts/layout-search/`) keeps the Nano, replaces the small node boards with scenario S1 carriers (drive+sensor carrier with the power carrier stacked above it as one solid 111 x 81 x 44.2 mm column, a 69 x 51 x 22.1 mm vacuum carrier, a 40 x 30 x 10 mm CAN hub kept within 200 mm of both carriers and the CANable), and grows R by 10 mm from 218 until every box fits. Single seed, six tries per radius, each radius warm-started from the last. Same limits as the original search: axis-aligned boxes, no walls, ducts or cable runs.

| R | Width | Result |
|---|---|---|
| 218 | 436 mm | no fit (energy 922; stack, Nano, bin, train, fan all in conflict) |
| 228 | 456 mm | no fit (274) |
| 238 | 476 mm | no fit (200; stack, Nano, caster) |
| 248 | 496 mm | no fit (17; stack, Nano, caster, close) |
| **258** | **516 mm** | **fits** |

So the carriers cost about **40 mm of radius (80 mm of width)**. R 248 missed narrowly and might fit with more tries or another seed, so 258 is an upper bound from this procedure, not a minimum. Carrier sizes use the assumed figures in `carrier_sizing.py`.

## Perfboard layouts (2026-12-17, `hardware/wiring/perfboard/`)

`gen_perfboard.py` lays out scenario S1 at hole level (pin-to-pin, every plug pin) and writes `perfboard.pdf` and one KiCad netlist per carrier (`carrier_A/B/C.net`). Findings, all open for the owner:

1. **JST-GH is surface-mount only, as far as I know** (the series has SM and BM parts, no through-hole). On perfboard a GH plug needs a GH breakout adapter, or the carriers use another through-hole connector for the hub cables (for example JST-XH 4-pin, which breaks the DroneCAN pinout match with the hub ports). A custom PCB takes the SMD part directly. To verify against the JST catalogue.
2. **SuperMini GPIO21, 22 and 23 are inner pads, not header pins** (one third-party page; no official spec). `pins.md` uses them for FAN_EN and CAN TX/RX on the vacuum node. Proposed remap: FAN_EN GPIO6, TWAI_TX GPIO7, TWAI_RX GPIO2 (firmware pin map and `ricebot-params` would change). Alternatives: a DevKitC-1 for the vacuum node, or wires soldered to the inner pads.
3. **DRV8874 PMODE** (recalled, to check against the datasheet): floating selects PWM (IN1/IN2) mode; the firmware uses PH/EN, which needs PMODE tied to GND. `pins.md` has no PMODE wire. The Pololu pin names (SLEEP, FAULT, CS, VREF, IMODE) differ from the ones in `pins.md`.
4. The Pi and Nano buck EN gates have no pull-down in `pins.md`; 100 k pull-downs are proposed.
5. The ESP32 5 V source with a hub is undecided (a JST-GH pin is about 1 A, recalled).
6. Pack and motor current do not pass through any carrier; the INA180, fan FET and blower driver sit by the blower and plug in with signal-only XH plugs.
7. Drawn carrier sizes (spaced for wiring, not minimal): A 112 x 86 mm, B 102 x 76, C 86 x 56. The sizing pass gave 111 x 81, 87 x 64 and 69 x 51.

## GPIO or USB-C for the Pi's power (owner asked)

USB-C is more reliable. It is the Pi's intended input, a polarised connector rated for the 3 A the Pi 4 is specified for, and it seats firmly. The GPIO route uses 0.1 inch header pins and Dupont-style crimps (about 1 A each, from memory, no lock), which can work loose under vibration, are not polarised (a reversed plug on pin 2/4 can destroy the Pi), and bypass the Pi's own input protection. Cost of USB-C: a USB-C plug cable from the converter's output (cut-and-solder pigtail, or a plug-to-bare-wire cable), and a check that the voltage at the Pi stays above its under-voltage limit with the cable's drop (to verify on the bench, HV-series test). **Decided (owner, 2026-12-13): USB-C**, with the converter output on a screw terminal feeding a short cable.

## Consequences if accepted

- `hardware/wiring/generate_wiring.py` gets a connector field on every wire group; the diagrams and `pins.md` show it.
- `hardware/bom.md` gets the connector families, crimp tools and a spare-pin kit (section 6.13 and 3.5).
- `hardware/component-selection.md` §3.3 E1 is extended by rules 1-6.
- Ratings above are replaced by datasheet values before ordering.
