# Carriers variant: exploded PNG views, made in a TEMPORARY document (rice_bot_exploded_tmp) from translated copies of the model's shapes; the model itself is never moved.
#   VIEW = 'main' | 'stack'   (GUI session) -> images/exploded-main.png, exploded-main-side.png / exploded-stack.png, exploded-stack-side.png
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import os, re, FreeCAD as App, FreeCADGui as Gui, Part
from PySide import QtWidgets
V = App.Vector
src = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
IMG = RB_WT + "/cad/out/alt-carriers/images/"; os.makedirs(IMG, exist_ok=True)
# Subsystem package: set SUB = 'CHS' ... before running; only that subsystem's parts are drawn, PNGs go to packages/<name>/images/exploded*.png
SUB = globals().get("SUB", None)
if SUB:
    import json
    _M = json.load(open(RB_WT + "/cad/alt-carriers/subassemblies.json"))
    IMG = RB_WT + "/cad/out/alt-carriers/packages/%s/images/" % _M["subsystems"][SUB]["folder"]
    os.makedirs(IMG, exist_ok=True)
exec(open(RB_WT + "/cad/alt-carriers/scripts/ca_lib.py").read().split("def walk_solids")[0].split("import math")[0]) if False else None
def leaves():
    """(name, holder, shape, colour) of every component under Envelopes / Printed (links and parts with their global placement)."""
    out = []
    def colour(o):
        try: return tuple(o.ViewObject.ShapeColor)[:3]
        except Exception: return (0.6, 0.6, 0.65)
    def walk(g):
        for o in g.Group:
            if o.TypeId == "App::DocumentObjectGroup": walk(o)
            elif o.isDerivedFrom("App::Link") or (o.isDerivedFrom("App::Part") and not o.isDerivedFrom("PartDesign::Body")):
                tgt = o.getLinkedObject(True); mem = set(c.Name for c in tgt.Group)
                for ch in tgt.Group:
                    if not hasattr(ch, "Shape") or ch.TypeId.startswith(("Sketcher", "App::Origin")): continue
                    if any(u.Name in mem and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common") for u in ch.InList): continue
                    s = Part.getShape(o, ch.Name + ".", needSubElement=True, transform=True)
                    if not s.isNull() and s.Solids: out.append((ch.Name, o.Name, s, colour(ch)))
            elif (o.TypeId in ("PartDesign::Body", "Part::Mirroring") or (hasattr(o, "Shape") and not o.isDerivedFrom("PartDesign::Feature"))) and o.ViewObject is not None:
                if not o.Shape.isNull() and o.Shape.Solids: out.append((o.Name, o.Name, o.Shape.copy(), colour(o)))
    for n in ("Envelopes", "Printed"): walk(src.getObject(n))
    return out
HANG = {"RaspberryPi4B", "DRV8874_L", "DRV8874_R", "D36V50F5_A", "D36V50F5_B", "D36V28F5", "IMU_ICM42688", "INA226", "FET_Fan", "INA180_Fan", "QiReceiverBoard", "WS7040_Driver", "Charger25Click", "CANable2"}
def main_dz(n, holder):
    if holder in ("DriveUnit_L", "DriveUnit_R") or n.startswith(("SwingArm", "Spring_", "WheelDropSwitch")): return (0, 0, -90)
    if n == "Caster" or n.startswith(("SeamStrap",)): return (0, 0, -90)
    if n == "NozzleDuct": return (0, 0, -60)
    if n.startswith("Bumper"): return (170, 0, 0)
    if n.startswith("BasePlate"): return (0, 0, 0)
    if n == "Lidar_C1": return (0, 0, 380)
    if n in ("LidarCup", "CameraBoard", "CameraLens") or holder == "Camera_IMX219": return (0, 0, 300)
    if n == "BinHatch": return (0, 0, 300)
    if n.startswith("TopPlate") or n in HANG or n.startswith("CarrierVac") or n.startswith("EStop"): return (0, 0, 230) if not n.startswith("EStop") else (0, 0, 40)
    if n in ("RiserDuct", "FanBox", "Bin", "FilterSheet") or n.startswith(("Seal", "WS7040_B", "WS7040_O")): return (0, 0, 130)
    return (0, 0, 60)
def stack_kind(n):
    m = re.match(r"Carrier(Lower|Upper)_(.*)", n)
    if not m: return None
    lvl, rest = m.group(1), m.group(2)
    if rest == "Board": return lvl, 0
    if "_Header" in rest: return lvl, 2
    if re.match(r"(XT\d+|XH\d+|GH\d+|SCREW\d+|Discretes)\d*$", rest): return lvl, 1
    return lvl, 3
def stack_dz(n, holder):
    if n.startswith("Riser_"): return (0, 0, 70)
    k = stack_kind(n)
    if k:
        lvl, kind = k; base = 25 if lvl == "Lower" else 140
        return (0, 0, base + (0, 22, 40, 66)[kind])
    if n == "CanHub" or n.startswith("CanHub"): return (0, 0, 25)
    return (0, 0, 0)
def build(view):
    tmp = App.getDocument("rice_bot_exploded_tmp") if "rice_bot_exploded_tmp" in App.listDocuments() else App.newDocument("rice_bot_exploded_tmp")
    for o in list(tmp.Objects): tmp.removeObject(o.Name)
    for n, holder, s, col in leaves():
        if SUB and _M["solids"].get(n + "@" + holder, _M["solids"].get(n))["subsystem"] != SUB: continue
        if view == "main": dz = main_dz(n, holder)
        else:
            if not (n.startswith(("CarrierLower", "CarrierUpper", "Riser_", "CanHub")) or n == "BasePlate_RC"): continue
            dz = stack_dz(n, holder)
        s = s.copy(); s.translate(V(*dz))
        o = tmp.addObject("Part::Feature", re.sub(r"\W", "_", n + ("_" + holder if holder != n else "")))
        o.Shape = s
        o.ViewObject.ShapeColor = col
        o.ViewObject.LineColor = (0.05, 0.05, 0.05)
    tmp.recompute()
    Gui.setActiveDocument("rice_bot_exploded_tmp")
    return tmp
def shots(view, names):
    mdi = Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
    for w in mdi.subWindowList():
        if w.windowTitle().startswith("rice_bot_exploded_tmp"): mdi.setActiveSubWindow(w); break
    v = Gui.ActiveDocument.ActiveView
    for suffix, fn in names:
        getattr(v, fn)(); v.fitAll(); Gui.updateGui()
        v.saveImage(IMG + ("exploded%s.png" % suffix if SUB else "exploded-%s%s.png" % (view, suffix)), 1600, 1100 if suffix != "-side" else 900, "White"); print("saved exploded-%s%s" % (view, suffix))
VIEW = globals().get("VIEW", "main")
build(VIEW)
shots(VIEW, [("", "viewIsometric"), ("-side", "viewFront")] if VIEW == "main" else [("", "viewIsometric"), ("-side", "viewFront"), ("-top", "viewTop")])
if globals().get("CLOSE", True): App.closeDocument("rice_bot_exploded_tmp"); Gui.setActiveDocument(src.Name)
