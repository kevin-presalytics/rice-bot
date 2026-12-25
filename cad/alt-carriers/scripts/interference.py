"""Single-level alternative: full-assembly pairwise interference check + keep-out check.

Adapted copy of cad/scripts/full_interference.py for cad/alt-carriers/rice-bot-carriers.FCStd
(the master script and its defaults are unchanged).

Run headless (writes the report):
  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/alt-carriers/scripts/interference.py
Run in the live GUI session for a quick look (no report written unless RB_WRITE=1):
  python3 tools/fc.py cad/alt-carriers/scripts/interference.py

Components = every solid with a PartSource property (sub_lib.parts / part_shapes: PartDesign bodies, Part primitives, the drive units'
children with their global placement, the camera App::Part), which sit in the Subassemblies/Sub_* containers (ADR 0015), PLUS a sweep
of every other solid in the document (stray objects in no group, or in any other group), so nothing can hide. Excluded: KeepOuts/ (tested separately),
Reference/, Construction/, drawing groups, exploded helpers, PartDesign features inside bodies, and objects consumed
as inputs by another feature (boolean operands, extrusion profiles, mirror sources already listed). Stray solids are
listed in the report and fail the check. Every pair whose bounding boxes overlap is tested
with a boolean common; volume > TOL is an interference. Pairs in ALLOW are intentional contacts (listed with
their reason in the report). Keep-outs (KeepOuts/) are tested against every component that is not their owner.
"""
import csv
import os
import time

import FreeCAD as App
import Part

import builtins as _rb_b
RB_WT = getattr(_rb_b, "RB_WT", None) or os.environ["RB_WT"]    # worktree root, set by cad/scripts/regen.py
ROOT = RB_WT
PATH = os.environ.get("RB_FCSTD", os.path.join(ROOT, "cad/alt-carriers/rice-bot-carriers.FCStd"))
OUT = os.environ.get("RB_OUT", os.path.join(ROOT, "cad/alt-carriers/interference-report"))
TOL = float(os.environ.get("RB_TOL", "1.0"))
HEADLESS = not App.GuiUp
if HEADLESS:
    doc = App.openDocument(PATH)
    doc.recompute()
else:
    doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
WRITE = HEADLESS or os.environ.get("RB_WRITE") == "1"

# Intentional contacts: (part A, part B) -> reason. Names are object Labels; '*' prefix match with fnmatch.
ALLOW = {
    ("EStop_Body", "EStopPanel"): "panel mount: the e-stop bushing passes through the 22.3 mm panel hole (envelope is a plain cylinder)",
    ("EStop_Head", "EStopPanel"): "head seats on the panel front face",
    ("WS7040_Blower", "WS7040_Outlet"): "same bought assembly (blower volute + outlet stub)",
    ("WS7040_Outlet", "FanBox"): "outlet stub sits in the exhaust tube bore (press fit + foam)",
    ("Lidar_C1", "LidarCup"): "C1 base sits on the cup floor (contact)",
}
import fnmatch


def allowed(a, b):
    for (x, y), why in ALLOW.items():
        if (fnmatch.fnmatch(a, x) and fnmatch.fnmatch(b, y)) or (fnmatch.fnmatch(a, y) and fnmatch.fnmatch(b, x)):
            return why
    return None


SKIP = ("Sketcher::", "PartDesign::Plane", "PartDesign::Line", "PartDesign::Point", "PartDesign::CoordinateSystem",
        "App::Origin", "App::Plane", "App::Line", "App::DocumentObjectGroup", "Spreadsheet::", "TechDraw::")


SEEN = set()


