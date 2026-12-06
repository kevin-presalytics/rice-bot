# Battery & Charging Requirements

| | |
|---|---|
| **Status** | Draft v0.4. Confirmed (owner, 2026-11-29): U1–U5, a **ready-made 4S LiFePO4 pack**, an **off-the-shelf Qi pad**, deep standby with **Wi-Fi wake**, and a dedicated **power node**. Open: dock build phase. See [ADR 0003](../docs/decisions/0003-power-system.md). |
| **Date** | 2026-11-29 |
| **Parent** | [Component Selection](component-selection.md) §9 |
| **New scope** | A **home station with wireless charging**. The HLD previously listed "automatic charging dock" as a non-goal for v1. |

---

## 1. Assumptions about use (to validate)

| # | Assumption | Value |
|---|---|---|
| U1 | Typical mission | Patrol and spot-clean after the dog eats, **2–3 times a day, ≤ 30 min each** |
| U2 | Longest mission | A full mapping run of the house, **~60 min** (occasional) |
| U3 | Time between missions | Several hours, so charging can be slow |
| U4 | Where the robot lives | Docked at the home station near the dog area (HLD Q4) |
| U5 | Who is around | **Charging is unattended.** The robot charges by itself, often when nobody is watching. |

U5 is the most important. The HLD currently says "never charge unattended", and an autonomous dock contradicts that. The charging design has to be safe enough to leave alone with a dog in the house.

---

## 2. Requirements

### 2.1 Energy and power

| # | Requirement | Derivation |
|---|---|---|
| B1 | Usable energy **≥ 50 Wh** | Mapping: 60 min × ~35 W ≈ 35 Wh. Add 20% aging margin and keep a reserve for the return to dock: about 50 Wh. |
| B2 | Peak discharge **above the measured peak, ≥ 15 A target** (BMS and cells); confirm with the vacuum bench test | Vacuum ~8 A + motor stalls ~4 A + computers ~3 A ≈ 15 A, plus margin for vacuum inrush |
| B3 | Voltage window compatible with the **12 V motors and vacuum** | Avoids over-volting them or needing boost converters |
| B4 | **Return-to-dock reserve:** the mission manager starts RETURN at ≤ 25% state of charge | The power node's battery monitor (INA226) measures energy used; the BATTERY message on CAN carries it |
| B5 | Mass ≤ ~700 g | Keeps the robot within its ~3 kg target |

### 2.2 Safety (unattended charging)

| # | Requirement |
|---|---|
| S1 | **Cell chemistry that's tolerant of abuse and thermal runaway** (see §3) |
| S2 | A BMS with overcharge, over-discharge, overcurrent and short-circuit protection, plus cell balancing |
| S3 | A **dedicated CC/CV charger** matched to the chemistry. The wireless receiver never connects straight to the pack. |
| S4 | **A temperature sensor (NTC) on the pack.** The charger stops above ~45 °C or below 0 °C, and the power node reports pack temperature on CAN. |
| S5 | A charge timeout and termination done in hardware, not only in software |
| S6 | **The dock's transmitter coil only switches on when the robot is present** (e.g. a magnet in the robot and a Hall sensor in the dock, or a transmitter that detects a receiver). This prevents heating stray metal on the pad: **dog tags, a metal bowl, keys**. |
| S7 | A fuse between the charger and the pack |

### 2.3 Charging and docking (built around an off-the-shelf Qi pad)

| # | Requirement | Derivation |
|---|---|---|
| C1 | **Restore each day's energy (~35–53 Wh) between missions.** Full charge from empty overnight. | Usage: 2–3 × 30 min × ~35 W. At ~10 W into the pack that's ~4–5 h a day; 77 Wh from empty takes ~8 h. |
| C2 | **Charging approach: a certified, off-the-shelf Qi pad** (15 W class, with foreign-object detection), plus a **15 W Qi receiver module with 9–12 V output** on the robot | Owner preference. Pads are cheap and run from a USB-C wall adapter. Their **foreign-object detection covers S6** (dog tags, a metal bowl). |
| C3 | **Docked deep standby ≤ ~1 W:** the Pi and Nano are switched off by load switches (the lidar is USB-powered from the Pi, so it goes off with it); only the **power node** stays awake | A 15 W pad delivers less than the Pi + Nano + lidar idle load (~12–15 W) |
| C4 | **Wake-up:** the power node powers the Pi back on at a scheduled mission time, on a button press, or on a **Wi-Fi request (MQTT)**. The Pi shuts down cleanly when docked: the power node cuts power only after the Pi's heartbeat stops plus a delay. The Pi 4B can't power itself on, so switching its 5 V rail is the wake mechanism. | Makes C3 possible. Mission start is ~30–60 s slower (boot time), which is acceptable. |
| C5 | **The receiver coil sits within ~5 mm of the pad's surface and within ~±5 mm of its center** | Qi's gap and alignment limits |
| C6 | **Dock geometry:** the pad is raised on a platform, with a funnel or rails that center the robot. **Nav2's docking server** (`opennav_docking`, part of Nav2 since Jazzy) handles the final ~0.5 m. | Nav2 alone only gets within ~5 cm |
| C7 | **A buck-boost CC/CV charger** between the receiver and the pack: **MikroE Charger 25 Click (TI BQ25792)**, 3.6–24 V input, so any 5–12 V Qi receiver works. Configured over I²C by the power node for LFP (14.4–14.6 V). | S3 |
| C8 | **Charge detection:** the charger status goes to the power node and onto CAN as a new `POWER_STATUS` message; mission manager DOCKED/CHARGING states | |
| C9 | **Bench test early:** measure the energy that actually reaches the pack through the chosen pad + receiver + charger, and the coil temperature | Cheap parts vary. Fallback is a higher-power module pair (§4). |
| C10 | The dock runs from a wall adapter (USB-C PD for the Qi pad); no high voltage in the DIY parts | Safety |

