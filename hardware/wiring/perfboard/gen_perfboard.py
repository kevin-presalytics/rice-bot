#!/usr/bin/env python3
"""Perfboard carrier layouts (ADR 0013, scenario S1): hole-level diagrams + wire lists.

Writes perfboard.html (printed to PDF with headless Chrome). Grid = 2.54 mm. Wires are drawn on the
SOLDER side as straight point-to-point links (insulated wire, may cross); GND goes to the rail rows.
SOURCE of every connection: the GPIO map in pins.md (cross-checked below). Module pin ORDER is from the
vendor page for the ESP32-C6-DevKitC-1 and the SuperMini; everything marked ASSUMED is a guess to verify.
"""
import math, re, sys, html, pathlib
HERE = pathlib.Path(__file__).parent
P = 24.0  # px per hole

# ---------------------------------------------------------------- part pin tables
DK_J1 = ['3V3','RST','IO4','IO5','IO6','IO7','IO0','IO1','IO8','IO10','IO11','IO2','IO3','5V','GND_a','NC']
DK_J3 = ['GND_b','IO16','IO17','IO15','IO23','IO22','IO21','IO20','IO19','IO18','IO9','GND_c','IO13','IO12','GND_d','NC2']
SM_L = ['IO16','IO17','IO0','IO1','IO2','IO3','IO4','IO5','IO6','IO7']          # SuperMini left, USB at top
SM_R = ['5V','GND','3V3','IO20','IO19','IO18','IO15','IO14','IO9','IO8']         # right
SN = ['3V3','GND','D','R','CANH','CANL']                                         # ASSUMED order of a 6-hole socket

class Board:
    def __init__(s, key, title, W, H, sub):
        s.key,s.title,s.W,s.H,s.sub = key,title,W,H,sub
        s.parts=[]; s.pin={}; s.nets={}; s.far={}; s.notes=[]; s.outl=[]
    def add_pin(s, ref, name, x, y, label=None):
        assert (x,y) not in s.holes(), f"{s.key}: hole {x},{y} used twice ({ref}.{name})"
        s.pin[f"{ref}.{name}"]=(x,y,label or name)
    def holes(s): return {(x,y) for x,y,_ in s.pin.values()}
    def devkit(s, ref, x, y, title):
        for i,n in enumerate(DK_J1): s.add_pin(ref,n,x+i,y)
        for i,n in enumerate(DK_J3): s.add_pin(ref,n,x+i,y+9)
        s.outl.append(('dk',x-2.5,y-0.5,x+17.9,y+9.5,f"{ref} {title}"))
    def supermini(s, ref, x, y, title):
        for i,n in enumerate(SM_L): s.add_pin(ref,n,x,y+i)
        for i,n in enumerate(SM_R): s.add_pin(ref,n,x+6,y+i)
        s.outl.append(('dk',x-0.7,y-1.3,x+6.7,y+9.5,f"{ref} {title}"))
    def sn65(s, ref, x, y, title):
        for i,n in enumerate(SN): s.add_pin(ref,n,x+i,y)
        s.outl.append(('mod',x-0.6,y-1.0,x+5.6,y+1.0,f"{ref} {title}"))
    def conn(s, ref, x, y, n, title, far):
        for i in range(n): s.add_pin(ref,str(i+1),x+i,y)
        s.far[ref]=(title,far)
        s.outl.append(('con',x-0.6,y-0.8,x+n-0.4,y+0.8,f"{ref} {title}"))
    def part2(s, ref, x1, y1, x2, y2, val):
        s.add_pin(ref,'1',x1,y1); s.add_pin(ref,'2',x2,y2)
        s.outl.append(('r',x1,y1,x2,y2,f"{ref} {val}"))
    def fet(s, ref, x, y, val):
        for i,n in enumerate('GSD'): s.add_pin(ref,n,x+i,y)
        s.outl.append(('mod',x-0.6,y-0.8,x+2.6,y+0.8,f"{ref} {val}"))
    def net(s, name, *pins):
        for p in pins: assert p in s.pin, f"{s.key}: unknown pin {p} in net {name}"
        s.nets.setdefault(name,[]).extend(pins)