def walk(grp, out, path, items=None):
    for o in (grp.Group if items is None else items):
        SEEN.add(o.Name)
        if o.TypeId.startswith("App::DocumentObjectGroup"):
            walk(o, out, path + [o.Label])
        elif (o.isDerivedFrom("App::Part") and not o.isDerivedFrom("PartDesign::Body")) or o.isDerivedFrom("App::Link"):
            tgt = o.getLinkedObject(True)
            if not tgt.isDerivedFrom("App::Part"):
                continue
            sfx = "" if tgt is o else " [%s]" % o.Label
            members = set(c.Name for c in tgt.Group)
            for ch in tgt.Group:
                if ch.TypeId.startswith(SKIP) or not hasattr(ch, "Shape") or ch.Shape.isNull():
                    continue
                if any(u.Name in members and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common", "Part::MultiFuse", "Part::MultiCommon") for u in ch.InList):
                    continue  # intermediate (consumed by another member, e.g. WheelBlank -> Wheel)
                try:
                    s = Part.getShape(o, ch.Name + ".", needSubElement=True, transform=True)
                except Exception:
                    continue
                SEEN.add(ch.Name)
                if not s.isNull() and s.Solids:
                    out.append((ch.Label + sfx, "/".join(path + [o.Label]), s))
        elif o.TypeId.startswith(SKIP) or o.isDerivedFrom("PartDesign::Feature") and not o.isDerivedFrom("PartDesign::Body"):
            continue
        elif hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Solids:
            out.append((o.Label, "/".join(path), o.Shape.copy()))


# components = every solid tagged with a PartSource (sub_lib.parts / part_shapes), bought stand-ins first, then the printed parts
# (order of part-order.json); the group column is the chain of model-tree groups above the part (Subassemblies/<subsystem>)
_sl = {}; exec(open(RB_WT + "/cad/alt-carriers/scripts/sub_lib.py").read(), _sl)
def _gpath(o):
    names = []
    while True:
        p = next((x for x in o.InList if (x.TypeId == "App::DocumentObjectGroup" or _sl["_is_sub"](x)) and o in x.Group), None)
        if p is None: return names
        names.insert(0, p.Label); o = p
PRINTED_LABELS = set(o.Label for o in _sl["parts"](doc, source="printed"))
comps, kos = [], []
_ps = _sl["part_shapes"](doc)
for _o, _top, _s in sorted(_ps, key=lambda t: _sl["source_of"](t[0]) == "printed"):    # stable: non-printed first
    SEEN.update((_o.Name, _top.Name))
    comps.append((_o.Label + ("" if _top is _o or _top.TypeId == "App::Part" else " [%s]" % _top.Label),
                  "/".join(_gpath(_top) + ([] if _top is _o else [_top.Label])), _s))
walk(doc.getObject("KeepOuts"), kos, ["KeepOuts"])

# ---- sweep: every other solid in the document
EXCL_GROUPS = ("KeepOuts", "Reference", "Construction", "SL_Drawings", "Drawings")      # the Subassemblies containers hold the parts: they are swept (ADR 0015)
EXCL = set()
def _excl(o):
    if o.Name in EXCL: return
    EXCL.add(o.Name)
    for c in getattr(o, "Group", []) or []: _excl(c)
    for c in o.OutListRecursive if o.TypeId != "App::DocumentObjectGroup" else []: EXCL.add(c.Name)
for o in doc.Objects:
    if o.TypeId == "App::DocumentObjectGroup" and (o.Name in EXCL_GROUPS or o.Label in EXCL_GROUPS or o.Label.startswith(("Exploded", "Drawings"))):
        _excl(o)
    if o.Name.startswith("Exploded") or o.TypeId.startswith("TechDraw::"):
        _excl(o)
CONSUMERS_IGNORED = ("App::DocumentObjectGroup",)
stray_objs = []
for o in doc.Objects:
    if o.Name in SEEN or o.Name in EXCL or o.TypeId.startswith(SKIP):
        continue
    if o.isDerivedFrom("PartDesign::Feature") and not o.isDerivedFrom("PartDesign::Body"):
        continue
    if _sl["_is_sub"](o):
        continue  # a Sub_* subsystem container: its members are swept one by one
    if o.getParentGeoFeatureGroup() is not None and not _sl["_is_sub"](o.getParentGeoFeatureGroup()):
        continue  # member of a Body / App::Part: handled through its container (a member of a Sub_* container is swept)
    if any(u.TypeId not in CONSUMERS_IGNORED for u in o.InList):
        continue  # input of another feature (boolean operand, profile, link target, mirror source)
    if o.isDerivedFrom("App::Part") or o.isDerivedFrom("App::Link") or (hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Solids):
        stray_objs.append(o)
n0 = len(comps)
walk(None, comps, ["(no group)"], items=stray_objs)
STRAY = [c[0] for c in comps[n0:]]
print("stray solids (no PartSource property):", STRAY)
print("components:", len(comps), "keep-outs:", len(kos))

# keep-out owners: a keep-out may touch the part it belongs to (prefix of the keep-out name)
KO_OWNER = {
    "PiCoolerZone": ["RaspberryPi4B"], "PiPortCables": ["RaspberryPi4B"], "NanoFanAir": ["JetsonNano"],
    "NanoUSBC_Plug": ["JetsonNano"], "NanoRJ45_Plug": ["JetsonNano"], "NanoUSB3_PLACEHOLDER": ["JetsonNano"],
    "CANableUSB_Plug": ["CANable2"], "CANableTerminalAccess": ["CANable2"], "ScanPlane": ["Lidar_C1"],
    "CameraView": ["Camera*", "Lens*", "IMX219*", "Sensor*"], "QiMetalFree": ["QiCoil", "Bin", "BasePlate*", "TopPlate*"],
    "Antenna_SensorNode": ["SensorNode_ESP32C6"], "Antenna_DriveNode": ["DriveNode_ESP32C6"],
    "Antenna_PowerNode": ["PowerNode_ESP32C6"], "PowerSwitchSpace": ["BasePlate*"], "ChargePortSpace": ["BasePlate*"],
    "BumperZone": ["Bumper*", "SwitchMount*", "CameraLens"],
    "Antenna_CarrierLower_Drive": ["CarrierLower_DevKit_Drive*"], "Antenna_CarrierLower_Sensor": ["CarrierLower_DevKit_Sensor*"],
    "Antenna_CarrierUpper_Power": ["CarrierUpper_DevKit_Power*"], "Antenna_CarrierVac": ["CarrierVac_SuperMini*"],
}
DRIVE = ["Encoder*", "MotorCan*", "Gearbox*", "Shaft*", "Hub*", "Wheel_*", "GearboxScrewHead*", "SwingArm*", "ArmBracket*",
         "Spring_*", "WheelDropSwitch*"]
for k in ("MotorTravel_L", "MotorTravel_R", "WheelWell_L", "WheelWell_R", "SwingArmZone_L", "SwingArmZone_R"):
    KO_OWNER[k] = DRIVE + ["BasePlate*"]  # wells are cut in the plate; the master's SwingArmZone placeholder reaches 3.5 mm
    # below the plate top (17.5): the real swing arm is checked as a solid, and its +-susp_travel sweep vs the plate is 0 mm3
KO_PASS = {  # keep-outs that are allowed to contain printed plastic (RF/air pass through PETG); reason
    "Antenna_SensorNode": "PETG is RF-transparent; only metal/boards must stay out",
    "Antenna_DriveNode": "PETG is RF-transparent; only metal/boards must stay out",
    "Antenna_PowerNode": "PETG is RF-transparent; only metal/boards must stay out",
    "QiMetalFree": "PETG is allowed in the Qi field; only metal must stay out",
    "Antenna_CarrierLower_Drive": "PETG is RF-transparent", "Antenna_CarrierLower_Sensor": "PETG is RF-transparent",
    "Antenna_CarrierUpper_Power": "PETG is RF-transparent", "Antenna_CarrierVac": "PETG is RF-transparent",
}


def owner_ok(ko, comp, group):
    for pat in KO_OWNER.get(ko, []):
        if fnmatch.fnmatch(comp, pat):
            return True
    if ko in KO_PASS and comp in PRINTED_LABELS:       # printed parts (PartSource = printed), formerly: group starts with "Printed"
        return True
    return False


t0 = time.time()
hits, allowed_hits, checked = [], [], 0
for i in range(len(comps)):
    ni, gi, si = comps[i]
    bi = si.BoundBox
    for j in range(i + 1, len(comps)):
        nj, gj, sj = comps[j]
        if not bi.intersect(sj.BoundBox):
            continue
        checked += 1
        try:
            v = si.common(sj).Volume
        except Exception as e:
            hits.append((ni, gi, nj, gj, -1.0, "boolean failed: %s" % e))
            continue
        if v > TOL:
            why = allowed(ni, nj)
            (allowed_hits if why else hits).append((ni, gi, nj, gj, round(v, 2), why or ""))
ko_hits = []
for nk, gk, sk in kos:
    bk = sk.BoundBox
    for nc, gc, sc in comps:
        if owner_ok(nk, nc, gc) or not bk.intersect(sc.BoundBox):
            continue
        try:
            v = sk.common(sc).Volume
        except Exception as e:
            ko_hits.append((nk, nc, gc, -1.0)); continue
        if v > TOL:
            ko_hits.append((nk, nc, gc, round(v, 2)))
hits.sort(key=lambda h: -h[4])
print("stray solids %d" % len(STRAY))
print("pairs checked %d in %.0f s; interferences %d, allowed contacts %d, keep-out violations %d" % (
    checked, time.time() - t0, len(hits), len(allowed_hits), len(ko_hits)))
for h in hits:
    print("  HIT %-28s %-28s %10s %s" % (h[0], h[2], h[4], h[5]))
for h in allowed_hits:
    print("  ok  %-28s %-28s %10s (%s)" % (h[0], h[2], h[4], h[5][:50]))
for h in ko_hits:
    print("  KO  %-28s %-28s %10s" % (h[0], h[1], h[3]))

if WRITE:
    with open(OUT + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "part_a", "group_a", "part_b", "group_b", "volume_mm3", "note"])
        for h in hits:
            w.writerow(["interference"] + list(h))
        for h in allowed_hits:
            w.writerow(["intentional"] + list(h))
        for h in ko_hits:
            w.writerow(["keep-out", h[0], "KeepOuts", h[1], h[2], h[3], ""])
    with open(OUT + ".md", "w") as f:
        f.write("# Carriers variant (R 258) interference report\n\n")
        f.write("Generated by `cad/alt-carriers/scripts/interference.py` on `%s`.\n\n" % os.path.basename(PATH))
        f.write("- Components checked: %d (every solid in the document except KeepOuts/Reference/Construction/drawings and feature inputs; drive-unit children included)\n" % len(comps))
        f.write("- **Stray solids without a PartSource property: %d** %s\n" % (len(STRAY), ", ".join(STRAY)))
        f.write("- Pairs with overlapping bounding boxes (boolean-tested): %d\n- Tolerance: %.1f mm³\n" % (checked, TOL))
        f.write("- **Unintended interferences: %d**\n- Intentional contacts: %d\n- Keep-out violations: %d (keep-outs tested: %d)\n\n" % (
            len(hits), len(allowed_hits), len(ko_hits), len(kos)))
        if hits:
            f.write("## Interferences\n\n| Part A | Group A | Part B | Group B | Overlap (mm³) | Note |\n|---|---|---|---|---|---|\n")
            for h in hits:
                f.write("| %s | %s | %s | %s | %s | %s |\n" % h)
        f.write("\n## Intentional contacts\n\n| Part A | Part B | Overlap (mm³) | Reason |\n|---|---|---|---|\n")
        for h in allowed_hits:
            f.write("| %s | %s | %s | %s |\n" % (h[0], h[2], h[4], h[5]))
        f.write("\n## Keep-outs\n\nKeep-outs pass-through rules: %s\n\n" % "; ".join("%s: %s" % kv for kv in KO_PASS.items()))
        if ko_hits:
            f.write("| Keep-out | Part | Group | Overlap (mm³) |\n|---|---|---|---|\n")
            for h in ko_hits:
                f.write("| %s | %s | %s | %s |\n" % h)
        else:
            f.write("No component enters a keep-out it does not own.\n")
    print("report written", OUT + ".md")
