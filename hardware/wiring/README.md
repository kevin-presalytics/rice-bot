# Wiring diagrams

| File | What |
|---|---|
| `ricebot-wiring.drawio` | **The diagrams** — open in draw.io (desktop, VS Code extension, or app.diagrams.net → Open). 9 pages: Index (code module → hardware → page) · CAN bus · Transceivers · Raspberry Pi 4B · Jetson Nano 2GB · Drive node · Sensor node · Vacuum node · Power node (+ distribution). Every page shows each pin-to-pin wire, colour-coded by net, plus a wire table. |
| `pins.md` | The same connections as Markdown tables (generated) |
| `generate_wiring.py` | **Source of truth.** The pin map is data in this script; pages are generated from it. Edit here, never in draw.io (edits there are overwritten). |
| `check_layout.py` | Lint: overlapping components, wires routed through boxes |
| `drawio_mcp_set_pages.py` | Writes `pages/*.xml` into the `.drawio` file through the draw.io MCP server (`set_page`), then reads every page back (`list_pages`, `get_page`) and checks vertex/wire counts against the source and that no wire has a missing end |

Regenerate after changing the pin map:

```bash
cd hardware/wiring
python3 generate_wiring.py && python3 check_layout.py
python3 drawio_mcp_set_pages.py $PWD/ricebot-wiring.drawio $PWD/pages   # via @drawio/mcp (npx)
```

(The page names/order must match the file; if pages are added or reordered, recreate the
empty `.drawio` skeleton first — see the generator's `names.txt`.)

## Status: PROPOSED pin map (2026-12-01)

ESP32-C6 constraints applied (Espressif DevKitC-1 user guide): no GPIO12/13 (USB),
strapping pins 4/5/8/9/15 avoided except where noted, ADC jobs on GPIO0–6, onboard RGB LED on GPIO8.
Same CAN pins on every node: **GPIO22 = TWAI TX → SN65HVD230 CTX, GPIO23 = TWAI RX ← CRX.**

| Node | Pins used |
|---|---|
| Drive | ENC 18/19/20/21 (PCNT) · EN/PH 10/11/6/7 (MCPWM) · CS 2/3 (ADC) · nSLEEP 1 · nFAULT 0 · CAN 22/23 |
| Sensor | IMU SPI 6/7/2 + CS 10 + INT 11 · I²C 19/18 · XSHUT 4/5 · bumpers 0/1 · wheel-drop 20/21 · buzzer 3 · LED 8 · CAN 22/23 |
| Vacuum (SuperMini) | FAN_EN 21 · FAN_PWM 20 · TACH 14 · FAN_I 1 (ADC) · LED_PWM 3 · CAN 22/23 |
| Power | I²C 19/18 (INA226 0x40, BQ25792 0x6B) · CHG_INT 20 · INA_ALERT 21 · NTC 2 (ADC) · RAIL_SENSE 1 (ADC) · PI_OFF 10 · NANO_OFF 11 · ESTOP_NO 0 · WAKE 3 · LED 8 · CAN 22/23 |

Design points worth checking (also noted on the pages):
1. **D36V50F5 EN pins** are pulled up to VIN on the board, so the power node drives them through 2N7002s
   (GPIO HIGH = converter OFF), never directly.
2. **The charger joins on the load side of the INA226 shunt**, so the shunt sees charge *and*
   discharge current (coulomb counting for state of charge).
3. **All power returns meet at one star point** (pack −).
4. **E-stop:** NC contact in the relay coil circuit (hardware cut of the motor + vacuum rail); NO
   contact to the power node (sends `ESTOP`); a divider on the switched rail confirms the relay opened.
5. **DevKit back-feed:** nodes take 5 V from the bus. Don't plug USB in at the same time without a diode.
6. **Termination:** 120 Ω only at the CANable and the vacuum node (bus ends). Remove it from the other
   three SN65HVD230 boards.

**Verify against the purchased part before wiring:** WS7040 driver board pins and input voltage,
Charger 25 Click CE/QON pins, DRV8874 PMODE default and CS volts-per-amp, VL53L4CD breakout pull-ups,
Qi receiver output pins, the C6 SuperMini header labels, the 40 mm Nano fan current.