boards=[]
# ================================================================ BOARD A: drive + sensor
A=Board('A','Carrier A: drive node + sensor node (merged)',44,34,'two DevKitC-1, two SN65HVD230, 11 connectors')
A.devkit('U1',3,4,'ESP32-C6-DevKitC-1 (drive)'); A.devkit('U2',3,19,'ESP32-C6-DevKitC-1 (sensor)')
A.sn65('U3',23,6,'SN65HVD230 (drive)'); A.sn65('U4',23,21,'SN65HVD230 (sensor)')
A.conn('J1',31,6,4,'CAN-D GH4',['+5V from hub','CAN_H','CAN_L','GND'])
A.conn('J2',31,21,4,'CAN-S GH4',['+5V from hub','CAN_H','CAN_L','GND'])
A.conn('J3',23,10,6,'DRV-L XH6',['DRV8874 L EN/IN1','DRV8874 L PH/IN2','DRV8874 L CS','DRV8874 L SLEEP','DRV8874 L FAULT','DRV8874 L GND'])
A.conn('J4',31,10,6,'DRV-R XH6',['DRV8874 R EN/IN1','DRV8874 R PH/IN2','DRV8874 R CS','DRV8874 R SLEEP','DRV8874 R FAULT','DRV8874 R GND'])
A.conn('J5',23,13,4,'ENC-L XH4',['encoder L C1/A','encoder L C2/B','encoder L VCC 3.3 V','encoder L GND'])
A.conn('J6',31,13,4,'ENC-R XH4',['encoder R C1/A','encoder R C2/B','encoder R VCC 3.3 V','encoder R GND'])
A.part2('R1',38,4,38,8,'10k nFAULT pull-up (PROPOSED value)')
A.conn('J7',23,25,8,'IMU XH8',['ICM-42688-P SCLK','MOSI (SDA/SDI)','MISO (SDO)','CS','INT1','VCC 3.3 V','GND','spare (no connection)'])
A.conn('J8',23,28,5,'TOF-L XH5',['VL53L4CD L SDA','SCL','XSHUT','VIN 3.3 V','GND'])
A.conn('J9',31,28,5,'TOF-R XH5',['VL53L4CD R SDA','SCL','XSHUT','VIN 3.3 V','GND'])
A.conn('J10',23,31,2,'BUMP-L XH2',['bumper L NO','bumper L C (GND)'])
A.conn('J11',27,31,2,'BUMP-R XH2',['bumper R NO','bumper R C (GND)'])
A.conn('J12',31,31,2,'DROP-L XH2',['wheel-drop L NO','wheel-drop L C (GND)'])
A.conn('J13',35,31,2,'DROP-R XH2',['wheel-drop R NO','wheel-drop R C (GND)'])
A.conn('J14',39,31,2,'BUZZER XH2',['buzzer + (5 V)','buzzer - (to Q1 drain)'])
A.fet('Q1',38,21,'2N7002 on SOT-23 adapter (G,S,D order ASSUMED)')
A.part2('R2',35,23,39,23,'100 R gate'); A.part2('R3',36,25,40,25,'100k gate pull-down')
n=A.net
n('GND','U1.GND_a','U1.GND_b','U1.GND_c','U1.GND_d','U2.GND_a','U2.GND_b','U2.GND_c','U2.GND_d','U3.GND','U4.GND','J1.4','J2.4','J3.6','J4.6','J5.4','J6.4','J7.7','J8.5','J9.5','J10.2','J11.2','J12.2','J13.2','Q1.S','R3.2')
n('3V3_D','U1.3V3','U3.3V3','J5.3','J6.3','R1.2')
n('3V3_S','U2.3V3','U4.3V3','J7.6','J8.4','J9.4')
n('5V_D','U1.5V','J1.1'); n('5V_S','U2.5V','J2.1','J14.1')
n('EN_L','U1.IO10','J3.1'); n('PH_L','U1.IO11','J3.2'); n('CS_L','U1.IO2','J3.3')
n('EN_R','U1.IO6','J4.1'); n('PH_R','U1.IO7','J4.2'); n('CS_R','U1.IO3','J4.3')
n('nSLEEP','U1.IO1','J3.4','J4.4'); n('nFAULT','U1.IO0','J3.5','J4.5','R1.1')
n('ENC_L_A','U1.IO18','J5.1'); n('ENC_L_B','U1.IO19','J5.2'); n('ENC_R_A','U1.IO20','J6.1'); n('ENC_R_B','U1.IO21','J6.2')
n('TWAI_TX_D','U1.IO22','U3.D'); n('TWAI_RX_D','U1.IO23','U3.R'); n('CAN_H_D','U3.CANH','J1.2'); n('CAN_L_D','U3.CANL','J1.3')
n('SPI_SCLK','U2.IO6','J7.1'); n('SPI_MOSI','U2.IO7','J7.2'); n('SPI_MISO','U2.IO2','J7.3'); n('IMU_CS','U2.IO10','J7.4'); n('IMU_INT1','U2.IO11','J7.5')
n('I2C_SDA','U2.IO19','J8.1','J9.1'); n('I2C_SCL','U2.IO18','J8.2','J9.2'); n('XSHUT_L','U2.IO4','J8.3'); n('XSHUT_R','U2.IO5','J9.3')
n('BUMP_L','U2.IO0','J10.1'); n('BUMP_R','U2.IO1','J11.1'); n('DROP_L','U2.IO20','J12.1'); n('DROP_R','U2.IO21','J13.1')
n('BUZZER','U2.IO3','R2.1'); n('BUZZER_G','R2.2','Q1.G','R3.1'); n('BUZZER_D','Q1.D','J14.2')
n('TWAI_TX_S','U2.IO22','U4.D'); n('TWAI_RX_S','U2.IO23','U4.R'); n('CAN_H_S','U4.CANH','J2.2'); n('CAN_L_S','U4.CANL','J2.3')
A.notes=["The two DevKits keep separate 3V3 nets: each has its own regulator, so the two 3.3 V rails are never tied together.",
 "nSLEEP is one wire from GPIO1 to both driver plugs; nFAULT is one open-drain wired-OR net with a single pull-up (R1).",
 "GPIO4 and GPIO5 (XSHUT) are strapping pins: the ToF breakout pull-up keeps them high at boot (pins.md).",
 "Motor power (12.8 V) does NOT pass through this board: the two DRV8874 breakouts get power and motor plugs (XT30) off-board.",
 "PMODE of each DRV8874 must be tied to GND at the driver board for PHASE/ENABLE mode (not in pins.md: see the Findings page, finding 3)."]
boards.append(A)

