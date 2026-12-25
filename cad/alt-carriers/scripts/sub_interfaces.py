#!/usr/bin/env python3
"""Write packages/<subsystem>/interfaces.md (+ interfaces-contacts.csv) from the model. Plain Python, no FreeCAD:
  python3 cad/alt-carriers/scripts/sub_interfaces.py
Inputs (all derived from the model or its own data, nothing typed in by hand except the two tables below, which cite their source):
  subassemblies.json            part -> subsystem manifest (sub_manifest.py)
  cad/out/alt-carriers/build/interfaces-geom.json   measured contacts / gaps <= 2 mm between solids of different subsystems (sub_geom.py)
  carriers_layout.json          connector labels of the perfboard carriers A / B / C
  can-stubs.json                CAN stub routing from the model (cs_cables.py)
  interference-report.csv       keep-out violations (interference.py)
  JOINTS below                  fasteners that join parts of two subsystems (counts from the BOM notes = hole sketches)
  CABLES below                  cables that leave a subsystem (ADR 0013 connector schedule, row numbers given)
"""
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import csv, fnmatch, json, os, collections
ROOT = os.environ.get("RB_CARRIERS", RB_WT + "/cad/alt-carriers")
M = json.load(open(ROOT + "/subassemblies.json"))
G = json.load(open(ROOT + "/../out/alt-carriers/build/interfaces-geom.json"))
LAY = json.load(open(ROOT + "/carriers_layout.json"))
STUBS = json.load(open(ROOT + "/can-stubs.json"))
KOV = [r for r in csv.DictReader(open(ROOT + "/interference-report.csv")) if r["kind"] == "keep-out"]
NAME = {c: v["name"] for c, v in M["subsystems"].items()}
SOL = {k.split("@")[0]: v["subsystem"] for k, v in M["solids"].items()}
for k, v in M["solids"].items():
    SOL.setdefault(v["holder"], v["subsystem"])


def sub_of(pat):
    s = {c for n, c in SOL.items() if fnmatch.fnmatch(n, pat)}
    assert s, "pattern matches no solid: " + pat
    assert len(s) == 1, (pat, s)
    return s.pop()


# (BOM item, qty, joint, part A pattern, part B pattern): from the BOM hardware notes (counted from the hole sketches)
JOINTS = [
    ("H07", 4, "PT screw M3x10 from below through the 4 mm base plate into the arm bracket", "ArmBracket_*", "BasePlate_*"),
    ("H13", 2, "PT screw M2x6, caster flange through the base plate", "Caster", "BasePlate_*"),
    ("H07", 4, "PT screw M3x10 from the top, ToF mounts into the base plate", "ToFMount_*", "BasePlate_*"),
    ("H07", 2, "PT screw M3x10 from below through the base plate, nozzle duct", "NozzleDuct", "BasePlate_*"),
    ("H07", 3, "PT screw M3x10 from below through the base plate, fan box", "FanBox", "BasePlate_*"),
    ("H03", 2, "M3x8 from below through the 4 mm base plate into the 2 heat-set inserts of the riser duct (battery access)", "RiserDuct", "BasePlate_*"),
    ("H07", 2, "PT screw M3x10 from below through the base plate, e-stop panel", "EStopPanel", "BasePlate_*"),
    ("H02", 4, "M3x8 from the top plate into the 4 heat-set inserts in the lidar cup ears", "LidarCup", "TopPlate_*"),
    ("H10", 4, "PT screw M2.5x6, Raspberry Pi on 4 hanging posts", "RaspberryPi4B", "TopPlate_*"),
    ("H10", 4, "PT screw M2.5x6, Jetson Nano on 4 posts", "JetsonNano", "BasePlate_*"),
    ("H11", 8, "PT screw M2x5, D36 regulators on the top-plate posts (3 + 3 + 2)", "D36V*", "TopPlate_*"),
    ("H11", 4, "PT screw M2x5, carrier A corner islands through the 4 mm deck", "CarrierLower_Board", "BasePlate_*"),
    ("H11", 2, "PT screw M2x5, CAN hub posts", "CanHub", "BasePlate_*"),
    ("H11", 4, "PT screw M2x5, vacuum carrier C on 4 hanging standoffs", "CarrierVac_Board", "TopPlate_*"),
    ("H12", 4, "PT screw M2x10, bumper microswitches on the switch mounts", "BumperSwitch_*", "SwitchMount_*"),
    ("H16", 8, "M2x6, carrier B on its 4 risers (4) and the risers on carrier A (4)", "CarrierUpper_Board", "CarrierLower_Board"),
]