### 2.4 Remote wake over Wi-Fi (power node)

| # | Requirement |
|---|---|
| W1 | In standby, the power node stays on the home Wi-Fi using power-saving modes (modem sleep / Wi-Fi 6 target wake time), within the C3 budget |
| W2 | **MQTT** (e.g. Mosquitto on a home server): the node subscribes to a wake topic and publishes docked status (battery level, charging state, pack temperature) while the Pi is off. A Wake-on-LAN magic-packet listener is an optional extra. |
| W3 | **The Wi-Fi interface only accepts *wake* and *report status*.** It never accepts drive, vacuum or configuration commands. The MQTT connection uses credentials. |
| W4 | Wi-Fi credentials and broker settings are kept out of the git repo (provisioned separately) |
| W5 | The power node's Wi-Fi radio may stay on during missions, because the power node runs no safety reflexes. The other nodes keep their radios off. |

---

## 3. Chemistry

| | **LiFePO4 (LFP), 4S** ✅ chosen | Li-ion NMC 18650, 3S | LiPo 3S |
|---|---|---|---|
| Voltage window | 10.0–14.6 V (12.8 V nominal) | 9.0–12.6 V (11.1 V nominal) | 9.9–12.6 V |
| Thermal runaway | **Very resistant** | Moderate | Worst |
| Cycle life | **2000+** | 500–1000 | 300–500 |
| Energy density | Lower (~1.5× heavier for the same Wh) | High | High |
| Fit for **unattended docked charging** | **Best** | OK with a good BMS | ❌ |
| Fit with 12 V motors | Good (≤ 14.6 V; limit PWM when full) | Good | Good |

**Decision: a ready-made 4S LiFePO4 pack with built-in BMS** (12.8 V nominal, ~6 Ah, **~77 Wh**, ~600 g; typically 4 × 32700 cells). Buy it finished: cells spot-welded, BMS fitted, shrink-wrapped. No cell work is done in this project. It meets B1, B2, B3, B5 and S1 with margin, and daily docked cycling is exactly where LFP's cycle life pays off.

Effects on other parts:
- **Motors:** the 12 V motors see up to 14.6 V on a full charge. The drive node limits maximum PWM duty, so a 178 RPM motor still gives plenty of speed.
- **Vacuum:** the 12 V vacuum needs PWM duty capped at ~80% when the pack is full.
- **Converters:** the 5 V buck converters and DRV8874s are all fine across 10–14.6 V.
- **State of charge:** the LFP voltage curve is too flat to read charge level from voltage, so the **power node counts energy in and out** (coulomb counting with the INA226), resetting to 100% at charge termination.

### 3.1 Purchase checks for the pack

| # | Check |
|---|---|
| P1 | 4S LiFePO4, 12.8 V nominal, **≥ 6 Ah (≥ 75 Wh)** |
| P2 | **BMS continuous discharge above the measured peak** (vacuum + motors + computers, expected ~10–15 A; aim for ≥ 15 A). Small 6 Ah packs are often only ~10 A continuous, so **choose the pack after the vacuum bench test measures real current.** |
| P3 | BMS **balances the cells** and protects against overcharge, over-discharge, overcurrent and short circuit |
| P4 | Built-in **temperature sensor (NTC)** with a lead we can read, or space to tape the power node's own NTC to the pack (S4) |
| P5 | Shape and size: a **flat 1×4 row (~130 × 70 × 35 mm) or a 2×2 block (~70 × 70 × 70 mm)**. Pick one before CAD and measure it on arrival. |
| P6 | Leads ≥ 16 AWG with an **XT60**, or bare leads to fit one |
| P7 | A seller that provides a datasheet with the BMS ratings, not just a marketing listing |