# ================================================================ BOARD B: power node
B=Board('B','Carrier B: power node (stacked above carrier A)',40,30,'one DevKitC-1, one SN65HVD230, 8 connectors, 2 gates, dividers')
B.devkit('U5',3,4,'ESP32-C6-DevKitC-1 (power)'); B.sn65('U6',23,5,'SN65HVD230 (power)')
B.conn('J1',31,5,4,'CAN-P GH4',['+5V from hub','CAN_H','CAN_L','GND'])
B.conn('J2',23,9,2,'ESTOP XH2',['e-stop NO 1','e-stop NO 2 (GND)'])
B.conn('J3',27,9,2,'WAKE XH2',['wake button A','wake button B (GND)'])
B.conn('J4',31,9,2,'NTC XH2',['pack NTC lead A','pack NTC lead B (to GND)'])
B.conn('J5',35,9,2,'RAILSENSE XH2',['motor rail + (after F1)','power GND star'])
B.conn('J6',23,12,2,'BUCK-EN XH2',['Pi buck EN (Q2 drain)','Nano buck EN (Q3 drain)'])
B.conn('J7',23,16,5,'INA226 XH5',['INA226 SDA','SCL','ALERT','VCC 3.3 V','GND'])
B.conn('J8',23,19,5,'CHARGER XH5',['Charger 25 Click SDA','SCL','INT','3V3','GND'])
B.part2('R1',30,12,34,12,'47k rail divider top'); B.part2('R2',30,14,34,14,'10k rail divider bottom'); B.part2('C1',36,14,38,14,'100 nF')
B.part2('R3',30,16,34,16,'10k NTC divider (3V3 side)')
B.fet('Q2',30,19,'2N7002 Pi EN (SOT-23 adapter)'); B.fet('Q3',34,19,'2N7002 Nano EN (SOT-23 adapter)')
B.part2('R4',30,22,34,22,'100k gate pull-down Q2 (PROPOSED)'); B.part2('R5',36,22,38,22,'100k gate pull-down Q3 (PROPOSED)')
B.part2('R6',30,25,34,25,'10k INT pull-up (PROPOSED)'); B.part2('R7',36,25,38,25,'10k ALERT pull-up (PROPOSED)')
n=B.net
n('GND','U5.GND_a','U5.GND_b','U5.GND_c','U5.GND_d','U6.GND','J1.4','J2.2','J3.2','J5.2','J7.5','J8.5','R2.2','C1.2','Q2.S','Q3.S','R4.2','R5.2')
n('3V3','U5.3V3','U6.3V3','J7.4','J8.4','R3.1','R6.2','R7.2')
n('5V','U5.5V','J1.1')
n('ESTOP_NO','U5.IO0','J2.1'); n('WAKE_BTN','U5.IO3','J3.1')
n('RAIL_SENSE','U5.IO1','R1.2','R2.1','C1.1'); n('MOTOR_RAIL','R1.1','J5.1')
n('PACK_NTC','U5.IO2','R3.2','J4.1'); n('NTC_B','J4.2','GND_X') if False else None
n('PI_EN','U5.IO10','Q2.G','R4.1'); n('NANO_EN','U5.IO11','Q3.G','R5.1')
n('PI_EN_N','Q2.D','J6.1'); n('NANO_EN_N','Q3.D','J6.2')
n('I2C_SDA','U5.IO19','J7.1','J8.1'); n('I2C_SCL','U5.IO18','J7.2','J8.2')
n('INA_ALERT','U5.IO21','J7.3','R7.1'); n('CHG_INT','U5.IO20','J8.3','R6.1')
n('TWAI_TX','U5.IO22','U6.D'); n('TWAI_RX','U5.IO23','U6.R'); n('CAN_H','U6.CANH','J1.2'); n('CAN_L','U6.CANL','J1.3')
# NTC lead B goes to GND on the board
B.nets['GND'].append('J4.2')
B.notes=["The pack current (up to 20 A), the relay, fuses, switch, e-stop contacts and the three buck converters are NOT on this board. They are wired with XT60/XT30, ring lugs and screw terminals (ADR 0013 rows 1-6, 13).",
 "J5 pin 2 is the only link from this board's GND to the power star point; it carries milliamps. A second pin in parallel is possible.",
 "R4-R7 and the gate pull-downs are not in pins.md: PROPOSED here, to confirm. Without R4/R5 the Pi/Nano buck EN could float while the ESP32 resets.",
 "I2C pull-ups: none drawn. Add 4.7k to 3V3 on SDA/SCL only if neither the INA226 breakout nor the Click board has them (verify).",
 "The ESP32 5 V comes from the CAN hub port (J1 pin 1), not from the logic buck as in the daisy-chain wiring."]
boards.append(B)

# ================================================================ BOARD C: vacuum node
C=Board('C','Carrier C: vacuum node',34,22,'one SuperMini C6, one SN65HVD230, 5 connectors, 1 gate')
C.supermini('U7',3,3,'ESP32-C6 SuperMini (vacuum)')
C.sn65('U8',14,4,'SN65HVD230 (vacuum)')
C.conn('J1',22,4,4,'CAN-V GH4',['+5V from hub','CAN_H','CAN_L','GND'])
C.conn('J2',14,8,2,'FAN-EN XH2',['FET module SIG','FET module GND'])
C.conn('J3',18,8,3,'FAN-CTL XH3',['WS7040 driver PWM','driver FG (tach)','driver GND (signal)'])
C.conn('J4',23,8,3,'FAN-I XH3',['INA180 VS 3.3 V','INA180 OUT','INA180 GND'])
C.conn('J5',14,12,2,'LED XH2',['LED strip - (Q4 drain)','spare'])
C.fet('Q4',19,12,'AO3400 on SOT-23 adapter')
C.part2('R1',23,12,27,12,'100 R gate'); C.part2('R2',24,14,28,14,'100k gate pull-down'); C.part2('R3',14,15,18,15,'10k tach pull-up (PROPOSED)')
n=C.net
n('GND','U7.GND','U8.GND','J1.4','J2.2','J3.3','J4.3','Q4.S','R2.2')
n('3V3','U7.3V3','U8.3V3','J4.1','R3.2')
n('5V','U7.5V','J1.1')
n('FAN_EN','U7.IO6','J2.1'); n('FAN_PWM','U7.IO20','J3.1'); n('FAN_TACH','U7.IO14','J3.2','R3.1'); n('FAN_I','U7.IO1','J4.2')
n('LED_PWM','U7.IO3','R1.1'); n('LED_G','R1.2','Q4.G','R2.1'); n('LED_N','Q4.D','J5.1')
n('TWAI_TX','U7.IO7','U8.D'); n('TWAI_RX','U7.IO2','U8.R'); n('CAN_H','U8.CANH','J1.2'); n('CAN_L','U8.CANL','J1.3')
C.notes=["PROPOSED REMAP: pins.md puts FAN_EN on GPIO21 and TWAI_TX/RX on GPIO22/23. On the SuperMini those three are inner pads, NOT on the headers (see the Findings page, finding 1). Here FAN_EN = GPIO6, TWAI_TX = GPIO7, TWAI_RX = GPIO2. The firmware pin map and ricebot-params must change if you accept.",
 "The 12 V path (CB1 5 A breaker, INA180 shunt, FET module, WS7040 driver, blower) is NOT on this board: those modules sit near the blower and plug in through J2-J4 (signals only).",
 "SuperMini row spacing (6 holes) and the SN65HVD230 pin order are ASSUMED. LED + is taken from the vacuum rail with a Y at the blower XT30, not through this board.",
 "The tach pull-up R3 can be dropped if the ESP32 internal pull-up is used (firmware)."]
