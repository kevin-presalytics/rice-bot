#!/usr/bin/env python3
"""Perfboard carrier sizing (ADR 0013). Footprints in mm (L, W, H above the carrier).

SOURCE per part: ENV = envelope in the CAD model (cad/scripts/layout-search/boxes.json);
ASSUMED = typical vendor figure or a guess, to verify against the purchased part.
Board area = sum of part areas * PACK (ASSUMED routing/clearance factor), rounded up to
the 2.54 mm grid plus a 3 mm edge on each side for mounting holes.
"""
import math, itertools
PACK = 1.8        # ASSUMED: area factor for keep-outs, wire routing, solder tails
EDGE = 3.0        # ASSUMED: mounting-hole margin each side
SOCKET_H = 8.5    # ASSUMED: female header height under a module
P = {  # name: (L, W, H, source)
 "DevKitC-1":      (51.8, 25.4, 12.0, "ENV"),
 "SuperMini C6":   (22.5, 18.0, 5.0, "ENV"),
 "SN65HVD230":     (20.0, 15.0, 4.0, "ENV"),
 "DRV8874":        (17.8, 15.2, 2.8, "ENV"),
 "INA226":         (25.0, 20.0, 3.0, "ENV"),
 "Charger Click":  (57.2, 25.4, 10.0, "ENV (Click size)"),
 "INA180 board":   (15.0, 10.0, 3.0, "ASSUMED"),
 "FET module":     (20.0, 15.0, 8.0, "ASSUMED"),
 "XT30PW socket":  (10.0, 10.0, 15.0, "ASSUMED"),
 "XT60 socket":    (16.0, 8.0, 16.0, "ASSUMED"),
 "XH 2-pin":       (5.0, 6.0, 7.0, "ASSUMED"),
 "XH 3-pin":       (7.5, 6.0, 7.0, "ASSUMED"),
 "XH 4-pin":       (10.0, 6.0, 7.0, "ASSUMED"),
 "XH 6-pin":       (15.0, 6.0, 7.0, "ASSUMED"),
 "XH 8-pin":       (20.0, 6.0, 7.0, "ASSUMED"),
 "GH 4-pin":       (6.0, 5.0, 4.0, "ASSUMED"),
 "screw term 2":   (10.0, 8.0, 10.0, "ASSUMED"),
 "discretes (R/Q/C block)": (15.0, 10.0, 3.0, "ASSUMED"),
}
sock = {"DevKitC-1","SuperMini C6","SN65HVD230","DRV8874","INA226","Charger Click","INA180 board","FET module"}
N = {
 "Drive":  {"DevKitC-1":1,"SN65HVD230":1,"DRV8874":2,"XT30PW socket":3,"XH 4-pin":2,"GH 4-pin":1,"discretes (R/Q/C block)":1},
 "Sensor": {"DevKitC-1":1,"SN65HVD230":1,"XH 8-pin":1,"XH 4-pin":2,"XH 2-pin":5,"GH 4-pin":1,"discretes (R/Q/C block)":1},
 "Power":  {"DevKitC-1":1,"SN65HVD230":1,"INA226":1,"Charger Click":1,"XT60 socket":1,"XH 2-pin":6,"XH 4-pin":1,"screw term 2":2,"GH 4-pin":1,"discretes (R/Q/C block)":2},
 "Vacuum": {"SuperMini C6":1,"SN65HVD230":1,"INA180 board":1,"FET module":1,"XT30PW socket":1,"XH 3-pin":1,"XH 4-pin":1,"XH 2-pin":1,"GH 4-pin":1,"discretes (R/Q/C block)":1},
}
# bare-board footprint used today in the CAD model (ENV, flat boards only, no connectors)
STD = [(50,70),(70,90),(80,100),(100,160)]
print(f"{'node':7}{'parts mm2':>10}{'board LxW':>14}{'std board':>12}{'height mm':>11}{'bare mm2':>10}")
tot=0; totbare=0
for n,c in N.items():
    a=sum(P[k][0]*P[k][1]*q for k,q in c.items())
    bare=sum(P[k][0]*P[k][1]*q for k,q in c.items() if k in sock)
    area=a*PACK
    # near-square-ish board with aspect ~1.4
    w=math.sqrt(area/1.4)+2*EDGE; l=1.4*math.sqrt(area/1.4)+2*EDGE
    std=min(((s,t) for s,t in STD if max(s,t)>=l and min(s,t)>=w),key=lambda x:x[0]*x[1],default=None)
    h=max(((P[k][2]+SOCKET_H) if k in sock else P[k][2]) for k in c)+1.6
    print(f"{n:7}{a:10.0f}{l:8.0f}x{w:<5.0f}{str(std):>12}{h:11.1f}{bare:10.0f}")
    tot+=(std[0]*std[1] if std else l*w); totbare+=bare
print(f"carriers {tot/100:.0f} cm2 vs bare boards {totbare/100:.0f} cm2")