### 3.2 Pack voltage: 12.8 V, not 24 V

24 V (8S LFP) was considered for lower current. It halves the current (peak ~15 A → ~7.5 A) but not the power, so runtime is unchanged. It was rejected because:
- **Charging:** the Qi receiver gives 9–12 V. A 12.8 V pack needs only a small step up (one buck-boost charger), while 29.2 V would need a ~2.5× boost stage plus a charger, with more loss and heat from a ~15 W budget.
- **Cells:** twice as many cells in series to balance.
- **Pack choice:** fewer small off-the-shelf packs.
- **No real need:** at ≤ 100 W peak, 12 V currents are routine. 24 V pays off from roughly 200–300 W.

Reliability comes from the electrical requirements in §3.3 instead.

### 3.3 Electrical reliability requirements (carry into `electrical.md`)

| # | Requirement |
|---|---|
| E1 | Crimped, locking connectors (XT60 for the battery; Molex Micro-Fit or JST for branches), correct wire gauge, strain relief. **No spring contacts anywhere in the power path.** |
| E2 | BMS rated above the measured peak current (P2) |
| E3 | Separate 5 V converters for the Pi and the Nano, with bulk capacitors, so motor and vacuum surges can't brown out the computers |
| E4 | Vacuum soft-start (PWM ramp) to limit inrush current |
| E5 | A fuse on every branch; the power node logs voltage dips (INA226) so problems show up early |


---

## 4. Wireless charging options

| Option | Power | Gap / alignment | Notes |
|---|---|---|---|
| **Off-the-shelf Qi pad (15 W) + 15 W Qi receiver module** ✅ chosen | ~15 W in, ~10 W into the pack | ≤ ~5 mm gap (one listing says 4 ± 3 mm), ~±5 mm alignment | Certified pads have **foreign-object detection**. Receiver modules with 9 V or 12 V output exist (e.g. QST QPR-6011 class, 12 V/1.25 A). Needs deep standby (C3) and a raised pad (C6). Qi2 (magnetic alignment) is worth checking for easier centering. |
| Higher-power module pair (fallback) | ~20–25 W (e.g. DFRobot 24 V → 5 V/5 A; Taidacent 24 V → 12 V/2 A) | 8–18 mm, more tolerant | No foreign-object detection, so S6 needs presence detection on the dock. One buyer measured ~65% efficiency at 8 mm, so expect heat. |
| Commercial robot wireless charging (WiBotic, Wiferion, …) | 100 W+ | Generous | Thousands of dollars ❌ |

### 4.1 Coil placement

| Placement | Pros | Cons |
|---|---|---|
| **Underside of the robot, over a raised pad on the dock** ✅ proposed | The pad sits on a platform so its surface is ≤ 5 mm below the robot's coil (ground clearance ~8–12 mm). The dock is a low ramp with side rails plus a backstop. It doesn't take up the robot's front (nozzle, camera) or rear (caster). | The coil must avoid the drive wheels, caster and nozzle duct. The ramp must not trip the cliff sensors. |
| Vertical coil on the robot's back, against a dock wall | The gap is set by a backstop, so the vertical gap is easy to control | The robot must back in (no camera at the rear; lidar-only docking). Uses up rear space. |

**CAD effect:** reserve a **flat area on the chassis underside for the Qi receiver coil (~Ø50 mm, a few mm thick; verify against the chosen module)** with only a thin plastic skin over it and no metal within ~10 mm. Also reserve space for the receiver and charger boards, the power node, and the load switches for the Pi and Nano. The dock itself becomes a second CAD project.

---

## 5. Open questions for the owner

1. ✅ Use assumptions U1–U5 confirmed.
2. ✅ Wireless: an off-the-shelf Qi pad. Fallback is a higher-power module pair, not contacts.
3. ✅ Chemistry: a **ready-made 4S LiFePO4 pack** with BMS. 24 V (8S) was considered and rejected (§3.2).
4. ✅ Deep standby on the dock, with Wi-Fi wake from a dedicated **power node**.
5. Does the dock belong in **v1**, or is it a later phase with the coil area and charger designed in from the start?

## Sources

- Qi receivers: [QST QPR-6011 datasheet](https://www.mouser.lt/datasheet/3/827/1/QPR-6011.pdf), [Microchip 15 W Qi receiver](https://www.microchip.com/DevelopmentTools/ProductDetails/PartNO/Qi-Wireless-15W-Receiver), [15 W module gap spec](https://www.globalsources.com/knowledge/15w-single-coil-wireless-charging-module/)
- Higher-power modules: [DFRobot / Core Electronics 5 V/5 A](https://core-electronics.com.au/wireless-charging-module-5v-5a.html), [Taidacent 12 V/2 A](https://www.desertcart.sg/zh/products/383484812-taidacent-12v-2a-high-power-8mm-18mm-wireless-charging-module)