boards.append(C)

# ---------------------------------------------------------------- cross-check against pins.md
def crosscheck():
    txt=(HERE.parent/'pins.md').read_text()
    secs={'A-drive':'## Drive node','A-sensor':'## Sensor node','B':'## Power node','C':'## Vacuum node'}
    want={}
    for k,h in secs.items():
        i=txt.index(h); j=txt.find('\n## ',i+5); body=txt[i:j if j>0 else None]
        want[k]={int(g):nm for g,nm in re.findall(r'GPIO(\d+)\s+(\w+)',body) if int(g) not in (22,23)}
    def have(b,ref): 
        d={}
        for nm,pins in b.nets.items():
            for p in pins:
                if p.startswith(ref+'.IO'): d[int(p.split('.IO')[1])]=nm
        return d
    bad=0
    for k,b,ref in [('A-drive',A,'U1'),('A-sensor',A,'U2'),('B',B,'U5'),('C',C,'U7')]:
        h=have(b,ref); w=want[k]
        for g,nm in w.items():
            ok = g in h and re.sub(r'\W','',h[g]).lower().replace('spi','').replace('_','')==re.sub(r'\W','',nm).lower().replace('spi','').replace('_','') or (g in h and (nm.lower().replace('_','') in h[g].lower().replace('_','') or h[g].lower().replace('_','') in nm.lower().replace('_','')))
            if not ok: print(f"  [diff] {k} GPIO{g}: pins.md {nm!r}, drawing {h.get(g)!r}"); bad+=1
        for g in h:
            if g not in w and g not in (22,23): print(f"  [diff] {k} GPIO{g}: drawing {h[g]!r}, not in pins.md"); bad+=1
    print('cross-check diffs:',bad)
crosscheck()

# ---------------------------------------------------------------- drawing
PAL=['#1f77b4','#d62728','#9467bd','#8c564b','#e377c2','#17becf','#bcbd22','#7f7f7f','#ff7f0e','#2ca02c','#0b6e4f','#a0522d','#4b0082','#c71585']
def colour(name,i):
    b=re.sub(r'_[DSP]$','',name)
    return {'GND':'#111','3V3':'#f08c00','3V3_D':'#f08c00','3V3_S':'#f08c00','5V':'#d00','5V_D':'#d00','5V_S':'#d00',
            'CAN_H':'#d9a800','CAN_H_D':'#d9a800','CAN_H_S':'#d9a800','CAN_L':'#1e9e3a','CAN_L_D':'#1e9e3a','CAN_L_S':'#1e9e3a'}.get(name,PAL[i%len(PAL)])
def mst(pts):
    if len(pts)<2: return []
    inn=[0]; out=list(range(1,len(pts))); es=[]
    while out:
        best=min(((math.dist(pts[a],pts[b]),a,b) for a in inn for b in out))
        es.append((best[1],best[2])); inn.append(best[2]); out.remove(best[2])
    return es
