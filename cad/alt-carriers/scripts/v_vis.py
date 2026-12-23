# Single-level alt: visibility + colours (GUI only, re-runnable). Envelopes coloured by kind, printed parts by group,
# keep-outs hidden (set SHOW_KO = True before running to show them transparent).
import FreeCAD as App, FreeCADGui as Gui
doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
SHOW_KO = globals().get("SHOW_KO", False)
COL = {"Env_Drive": (0.25, 0.25, 0.28), "Env_Compute": (0.10, 0.45, 0.20), "Env_Sensors": (0.15, 0.35, 0.75),
       "Env_CAN_Nodes": (0.55, 0.20, 0.65), "Env_Power": (0.85, 0.55, 0.10), "Env_Vacuum": (0.20, 0.60, 0.65),
       "Printed_Chassis": (0.78, 0.78, 0.80), "Printed_Vacuum": (0.55, 0.80, 0.95), "Printed_Upper": (0.95, 0.95, 0.90),
       "Printed_Shell": (0.90, 0.90, 0.92), "Printed_Mounts": (0.98, 0.85, 0.60),
       "Printed_Power": (0.95, 0.75, 0.35)}
HIDE = set(globals().get("HIDE", ()))  # names to hide (e.g. the top-plate pieces for the "top, plate hidden" view)
KEEP_COLOR = {"Lidar_C1", "RaspberryPi4B", "JetsonNano", "Caster", "DRV8874_L", "DRV8874_R", "D36V50F5_A", "D36V50F5_B", "D36V28F5"}
def walk(g, top):
    for o in g.Group:
        if o.TypeId == "App::DocumentObjectGroup":
            o.ViewObject.Visibility = True if top != "KeepOuts" else SHOW_KO
            walk(o, top if top != "Printed" and top != "Envelopes" else o.Name)
            continue
        vo = o.ViewObject
        if vo is None: continue
        if top == "KeepOuts":
            vo.Visibility = SHOW_KO
            if hasattr(vo, "Transparency"): vo.Transparency = 80
            continue
        vo.Visibility = o.Name not in HIDE
        if o.TypeId == "App::Part":
            for ch in o.Group:
                if ch.ViewObject is None: continue
                used = any(u in o.Group and u.TypeId in ("Part::Cut", "Part::Fuse", "Part::Common", "Part::MultiFuse") for u in ch.InList)
                ch.ViewObject.Visibility = (not used) and not ch.TypeId.startswith(("Sketcher", "App::Origin"))
        if hasattr(o, "Source") and o.TypeId == "Part::Mirroring" and o.Source: o.Source.ViewObject.Visibility = True
        if top in COL and o.Name not in KEEP_COLOR and hasattr(vo, "ShapeColor") and o.TypeId not in ("App::Part", "App::Link"):
            vo.ShapeColor = COL[top]
for n in ("Envelopes", "Printed", "KeepOuts"):
    g = doc.getObject(n); g.ViewObject.Visibility = True if n != "KeepOuts" else SHOW_KO
    walk(g, n)
for n in ("Reference", "Construction"):
    g = doc.getObject(n)
    if g:
        for o in g.Group: o.ViewObject.Visibility = o.Name in ("D_Outline",)
for o in doc.Objects:
    if o.TypeId.startswith("Sketcher::") or o.TypeId.startswith("PartDesign::Plane"):
        if o.Name != "D_Outline": o.ViewObject.Visibility = False
Gui.getDocument(doc.Name).ActiveView.fitAll()
print("vis done")
