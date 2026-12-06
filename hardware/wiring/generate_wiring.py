#!/usr/bin/env python3
"""Rice-Bot wiring diagrams: the pin map is the DATA below; pages are generated.

    python3 hardware/wiring/generate_wiring.py      # writes pages/*.xml + pins.md

Each page is plain draw.io mxGraphModel XML in pages/, then written into
ricebot-wiring.drawio through the draw.io MCP server (set_page), see README.md.

Status: PROPOSED pin map (2026-12-01). ESP32-C6 facts from the Espressif
DevKitC-1 user guide: strapping pins GPIO4/5/8/9/15 avoided where possible,
GPIO12/13 = USB (never used), ADC1 = GPIO0-6, onboard RGB LED = GPIO8.
Third-party module pinouts marked (verify) must be checked against the
purchased part before wiring.
"""
import html
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# ----------------------------------------------------------------- wire colours
NET = {  # net class -> (colour, stroke width)
    "vbat": ("#c62828", 3), "12v": ("#e53935", 3), "5v": ("#ef6c00", 2), "3v3": ("#f9a825", 2),
    "gnd": ("#212121", 2), "canh": ("#7b1fa2", 2), "canl": ("#2e7d32", 2),
    "dig": ("#1565c0", 1.5), "pwm": ("#5e35b1", 1.5), "ana": ("#00897b", 1.5),
    "i2c": ("#ad1457", 1.5), "spi": ("#3949ab", 1.5), "data": ("#546e7a", 3), "motor": ("#6d4c41", 3),
}
LEGEND = [("vbat", "Battery / 12.8 V rail"), ("12v", "Switched motor+vacuum rail"), ("5v", "5 V"),
          ("3v3", "3.3 V"), ("gnd", "GND"), ("canh", "CAN_H"), ("canl", "CAN_L"),
          ("dig", "Digital I/O"), ("pwm", "PWM"), ("ana", "Analog"), ("i2c", "I²C"), ("spi", "SPI"),
          ("data", "USB / Ethernet / CSI cable"), ("motor", "Motor phase")]

PIN_H, HEAD = 20, 26