def hole(b,xy,P=P,off=(26,26)): return (off[0]+xy[0]*P, off[1]+xy[1]*P)
def svg(b):
    off=(34,34); Wp=off[0]*2+b.W*P; Hp=off[1]*2+b.H*P
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wp:.0f}" height="{Hp:.0f}" font-family="Helvetica,Arial,sans-serif">']
    o.append(f'<rect x="{off[0]-P:.0f}" y="{off[1]-P:.0f}" width="{(b.W+1)*P:.0f}" height="{(b.H+1)*P:.0f}" rx="8" fill="#e8d9a8" stroke="#8a7a3a" stroke-width="2"/>')
    # rulers
    for x in range(b.W):
        if x%5==0 or x==b.W-1: o.append(f'<text x="{off[0]+x*P:.1f}" y="{off[1]-P-4:.0f}" font-size="9" text-anchor="middle" fill="#555">{x+1}</text>')
    for y in range(b.H):
        if y%5==0 or y==b.H-1: o.append(f'<text x="{off[0]-P-5:.0f}" y="{off[1]+y*P+3:.1f}" font-size="9" text-anchor="end" fill="#555">{y+1}</text>')
    # holes (light dots)
    used=b.holes()
    for y in range(b.H):
        for x in range(b.W):
            if (x,y) in used: continue
            o.append(f'<circle cx="{off[0]+x*P:.1f}" cy="{off[1]+y*P:.1f}" r="1.6" fill="#b49a4a"/>')
    # rails
    rails=[0,b.H-1]
    for ry in rails:
        o.append(f'<line x1="{off[0]+P:.0f}" y1="{off[1]+ry*P:.0f}" x2="{off[0]+(b.W-2)*P:.0f}" y2="{off[1]+ry*P:.0f}" stroke="#111" stroke-width="3" opacity=".55"/>')
        o.append(f'<text x="{off[0]+(b.W-2)*P+6:.0f}" y="{off[1]+ry*P+3:.0f}" font-size="9" fill="#111">GND rail</text>')
    o.append(f'<line x1="{off[0]+P:.0f}" y1="{off[1]:.0f}" x2="{off[0]+P:.0f}" y2="{off[1]+(b.H-1)*P:.0f}" stroke="#111" stroke-width="3" opacity=".55"/>')
    # outlines
    for kind,x1,y1,x2,y2,lab in b.outl:
        fill={'dk':'#2f6f4f22','mod':'#33669922','con':'#ffffff55','r':'none'}[kind]
        if kind=='r':
            a=hole(b,(x1,y1),off=off); c=hole(b,(x2,y2),off=off)
            o.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{c[0]:.1f}" y2="{c[1]:.1f}" stroke="#a0522d" stroke-width="7" stroke-linecap="round" opacity=".45"/>')
            o.append(f'<text x="{(a[0]+c[0])/2:.1f}" y="{(a[1]+c[1])/2-7:.1f}" font-size="10" text-anchor="middle" fill="#6b3410">{html.escape(lab)}</text>')
            continue
        a=hole(b,(x1,y1),off=off); c=hole(b,(x2,y2),off=off)
        o.append(f'<rect x="{a[0]:.1f}" y="{a[1]:.1f}" width="{c[0]-a[0]:.1f}" height="{c[1]-a[1]:.1f}" rx="3" fill="{fill}" stroke="#335" stroke-width="1" stroke-dasharray="{"4 2" if kind!="con" else "0"}"/>')
        ty = a[1]-3 if kind!='dk' else a[1]-4
        if kind=='dk' and 'SuperMini' in lab: ty=a[1]-5
        o.append(f'<text x="{a[0]:.1f}" y="{ty:.1f}" font-size="11" font-weight="bold" fill="#223">{html.escape(lab)}</text>')
    # wires
    for i,(nm,pins) in enumerate(b.nets.items()):
        col=colour(nm,i)
        if nm=='GND':
            for p in pins:
                x,y,_=b.pin[p]; ry=0 if y<b.H/2 else b.H-1
                a=hole(b,(x,y),off=off); c=hole(b,(x,ry),off=off)
                if (x,ry) in used: c=hole(b,(x,ry),off=off)
                o.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{c[0]:.1f}" y2="{c[1]:.1f}" stroke="#111" stroke-width="1.1" opacity=".5"/>')
            continue
        pts=[b.pin[p][:2] for p in pins]
        for a,c in mst(pts):
            A_=hole(b,pts[a],off=off); C_=hole(b,pts[c],off=off)
            o.append(f'<line x1="{A_[0]:.1f}" y1="{A_[1]:.1f}" x2="{C_[0]:.1f}" y2="{C_[1]:.1f}" stroke="{col}" stroke-width="2" stroke-linecap="round" opacity=".85"/>')
    # pin dots + labels
    netof={}
    for nm,pins in b.nets.items():
        for p in pins: netof[p]=nm
    for key,(x,y,lab) in b.pin.items():
        h=hole(b,(x,y),off=off); ref,pn=key.split('.',1)
        conn=key in netof
        if pn in ('NC','NC2') : pass
        o.append(f'<circle cx="{h[0]:.1f}" cy="{h[1]:.1f}" r="{4 if conn else 2.6}" fill="{"#fff" if conn else "#999"}" stroke="{colour(netof[key],list(b.nets).index(netof[key])) if conn else "#999"}" stroke-width="1.8"/>')
    # labels (rotated, along inside of modules and above connectors)
    for kind,x1,y1,x2,y2,lab in b.outl:
        ref=lab.split()[0]
        if kind in('dk','mod','con'):
            for key,(x,y,l) in b.pin.items():
                if not key.startswith(ref+'.'): continue
                pn=key.split('.',1)[1]; h=hole(b,(x,y),off=off); nm=netof.get(key,'')
                txt=pn.replace('GND_a','GND').replace('GND_b','GND').replace('GND_c','GND').replace('GND_d','GND')
                if kind=='con': txt=f'{pn}'; 
                if nm and kind=='dk': txt=f'{txt}: {nm}'
                if kind=='dk' and ref in('U1','U2','U5'):
                    rot=90 if y==min(yy for kk,(xx,yy,_) in b.pin.items() if kk.startswith(ref+'.')) else -90
                    dy=7 if rot==90 else -7
                    o.append(f'<text transform="translate({h[0]:.1f},{h[1]+dy:.1f}) rotate({rot})" font-size="9.5" fill="{"#000" if nm else "#888"}" text-anchor="{"start" if rot==90 else "start"}">{html.escape(txt)}</text>')
                elif kind=='dk':   # supermini: vertical columns, labels inside
                    left = x==min(xx for kk,(xx,yy,_) in b.pin.items() if kk.startswith(ref+'.'))
                    o.append(f'<text x="{h[0]+(8 if left else -8):.1f}" y="{h[1]+3:.1f}" font-size="9.5" text-anchor="{"start" if left else "end"}" fill="{"#000" if nm else "#888"}">{html.escape(txt)}</text>')
                elif kind=='mod':
                    o.append(f'<text transform="translate({h[0]:.1f},{h[1]+8:.1f}) rotate(90)" font-size="9.5" fill="#000">{html.escape(pn+(":"+nm if nm else ""))}</text>')
                else:
                    o.append(f'<text x="{h[0]:.1f}" y="{h[1]-6:.1f}" font-size="9.5" text-anchor="middle" fill="#000">{html.escape(pn)}</text>')
    o.append('</svg>'); return '\n'.join(o)