# connector label prefix on a carrier -> (peer subsystem or None, peer description); carriers: A = Electronics, B = Power, C = Vacuum
CONN = [
    ("CAN-", "ELE", "CAN hub port (JST-GH cable, <= 300 mm)"), ("DRV-", "DRV", "DRV8874 motor driver module (XH6)"),
    ("ENC-", "DRV", "motor encoder (XH4)"), ("IMU", "SEN", "IMU breakout"), ("TOF-", "SEN", "ToF cliff sensor"),
    ("BUMP-", "SEN", "bumper microswitch"), ("DROP-", "SEN", "wheel-drop microswitch (on the swing arm)"), ("BUZZER", "ELE", "buzzer + RGB LED"),
    ("ESTOP", "PWR", "e-stop contacts"), ("WAKE", None, "wake button (not modeled)"), ("NTC", "PWR", "pack NTC"),
    ("RAILSENSE", "PWR", "rail divider"), ("BUCK-EN", "PWR", "5 V regulators"), ("INA226", "PWR", "INA226 monitor"), ("CHARGER", "PWR", "charger board"),
    ("FAN-", "VAC", "blower driver / current sense / MOSFET"), ("LED", "SEN", "floor-light LED strip"),
]
CARRIER_SUB = {"A": "ELE", "B": "PWR", "C": "VAC"}

# (ADR 0013 row, what, from subsystem, to subsystem, detail)
CABLES = [
    ("6", "12 V motor rail to the two DRV8874 (XT30)", "PWR", "DRV", "via the drive node; DRV8874 VIN"),
    ("8", "motor encoders (JST-XH 4-pin), 2 cables", "DRV", "ELE", "encoders in the swing arms to carrier A: flexing cable"),
    ("9", "blower trunk, VAC + GND (XT30)", "PWR", "VAC", "removable with the bin"),
    ("12", "floor-light LED (JST-XH 2-pin)", "SEN", "VAC", "LED XH2 sits on carrier C (BOM B38)"),
    ("13", "5 V feed regulator to the Pi (USB-C, BOM B54)", "PWR", "ELE", "keep-out PiUSBC_PowerCable; Pi USB-C port position ASSUMED"),
    ("15", "IMU and 2 ToF cables (JST-SH/GH or XH)", "SEN", "ELE", "to carrier A (IMU XH8, TOF-L/R XH5); the IMU is rigid: its cable must not pull on it"),
    ("16", "bumper and wheel-drop switches (JST-XH 2-pin), 4 cables", "SEN", "ELE", "to carrier A (BUMP-L/R, DROP-L/R)"),
    ("18", "USB: RPLIDAR C1 adapter to the Pi", "SEN", "ELE", "USB cable from the lidar adapter board"),
    ("20", "camera CSI ribbon (FFC, BOM B37)", "SEN", "ELE", "camera to the Jetson Nano; fix the ribbon so it cannot pull on the latch"),
]


def jt():
    out = []
    for item, q, txt, pa, pb in JOINTS:
        sa, sb = sub_of(pa), sub_of(pb)
        out.append((item, q, txt, pa, pb, sa, sb))
    return out


def cables():
    out = list(CABLES)
    for st in STUBS:
        to = st["to"]; tosub = SOL.get(to) or ("ELE" if to.startswith("CANable") else None)
        out.append(("14", "CAN stub %s -> %s, %.0f mm of cable (limit 300)" % (st["port"], to, st["cable"]), "ELE", tosub, st["what"]))
    return out


def connectors():
    out = []
    for key, carr in LAY.items():
        for it in carr["items"]:
            if it["kind"] != "con": continue
            lab = it["label"]
            for pre, peer, desc in CONN:
                if lab.startswith(pre):
                    out.append((key, CARRIER_SUB[key], lab, peer, desc)); break
            else:
                raise SystemExit("connector label without a peer rule: " + lab)
    return out


