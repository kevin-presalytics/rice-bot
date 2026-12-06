TOL = 0.01
KO_ALLOW = {"ScanPlane": {"Lidar_C1"}, "CameraCone": {"camera"}, "NanoFanAir": {"JetsonNano"},
            "PiPortCables": {"RaspberryPi4B", "CANable2"}, "QiMetalFree": {"QiCoil"},
            "PiCoolerZone": {"RaspberryPi4B"},   # 2026-12-01: cooler space above the vendor Pi model
            "NanoUSB3_PLACEHOLDER": {"JetsonNano"},   # 2026-12-01: the missing USB3 sits on its own footprint parts (pads, pins)
            "MotorTravel_L": {"drive_L"}, "WheelWell_L": {"drive_L"}, "SwingArmZone_L": {"drive_L", "WheelDropSwitch_L", "Spring_L"},
            "MotorTravel_R": {"drive_R"}, "WheelWell_R": {"drive_R"}, "SwingArmZone_R": {"drive_R", "WheelDropSwitch_R", "Spring_R"},
            "FilterZone": {"fan"},
            # stage 2c: the camera lens sits in the bumper's camera notch; the bumper springs run to the skin
            "BumperZone": {"camera", "BumperSpring_L", "BumperSpring_R",
                           # stage 3: the switch levers reach into the bumper zone up to bsw_gap from the skin
                           "BumperSwitchLever_L", "BumperSwitchLever_R"}}
def common_vol(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        # multi-solid vendor models (e.g. the 89-solid Pi 4B): only the solids whose box touches the other shape
        if max(len(a.Solids), len(b.Solids)) > 8:
            if len(a.Solids) < len(b.Solids): a, b = b, a
            # 2026-12-01 (691-solid Nano model): crop the other shape to the overlap box once, then test the solids
            ib = App.BoundBox(a.BoundBox); ib = ib.intersected(b.BoundBox) if hasattr(ib, "intersected") else ib
            bx = Part.makeBox(ib.XLength + 0.2, ib.YLength + 0.2, ib.ZLength + 0.2, App.Vector(ib.XMin - 0.1, ib.YMin - 0.1, ib.ZMin - 0.1))
            bc = b.common(bx)
            if bc.isNull() or bc.Volume < 1e-9: return 0.0
            return sum(s.common(bc).Volume for s in a.Solids if s.BoundBox.intersect(bc.BoundBox))
        return a.common(b).Volume
    except Exception as e:
        return -1
clashes = []
for i in range(len(ENV)):
    for j in range(i + 1, len(ENV)):
        a, b = ENV[i], ENV[j]
        if a[3] == b[3]:
            continue
        v = common_vol(a[1], b[1])
        if v > TOL or v < 0:
            clashes.append((a[0], b[0], round(v, 2)))
ko_hits = []
for k in KO:
    allow = KO_ALLOW.get(k[0], set())
    for e in ENV:
        if e[3] in allow or e[0] in allow:
            continue
        v = common_vol(k[1], e[1])
        if v > TOL or v < 0:
            ko_hits.append((k[0], e[0], round(v, 2)))
vacnames = {x[0] for x in VAC}
for vz in VAC:
    for k in KO:
        if k[0] in vacnames or k[0] in ("CameraCone",):
            continue
        v = common_vol(vz[1], k[1])
        if v > TOL:
            ko_hits.append((vz[0], k[0], round(v, 2)))
print("ENV-ENV clashes:", clashes)
print("KO hits:", ko_hits)

# --- stage 2a: printed parts ---
PRN_KO_ALLOW = {"SwingArmZone_L": {"SwingArm_L", "ArmBracket_L", "BasePlate_Left"}, "SwingArmZone_R": {"SwingArm_R", "ArmBracket_R", "BasePlate_Right"},  # the zone floor reaches under the plate
                "MotorTravel_L": {"SwingArm_L"}, "MotorTravel_R": {"SwingArm_R"},
                "QiMetalFree": {p[0] for p in PRN}}   # plastic is fine near the coil; metal is checked below
# stage 2b: the VacuumPath zones were reserved for the vacuum parts, which now fill them
VACZ = ("NozzleZone", "DuctRiser", "DuctOverBattery", "FilterZone", "BinZone")
VAC_PRN = {o.Name for o in doc.getObject("Printed_Vacuum").Group} if doc.getObject("Printed_Vacuum") else set()
VAC_ENV = {"FilterSheet", "InletFlap", "Gasket_DuctBin", "Gasket_FanInlet", "fan"}
PRN_KO_ALLOW["BumperZone"] = {"Bumper_L", "Bumper_R", "BumperSplice",   # stage 2c: the bumper fills its zone
                              "SwitchMount_L", "SwitchMount_R"}           # stage 3: the hard-stop faces sit at bsw_stop_x, 0.6 into it
for z in VACZ:
    PRN_KO_ALLOW[z] = PRN_KO_ALLOW.get(z, set()) | VAC_PRN
ko_hits = [h for h in ko_hits if not (h[0] in VACZ and h[1] in VAC_ENV)]
print("KO hits (vacuum placeholders in the VacuumPath zones removed):", ko_hits)
prn_env, prn_prn, prn_ko = [], [], []
for p in PRN:
    for e in ENV:
        v = common_vol(p[1], e[1])
        if v > TOL or v < 0: prn_env.append((p[0], e[0], round(v, 2)))
for i in range(len(PRN)):
    for j in range(i + 1, len(PRN)):
        v = common_vol(PRN[i][1], PRN[j][1])
        if v > TOL or v < 0: prn_prn.append((PRN[i][0], PRN[j][0], round(v, 2)))
for k in KO:
    for p in PRN:
        if p[0] in PRN_KO_ALLOW.get(k[0], set()): continue
        v = common_vol(k[1], p[1])
        if v > TOL or v < 0: prn_ko.append((k[0], p[0], round(v, 2)))
# stage 3: the snap-clip hooks reach 0.5 mm over the PCB edge, which lies inside the coarse board envelope boxes (expected)
PRN_ENV_ALLOW = {("UpperDeck_Right", "PowerNode_ESP32C6"), ("UpperDeck_Right", "PowerNode_SN65HVD230")}
# mount validation: the D36V50F5 PCB rests on its M2 standoffs; the face contact gives a zero-thickness boolean artifact
# (~0.07 mm3 per hole) with the Pololu STEP solid. Accepted only while every common solid is flat (Z extent < 0.01 mm).
def _flat_contact(pn, en):
    p_ = [x for x in PRN if x[0] == pn][0][1]; e_ = [x for x in ENV if x[0] == en][0][1]
    return all(s.BoundBox.ZLength < 0.01 for s in p_.common(e_).Solids)
for pn, en in (("UpperDeck_Right", "D36V50F5_A"), ("UpperDeck_Left", "D36V50F5_B"), ("PowerShelf", "D36V28F5")):
    if any(c[0] == pn and c[1] == en for c in prn_env) and _flat_contact(pn, en): PRN_ENV_ALLOW.add((pn, en))
print("PRINTED-ENV allowed contacts (snap-clip hooks over the board edge; D36 PCBs flat on their standoffs):", [c for c in prn_env if (c[0], c[1]) in PRN_ENV_ALLOW])
prn_env = [c for c in prn_env if (c[0], c[1]) not in PRN_ENV_ALLOW]
print("PRINTED-ENV clashes:", prn_env)
print("PRINTED-PRINTED clashes:", prn_prn)
print("PRINTED-KO hits:", prn_ko)
print('e2 part 1 done: now run e2b_check.py (suspension, Qi, bumper and switch sweeps)')
