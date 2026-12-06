# ADR 0003 — Power System: 4S LiFePO4, Qi Home Station, Power Node

| | |
|---|---|
| **Status** | Accepted (dock build phase still open) |
| **Date** | 2026-11-29 |
| **Affects** | [High-Level Design](../high-level-design.md) §1.2, §2, §3, §4, §8, §9; [Battery & Charging](../../hardware/battery-and-charging.md); [Component Selection](../../hardware/component-selection.md) §9 |

## Context

The owner wants a **home station with wireless charging**. The robot will charge itself every day, usually unattended, in a house with a dog. Usage: 2–3 patrols a day of ≤ 30 min each, plus an occasional ~60 min mapping run, which works out to ~35–53 Wh a day.

## Decision

1. **Battery: a ready-made 4S LiFePO4 pack with built-in BMS** (12.8 V, ~6 Ah, ~77 Wh, ~600 g), chosen using the purchase checks P1–P7.
   - LFP was chosen over Li-ion NMC for its resistance to thermal runaway, its 2000+ cycle life, and how well it tolerates sitting fully charged on the dock.
   - The cost is ~300 g more mass and about twice the volume.
2. **Pack voltage: 12.8 V, not 24 V.** 24 V halves the current but would need a large boost stage after the Qi receiver. At ≤ 100 W peak, the reliability benefit is better gained from wiring practice (requirements E1–E5).
3. **Charging: a certified off-the-shelf Qi pad (15 W)** on a raised platform at the home station. On the robot: a 15 W Qi receiver (9–12 V output), then a buck-boost CC/CV LFP charger, then the pack.
   - The pad's built-in foreign-object detection covers the risk of heating stray metal (dog tags, a metal bowl).
4. **Docked deep standby ≤ ~1 W.** The Pi and Nano are switched off. This is required because a 15 W pad can't cover their ~12–15 W idle load.
5. **A dedicated power node (a 4th ESP32-C6).** It owns:
   - battery monitoring and energy counting (INA226)
   - the charger, over I²C
   - pack temperature
   - the Pi and Nano power switches
   - e-stop sensing
   - **remote wake over Wi-Fi (MQTT)**, which accepts only wake and status requests
6. **Docking:** Nav2's docking server, plus a mechanical funnel on the dock for ±5 mm alignment.

## Rejected alternatives

| Alternative | Why rejected |
|---|---|
| Li-ion NMC 3S | Higher fire risk when charging unattended; shorter life when held at full charge |
| LiPo | Worst fire risk; fragile |
| AA NiMH in holders, or loose cells in holders | Too little energy (NiMH); spring contacts are unreliable at 15–20 A and under vibration |
| USB-C PD power bank | Many switch off at low load, pass-through charging is unreliable, and they can't supply peak current |
| 24 V (8S LFP) | See decision 2 |
| Higher-power inductive module pair | Kept as the fallback if the Qi bench test (C9) fails. It has no foreign-object detection. |
| Spring contacts | The owner prefers wireless |
| Wi-Fi wake on the sensor node | Wi-Fi would compete with the safety reflexes on a single-core chip, and the sensor node was short on pins |

## Consequences

- New CAN messages: `POWER_CMD` (0x120) and `POWER_STATUS` (0x320). `BATTERY` now comes from the power node.
- New mission mode: **DOCKED**. RETURN ends in docking.
- **CAD:**
  - a battery bay for the chosen pack shape
  - a Qi receiver coil area on the underside, with only a thin skin and no metal nearby
  - space for the charger, power node and load switches
  - the home station becomes a second CAD project
- **The HLD's "never charge unattended" rule is replaced** by the safety requirements S1–S7 in `battery-and-charging.md`.
- **Open:** whether the dock is built in v1 or later. The robot side is designed in from v1 either way.