JT, CB, CN = jt(), cables(), connectors()
# ---------------------------------------------------------------- per-package report
for c, v in M["subsystems"].items():
    f = v["folder"]; os.makedirs(ROOT + "/packages/" + f, exist_ok=True)
    others = [o for o in NAME if o != c]
    contacts = [g for g in G if c in (g["sa"], g["sb"])]
    rows = []
    for g in contacts:
        mine, theirs = (g["a"], g["b"]) if g["sa"] == c else (g["b"], g["a"])
        rows.append((g["sb"] if g["sa"] == c else g["sa"], mine, theirs, g["dist"], g["at"]))
    rows.sort(key=lambda r: (r[0], r[3], r[1]))
    with open(ROOT + "/packages/%s/interfaces-contacts.csv" % f, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["neighbour", "part_here", "part_there", "gap_mm", "x", "y", "z"])
        for r in rows: w.writerow([NAME[r[0]], r[1], r[2], r[3]] + r[4])
    L = ["# %s (RB-%s): interfaces to the other subsystems" % (v["name"], c), "",
         "Generated by `cad/alt-carriers/scripts/sub_interfaces.py` (contacts measured on the model by `sub_geom.py`, connectors from "
         "`carriers_layout.json`, CAN stubs from `can-stubs.json`, fasteners and cables from the BOM notes and ADR 0013). "
         "Frame: base_footprint, mm. Do not edit by hand: re-run the script after a model change.", ""]
    # summary table
    L += ["## Summary", "", "| Neighbour | Touching part pairs | Pairs within 2 mm | Fastener joints | Cables | Connectors | Keep-out hits |", "|---|---|---|---|---|---|---|"]
    detail = {}
    for o in others:
        t = sum(1 for r in rows if r[0] == o and r[3] <= 0.05); n = sum(1 for r in rows if r[0] == o and r[3] > 0.05)
        j = [x for x in JT if {x[5], x[6]} == {c, o}]
        cb = [x for x in CB if {x[2], x[3]} == {c, o}]
        cn = [x for x in CN if {x[1], x[3]} == {c, o}]
        ko = [r for r in KOV if {M["keepouts"].get(r["part_a"], "?"), SOL.get(r["part_b"], "?")} == {c, o}]
        detail[o] = (t, n, j, cb, cn, ko)
        L.append("| %s | %d | %d | %d | %d | %d | %d |" % (NAME[o], t, n, sum(x[1] for x in j), len(cb), len(cn), len(ko)))
    L.append("")
    for o in others:
        t, n, j, cb, cn, ko = detail[o]
        if not (t or n or j or cb or cn or ko): continue
        L += ["## %s <-> %s" % (v["name"], NAME[o]), ""]
        rr = [r for r in rows if r[0] == o]
        if rr:
            L += ["### Mounting faces and close fits (measured on the model)", "",
                  "Gap 0 = the solids touch (a seat, a mounting face or a hang-from). Gap > 0 = clearance below 2 mm. Position is the closest point. "
                  "Full list: `interfaces-contacts.csv`.", "", "| Part here | Part there | Gap mm | At X, Y, Z |", "|---|---|---|---|"]
            for r in rr[:30]:
                L.append("| %s | %s | %.2f | %.0f, %.0f, %.0f |" % (r[1], r[2], r[3], *r[4]))
            if len(rr) > 30: L.append("| ... | %d more rows in interfaces-contacts.csv | | |" % (len(rr) - 30))
            L.append("")
        if j:
            L += ["### Fasteners across the interface", "", "| BOM item | Qty | Joint | Here | There |", "|---|---|---|---|---|"]
            for x in j:
                here, there = (x[3], x[4]) if x[5] == c else (x[4], x[3])
                L.append("| %s | %d | %s | %s | %s |" % (x[0], x[1], x[2], here, there))
            L.append("")
        if cn:
            L += ["### Connectors on the carriers", "", "| Carrier | Connector | Plugs into |", "|---|---|---|"]
            for x in cn:
                L.append("| %s (%s) | %s | %s |" % (x[0], NAME[x[1]], x[2], x[4]))
            L.append("")
        if cb:
            L += ["### Cables", "", "| ADR 0013 row | Cable | From | To | Detail |", "|---|---|---|---|---|"]
            for x in cb:
                L.append("| %s | %s | %s | %s | %s |" % (x[0], x[1], NAME[x[2]], NAME.get(x[3], x[3]), x[4]))
            L.append("")
        if ko:
            L += ["### Keep-out violations (open issues in checks-report.md)", "", "| Keep-out | Part | Overlap mm3 |", "|---|---|---|"]
            for r in ko:
                L.append("| %s | %s | %s |" % (r["part_a"], r["part_b"], r["volume_mm3"]))
            L.append("")
    # keep-outs owned here
    mine = sorted(k for k, s in M["keepouts"].items() if s == c)
    L += ["## Keep-out volumes owned by this subsystem", "",
          ", ".join("`%s`" % k for k in mine) if mine else "None.", "",
          "Keep-outs are in `KeepOuts/` of the model (not in the subassembly parts). A keep-out may be entered by its owner only; the check is `interference.py`.", ""]
    # connectors within (carrier on this subsystem) with peer in other subsystem not covered above
    ext = [x for x in CN if x[1] == c and x[3] not in (None, c)]
    L += ["## Summary of connectors leaving this subsystem", "",
          ("%d connector(s) on %s plug to other subsystems (listed above per neighbour)." % (len(ext), "the carrier of this subsystem")) if ext else "None: every connector of this subsystem's carrier stays inside it.", ""]
    open(ROOT + "/packages/%s/interfaces.md" % f, "w").write("\n".join(L) + "\n")
    print(c, "contacts", len(rows), "joints", sum(len([x for x in JT if c in (x[5], x[6]) and x[5] != x[6]]) for _ in [0]), "->", f)
