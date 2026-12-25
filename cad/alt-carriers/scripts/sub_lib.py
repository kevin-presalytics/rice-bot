"""Subassembly split of the carriers model: subsystem names, the assignment rules, the solid enumerator.

exec'd by sub_manifest.py, sub_build.py, sub_interfaces.py, sub_package.py (headless or GUI). Read-only on the model.
Solid keys are the same as in y_drawings.py (object Name, or Name@Holder for a drive-unit child seen through the right-hand link).
"""
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import fnmatch, json, os, re
import FreeCAD as App, Part

ROOT = os.environ.get("RB_CARRIERS", RB_WT + "/cad/alt-carriers")
TODAY = "2026-12-20"

# code, folder, name, drawing number prefix
SUBS = [("CHS", "chassis", "Chassis"), ("DRV", "drivetrain", "Drivetrain"), ("VAC", "vacuum", "Vacuum"),
        ("PWR", "power", "Power"), ("ELE", "electronics", "Electronics"), ("SEN", "sensing", "Sensing")]
NAME = {c: n for c, f, n in SUBS}
FOLDER = {c: f for c, f, n in SUBS}
BYFOLDER = {f: c for c, f, n in SUBS}

# ---------------------------------------------------------------- assignment rules (first match wins), pattern on the solid name
# (pattern, subsystem, guessed?)  guessed = the owner's list did not name the part, so the assignment is a judgement call.
RULES = [
    # --- Chassis
    ("BasePlate_*", "CHS", 0), ("TopPlate_*", "CHS", 0), ("SeamStrap_*", "CHS", 0), ("Bumper_*", "CHS", 0), ("BumperSplice*", "CHS", 0),
    ("BumperGuide_*", "CHS", 0), ("SwitchMount_*", "CHS", 0),
    ("BumperSpring_*", "CHS", 1),          # return springs of the bumper: follow the bumper (not named in the owner's list)
    # --- Sensing (before the generic Bumper* rules would matter: BumperSwitch* does not match Bumper_*)
    ("BumperSwitch_*", "SEN", 0), ("BumperSwitchLever_*", "SEN", 0),
    ("WheelDropSwitch_*", "SEN", 1),       # microswitch on the swing arm: sensing by function (owner listed only the bumper switches)
    ("Lidar_C1", "SEN", 0), ("LidarCup", "SEN", 0), ("LidarUSBAdapter", "SEN", 1),   # adapter board is part of the lidar kit
    ("CameraBoard", "SEN", 0), ("CameraLens", "SEN", 0), ("IMU_ICM42688", "SEN", 0), ("ToF_Cliff_*", "SEN", 0), ("ToFMount_*", "SEN", 0),
    # --- Drivetrain
    ("DriveUnit_*", "DRV", 0), ("SwingArm_*", "DRV", 0), ("ArmBracket_*", "DRV", 0), ("Caster", "DRV", 0), ("Spring_*", "DRV", 1),
    ("DRV8874_*", "DRV", 1),               # motor driver modules: by function (owner listed none of them)
    # --- Vacuum
    ("NozzleDuct", "VAC", 0), ("RiserDuct", "VAC", 0), ("Bin", "VAC", 0), ("BinHatch", "VAC", 0), ("FanBox", "VAC", 0),
    ("WS7040_*", "VAC", 0), ("FilterSheet", "VAC", 0), ("Seal_*", "VAC", 0), ("CarrierVac_*", "VAC", 0),
    ("FET_Fan", "VAC", 0), ("INA180_Fan", "VAC", 0),
    # --- Power
    ("Battery_4S_LFP", "PWR", 0), ("Charger25Click", "PWR", 0), ("QiCoil", "PWR", 0), ("QiReceiverBoard", "PWR", 0),
    ("Relay_Socket", "PWR", 0), ("FuseBlock", "PWR", 0), ("EStop_*", "PWR", 0),
    ("EStopPanel", "PWR", 1),              # printed e-stop bracket in the wall: mount of a Power part, not structural (owner: "e-stop and panel")
    ("INA226", "PWR", 0), ("D36V*", "PWR", 0), ("CarrierUpper_*", "PWR", 0), ("Riser_*", "PWR", 0),
    # --- Electronics
    ("RaspberryPi4B", "ELE", 0), ("JetsonNano", "ELE", 0), ("CANable2", "ELE", 0), ("CarrierLower_*", "ELE", 0), ("CanHub*", "ELE", 0),
]

# keep-outs (not solids of the 193; listed for the interfaces): name pattern -> subsystem
KO_RULES = [("DriveKeepOuts_*", "DRV"), ("ScanPlane", "SEN"), ("CameraView", "SEN"), ("BumperZone", "CHS"),
            ("Pi*", "ELE"), ("Nano*", "ELE"), ("CANable*", "ELE"), ("QiMetalFree", "PWR"), ("PowerSwitchSpace", "PWR"), ("ChargePortSpace", "PWR"),
            ("Antenna_CarrierLower_*", "ELE"), ("Antenna_CarrierUpper_*", "PWR"), ("Antenna_CarrierVac", "VAC")]