def tables(b):
    rows=[]
    for i,(nm,pins) in enumerate(b.nets.items()):
        col=colour(nm,i)
        cells=', '.join(f'<b>{html.escape(p)}</b> ({b.pin[p][0]+1},{b.pin[p][1]+1})' for p in pins)
        rows.append(f'<tr><td><span class="sw" style="background:{col}"></span>{html.escape(nm)}</td><td>{len(pins)}</td><td>{cells}</td></tr>')
    s=f'<table class="w"><tr><th>Net (wire colour)</th><th>Holes</th><th>Connected holes: part.pin (column,row)</th></tr>{"".join(rows)}</table>'
    cr=[]
    for ref,(t,far) in b.far.items():
        for i,f in enumerate(far):
            key=f'{ref}.{i+1}'; nm=next((k for k,v in b.nets.items() if key in v),'-')
            x,y,_=b.pin[key]; cr.append(f'<tr><td>{ref} {html.escape(t)}</td><td>{i+1}</td><td>({x+1},{y+1})</td><td>{html.escape(nm)}</td><td>{html.escape(f)}</td></tr>')
    s+=f'<table class="w"><tr><th>Connector</th><th>Pin</th><th>Hole</th><th>Net on board</th><th>Cable goes to</th></tr>{"".join(cr)}</table>'
    return s

CSS="""@page{size:A3 landscape;margin:10mm} body{font-family:Helvetica,Arial,sans-serif;font-size:10.5px;color:#111}
h1{font-size:20px;margin:0 0 2px} h2{font-size:14px;margin:12px 0 4px} .pg{page-break-after:always} .sub{color:#444;margin-bottom:6px}
table.w{border-collapse:collapse;margin:6px 0;width:100%} table.w td,table.w th{border:1px solid #bbb;padding:2px 5px;vertical-align:top;text-align:left} th{background:#eee}
.sw{display:inline-block;width:22px;height:5px;margin-right:6px;vertical-align:middle} .warn{background:#fff3cd;border:1px solid #d9a800;padding:5px 8px;margin:6px 0}
ul{margin:4px 0 4px 18px;padding:0} .two{display:flex;gap:14px;align-items:flex-start}"""
def page(b,idx):
    notes=''.join(f'<li>{html.escape(x)}</li>' for x in b.notes)
    return f'''<div class="pg"><h1>{idx}. {html.escape(b.title)}</h1>
<div class="sub">{b.W} x {b.H} holes at 2.54 mm = {b.W*2.54:.0f} x {b.H*2.54:.0f} mm. {html.escape(b.sub)}. Viewed from the COMPONENT side; wires are on the solder side. Coordinates are (column,row), 1-based.</div>
<div class="two"><div>{svg(b)}</div><div style="min-width:330px"><div class="warn"><b>Read first</b><ul>{notes}</ul></div>
<div style="font-size:9.5px"><b>Key.</b> Large white dots = used holes. Grey = module pin not used. Green boxes = DevKit/MCU sockets (female headers); blue = socketed modules; white = plugs (JST-XH unless said). Brown bars = resistors/capacitors. Black lines to the GND rail rows (top and bottom, joined on the left edge). All other nets are straight links, one colour per net.</div></div></div>
<div style="page-break-before:always">{tables(b)}</div></div>'''

