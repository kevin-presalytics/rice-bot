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
 "CAN hub": (40.0, 30.0, 10.0, "ASSUMED (hub size not found; Holybro page not read)"),
}
sock = {"DevKitC-1","SuperMini C6","SN65HVD230","DRV8874","INA226","Charger Click","INA180 board","FET module"}

OFF = 1.3   # ASSUMED area factor for a bare module mounted off the carrier (margin + pigtail)
def mods(n): return {k:v for k,v in n.items()}
drive  = {"DevKitC-1":1,"SN65HVD230":1,"XT30PW socket":1,"XH 4-pin":2,"XH 6-pin":2,"GH 4-pin":1,"discretes (R/Q/C block)":1}
sensor = {"DevKitC-1":1,"SN65HVD230":1,"XH 8-pin":1,"XH 4-pin":2,"XH 2-pin":5,"GH 4-pin":1,"discretes (R/Q/C block)":1}
power  = {"DevKitC-1":1,"SN65HVD230":1,"XT60 socket":1,"XH 2-pin":6,"XH 4-pin":3,"screw term 2":2,"GH 4-pin":1,"discretes (R/Q/C block)":2}
vac    = {"SuperMini C6":1,"SN65HVD230":1,"XT30PW socket":1,"XH 3-pin":1,"XH 4-pin":1,"XH 2-pin":1,"GH 4-pin":1,"discretes (R/Q/C block)":1}
def add(*ds):
    r={}
    for d in ds:
        for k,q in d.items(): r[k]=r.get(k,0)+q
    return r
# modules moved off the carriers in the "drivers off" scenarios
off_drive = {"DRV8874":2}
off_power = {"INA226":1,"Charger Click":1}
off_vac   = {"INA180 board":1,"FET module":1}
on_drive  = {"DRV8874":2,"XT30PW socket":2}   # driver sockets + motor-rail connectors back on the carrier
on_power  = {"INA226":1,"Charger Click":1}
on_vac    = {"INA180 board":1,"FET module":1}
SC = {
 "S0 four carriers, hub, everything on board": ([add(drive,on_drive),sensor,add(power,on_power),add(vac,on_vac)],[],{"CAN hub":1}),
 "S1 options 2+3: drive+sensor merged, drivers/INA226/charger off, hub": ([add(drive,sensor),power,add(vac,on_vac)],[off_drive,off_power],{"CAN hub":1}),
 "S2 one merged board, no hub, drivers/INA226/charger off": ([add({k:v for k,v in add(drive,sensor,power,vac).items() if k!='GH 4-pin'},{"GH 4-pin":1})],[off_drive,off_power],{}),
 "S3 one merged board, no hub, everything on board": ([add({k:v for k,v in add(drive,sensor,power,vac,on_drive,on_power,on_vac).items() if k!='GH 4-pin'},{"GH 4-pin":1})],[],{}),
}
STD = [(50,70),(70,90),(80,100),(100,160),(160,200)]
def area(c): return sum(P[k][0]*P[k][1]*q for k,q in c.items())
def board(c):
    a=area(c)*PACK
    w=math.sqrt(a/1.4)+2*EDGE; l=1.4*math.sqrt(a/1.4)+2*EDGE
    std=min(((s,t) for s,t in STD if max(s,t)>=l and min(s,t)>=w),key=lambda x:x[0]*x[1],default=None)
    h=max(((P[k][2]+SOCKET_H) if k in sock else P[k][2]) for k in c)+1.6
    return l,w,std,h
print(f"PACK={PACK} EDGE={EDGE} OFF={OFF}")
for name,(boards,offs,extra) in SC.items():
    print("\n"+name)
    tb=0
    for i,c in enumerate(boards):
        l,w,std,h=board(c)
        print(f"   carrier {i+1}: parts {area(c)/100:5.1f} cm2 -> {l:4.0f}x{w:3.0f} mm  stock {std}  height {h:4.1f}")
        tb+=l*w
    ob=sum(area(o)*OFF for o in offs)+sum(P[k][0]*P[k][1]*q for k,q in extra.items())
    print(f"   carriers {tb/100:5.0f} cm2 (cut to size) + off-carrier modules and hub {ob/100:4.0f} cm2 = {(tb+ob)/100:5.0f} cm2")
