# Single-level alt: visibility + colours (GUI only, re-runnable). Bought parts coloured by subsystem, printed parts by role,
# keep-outs hidden (set SHOW_KO = True before running to show them transparent).
# The parts are found and coloured through their properties (PartSource, Subsystem), not through group names (ADR 0015: the six
# Subassemblies/Sub_* containers hold them). The colours and transparency are the ones the old Env_* / Printed_* groups gave.
import fnmatch
import FreeCAD as App, FreeCADGui as Gui
doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
SHOW_KO = globals().get("SHOW_KO", False)
COL = {"drive": (0.25, 0.25, 0.28), "compute": (0.10, 0.45, 0.20), "sensors": (0.15, 0.35, 0.75),
       "can_nodes": (0.55, 0.20, 0.65), "power": (0.85, 0.55, 0.10), "vacuum": (0.20, 0.60, 0.65),
       "printed_chassis": (0.78, 0.78, 0.80), "printed_vacuum": (0.55, 0.80, 0.95), "printed_upper": (0.95, 0.95, 0.90),
       "printed_shell": (0.90, 0.90, 0.92), "printed_mounts": (0.98, 0.85, 0.60),
       "printed_power": (0.95, 0.75, 0.35)}
HIDE = set(globals().get("HIDE", ()))  # names to hide (e.g. the top-plate pieces for the "top, plate hidden" view)
KEEP_COLOR = {"Lidar_C1", "RaspberryPi4B", "JetsonNano", "Caster", "DRV8874_L", "DRV8874_R", "D36V50F5_A", "D36V50F5_B", "D36V28F5"}
NO_RECOLOUR = ("Carrier*", "Riser_*", "CanHub*", "Seal_*")     # carrier boards and seals keep the colours their builders gave them
UPPER = ("TopPlate_*", "Bumper*", "SwitchMount_*", "LidarCup", "BinHatch")   # printed parts of the upper layer (a lighter shade)
_sl = {}; exec(open((getattr(__import__("builtins"), "RB_WT", None) or __import__("os").environ["RB_WT"]) + "/cad/alt-carriers/scripts/sub_lib.py").read(), _sl)   # parts() helper
parts_, source_of, _is_sub = _sl["parts"], _sl["source_of"], _sl["_is_sub"]
def colour_key(o):
    """Colour class of a part from its properties; None = leave the colour alone."""
    if any(fnmatch.fnmatchcase(o.Name, p) for p in NO_RECOLOUR): return None
    sub = o.Subsystem
    if o.PartSource == "printed":
        if any(fnmatch.fnmatchcase(o.Name, p) for p in UPPER): return "printed_upper"
        return {"CHS": "printed_chassis", "DRV": "printed_chassis", "SEN": "printed_chassis", "VAC": "printed_vacuum", "PWR": "printed_power"}.get(sub)
    # bought / hardware / assumed stand-ins: one colour per subsystem; the bumper springs (hardware of the Chassis) kept the sensor blue
    return {"DRV": "drive", "ELE": "compute", "SEN": "sensors", "CHS": "sensors", "PWR": "power", "VAC": "vacuum"}.get(sub)
def is_part_top(o):
    """A part itself, or the holder (DriveUnit_L, Camera_IMX219) / link (DriveUnit_R) of parts."""
    lo = o.LinkedObject if o.TypeId == "App::Link" else o
    return source_of(lo) is not None or (lo.TypeId == "App::Part" and any(source_of(c) for c in lo.Group))
def walk_ko(g):
    for o in g.Group:
        if o.TypeId == "App::DocumentObjectGroup":
            o.ViewObject.Visibility = SHOW_KO
            walk_ko(o); continue
        vo = o.ViewObject
        if vo is None: continue
        vo.Visibility = SHOW_KO
        if hasattr(vo, "Transparency"): vo.Transparency = 80
def show_part(o):
    vo = o.ViewObject
    if vo is None: return
    vo.Visibility = o.Name not in HIDE
    if o.TypeId == "App::Part":
        for ch in o.Group:
            if ch.ViewObject is None: continue
            used = any(u in o.Group and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common", "Part::MultiFuse") for u in ch.InList)
            ch.ViewObject.Visibility = (not used) and not ch.TypeId.startswith(("Sketcher", "App::Origin"))
    if o.TypeId == "Part::Mirroring" and o.Source: o.Source.ViewObject.Visibility = True
    key = colour_key(o) if source_of(o) is not None else None
    if key and o.Name not in KEEP_COLOR and hasattr(vo, "ShapeColor"): vo.ShapeColor = COL[key]
doc.getObject("Subassemblies").ViewObject.Visibility = True
for sub in [o for o in doc.Objects if _is_sub(o)]:          # the six containers; the parts in them are shown
    sub.ViewObject.Visibility = True
    for o in sub.Group:
        if is_part_top(o): show_part(o)                       # helper objects of a part (seal operands) keep their visibility
g = doc.getObject("KeepOuts"); g.ViewObject.Visibility = SHOW_KO
walk_ko(g)
for n in ("Reference", "Construction"):
    g = doc.getObject(n)
    if g:
        for o in g.Group: o.ViewObject.Visibility = o.Name in ("D_Outline",)
for o in doc.Objects:
    if o.TypeId.startswith("Sketcher::") or o.TypeId.startswith("PartDesign::Plane"):
        if o.Name != "D_Outline": o.ViewObject.Visibility = False
Gui.getDocument(doc.Name).ActiveView.fitAll()
print("vis done")