# ---------------------------------------------------------------- overview + findings pages, output
def overview():
    cnt=sum(len(b.far) for b in boards)
    bs=''.join(f'<tr><td>{b.key}</td><td>{html.escape(b.title.split(": ")[1])}</td><td>{b.W} x {b.H}</td><td>{b.W*2.54:.0f} x {b.H*2.54:.0f} mm</td><td>{len(b.pin)}</td><td>{sum(len(v) for v in b.nets.values())}</td><td>{len(b.nets)}</td></tr>' for b in boards)
    d=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="400" font-family="Helvetica,Arial,sans-serif" font-size="11">']
    def box(x,y,w,h,t,f='#eef'): d.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{f}" stroke="#335"/>'); [d.append(f'<text x="{x+w/2}" y="{y+16+i*14}" text-anchor="middle">{html.escape(s)}</text>') for i,s in enumerate(t.split('|'))]
    def ln(a,b_,c='#333',dash=''): d.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b_[0]}" y2="{b_[1]}" stroke="{c}" stroke-width="2" {dash}/>')
    box(470,150,160,70,'CAN HUB (off the shelf)|5 x JST-GH|stub cables <= 0.3 m','#fff3cd')
    box(40,20,230,110,'CARRIER A|drive + sensor|J1/J2 GH to hub|J3-J6 drivers + encoders|J7-J13 IMU, ToF, switches|J14 buzzer','#e3f2e3')
    box(40,250,230,110,'CARRIER B|power node|J1 GH to hub|J2-J6 e-stop, wake, NTC,|rail sense, buck EN|J7 INA226  J8 charger','#e3f2e3')
    box(830,20,230,90,'CARRIER C|vacuum node|J1 GH to hub|J2-J4 fan FET, fan, current|J5 LED','#e3f2e3')
    box(830,250,230,70,'Pi 4B + CANable 2.0|USB, GH 4-pin to hub','#eee')
    ln((270,90),(470,170)); ln((270,100),(470,185),dash='stroke-dasharray="5 3"'); ln((270,300),(470,205)); ln((830,70),(630,170)); ln((830,285),(630,205))
    d.append('<text x="330" y="112" font-size="10">2 stubs (drive, sensor)</text>')
    d.append('<text x="40" y="380" font-size="10">Off the boards (not drawn as pins here): 2x DRV8874 + XT30 motor plugs, INA226, Charger 25 Click, FET module, INA180, WS7040 driver, relay, fuses, switch, e-stop, bucks.</text>')
    d.append('</svg>')
    return f'''<div class="pg"><h1>Rice-Bot perfboard carriers: hole-level wiring (ADR 0013, scenario S1)</h1>
<div class="sub">Generated by hardware/wiring/perfboard/gen_perfboard.py from the pin map (pins.md). PROPOSED, not built. Each board has a layout page and a table page; the last page has findings and assumptions.</div>
{''.join(d)}
<table class="w"><tr><th>Board</th><th>Name</th><th>Holes</th><th>Size</th><th>Pins drawn</th><th>Pin-to-net links</th><th>Nets</th></tr>{bs}</table>
<div class="warn"><b>How to read the boards.</b> Each board is shown from the component side. Every hole that is used has a white dot ringed in its net colour; wires are insulated links on the solder side, drawn straight between holes (they may cross). GND is drawn as a short stub to the nearest GND rail row. The table under each board lists, for each net, every hole in it, so the drawing and the table carry the same data.</div></div>'''
def findings():
    sizes=[(b.key,b.W*2.54,b.H*2.54) for b in boards]
    return f'''<div class="pg"><h1>Findings, changes against ADR 0013 and assumptions</h1>
<h2>Findings that need an owner decision</h2><ol>
<li><b>SuperMini: GPIO21, GPIO22 and GPIO23 are not on the headers.</b> The vendor page I read (deepbluembedded, third-party; no official spec) lists them as inner pads. pins.md puts FAN_EN on GPIO21 and TWAI_TX/RX on GPIO22/23 for the vacuum node, so those three cannot go through the board's sockets. Page 4 shows a proposed remap (FAN_EN GPIO6, TWAI_TX GPIO7, TWAI_RX GPIO2; the ESP32 can route the CAN peripheral to any pin, to verify). Alternatives: use a DevKitC-1 for the vacuum node (bigger), or solder wires to the inner pads (not removable). Needs the firmware pin map changed if accepted.</li>
<li><b>Pi EN gates:</b> pins.md shows no gate pull-down on the 2N7002s that pull the Pi and Nano buck EN pins low. I added 100k pull-downs (R4, R5). Not in the ADR yet.</li>
<li><b>DRV8874 mode pin (check the datasheet).</b> Pololu #4035 has a PMODE pin, floating by default. My recollection of the DRV8874 datasheet is that floating selects PWM mode (IN1/IN2) and PH/EN mode needs PMODE tied to GND. The firmware drives EN (PWM) and PH (direction), which is PH/EN mode. pins.md has no PMODE wire. Tie PMODE to GND on each driver board, after checking the datasheet. Also: the Pololu page names the pins SLEEP, FAULT, CS, VREF, IMODE (not nSLEEP/nFAULT/IPROPI); the carrier's pin map and the sensing figure (about 1.1 V/A, page value) should be rechecked against the purchased board.</li>
<li><b>ESP32 5 V now comes from the hub.</b> The daisy-chain version had the logic buck feed the bus at the power node. With a hub the 5 V source must be chosen (powered hub or the logic buck into a hub port). One JST-GH pin is rated about 1 A (recalled), so a single port must not carry the sum of all nodes.</li></ol>
<h2>Differences from the sizing pass (carrier_sizing.py)</h2><ul>
<li>No XT60 and no XT30 motor plugs on any carrier: the pack and motor currents never run through perfboard. The XT60 goes to the INA226/fuse block; each driver breakout gets its own XT30 feed.</li>
<li>INA180, the fan FET module and the blower driver sit by the blower, off the carrier, and plug in with signal-only XH plugs (the sizing assumed the INA180 and FET on board).</li>
<li>ToF cables need 5 wires (SDA, SCL, XSHUT, 3V3, GND): XH 5-pin, not the XH 4-pin of the sizing script. The vacuum carrier now has 5 connectors.</li>
<li>Drawn sizes (my spacing, not the minimum): A {sizes[0][1]:.0f} x {sizes[0][2]:.0f} mm, B {sizes[1][1]:.0f} x {sizes[1][2]:.0f} mm, C {sizes[2][1]:.0f} x {sizes[2][2]:.0f} mm, against sized 111 x 81, 87 x 64, 69 x 51. B and C came out larger because the pins and plugs are placed with room for wiring. The CAD must be checked against these before the R 258 carriers are called final.</li></ul>
<h2>Assumed, to verify against the purchased parts</h2><ul>
<li>ESP32-C6-DevKitC-1: pin names and order are from the Espressif user guide (J1 and J3, 16 pins each). Which header is on which side and where pin 1 sits are not stated in text: both rows are drawn pin 1 at the left. The vendor table lists 3V3 first and 5V last, so I assume the pin 1 end is the antenna end and the USB ports are at the right (5V) end: the module antenna then overhangs the left board edge. Verify on the board. USB (flashing) access at the right end must be kept clear.</li>
<li>SuperMini: pin order from one third-party page; row spacing (6 holes) assumed. SN65HVD230 module: pin order (3V3, GND, D, R, CANH, CANL) assumed, boards vary. 2N7002 and AO3400 are SOT-23 parts: they need a SOT-23-to-DIP adapter or a TO-92 swap, and the G/S/D order drawn is assumed.</li>
<li>JST-XH/GH and part sizes are the assumed ones in carrier_sizing.py. Resistor values marked PROPOSED are not in the pin map.</li>
<li>Termination is not drawn: the SN65HVD230 boards, hub and CANable terminations need a bench check (ADR 0013).</li></ul></div>'''
def main():
    body=overview()+''.join(page(b,i+2) for i,b in enumerate(boards))+findings()
    (HERE/'perfboard.html').write_text(f'<!doctype html><meta charset="utf-8"><title>Rice-Bot perfboard carriers</title><style>{CSS}</style>{body}')
    print('wrote perfboard.html')
if __name__=='__main__': main()