# BOM items with NO modelled solid (or a split the solids cannot give): item -> (subsystem, guessed?, reason)
BOM_UNMODELED = {
    "B30": ("CHS", 1, "foam tape: battery pads and hub pad, not modeled; general consumable"),
    "B32": ("ELE", 0, "microSD for Pi + Nano"), "B33": ("ELE", 0, "Pi heatsink + fan"), "B34": ("ELE", 0, "Nano fan"),
    "B35": ("ELE", 0, "Ethernet cable Pi-Nano"), "B36": ("ELE", 0, "USB cable for the CANable"),
    "B37": ("SEN", 0, "CSI ribbon camera-Nano"), "B38": ("SEN", 1, "floor-light LED: lights the camera view; plugs into carrier C (Vacuum), see interfaces"),
    "B39": ("ELE", 1, "buzzer + RGB LED: plug into carrier A (BUZZER XH2), user feedback"),
    "B40": ("ELE", 0, "JST-GH CAN stubs hub-carriers (harness)"),
    "B43": ("PWR", 1, "NTC thermistors: read by the power node (NTC XH2 on carrier B); mounting spot not fixed"),
    "B44": ("PWR", 0, "main power switch"), "B45": ("PWR", 0, "fuses"), "B46": ("PWR", 0, "XT60 pairs (battery, trunk)"),
    "B47": ("ELE", 1, "wire set / harness: shared by all subsystems, assigned to the harness owner"),
    "B48": ("PWR", 1, "bulk capacitors: power rail"), "B49": ("VAC", 0, "pre-filter mesh"),
    "B54": ("ELE", 0, "USB-C cable regulator -> Pi (Pi end is Electronics, regulator end is Power; see interfaces)"),
}

# Hardware items whose parts sit in several subsystems: item -> {subsystem: qty}; sums are asserted against the BOM quantity.
# Counts are from the BOM notes (themselves counted from the hole sketches, insert_walls.py).
HW_SPLIT = {
    "H01": {"CHS": 23, "SEN": 4, "VAC": 2, "DRV": 2},   # pillars 9 + posts 12 + guide pins 2 (CHS); cup ears 4; riser-duct lugs 2; arm pivots 2
    "H02": {"CHS": 21, "SEN": 4},                       # pillars 9 + posts 12; cup ears 4
    "H03": {"VAC": 2}, "H04": {"DRV": 8},
    "H05": {"DRV": 2, "CHS": 2},                        # arm pivots 2; bumper guide pins 2
    "H06": {"SEN": 4},
    "H07": {"DRV": 4, "CHS": 8, "VAC": 5, "PWR": 2, "SEN": 4},   # ArmBracket 4; BumperGuide 4 + SwitchMount 4; NozzleDuct 2 + FanBox 3; EStopPanel 2; ToFMount 4
    "H08": {"CHS": 24}, "H09": {"CHS": 6},
    "H10": {"ELE": 8},
    "H11": {"PWR": 8, "ELE": 6, "VAC": 4},              # D36 regulators 8; carrier A corners 4 + CAN hub 2; carrier C 4
    "H12": {"SEN": 4},
    "H13": {"DRV": 2, "SEN": 4},                        # caster 2; camera board 4
    "H16": {"PWR": 8},                                  # carrier B on its risers: the joint is between carrier A and B; assigned to the carrier B owner
    "H14": {"DRV": 2}, "H15": {"CHS": 2},
}
HW_GUESS = {"H16", "H15", "H14", "H01", "H05"}   # split involves a judgement (carrier-A/B joint, bumper spring, shoulder screw owner)


def getdoc():
    n = getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers")
    try:
        return App.getDocument(n)
    except Exception:
        d = App.openDocument(ROOT + "/rice-bot-carriers.FCStd"); d.recompute(); return d


def rule(name):
    """(subsystem, guessed) of a solid name (without @holder)."""
    for pat, s, g in RULES:
        if fnmatch.fnmatch(name, pat):
            return s, g
    return None, 0


def comps(doc):
    """(key, top-level object name, global shape) for every solid under Printed/ and Envelopes/ (same set as y_drawings.py)."""
    out = []
    def walk(grp):
        for o in grp.Group:
            if o.TypeId == "App::DocumentObjectGroup":
                walk(o); continue
            if o.isDerivedFrom("App::Link") or (o.isDerivedFrom("App::Part") and not o.isDerivedFrom("PartDesign::Body")):
                tgt = o.getLinkedObject(True); mem = set(c.Name for c in tgt.Group)
                for ch in tgt.Group:
                    if not hasattr(ch, "Shape") or ch.TypeId.startswith(("Sketcher", "App::Origin")): continue
                    if any(u.Name in mem and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common") for u in ch.InList): continue
                    s = Part.getShape(o, ch.Name + ".", needSubElement=True, transform=True)
                    if not s.isNull() and s.Solids: out.append((ch.Name if tgt is o else ch.Name + "@" + o.Name, o.Name, s))
            elif o.TypeId == "PartDesign::Body" or (hasattr(o, "Shape") and not o.isDerivedFrom("PartDesign::Feature")):
                if not o.Shape.isNull() and o.Shape.Solids: out.append((o.Name, o.Name, o.Shape.copy()))
    walk(doc.Printed); walk(doc.Envelopes)
    return out


def load_manifest():
    return json.load(open(ROOT + "/subassemblies.json"))
