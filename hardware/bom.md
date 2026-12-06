# Bill of Materials

| | |
|---|---|
| **Status** | Draft v0.1 |
| **Date** | 2026-11-29 |
| **Basis** | [component-selection.md](component-selection.md), [battery-and-charging.md](battery-and-charging.md), ADRs [0002](../docs/decisions/0002-compute-architecture.md)–[0005](../docs/decisions/0005-node-microcontrollers.md). The owner accepted all remaining proposed choices on 2026-11-29. |
| **Prices** | Rough USD estimates for late 2026, from memory and spot checks. **Not quotes.** SBC and memory prices have been volatile all year. |

**Status key**
- ✅ decided: buy as specified
- 🔎 pick a specific product (the spec is fixed, the listing isn't)
- 🧪 buy only after a bench test or measurement
- ❓ depends on what you already own

---

## 1. Compute

| # | Item | Spec / part | Qty | Unit $ | Ext $ | Status | Notes |
|---|---|---|---|---|---|---|---|
| 1.1 | Main computer | Raspberry Pi 4B, **4 GB or more** | 1 | 75 | 75 | ❓ | Skip if owned. A Pi 5 is the drop-in upgrade ([ADR 0002](../docs/decisions/0002-compute-architecture.md)). |
| 1.2 | Inference computer | Jetson Nano 2 GB dev kit | 1 | — | 0 | ✅ owned | |
| 1.3 | microSD cards | 64 GB, A2 / U3 | 2 | 12 | 24 | ✅ | One for the Pi, one for the Nano |
| 1.4 | Pi cooling | Low-profile heatsink + 5 V fan | 1 | 8 | 8 | 🔎 | |
| 1.5 | Nano fan | 40 mm 5 V fan for the Nano heatsink | 1 | 6 | 6 | 🔎 | |
| 1.6 | Ethernet cable | Cat6, flat, ~0.3 m | 1 | 5 | 5 | ✅ | Pi ↔ Nano |
| | | | | | **118** | | **43 if the Pi is owned** |

## 2. Sensors

| # | Item | Spec / part | Qty | Unit $ | Ext $ | Status | Notes |
|---|---|---|---|---|---|---|---|
| 2.1 | Lidar | **Slamtec RPLIDAR C1** (includes USB adapter) | 1 | 75 | 75 | ✅ | |
| 2.2 | Camera | **IMX219 color camera, ~120° lens** (e.g. Waveshare IMX219-120) | 1 | 25 | 25 | ✅ | Native JetPack 4.6 support |
| 2.3 | CSI ribbon | 15-pin, 1 mm pitch, 30 cm | 1 | 5 | 5 | 🔎 | Length depends on the CAD layout |
| 2.4 | IMU | **ICM-42688-P** breakout (SPI) | 1 | 12 | 12 | 🔎 | |
| 2.5 | Cliff sensors | **VL53L4CD** ToF breakout (or VL6180X) | 2 | 12 | 24 | 🔎 | Front corners |
| 2.6 | Microswitches | Lever microswitches (bumper 2–4, wheel-drop 2) | 1 pack of 10 | 8 | 8 | ✅ | |
| 2.7 | Floor light | White LED strip, 12 V (or 5 V), short length | 1 | 6 | 6 | 🔎 | PWM-dimmed from the vacuum node |
| 2.8 | Status | Buzzer + RGB LED (WS2812 or discrete) | 1 set | 4 | 4 | ✅ | |
| | | | | | **159** | | |

## 3. CAN network and nodes

| # | Item | Spec / part | Qty | Unit $ | Ext $ | Status | Notes |
|---|---|---|---|---|---|---|---|
| 3.1 | Node boards | **ESP32-C6-DevKitC-1 (N8)** | 5 | 10 | 50 | ✅ | Drive, sensor, power, bench, spare ([ADR 0005](../docs/decisions/0005-node-microcontrollers.md)) |
| 3.2 | Small node boards | **ESP32-C6 SuperMini** (~22.5 × 18 mm, ~14–16 free GPIO) | 2 | 5 | 10 | ✅ | Vacuum + spare |
| 3.3 | CAN transceivers | **TI SN65HVD230** breakout (e.g. Waveshare) | 6 | 4 | 24 | ✅ | Remove the 120 Ω resistor except at the bus end |
| 3.4 | USB-CAN adapter | **CANable 2.0** (flash candleLight firmware) | 2 | 30 | 60 | ✅ | Robot + bench/laptop sniffer |
| 3.5 | Bus cabling | **JST-GH 4-pin** pre-crimped cables + PCB headers (DroneCAN pinout) | 1 kit | 15 | 15 | 🔎 | Pre-crimped avoids buying a JST-GH crimper |
| 3.6 | External ADC (optional) | ADS1115 I²C breakout | 1 | 5 | 5 | 🧪 | Only if the ESP32 ADC is too noisy for motor current |
| | | | | | **164** | | |

## 4. Drive

| # | Item | Spec / part | Qty | Unit $ | Ext $ | Status | Notes |
|---|---|---|---|---|---|---|---|
| 4.1 | Drive motors | **JGB37-520, 12 V, ~178 RPM, Hall quadrature encoder** | 2 | 15 | 30 | ✅ | Order both from the same listing so they match |
| 4.2 | Wheels | 65–70 mm rubber wheels + **6 mm D-shaft hubs** | 2 | 8 | 16 | 🔎 | Pick a product before CAD (diameter, width, hub bolt pattern) |
| 4.3 | Caster | **Pololu ¾″ metal ball caster** | 1 | 7 | 7 | 🔎 | The height option sets ground clearance; choose with the CAD |
| 4.4 | Motor drivers | **Pololu DRV8874** single-channel carrier | 2 | 10 | 20 | ✅ | Current-sense output to the ESP32 ADC |
| 4.5 | Suspension hardware | Compression springs, M3 shoulder bolts / pins, small bearings | 1 set | 10 | 10 | 🔎 | Sized in the CAD for the sprung swing-arms |
| | | | | | **83** | | |

## 5. Vacuum

| # | Item | Spec / part | Qty | Unit $ | Ext $ | Status | Notes |
|---|---|---|---|---|---|---|---|
| 5.1 | Vacuum fan | **Wonsmart WS7040-12V brushless blower + driver board** (0–5 V / PWM speed input) | 1 | 50 | 50 | ✅ | Check the driver is rated ≥ 15 V (pack is 14.6 V full); else add a 12 V buck-boost (~$15). Prefer a driver with an FG/tach output. See component-selection §10.2. |
| 5.2 | Fan power switch | Logic-level N-MOSFET module (3.3 V gate drive) | 1 | 6 | 6 | ✅ | Cuts the driver board's supply when the vacuum is off (standby draw); speed comes from the driver's PWM input |
| 5.3 | Fan current sense | INA180 shunt amplifier or ACS724 module | 1 | 6 | 6 | 🔎 | Clog / full-bin detection |
| 5.4 | Filter media | Replacement vacuum filter sheet (cut to fit a printed frame) + fine mesh pre-filter | 1 | 8 | 8 | 🔎 | Bin and filter come before the fan |
| | | | | | **70** | | |

## 6. Power and charging

| # | Item | Spec / part | Qty | Unit $ | Ext $ | Status | Notes |
|---|---|---|---|---|---|---|---|
| 6.1 | Battery | **Ready-made 12.8 V 4S LiFePO4, ~6 Ah (~77 Wh), with BMS** | 1 | 55 | 55 | 🧪 | **Buy after the vacuum test.** Small packs often have only a **~10 A continuous** BMS. Pick one rated above the measured peak (vacuum ≤ 4.8 A with the WS7040 + motors + computers, likely ~8–12 A). Purchase checks P1–P7 are in [battery-and-charging.md](battery-and-charging.md). |
| 6.2 | Charger | **MikroE Charger 25 Click** (TI BQ25792, buck-boost, 3.6–24 V in, I²C) | 1 | 35 | 35 | 🔎 | Configured by the power node for LFP (14.6 V, or 14.4 V for longer life). **Check the register settings against the datasheet.** |
| 6.3 | Qi receiver | **15 W Qi receiver module**, 5–12 V output | 1 | 15 | 15 | 🔎 | Cheap listings are often transmitters, so check the product type. The BQ25792 accepts any 5–12 V output. |
| 6.4 | Qi pad | **Certified 15 W Qi pad with foreign-object detection** | 1 | 20 | 20 | 🔎 | For the home station (build phase still open) |
| 6.5 | Pad power supply | USB-C PD wall adapter matching the pad | 1 | 15 | 15 | 🔎 | |
| 6.6 | Battery monitor | INA226 breakout + shunt | 1 | 5 | 5 | ✅ | Energy counting (state of charge) |
| 6.7 | Pack temperature | 10 kΩ NTC thermistor (if the pack has none) | 2 | 1 | 2 | ✅ | |
| 6.8 | 5 V for the Pi and Nano | **Pololu D36V50F5** (5 V, 5.5 A) **with enable pin** | 2 | 25 | 50 | ✅ | The power node drives EN directly, so no separate load switches (C3/C4) |
| 6.9 | 5 V for logic | Pololu D36V28F5 (5 V, 2.8 A) | 1 | 15 | 15 | ✅ | Feeds the JST-GH bus |
| 6.10 | E-stop | 22 mm latching mushroom e-stop, NC + NO contacts | 1 | 12 | 12 | ✅ | NC breaks the relay coil; NO goes to the power node |
| 6.11 | Motor/vacuum relay | 12 V automotive relay (30–40 A) + socket | 1 | 8 | 8 | ✅ | |
| 6.12 | Main switch | DC-rated rocker or key switch, ≥ 20 A | 1 | 6 | 6 | 🔎 | |
| 6.13 | Connectors | XT60 pairs | 5 | 1.5 | 8 | ✅ | |
| 6.14 | Fuses | Mini blade fuse block (4–6 way) + fuse assortment | 1 | 12 | 12 | ✅ | |
| 6.14a | Fan breaker | 5 A resettable breaker for the fan branch (eFuse module or blade-style breaker) | 1 | 6 | 6 | 🔎 | Owner 2026-12-05; trip > 5 A (A-V15). Price is a placeholder until the type is chosen |
| 6.15 | Wire | Silicone wire 16 AWG + 22 AWG, twisted pair for CAN | 1 set | 20 | 20 | ✅ | |
| 6.16 | Capacitors | Bulk electrolytics (470–1000 µF) for the converter inputs and outputs | 1 kit | 8 | 8 | ✅ | E3 |
| | | | | | **286** | | |

## 7. Mechanical and miscellaneous

| # | Item | Spec / part | Qty | Unit $ | Ext $ | Status | Notes |
|---|---|---|---|---|---|---|---|
| 7.1 | Filament | PETG (chassis, mounts) + PLA (prototypes), 1 kg each | 2 | 20 | 40 | ❓ | Assumes you have a 3D printer, or access to one |
| 7.2 | Fasteners | **Fastening rule (owner, 2026-12-02):** brass heat-set inserts only on joints opened often; PT self-tapping screws for plastics everywhere else; snap-in cradles for hole-less boards. (a) **Inserts:** ruthex RX-M3x5.7, 100-pc pack ([3DJake](https://www.3djake.com/ruthex/threaded-insert-m3-100-pieces), $8.17 on 2026-12-02); the model needs **30** (shell 16, upper deck onto its pillars 10, shoulder-screw seats 4). No M2 / M2.5 inserts any more, so the M2-M5 box and the M2.5 pack are dropped. (b) **Self-tapping screws:** PT-style thread-forming screws for thermoplastics (30° flank, EJOT PT / WN 1411 type), zinc steel, pan head + a few countersunk: one M2 / M2.5 (or M2.6) / M3 assortment (generic, e.g. AliExpress "PT self tapping screws for plastic"; ~$12, approx, verify). Pilot hole 0.8 d1, boss 2 d1, engagement 2 d1 from the EJOT DELTA PT boss design ([flyer](https://web.archive.org/web/20180107215627/http://www.ejot.co.uk:80/medias/sys_master/images/h61/hae/8882564104222/EJOT-DELTA-PT-english-Flyer.pdf)); Params `st_*`. Counts and lengths per joint: `cad/exports/bom.md` (H items). (c) **Machine screws:** M3 socket / low-head (shell, deck, gearbox), M2.5 × 8 (C1), D4 shoulder screws (~$6, approx) | 1 pack + 1 kit + screws | | 26 | ❓ | Revised 2026-12-02 (was the ruthex M2-M5 box + M2.5 pack, $40, 97 inserts). Print a pilot test coupon first |
| 7.3 | Standoffs | Printed into the decks and shelves (3 mm posts with PT self-tapping pilot holes; no inserts) | — | 0 | 0 | ✅ | No standoff kit needed |
| 7.4 | Gamepad | USB / Bluetooth gamepad (8BitDo, Xbox) | 1 | 30 | 30 | ❓ | Teleop + MAPPING mode; skip if owned |
| | | | | | **96** | | |

---

## 8. Totals

| Group | $ |
|---|---|
| Compute | 118 (43 if the Pi is owned) |
| Sensors | 159 |
| CAN network and nodes | 164 |
| Drive | 83 |
| Vacuum | 70 |
| Power and charging | 292 |
| Mechanical and misc | 96 |
| **Total** | **~$987** (~$912 if the Pi is owned) |

This is above the ~$535–710 estimate in component-selection §14. Most of the increase comes from the power system added since then: the Qi pad, receiver, charger board and power node, plus the Pololu converters.

**Where to save if needed**

| Change | Saves | Trade-off |
|---|---|---|
| Generic buck converters with enable pins instead of Pololu | ~$40 | Weaker ripple and current specs (E3) |
| One CANable instead of two | ~$30 | No separate bench sniffer; borrow the robot's |
| Generic SN65HVD230 boards | ~$12 | Quality varies |
| Pi already owned, gamepad owned | $105 | — |
| Defer the home station (Qi pad + PD adapter) | $35 | Charge manually through the same charger board until the dock is built |

## 9. Bench tools (not in the total)

| Item | Approx $ | Why |
|---|---|---|
| Current-limited bench power supply (0–30 V, 5 A) | 60–80 | Safe bring-up of motors and nodes |
| Logic analyzer, 8 channel (sigrok/PulseView) | 15 | Decodes CAN, SPI, I²C, UART |
| Multimeter | 30 | — |
| Soldering station | 50–80 | — |
| Digital calipers | 20 | Measuring every envelope before CAD |
| Oscilloscope (optional) | 300+ | Seeing CAN_H/CAN_L and termination effects |

---

## 10. Suggested order of purchase

Buying everything at once risks paying for parts that a bench test later changes. Buy in waves that match the roadmap:

| Wave | Buy | Unlocks |
|---|---|---|
| **1. CAN bench (Phase 0)** | 3.1 (×3), 3.3 (×3), 3.4 (×2), 3.5, the logic analyzer, a bench PSU | ESP32 + CAN + Rust toolchain on the bench, `vcan0` → real bus |
| **2. Vacuum test** | 5.1–5.4, filament | Nozzle bench test, which gives the **real vacuum current**, needed for sizing the battery's BMS |
| **3. Measure for CAD** | 2.1, 2.2, 4.1–4.3, 1.1 (if needed), calipers | Real envelopes for the chassis layout |
| **4. Drive and sensing** | 4.4–4.5, 2.3–2.8, the remaining 3.x | Drive node + sensor node |
| **5. Power** | 6.1 (sized from wave 2), 6.2, 6.3, 6.6–6.16 | Robot runs on battery; power node |
| **6. Home station** | 6.4, 6.5 | Docking + wireless charging |

## 11. Open items that affect the BOM

- [ ] Do you already own a **Pi 4B** (and how much RAM), a **gamepad**, a **3D printer**, and the bench tools?
- [ ] **Vacuum current** (wave 2) → BMS rating for 6.1
- [ ] **Pack shape** (1×4 row or 2×2 block) → battery bay in CAD
- [ ] **Wheel product** (diameter, hub) and **caster height** → CAD
- [ ] **Qi receiver** listing (verify it's a receiver; check its coil size)
- [ ] **Charger 25 Click** LFP register settings (VREG 14.4–14.6 V, termination, recharge threshold)
- [ ] Home station build phase (v1 or later)

## Sources

- Charger: [MikroE Charger 25 Click datasheet](https://www.mouser.com/datasheet/2/272/Charger_25_Click-3318480.pdf), [TI BQ25792](https://ti.com/document-viewer/lit/html/SLUSDG1), [BQ25792 EVM](https://www.ti.com/tool/BQ25792EVM)
- LiFePO4 packs (BMS ratings): [Mantech 12.8 V 6 Ah datasheet](https://mantech.co.za/Datasheets/Products/r-lfp12.8v6ah-230619a.pdf), [LiTech Power 4S1P 12.8 V 6 Ah](https://litechpower.com/?p=3610), [batteryspace 12.8 V 6 Ah](https://www.batteryspace.com/custom-lfp-18650-flat-battery-pack-12-8v-6000-mah-77wh-2a-rate-w-pcb-7-2.aspx)
- ESP32-C6 SuperMini: [espboards.dev](https://www.espboards.dev/esp32/esp32-c6-super-mini/), [safe GPIOs](https://esp32.co.uk/esp32-c6-supermini-pinout-safe-gpios/)
- Qi receivers: [Microchip 15 W receiver](https://www.microchip.com/en-us/development-tool/QI-WIRELESS-15W-RECEIVER), [NXP WPR1500-HVMPP](https://www.nxp.com/design/design-center/development-boards-and-designs/high-voltage-mpp-wireless-charging-receiver:WPR1500-HVMPP)