# ---------------------------------------------------------------- KiCad netlist export (legacy .net, KiCad 6-9 "Import Netlist")
FP_SOCK='Connector_PinSocket_2.54mm:PinSocket_1x{n:02d}_P2.54mm_Vertical'
def kicad_netlist(b):
    comps={}   # ref -> (value, footprint, {pinname: pad})
    for kind,x1,y1,x2,y2,lab in b.outl:
        ref,_,val=lab.partition(' ')
        pins=[k.split('.',1)[1] for k in b.pin if k.startswith(ref+'.')]
        if kind=='dk' and ref!='U7':
            comps[ref+'a']=(val+' socket J1 (16 pins)',FP_SOCK.format(n=16),{n:i+1 for i,n in enumerate(DK_J1) if n in pins})
            comps[ref+'b']=(val+' socket J3 (16 pins)',FP_SOCK.format(n=16),{n:i+1 for i,n in enumerate(DK_J3) if n in pins})
        elif ref=='U7':
            comps['U7a']=(val+' left header (USB at top)',FP_SOCK.format(n=10),{n:i+1 for i,n in enumerate(SM_L)})
            comps['U7b']=(val+' right header',FP_SOCK.format(n=10),{n:i+1 for i,n in enumerate(SM_R)})
        elif kind=='mod' and ref.startswith('U'):
            comps[ref]=(val+' (6-pin socket, order ASSUMED)',FP_SOCK.format(n=6),{n:i+1 for i,n in enumerate(SN)})
        elif kind=='mod':
            comps[ref]=(val+' (3-pin adapter, G S D ASSUMED)','Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',{'G':1,'S':2,'D':3})
        elif kind=='con':
            n=len(pins)
            fp=(f'Connector_JST:JST_GH_SM{n:02d}B-GHS-TB_1x{n:02d}-1MP_P1.25mm_Horizontal' if 'GH' in val
                else f'Connector_JST:JST_XH_B{n}B-XH-A_1x{n:02d}_P2.50mm_Vertical')
            comps[ref]=(val,fp,{str(i+1):i+1 for i in range(n)})
        elif kind=='r':
            fp=('Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm' if ref.startswith('C') else 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal')
            comps[ref]=(val,fp,{'1':1,'2':2})
    pad={}
    for cref,(v,f,pm) in comps.items():
        base=cref[:-1] if cref[-1] in 'ab' and cref[0]=='U' and (cref[:-1]+'.') in ''.join(k.split('.')[0]+'.' for k in b.pin) and cref not in b.outl else cref
        for pn,num in pm.items(): pad[f"{base}.{pn}"]=(cref,num)
    q=lambda s:'"'+str(s).replace('"',"'")+'"'
    o=['(export (version E)',f' (design (source {q("hardware/wiring/perfboard/gen_perfboard.py")}) (tool "gen_perfboard.py"))',' (components']
    for cref,(v,f,_) in sorted(comps.items()):
        o.append(f'  (comp (ref {q(b.key+"_"+cref)}) (value {q(v)}) (footprint {q(f)}))')
    o.append(' )'); o.append(' (nets')
    code=0
    for nm,pins in b.nets.items():
        nodes=[pad[p] for p in pins]
        if len(nodes)<2: continue
        code+=1
        o.append(f'  (net (code {code}) (name {q("/"+nm)})')
        for cref,num in nodes: o.append(f'   (node (ref {q(b.key+"_"+cref)}) (pin {q(num)}))')
        o.append('  )')
    o.append(' )'); o.append(')')
    return '\n'.join(o), comps, code
def export_all():
    for b in boards:
        txt,comps,nn=kicad_netlist(b)
        (HERE/f'carrier_{b.key}.net').write_text(txt+'\n')
        assert txt.count('(')==txt.count(')')
        nodes=txt.count('(node'); links=sum(len(v) for v in b.nets.values() if len(v)>=2)
        assert nodes==links,(b.key,nodes,links)
        print(f'carrier_{b.key}.net: {len(comps)} components, {nn} nets, {nodes} pin links')
if __name__=='__main__': export_all()

# ---------------------------------------------------------------- JSON for the CAD (mm, board corner = origin, component side up)
import json
H_ABOVE={'dk':8.5+12.0,'mod':8.5+4.0,'con':7.0,'r':3.0}   # ASSUMED heights above the board top face (socket 8.5 + module)
def layout_json():
    out={}
    for b in boards:
        items=[]
        for kind,x1,y1,x2,y2,lab in b.outl:
            ref,_,val=lab.partition(' ')
            k=kind
            h=H_ABOVE[kind]
            if ref=='U7': h=8.5+5.0
            if ref.startswith('Q'): h=6.0
            if 'GH' in val: h=5.0
            if ref.startswith('C') and kind=='r': h=5.0
            X1,X2=sorted(((x1+0.5)*2.54,(x2+0.5)*2.54)); Y1,Y2=sorted(((y1+0.5)*2.54,(y2+0.5)*2.54))
            if kind=='r': X1-=1.5;X2+=1.5;Y1-=1.5;Y2+=1.5
            items.append(dict(ref=b.key+'_'+ref,kind=k,label=val,x1=round(X1,2),x2=round(X2,2),y1=round(Y1,2),y2=round(Y2,2),h_above_board=h))
            assert X1>=-3.0 and X2<=b.W*2.54+0.1 and Y1>=-0.1 and Y2<=b.H*2.54+0.1,(b.key,ref,X1,X2,Y1,Y2)
        out[b.key]=dict(title=b.title,size_x=round(b.W*2.54,1),size_y=round(b.H*2.54,1),board_t=1.6,underside_clear=3.0,items=items,
          note="x right, y down (as in the PDF, component side up); X1<0 for a DevKit means the antenna overhang past the board edge is NOT included in the box; all heights ASSUMED")
    (HERE/'carriers_layout.json').write_text(json.dumps(out,indent=1))
if __name__=='__main__': layout_json()