class Page:
    def __init__(self, name, title):
        self.name, self.title = name, title
        self.cells, self.n = [], 0
        self.comps = {}
        self.rows = []  # wire table rows: (from, to, signal, net, note)
        self.bottom = 0

    def _id(self):
        self.n += 1
        return f"c{self.n}"

    def comp(self, cid, title, x, y, w=200, left=(), right=(), fill="#eceff1", note=""):
        """A component with pins down its left and/or right edge. Pins: (pin_id, label)."""
        rows = max(len(left), len(right), 1)
        h = HEAD + rows * PIN_H + (18 if note else 0)
        t = html.escape(title)
        self.cells.append(
            f'<mxCell id="{cid}" value="&lt;b&gt;{html.escape(t)}&lt;/b&gt;" '
            f'style="swimlane;startSize={HEAD};html=1;whiteSpace=wrap;fillColor={fill};rounded=1;arcSize=6;fontSize=12;" '
            f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        half = w / 2 if (left and right) else w
        for side, pins in (("L", left), ("R", right)):
            for i, (pid, label) in enumerate(pins):
                px = 0 if side == "L" or not left else w - half
                if side == "R" and not left:
                    px = 0
                align = "left" if side == "L" else "right"
                self.cells.append(
                    f'<mxCell id="{cid}.{pid}" value="{html.escape(html.escape(label))}" '
                    f'style="text;html=1;align={align};verticalAlign=middle;spacingLeft=4;spacingRight=4;'
                    f'fontSize=10;fontFamily=monospace;strokeColor=#b0bec5;fillColor=#ffffff;" '
                    f'vertex="1" parent="{cid}"><mxGeometry x="{px}" y="{HEAD + i * PIN_H}" width="{half}" '
                    f'height="{PIN_H}" as="geometry"/></mxCell>')
                self.comps[f"{cid}.{pid}"] = (side, title, label)
        if note:
            self.cells.append(
                f'<mxCell id="{cid}._note" value="{html.escape(html.escape(note))}" '
                f'style="text;html=1;fontSize=9;fontColor=#b71c1c;align=center;" vertex="1" parent="{cid}">'
                f'<mxGeometry x="0" y="{h - 18}" width="{w}" height="18" as="geometry"/></mxCell>')
        self.bottom = max(self.bottom, y + h)
        return y + h

    def wire(self, a, b, net, signal="", note=""):
        col, sw = NET[net]
        sa, sb = self.comps[a][0], self.comps[b][0]
        ex = 1 if sa == "R" else 0
        en = 1 if sb == "R" else 0
        lbl = f' value="{html.escape(html.escape(signal))}"' if signal else ' value=""'
        self.cells.append(
            f'<mxCell id="{self._id()}"{lbl} style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=none;'
            f'strokeColor={col};strokeWidth={sw};fontSize=9;fontColor={col};labelBackgroundColor=#ffffff;'
            f'exitX={ex};exitY=0.5;entryX={en};entryY=0.5;jettySize=12;" edge="1" source="{a}" target="{b}" parent="1">'
            f'<mxGeometry relative="1" as="geometry"/></mxCell>')
        fa, fb = self.comps[a], self.comps[b]
        self.rows.append((f"{fa[1]} · {fa[2]}", f"{fb[1]} · {fb[2]}", signal, net, note))

    def text(self, x, y, w, h, value, size=11, style=""):
        self.cells.append(
            f'<mxCell id="{self._id()}" value="{html.escape(value)}" style="text;html=1;whiteSpace=wrap;'
            f'align=left;verticalAlign=top;fontSize={size};{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def legend(self, x, y):
        self.text(x, y, 200, 20, "<b>Wire colours</b>", 11)
        for i, (k, label) in enumerate(LEGEND):
            col, sw = NET[k]
            yy = y + 24 + i * 16
            self.cells.append(
                f'<mxCell id="{self._id()}" value="" style="endArrow=none;html=1;strokeColor={col};strokeWidth={sw};" '
                f'edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{x}" y="{yy + 8}" as="sourcePoint"/>'
                f'<mxPoint x="{x + 36}" y="{yy + 8}" as="targetPoint"/></mxGeometry></mxCell>')
            self.text(x + 42, yy, 180, 16, label, 10)

    def table(self, x, y, w):
        rows = "".join(
            f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td><b>{html.escape(s)}</b></td>"
            f"<td style='color:{NET[n][0]}'>■ {n}</td><td>{html.escape(note)}</td></tr>"
            for a, b, s, n, note in self.rows)
        t = ("<table border='1' cellpadding='3' style='border-collapse:collapse;font-size:10px;width:100%'>"
             "<tr style='background:#eceff1'><th>From</th><th>To</th><th>Signal</th><th>Net</th><th>Note</th></tr>"
             f"{rows}</table>")
        self.text(x, y, w, 22 + 19 * len(self.rows), t, 10)

    def xml(self):
        head = (f'<mxCell id="title" value="&lt;b&gt;{html.escape(html.escape(self.title))}&lt;/b&gt;" '
                'style="text;html=1;fontSize=20;align=left;" vertex="1" parent="1">'
                '<mxGeometry x="40" y="10" width="1100" height="34" as="geometry"/></mxCell>')
        return ('<mxGraphModel adaptiveColors="auto" grid="1" gridSize="10" page="0"><root><mxCell id="0"/>'
                '<mxCell id="1" parent="0"/>' + head + "".join(self.cells) + "</root></mxGraphModel>")


# ---------------------------------------------------------------- shared parts
JST = [("v5", "1 +5V"), ("h", "2 CAN_H"), ("l", "3 CAN_L"), ("g", "4 GND")]   # DroneCAN pinout
SN65_MCU = [("v33", "3V3"), ("gnd", "GND"), ("ctx", "CTX (D)"), ("crx", "CRX (R)")]
SN65_BUS = [("canh", "CANH"), ("canl", "CANL")]
DEVKIT_NOTE = "Bus 5V → 5V pin: unplug USB or add a diode (back-feed)"


def can_block(p, node, mcu, mcu_right, y, term=False):
    """SN65HVD230 + two JST-GH bus connectors for one node, placed just right of
    the MCU (mcu_right = MCU's right edge) from height y down, wired to MCU pins
    mcu.v33, mcu.gnd, mcu.g22 (TWAI TX), mcu.g23 (TWAI RX), mcu.v5, mcu.gndb."""
    t = "120 Ω FITTED (bus end)" if term else "remove 120 Ω (not bus end)"
    x = mcu_right + 60
    yb = p.comp(f"{node}_sn", "SN65HVD230 CAN board", x, y, 220, left=SN65_MCU, right=SN65_BUS,
                fill="#e1f5fe", note=t)
    p.comp(f"{node}_j1", "JST-GH bus IN", x, y + 150, 160, left=JST, fill="#f3e5f5")
    p.comp(f"{node}_j2", "JST-GH bus OUT", x, y + 290, 160, left=JST, fill="#f3e5f5")
    p.wire(f"{mcu}.v33", f"{node}_sn.v33", "3v3", "3V3")
    p.wire(f"{mcu}.gnd", f"{node}_sn.gnd", "gnd", "GND")
    p.wire(f"{mcu}.g22", f"{node}_sn.ctx", "dig", "TWAI_TX", "GPIO22 → transceiver D")
    p.wire(f"{mcu}.g23", f"{node}_sn.crx", "dig", "TWAI_RX", "transceiver R → GPIO23")
    p.wire(f"{node}_sn.canh", f"{node}_j1.h", "canh", "CAN_H")
    p.wire(f"{node}_sn.canl", f"{node}_j1.l", "canl", "CAN_L")
    for pin, net in (("v5", "5v"), ("h", "canh"), ("l", "canl"), ("g", "gnd")):
        p.wire(f"{node}_j1.{pin}", f"{node}_j2.{pin}", net, "", "pass-through (daisy chain)")
    p.wire(f"{node}_j1.v5", f"{mcu}.v5", "5v", "+5V bus", "powers the board; it makes its own 3.3 V")
    p.wire(f"{node}_j1.g", f"{mcu}.gndb", "gnd", "GND")
    return yb


# ===================================================================== pages
pages = []

# --- 1. Drive node -----------------------------------------------------------
p = Page("Drive node", "Drive node — ESP32-C6-DevKitC-1 · 2× DRV8874 · 2× JGB37-520 encoder motors")
mcu_l = [("enla", "GPIO18  ENC_L_A"), ("enlb", "GPIO19  ENC_L_B"), ("enra", "GPIO20  ENC_R_A"),
         ("enrb", "GPIO21  ENC_R_B"), ("v33e", "3V3 (encoders)"), ("gnde", "GND (encoders)")]
mcu_r = [("g10", "GPIO10  EN_L (PWM)"), ("g11", "GPIO11  PH_L"), ("g6", "GPIO6  EN_R (PWM)"),
         ("g7", "GPIO7  PH_R"), ("g2", "GPIO2  CS_L (ADC1_CH2)"), ("g3", "GPIO3  CS_R (ADC1_CH3)"),
         ("g1", "GPIO1  nSLEEP (both)"), ("g0", "GPIO0  nFAULT (both, pull-up)"), ("gndd", "GND (drivers)"),
         ("g22", "GPIO22  TWAI_TX"), ("g23", "GPIO23  TWAI_RX"), ("v33", "3V3"), ("gnd", "GND"),
         ("v5", "5V (in)"), ("gndb", "GND (bus)")]
p.comp("mcu", "ESP32-C6-DevKitC-1 (drive)", 420, 80, 380, left=mcu_l, right=mcu_r, fill="#e8f5e9", note=DEVKIT_NOTE)
for side, y in (("L", 60), ("R", 260)):
    p.comp(f"enc{side}", f"JGB37-520 {side} — encoder wires", 40, y, 220,
           right=[("a", "C1 / A"), ("b", "C2 / B"), ("vcc", "VCC (3.3 V)"), ("gnd", "GND")], fill="#efebe9",
           note="same 6-wire cable as the motor terminals")
    p.comp(f"mot{side}", f"JGB37-520 {side} — motor terminals", 1330, y + 40, 200,
           left=[("m1", "M1 (motor +)"), ("m2", "M2 (motor −)")], fill="#efebe9")
drv_pins = [("en", "EN/IN1"), ("ph", "PH/IN2"), ("cs", "CS (IPROPI)"), ("slp", "nSLEEP"), ("flt", "nFAULT"),
            ("gnd", "GND"), ("pmode", "PMODE (n/c: PH/EN mode, verify)")]
drv_pwr = [("vin", "VIN"), ("pgnd", "GND"), ("o1", "OUT1"), ("o2", "OUT2")]
p.comp("drvL", "Pololu DRV8874 #4035 — LEFT", 900, 40, 340, left=drv_pins, right=drv_pwr, fill="#fff3e0")
p.comp("drvR", "Pololu DRV8874 #4035 — RIGHT", 900, 260, 340, left=drv_pins, right=drv_pwr, fill="#fff3e0")
p.comp("rail", "Motor rail (relay-switched, F1 5 A)", 1330, 470, 220, left=[("v", "+12.8 V MOTOR"), ("g", "GND")],
       fill="#ffebee")
for s, a, b in (("L", "enla", "enlb"), ("R", "enra", "enrb")):
    p.wire(f"enc{s}.a", f"mcu.{a}", "dig", f"ENC_{s}_A", "PCNT unit")
    p.wire(f"enc{s}.b", f"mcu.{b}", "dig", f"ENC_{s}_B", "PCNT unit (quadrature)")
    p.wire(f"enc{s}.vcc", "mcu.v33e", "3v3", "3V3", "Hall encoder at 3.3 V → 3.3 V-safe outputs")
    p.wire(f"enc{s}.gnd", "mcu.gnde", "gnd", "GND")
for s, en, ph, cs in (("L", "g10", "g11", "g2"), ("R", "g6", "g7", "g3")):
    p.wire(f"mcu.{en}", f"drv{s}.en", "pwm", f"EN_{s}", "MCPWM, ~20 kHz")
    p.wire(f"mcu.{ph}", f"drv{s}.ph", "dig", f"PH_{s}", "direction")
    p.wire(f"drv{s}.cs", f"mcu.{cs}", "ana", f"CS_{s}", "current sense (verify V/A vs 3.3 V ADC range)")
    p.wire("mcu.g1", f"drv{s}.slp", "dig", "nSLEEP")
    p.wire(f"drv{s}.flt", "mcu.g0", "dig", "nFAULT", "open-drain, wired-OR")
    p.wire(f"drv{s}.gnd", "mcu.gndd", "gnd", "GND")
    p.wire("rail.v", f"drv{s}.vin", "12v", "VMOT")
    p.wire("rail.g", f"drv{s}.pgnd", "gnd", "PGND")
    p.wire(f"drv{s}.o1", f"mot{s}.m1", "motor", "M1")
    p.wire(f"drv{s}.o2", f"mot{s}.m2", "motor", "M2")
can_block(p, "drive", "mcu", 800, 480)
p.legend(1620, 60)
pages.append(p)

# --- 2. Sensor node ----------------------------------------------------------
p = Page("Sensor node", "Sensor node — ESP32-C6-DevKitC-1 · ICM-42688-P · 2× VL53L4CD · bumpers · wheel-drop · buzzer")
mcu_l = [("g6", "GPIO6  SPI_SCLK"), ("g7", "GPIO7  SPI_MOSI"), ("g2", "GPIO2  SPI_MISO"), ("g10", "GPIO10  IMU_CS"),
         ("g11", "GPIO11  IMU_INT1"), ("v33i", "3V3 (IMU)"), ("gndi", "GND (IMU)"),
         ("g19", "GPIO19  I2C_SDA"), ("g18", "GPIO18  I2C_SCL"), ("g4", "GPIO4  XSHUT_L"), ("g5", "GPIO5  XSHUT_R"),
         ("v33t", "3V3 (ToF)"), ("gndt", "GND (ToF)")]
mcu_r = [("g0", "GPIO0  BUMP_L"), ("g1", "GPIO1  BUMP_R"), ("g20", "GPIO20  DROP_L"), ("g21", "GPIO21  DROP_R"),
         ("gnds", "GND (switch common)"), ("g3", "GPIO3  BUZZER"), ("g8", "GPIO8  onboard RGB LED (status)"),
         ("g22", "GPIO22  TWAI_TX"), ("g23", "GPIO23  TWAI_RX"), ("v33", "3V3"), ("gnd", "GND"),
         ("v5", "5V (in)"), ("gndb", "GND (bus)")]
p.comp("mcu", "ESP32-C6-DevKitC-1 (sensor) — mount near (0,0)", 420, 80, 400, left=mcu_l, right=mcu_r,
       fill="#e8f5e9", note=DEVKIT_NOTE)
p.comp("imu", "ICM-42688-P breakout (SPI)", 40, 60, 240,
       right=[("sclk", "SCL/SCLK"), ("sdi", "SDA/SDI"), ("sdo", "SDO/AD0"), ("cs", "CS"), ("int", "INT1"),
              ("vcc", "VCC 3.3 V"), ("gnd", "GND")], fill="#e3f2fd")
for i, s in enumerate(("L", "R")):
    p.comp(f"tof{s}", f"VL53L4CD ToF — front {'left' if s == 'L' else 'right'} corner", 40, 250 + i * 170, 240,
           right=[("sda", "SDA"), ("scl", "SCL"), ("xs", "XSHUT"), ("vin", "VIN"), ("gnd", "GND")], fill="#e3f2fd",
           note="I²C 0x29 default; XSHUT sequencing sets 2nd address")
p.wire("imu.sclk", "mcu.g6", "spi", "SCLK", "FSPICLK (IO MUX)")
p.wire("imu.sdi", "mcu.g7", "spi", "MOSI", "FSPID")
p.wire("imu.sdo", "mcu.g2", "spi", "MISO", "FSPIQ")
p.wire("imu.cs", "mcu.g10", "spi", "CS")
p.wire("imu.int", "mcu.g11", "dig", "IMU_INT1", "data-ready")
p.wire("imu.vcc", "mcu.v33i", "3v3", "3V3")
p.wire("imu.gnd", "mcu.gndi", "gnd", "GND")
for s, xs in (("L", "g4"), ("R", "g5")):
    p.wire(f"tof{s}.sda", "mcu.g19", "i2c", "SDA", "shared bus, 4.7 kΩ pull-ups on breakout")
    p.wire(f"tof{s}.scl", "mcu.g18", "i2c", "SCL")
    p.wire(f"tof{s}.xs", f"mcu.{xs}", "dig", f"XSHUT_{s}", "strapping pin: breakout pull-up keeps it high at boot (OK)")
    p.wire(f"tof{s}.vin", "mcu.v33t", "3v3", "3V3")
    p.wire(f"tof{s}.gnd", "mcu.gndt", "gnd", "GND")
sw = [("bumpL", "Bumper switch L (NO)", "g0", "BUMP_L"), ("bumpR", "Bumper switch R (NO)", "g1", "BUMP_R"),
      ("dropL", "Wheel-drop switch L (NO)", "g20", "DROP_L"), ("dropR", "Wheel-drop switch R (NO)", "g21", "DROP_R")]
for i, (cid, t, g, sig) in enumerate(sw):
    p.comp(cid, t, 920, 60 + i * 90, 200, left=[("c", "C"), ("no", "NO")], fill="#fffde7")
    p.wire(f"mcu.{g}", f"{cid}.no", "dig", sig, "internal pull-up; closed = LOW")
    p.wire("mcu.gnds", f"{cid}.c", "gnd", "GND")
p.comp("buz", "Buzzer driver: 2N7002 + 5 V active buzzer", 920, 430, 260,
       left=[("gate", "Gate (100 Ω, 100 kΩ to GND)"), ("src", "Source → GND"), ("bz", "Buzzer + ← 5V")],
       fill="#fffde7")
p.wire("mcu.g3", "buz.gate", "dig", "BUZZER")
p.wire("buz.src", "mcu.gnds", "gnd", "GND")
p.wire("buz.bz", "mcu.v5", "5v", "+5V")
can_block(p, "sensor", "mcu", 820, 520)
p.legend(1500, 60)
pages.append(p)

# --- 3. Vacuum node ----------------------------------------------------------
p = Page("Vacuum node", "Vacuum node — ESP32-C6 SuperMini · WS7040-12V blower + driver · INA180 · LED floor light")
mcu_l = [("g21", "GPIO21  FAN_EN (MOSFET)"), ("g20", "GPIO20  FAN_PWM"), ("g14", "GPIO14  FAN_TACH (FG)"),
         ("g1", "GPIO1  FAN_I (ADC1_CH1)"), ("g3", "GPIO3  LED_PWM (MOSFET)"), ("v33a", "3V3 (INA180)"),
         ("gnda", "GND (signals)")]
mcu_r = [("g22", "GPIO22  TWAI_TX"), ("g23", "GPIO23  TWAI_RX"), ("v33", "3V3"), ("gnd", "GND"),
         ("v5", "5V (in)"), ("gndb", "GND (bus)")]
p.comp("mcu", "ESP32-C6 SuperMini (vacuum)", 470, 120, 360, left=mcu_l, right=mcu_r, fill="#e8f5e9",
       note="safe GPIOs only (0-3,14,20-23); verify header labels")
p.comp("fet", "Logic-level N-MOSFET module (fan supply)", 40, 40, 300,
       right=[("in", "SIG / gate"), ("gnd", "GND")], left=[("vin", "V+ in"), ("vout", "V+ out → driver")],
       fill="#fff3e0")
p.comp("drv", "WS7040 driver board (verify pinout)", 40, 200, 300,
       right=[("pwm", "PWM / 0-5 V speed"), ("fg", "FG (tach, open-collector)"), ("gnd", "GND (signal)")],
       left=[("vp", "V+ (rated ≥ 15 V?)"), ("vg", "GND"), ("ma", "U"), ("mb", "V"), ("mc", "W")], fill="#fff3e0",
       note="If driver is 12 V-only: add 12 V buck-boost before V+")
p.comp("ina", "INA180 shunt amp (or ACS724)", 40, 420, 300,
       right=[("out", "OUT (analog)"), ("vs", "VS 3.3 V"), ("gnd", "GND")],
       left=[("inp", "IN+ (shunt high side)"), ("inn", "IN− → fan V+")], fill="#e0f2f1",
       note="Shunt + gain: full-scale ≤ 3.3 V at ~6 A")
p.comp("led", "LED strip driver: AO3400 low-side", 40, 600, 300,
       right=[("gate", "Gate (100 Ω, 100 kΩ to GND)"), ("src", "Source → GND")], left=[("drain", "Drain ← LED −")],
       fill="#fffde7")
p.comp("rail", "Vacuum rail (relay-switched, F2 15 A)", -320, 420, 220, right=[("v", "+12.8 V VAC"), ("g", "GND")],
       fill="#ffebee")
p.comp("cb", "CB1 5 A resettable breaker (fan branch, A-V15)", -320, 40, 220,
       right=[("in", "IN ← VAC"), ("out", "OUT → fan branch")], fill="#ffebee",
       note="part open: eFuse or blade breaker (A-V16)")
p.comp("fan", "WS7040-12V blower (3-phase BLDC)", -320, 220, 220, right=[("u", "U"), ("v", "V"), ("w", "W")],
       fill="#efebe9")
p.comp("strip", "LED floor light strip 12 V", -320, 600, 220, right=[("p", "+"), ("m", "−")], fill="#efebe9")
p.wire("mcu.g21", "fet.in", "dig", "FAN_EN", "standby: cut driver supply")
p.wire("mcu.g20", "drv.pwm", "pwm", "FAN_PWM", "3.3 V PWM into 0-5 V input (verify threshold)")
p.wire("drv.fg", "mcu.g14", "dig", "FAN_TACH", "pull-up to 3.3 V on the ESP side")
p.wire("ina.out", "mcu.g1", "ana", "FAN_I", "clog / full-bin detection")
p.wire("mcu.g3", "led.gate", "pwm", "LED_PWM", "dimming")
p.wire("mcu.v33a", "ina.vs", "3v3", "3V3")
for a in ("drv.gnd", "ina.gnd", "led.src", "fet.gnd"):
    p.wire(a, "mcu.gnda", "gnd", "GND")
p.wire("rail.v", "cb.in", "12v", "VAC")
p.wire("cb.out", "ina.inp", "12v", "VAC FAN", "trips > 5 A; the LED stays on the rail side")
p.wire("ina.inn", "fet.vin", "12v", "VAC (sensed)")
p.wire("fet.vout", "drv.vp", "12v", "FAN V+")
p.wire("drv.vg", "rail.g", "gnd", "PGND")
p.wire("drv.ma", "fan.u", "motor", "U")
p.wire("drv.mb", "fan.v", "motor", "V")
p.wire("drv.mc", "fan.w", "motor", "W")
p.wire("strip.p", "rail.v", "12v", "LED +")
p.wire("strip.m", "led.drain", "12v", "LED −")
can_block(p, "vacuum", "mcu", 830, 140, term=True)
p.legend(1500, 60)
pages.append(p)

# --- 4. Power node + distribution -------------------------------------------
p = Page("Power node", "Power node + distribution — ESP32-C6-DevKitC-1 · INA226 · Charger 25 Click (BQ25792) · Qi · bucks · e-stop")
mcu_l = [("g19", "GPIO19  I2C_SDA"), ("g18", "GPIO18  I2C_SCL"), ("g20", "GPIO20  CHG_INT"),
         ("g21", "GPIO21  INA_ALERT"), ("g2", "GPIO2  PACK_NTC (ADC1_CH2)"),
         ("v33p", "3V3 (I²C devices)"), ("gndp", "GND (signals)")]
mcu_r = [("g10", "GPIO10  PI_EN (via NMOS)"), ("g11", "GPIO11  NANO_EN (via NMOS)"), ("g0", "GPIO0  ESTOP_NO"),
         ("g3", "GPIO3  WAKE_BTN"), ("g1", "GPIO1  RAIL_SENSE (ADC1_CH1)"), ("g8", "GPIO8  onboard RGB LED"),
         ("gnds", "GND (switches)"),
         ("g22", "GPIO22  TWAI_TX"), ("g23", "GPIO23  TWAI_RX"), ("v33", "3V3"), ("gnd", "GND"),
         ("v5", "5V (in)"), ("gndb", "GND (bus)")]
p.comp("mcu", "ESP32-C6-DevKitC-1 (power) + Wi-Fi wake", 760, 520, 420, left=mcu_l, right=mcu_r, fill="#e8f5e9",
       note=DEVKIT_NOTE)
# power path
p.comp("bat", "4S LiFePO4 pack 12.8 V (BMS) — XT60", 40, 60, 240, right=[("p", "+ (XT60)"), ("m", "− (XT60)"),
       ("ntc", "NTC lead A"), ("ntcb", "NTC lead B")], fill="#ffebee")
p.comp("ina", "INA226 breakout (0x40)", 360, 140, 260, left=[("inp", "IN+ / VBUS"), ("gnd2", "GND (power)")],
       right=[("inn", "IN− (to loads)"), ("sda", "SDA"), ("scl", "SCL"), ("alert", "ALERT"), ("vcc", "VCC 3.3 V"),
              ("gnd", "GND")], fill="#e0f2f1", note="shunt in pack + lead (high side)")
p.comp("sw", "Main switch ≥ 20 A", 760, 40, 180, left=[("i", "IN")], right=[("o", "OUT")], fill="#ffebee")
p.comp("fuse", "Mini blade fuse block", 960, 40, 240, left=[("in", "BUS +")],
       right=[("f0", "F0 20 A  switched-rail feed"), ("f3", "F3 5 A  compute"), ("f4", "F4 3 A  logic"),
              ("f5", "F5 2 A  relay coil")], fill="#ffebee")
p.comp("estop", "E-stop 22 mm (NC + NO)", 1620, 200, 220, left=[("nc1", "NC 1"), ("nc2", "NC 2"), ("no1", "NO 1"),
       ("no2", "NO 2")], fill="#ffcdd2")
p.comp("relay", "12 V automotive relay 30-40 A", 1620, 40, 220, left=[("85", "85 coil +"), ("86", "86 coil −"),
       ("30", "30 COM")], right=[("87", "87 NO")], fill="#ffcdd2")
p.comp("sfuse", "Inline fuses (switched rails)", 1900, 40, 260, left=[("i1", "F1 in"), ("i2", "F2 in")],
       right=[("o1", "F1 5 A → drive rail (DRV8874 VIN)"), ("o2", "F2 15 A → vacuum rail")], fill="#ffebee")
p.comp("bpi", "Pololu D36V50F5 (Pi)", 1500, 440, 220, left=[("vin", "VIN"), ("en", "EN"), ("gnd", "GND")],
       right=[("vout", "VOUT 5 V → Pi"), ("og", "GND → Pi")], fill="#fff3e0")
p.comp("bnano", "Pololu D36V50F5 (Nano)", 1500, 580, 220, left=[("vin", "VIN"), ("en", "EN"), ("gnd", "GND")],
       right=[("vout", "VOUT 5 V → Nano USB-C"), ("og", "GND → Nano")], fill="#fff3e0")
p.comp("blog", "Pololu D36V28F5 (logic bus)", 1500, 720, 220, left=[("vin", "VIN"), ("gnd", "GND")],
       right=[("vout", "VOUT → JST-GH +5V"), ("og", "GND → JST-GH")], fill="#fff3e0", note="always on (power node lives here)")
p.comp("q1", "2N7002 ×2 (EN pull-down)", 1260, 1000, 180, left=[("g1", "Gate Pi"), ("g2", "Gate Nano"), ("s", "Sources")],
       right=[("d1", "Drain Pi EN"), ("d2", "Drain Nano EN")], fill="#fffde7", note="GPIO HIGH = converter OFF")
p.comp("qi", "Qi receiver 15 W (5-12 V out)", 40, 340, 240, right=[("o", "VOUT"), ("g", "GND")], fill="#e8eaf6",
       note="coil on chassis underside")
p.comp("chg", "MikroE Charger 25 Click (BQ25792, 0x6B)", 360, 340, 300,
       left=[("vin", "VIN (3.6-24 V)"), ("gin", "GND")],
       right=[("vbat", "VBAT → bus side of shunt (fuse)"), ("sda", "SDA"), ("scl", "SCL"), ("int", "INT"), ("v33", "3V3 (mikroBUS)"),
              ("gnd", "GND")], fill="#e8eaf6", note="configure 4S LFP 14.4-14.6 V over I²C; CE/QON pins: verify")
p.comp("ntcr", "NTC divider: 10 kΩ (3V3 → midpoint)", 40, 480, 240,
       right=[("top", "3V3"), ("mid", "midpoint = NTC A"), ("nb", "NTC B (to GND)"), ("gnd", "GND")], fill="#e0f2f1",
       note="NTC from midpoint to GND; check β/10 k value")
p.comp("div", "Rail sense divider 47k/10k (+100 nF)", 1800, 900, 240, left=[("top", "+ motor rail"), ("mid", "midpoint"),
       ("bot", "GND")], fill="#e0f2f1", note="14.6 V → 2.56 V")
p.comp("gbar", "Power GND star point", 1000, 200, 140,
       left=[("bat", "pack − (XT60)"), ("relay", "relay 86"), ("bpi", "buck Pi"), ("bnano", "buck Nano"),
              ("blog", "buck logic"), ("ina", "INA226 GND"), ("div", "divider")], fill="#cfd8dc")
p.comp("wake", "Wake push-button", 40, 720, 240, right=[("a", "A"), ("b", "B")], fill="#fffde7")
p.wire("bat.p", "ina.inp", "vbat", "PACK +")
p.wire("ina.inn", "sw.i", "vbat", "PACK + (sensed)")
p.wire("sw.o", "fuse.in", "vbat", "BUS +")
p.wire("fuse.f5", "estop.nc1", "vbat", "COIL feed")
p.wire("estop.nc2", "relay.85", "vbat", "COIL +", "pressing E-stop opens NC → relay drops")
p.wire("relay.86", "gbar.relay", "gnd", "COIL −")
p.wire("bat.m", "gbar.bat", "gnd", "PACK −", "star point: all power returns meet here")
p.wire("fuse.f0", "relay.30", "vbat", "SW FEED")
p.wire("relay.87", "sfuse.i1", "12v", "SWITCHED")
p.wire("relay.87", "sfuse.i2", "12v", "SWITCHED")
p.wire("fuse.f3", "bpi.vin", "vbat", "COMPUTE")
p.wire("fuse.f3", "bnano.vin", "vbat", "COMPUTE")
p.wire("fuse.f4", "blog.vin", "vbat", "LOGIC")
for b in ("bpi", "bnano", "blog"):
    p.wire(f"{b}.gnd", f"gbar.{b}", "gnd", "GND")
p.wire("q1.d1", "bpi.en", "dig", "PI_EN̅", "EN pulled up to VIN on board: never drive it from a GPIO directly")
p.wire("q1.d2", "bnano.en", "dig", "NANO_EN̅")
p.wire("mcu.g10", "q1.g1", "dig", "PI_OFF")
p.wire("mcu.g11", "q1.g2", "dig", "NANO_OFF")
p.wire("q1.s", "mcu.gnds", "gnd", "GND")
p.wire("estop.no1", "mcu.g0", "dig", "ESTOP_NO", "pressed = LOW (pull-up); power node sends ESTOP 0x010")
p.wire("estop.no2", "mcu.gnds", "gnd", "GND")
p.wire("sfuse.o1", "div.top", "12v", "MOTOR RAIL")
p.wire("div.mid", "mcu.g1", "ana", "RAIL_SENSE", "relay actually closed?")
p.wire("div.bot", "gbar.div", "gnd", "GND")
p.wire("qi.o", "chg.vin", "12v", "QI 5-12 V")
p.wire("qi.g", "chg.gin", "gnd", "GND")
p.wire("chg.vbat", "ina.inn", "vbat", "CHARGE", "inline fuse (S7); joins on the load side of the shunt so INA226 counts charge AND discharge")
p.wire("ina.sda", "mcu.g19", "i2c", "SDA")
p.wire("ina.scl", "mcu.g18", "i2c", "SCL")
p.wire("chg.sda", "mcu.g19", "i2c", "SDA", "shared I²C")
p.wire("chg.scl", "mcu.g18", "i2c", "SCL")
p.wire("chg.int", "mcu.g20", "dig", "CHG_INT", "open-drain, pull-up")
p.wire("ina.alert", "mcu.g21", "dig", "INA_ALERT", "optional over-current alert")
p.wire("ina.vcc", "mcu.v33p", "3v3", "3V3")
p.wire("chg.v33", "mcu.v33p", "3v3", "3V3")
p.wire("ina.gnd", "mcu.gndp", "gnd", "GND")
p.wire("chg.gnd", "mcu.gndp", "gnd", "GND")
p.wire("ina.gnd2", "gbar.ina", "gnd", "GND")
p.wire("ntcr.top", "mcu.v33p", "3v3", "3V3")
p.wire("ntcr.mid", "mcu.g2", "ana", "PACK_NTC")
p.wire("bat.ntc", "ntcr.mid", "ana", "NTC A")
p.wire("bat.ntcb", "ntcr.nb", "gnd", "NTC B")
p.wire("ntcr.nb", "ntcr.gnd", "gnd", "GND", "on the divider board")
p.wire("ntcr.gnd", "mcu.gndp", "gnd", "GND")
p.wire("wake.a", "mcu.g3", "dig", "WAKE_BTN", "pull-up; pressed = LOW")
p.wire("wake.b", "mcu.gnds", "gnd", "GND")
can_block(p, "power", "mcu", 1180, 1130)
p.wire("blog.vout", "power_j2.v5", "5v", "+5V → bus", "logic buck feeds the JST-GH chain here")
p.wire("blog.og", "power_j2.g", "gnd", "GND → bus")
p.legend(40, 840)
pages.append(p)

# --- 5. Raspberry Pi ---------------------------------------------------------
p = Page("Raspberry Pi 4B", "Raspberry Pi 4B — ROS 2 computer: CANable, RPLIDAR C1, Ethernet to Nano, power")
p.comp("pi", "Raspberry Pi 4B (4 GB+)", 520, 80, 360,
       left=[("p2", "GPIO hdr pin 2  5V"), ("p4", "GPIO hdr pin 4  5V"), ("p6", "GPIO hdr pin 6  GND"),
             ("p9", "GPIO hdr pin 9  GND")],
       right=[("usb3a", "USB 3.0 port A"), ("usb2a", "USB 2.0 port A"), ("usb2b", "USB 2.0 port B"), ("eth", "Ethernet RJ45"),
              ("fan5", "fan 5V (Active Cooler hdr)")], fill="#e8f5e9",
       note="5 V via header pins bypasses the polyfuse: fused upstream (F3)")
p.comp("buck", "D36V50F5 (Pi) — from Power node page", 120, 80, 260, right=[("v", "VOUT 5 V"), ("g", "GND")],
       fill="#fff3e0")
p.comp("canable", "CANable 2.0 (candleLight → can0)", 1000, 40, 280, left=[("usb", "USB")],
       right=[("h", "CAN_H"), ("l", "CAN_L"), ("g", "GND"), ("term", "120 Ω term: ON (bus end)")], fill="#e1f5fe")
p.comp("lidad", "RPLIDAR C1 USB adapter (UART→USB)", 1000, 210, 280, left=[("usb", "USB")],
       right=[("v5", "5V"), ("g", "GND"), ("tx", "RX ← lidar TX"), ("rx", "TX → lidar RX")], fill="#e3f2fd")
p.comp("lidar", "RPLIDAR C1", 1360, 210, 180, left=[("v5", "VCC 5V"), ("g", "GND"), ("tx", "TX"), ("rx", "RX")],
       fill="#e3f2fd")
p.comp("pad", "Gamepad (USB dongle / BT)", 1000, 380, 280, left=[("usb", "USB")], fill="#eceff1")
p.comp("nano", "Jetson Nano 2 GB — see its page", 1000, 470, 280, left=[("eth", "Ethernet RJ45")], fill="#e8eaf6",
       note="direct cable, static IPs, UDP detections :5600")
p.comp("bus", "JST-GH bus → drive node IN", 1360, 40, 180, left=[("h", "2 CAN_H"), ("l", "3 CAN_L"), ("g", "4 GND")],
       fill="#f3e5f5", note="pin 1 (+5V) not connected here")
p.wire("buck.v", "pi.p2", "5v", "+5V")
p.wire("buck.v", "pi.p4", "5v", "+5V", "both 5V pins for current")
p.wire("buck.g", "pi.p6", "gnd", "GND")
p.wire("buck.g", "pi.p9", "gnd", "GND")
p.wire("pi.usb2a", "canable.usb", "data", "USB", "gs_usb → can0, 500 kbit/s")
p.wire("pi.usb3a", "lidad.usb", "data", "USB", "sllidar_ros2 /dev/ttyUSB0, 460800 baud")
p.wire("lidad.v5", "lidar.v5", "5v", "5V")
p.wire("lidad.g", "lidar.g", "gnd", "GND")
p.wire("lidar.tx", "lidad.tx", "dig", "UART TX→RX")
p.wire("lidad.rx", "lidar.rx", "dig", "UART RX←TX")
p.wire("pi.usb2b", "pad.usb", "data", "USB")
p.wire("pi.eth", "nano.eth", "data", "Ethernet")
p.wire("canable.h", "bus.h", "canh", "CAN_H")
p.wire("canable.l", "bus.l", "canl", "CAN_L")
p.wire("canable.g", "bus.g", "gnd", "GND", "common ground with the nodes")
p.legend(1600, 60)
pages.append(p)

# --- 6. Jetson Nano ----------------------------------------------------------
p = Page("Jetson Nano 2GB", "Jetson Nano 2 GB — camera + detector (no ROS): power, CSI camera, Ethernet, fan")
p.comp("nano", "Jetson Nano 2 GB dev kit", 520, 80, 380,
       left=[("usbc", "USB-C power (5 V 3 A)"), ("p4", "40-pin hdr pin 4  5V (fan)"), ("p6", "40-pin hdr pin 6  GND (fan)")],
       right=[("csi", "CSI camera connector (15-pin FFC)"), ("eth", "Ethernet RJ45")], fill="#e8eaf6",
       note="40-pin GPIO otherwise unused")
p.comp("buck", "D36V50F5 (Nano) — from Power node page", 120, 60, 280,
       right=[("v", "VOUT 5 V → USB-C pigtail VBUS"), ("g", "GND → USB-C GND")], fill="#fff3e0",
       note="EN switched by power node (deep standby)")
p.comp("fan", "40 mm 5 V fan (heatsink)", 120, 220, 280, right=[("v", "+ (red)"), ("g", "− (black)")], fill="#eceff1")
p.comp("cam", "IMX219-120 camera (Waveshare)", 1000, 60, 260, left=[("ffc", "15-pin FFC")], fill="#e3f2fd",
       note="short ribbon; nvarguscamerasrc")
p.comp("pi", "Raspberry Pi 4B — see its page", 1000, 200, 260, left=[("eth", "Ethernet RJ45")], fill="#e8f5e9")
p.wire("buck.v", "nano.usbc", "5v", "+5V")
p.wire("buck.g", "nano.usbc", "gnd", "GND")
p.wire("fan.v", "nano.p4", "5v", "+5V")
p.wire("fan.g", "nano.p6", "gnd", "GND")
p.wire("nano.csi", "cam.ffc", "data", "MIPI CSI-2 (FFC)")
p.wire("nano.eth", "pi.eth", "data", "Ethernet", "UDP detections → Pi vision_bridge")
p.legend(1350, 60)
pages.append(p)

# --- 7. CAN bus overview ---------------------------------------------------
p = Page("CAN bus", "CAN bus — topology, transceivers, termination (CAN 2.0B, 500 kbit/s, JST-GH DroneCAN pinout)")
chain = [("canable", "CANable 2.0 (on Pi USB)", "120 Ω ON — bus end A"),
         ("drive", "Drive node (DevKitC-1 + SN65HVD230)", "no termination"),
         ("sensor", "Sensor node (DevKitC-1 + SN65HVD230)", "no termination"),
         ("power", "Power node (DevKitC-1 + SN65HVD230)", "no termination; D36V28F5 injects +5V here"),
         ("vacuum", "Vacuum node (SuperMini + SN65HVD230)", "120 Ω ON — bus end B (farthest)")]
for i, (cid, t, note) in enumerate(chain):
    left = [] if cid == "canable" else JST
    p.comp(cid, t, 40 + i * 330, 120, 260, left=left, right=JST, fill="#e1f5fe" if "120" in note else "#eceff1", note=note)
for (a, *_), (b, *_) in zip(chain, chain[1:]):
    for pin, net, sig in (("v5", "5v", "+5V"), ("h", "canh", "CAN_H"), ("l", "canl", "CAN_L"), ("g", "gnd", "GND")):
        if a == "canable" and pin == "v5":
            continue
        p.wire(f"{a}.{pin}", f"{b}.{pin}", net, sig, "JST-GH 4-pin, CAN_H/CAN_L twisted")
p.text(40, 330, 1600, 160,
       "<b>Rules.</b> One linear bus, no stubs longer than ~0.3 m. Termination only at the two ends (CANable, vacuum node): "
       "<b>remove the 120 Ω resistor from the drive, sensor and power SN65HVD230 boards</b>. Measure 60 Ω between CAN_H and "
       "CAN_L with power off. Each SN65HVD230 runs from its node's 3.3 V, Rs tied to GND (high-speed). ESP32 TWAI: "
       "GPIO22 = TX → board CTX, GPIO23 = RX ← board CRX, on every node. The CANable does not supply +5V; the logic "
       "buck (power node page) feeds pin 1 of the chain. Node order follows the chassis layout and may change; keep the "
       "ends terminated.", 12)
p.legend(40, 520)
pages.append(p)



# --- 8. Transceivers -------------------------------------------------------
p = Page("Transceivers", "CAN transceivers — 4× SN65HVD230 (one per ESP32-C6 node) + CANable 2.0 on the Pi, full pinout")
CAN_MCU = [("v33", "3V3"), ("gnd", "GND"), ("g22", "GPIO22  TWAI_TX"), ("g23", "GPIO23  TWAI_RX"),
           ("v5", "5V (in)"), ("gndb", "GND (bus)")]
p.comp("pi", "Raspberry Pi 4B", -260, 500, 200, right=[("usb", "USB 2.0 port")], fill="#e8f5e9")
p.comp("canable", "CANable 2.0 (candleLight → can0)", 40, 500, 220, left=[("usb", "USB")],
       right=[("h", "CAN_H"), ("l", "CAN_L"), ("g", "GND")], fill="#e1f5fe", note="120 Ω ON (bus end A)")
p.wire("pi.usb", "canable.usb", "data", "USB", "gs_usb, 500 kbit/s")
nodes = [("drive", "DevKitC-1"), ("sensor", "DevKitC-1"), ("power", "DevKitC-1"), ("vacuum", "SuperMini")]
for i, (node, board) in enumerate(nodes):
    x = 40 + i * 560
    p.comp(f"{node}_mcu", f"ESP32-C6 {board} ({node}) — CAN pins", x, 300, 220, right=CAN_MCU, fill="#e8f5e9")
    can_block(p, node, f"{node}_mcu", x + 220, 300, term=(node == "vacuum"))
p.wire("canable.h", "drive_j1.h", "canh", "CAN_H", "bus start")
p.wire("canable.l", "drive_j1.l", "canl", "CAN_L")
p.wire("canable.g", "drive_j1.g", "gnd", "GND")
for (a, _), (b, _) in zip(nodes, nodes[1:]):
    for pin, net, sig in (("v5", "5v", "+5V"), ("h", "canh", "CAN_H"), ("l", "canl", "CAN_L"), ("g", "gnd", "GND")):
        p.wire(f"{a}_j2.{pin}", f"{b}_j1.{pin}", net, sig, f"{a} OUT → {b} IN")
p.text(40, p.bottom + 30, 1800, 60,
       "<b>SN65HVD230 board pins:</b> 3V3 (from the node's DevKit 3.3 V), GND, CTX = driver input D (from TWAI TX), "
       "CRX = receiver output R (to TWAI RX), CANH, CANL. Rs to GND = high-speed mode. Bus pins tolerate −4…+16 V. "
       "<b>Termination:</b> remove the on-board 120 Ω on drive, sensor and power; keep it on vacuum (bus end B). "
       "The +5V on the bus comes from the power node's D36V28F5 (Power node page); the CANable does not supply it.", 11)
p.bottom += 100
p.legend(2300, 60)
pages.append(p)


# --- 0. Index: code modules → hardware → pages ---------------------------
p = Page("Index", "Rice-Bot wiring — index: code module → hardware → page")
rows = [
    ("src/modules/ros", "Raspberry Pi 4B (ROS 2 Jazzy)", "Raspberry Pi 4B", "power, CANable (USB), RPLIDAR C1, gamepad, Ethernet"),
    ("src/modules/models", "Jetson Nano 2 GB (camera + detector, no ROS)", "Jetson Nano 2GB", "power, IMX219 CSI camera, Ethernet, fan"),
    ("src/modules/firmware · drive-node", "ESP32-C6-DevKitC-1 + SN65HVD230", "Drive node", "2× DRV8874, 2× JGB37-520 encoder motors"),
    ("src/modules/firmware · sensor-node", "ESP32-C6-DevKitC-1 + SN65HVD230", "Sensor node", "ICM-42688-P, 2× VL53L4CD, bumpers, wheel-drop, buzzer"),
    ("src/modules/firmware · vacuum-node", "ESP32-C6 SuperMini + SN65HVD230", "Vacuum node", "WS7040 blower + driver, INA180, LED floor light"),
    ("src/modules/firmware · power-node", "ESP32-C6-DevKitC-1 + SN65HVD230", "Power node", "pack, INA226, BQ25792 charger, Qi, bucks, e-stop/relay"),
    ("(all) CAN transceivers", "4× SN65HVD230 + CANable 2.0", "Transceivers", "full transceiver pinouts, bus connectors, termination"),
    ("(all) CAN bus", "JST-GH DroneCAN chain, 500 kbit/s", "CAN bus", "topology and termination"),
]
t = ("<table border='1' cellpadding='6' style='border-collapse:collapse;font-size:12px'>"
     "<tr style='background:#eceff1'><th>Code module</th><th>Hardware</th><th>Page</th><th>Covers</th></tr>"
     + "".join(f"<tr><td><code>{html.escape(a)}</code></td><td>{html.escape(b)}</td><td><b>{html.escape(c)}</b></td>"
               f"<td>{html.escape(d)}</td></tr>" for a, b, c, d in rows) + "</table>")
p.text(40, 70, 1100, 320, t, 12)
p.text(40, 400, 1100, 80,
       "<b>Status: PROPOSED pin map (2026-12-01).</b> Source of truth: <code>generate_wiring.py</code> (pages are generated; "
       "edit the script, not the diagram). Parts marked <i>verify</i> must be checked against the purchased module. "
       "Wire colours: see the legend on each page.", 12)
pages.append(p)

# Reading order: index, bus overview, transceivers, computers, then the four nodes.
pages = [pages[8], pages[6], pages[7], pages[4], pages[5], pages[0], pages[1], pages[2], pages[3]]


# ------------------------------------------------------------------- outputs
def main():
    out = HERE / "pages"
    out.mkdir(exist_ok=True)
    md = ["# Rice-Bot pin map (generated by generate_wiring.py — edit the script, not this file)\n",
          "Status: **PROPOSED** (2026-12-01). Items marked *verify* depend on the purchased module.\n"]
    for i, pg in enumerate(pages):
        if pg.rows and pg.name not in ("CAN bus",):
            pg.table(40, pg.bottom + 60, 1500)
        (out / f"{i}.xml").write_text(pg.xml())
        md.append(f"\n## {pg.title}\n\n| From | To | Signal | Net | Note |\n|---|---|---|---|---|")
        md += [f"| {a} | {b} | {s} | {n} | {note} |" for a, b, s, n, note in pg.rows]
    (HERE / "pins.md").write_text("\n".join(md) + "\n")
    names = [pg.name for pg in pages]
    (out / "names.txt").write_text("\n".join(names) + "\n")
    print(f"wrote {len(pages)} pages: {', '.join(names)}")


if __name__ == "__main__":
    main()
