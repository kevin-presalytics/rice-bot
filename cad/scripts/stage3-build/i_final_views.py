# Stage 3 D: colours for the new parts and the final screenshots (KeepOuts hidden). Front = looking from +X (viewRight),
# right = from -Y (viewFront). The exploded view uses temporary copies of every visible part, offset per group, which are
# deleted afterwards; the real placements are never changed.
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import FreeCAD as App, FreeCADGui as Gui, Part
V = App.Vector
doc = App.getDocument("rice_bot")
App.setActiveDocument("rice_bot"); Gui.ActiveDocument = Gui.getDocument("rice_bot")
def col(n, c, t=0):
    v = doc.getObject(n).ViewObject; v.ShapeColor = c; v.Transparency = t; v.Visibility = True
for n in ("SwitchMount_L", "SwitchMount_R"): col(n, (0.95, 0.55, 0.15))
for n in ("BumperSwitchLever_L", "BumperSwitchLever_R"): col(n, (0.75, 0.75, 0.8))
col("Shell_FrontRight", (0.80, 0.83, 0.87))
doc.Shell_FrontRight_Mirror.ViewObject.Visibility = False
def kids(o):
    out = []
    for c in getattr(o, "Group", []): out.append(c); out += kids(c)
    return out
for o in [doc.KeepOuts] + kids(doc.KeepOuts): o.ViewObject.Visibility = False
for n in ("FrontZone_Limit", "D_Prism", "TurningCircle"): doc.getObject(n).ViewObject.Visibility = False
v = Gui.ActiveDocument.ActiveView
D = RB_WT + "/cad/out/rice-bot/images/"; __import__("os").makedirs(D, exist_ok=True)
def shot(name, view):
    getattr(v, view)(); v.fitAll(); v.saveImage(D + name, 1600, 1200, "White")
shot("final-iso.png", "viewIsometric"); shot("final-front.png", "viewRight"); shot("final-top.png", "viewTop")
shot("final-right.png", "viewFront"); shot("final-bottom.png", "viewBottom")
SHELLS = ("Shell_FrontLeft", "Shell_FrontRight", "Shell_RearLeft", "Shell_RearRight")
for n in SHELLS: doc.getObject(n).ViewObject.Visibility = False
shot("final-iso-shell-hidden.png", "viewIsometric")
for n in SHELLS: doc.getObject(n).ViewObject.Visibility = True
# ---- exploded view (temporary copies) ----
def offset(name, grp):
    if name.startswith("Shell_Rear"): return V(-60, 0, 260)
    if name.startswith("Shell_Front"): return V(90, 0, 230)
    if grp in ("Printed_Upper",) and name.startswith(("Bumper", "SwitchMount", "BumperSplice")): return V(150, 0, 0)
    if name.startswith(("UpperDeck", "LidarMount", "CameraBracket")): return V(0, 0, 70) + (V(0, 0, 45) if name == "LidarMount" else V(0, 0, 0))
    if grp in ("Env_Compute", "Env_CAN_Nodes"): return V(0, 0, 90)
    if name in ("Lidar_C1",): return V(0, 0, 200)
    if grp == "Printed_Vacuum" and name in ("Bin", "BinLid", "FilterFrame"): return V(0, 0, 100) + (V(0, 0, 25) if name == "BinLid" else V(0, 0, 0))
    if name == "Nozzle": return V(0, 0, -60)
    if grp == "Env_Drive" or name.startswith(("SwingArm", "ArmBracket")): return V(0, 60 if "_L" in name or name == "DriveUnit_L" else -60, 0)
    return V(0, 0, 0)
tmp = []
def grp_of(o):
    for p in o.InList:
        if p.TypeId == "App::DocumentObjectGroup": return p.Name
    return ""
items = []
for o in doc.Objects:
    if o.TypeId in ("App::DocumentObjectGroup", "Spreadsheet::Sheet") or not hasattr(o, "Shape") or o.Name.startswith("EXPL_"): continue
    if o.TypeId in ("Sketcher::SketchObject", "PartDesign::Plane", "App::Origin", "App::Line", "App::Plane"): continue
    vo = o.ViewObject
    if vo is None or not vo.Visibility or not o.Shape.Solids: continue
    if o.TypeId == "App::Part": continue
    items.append(o)
hidden = []
for o in items:
    if o.TypeId == "App::Link":
        s = Part.getShape(o); name = o.Name; g = "Env_Drive"
    else:
        s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); name = o.Name; g = grp_of(o)
        if not g and o.InList and o.InList[0].TypeId == "App::Part": g = "Env_Drive"; name = o.InList[0].Name
    s.translate(offset(name if not name.startswith("DriveUnit") else name, g) if True else V())
    t = doc.addObject("Part::Feature", "EXPL_" + o.Name); t.Shape = s
    try:
        t.ViewObject.ShapeColor = o.ViewObject.ShapeColor if o.TypeId != "App::Link" else doc.DriveUnit_L.Group[0].ViewObject.ShapeColor
        t.ViewObject.Transparency = o.ViewObject.Transparency if hasattr(o.ViewObject, "Transparency") else 0
    except Exception: pass
    tmp.append(t.Name); o.ViewObject.Visibility = False; hidden.append(o)
for o in doc.Objects:
    if o.TypeId == "App::Part" and o.ViewObject.Visibility: o.ViewObject.Visibility = False; hidden.append(o)
shot("final-exploded.png", "viewIsometric")
for n in tmp: doc.removeObject(n)
for o in hidden: o.ViewObject.Visibility = True
v.viewIsometric(); v.fitAll()
print("exploded: %d temporary copies made and removed; leftovers:" % len(tmp), [o.Name for o in doc.Objects if o.Name.startswith("EXPL_")])
doc.save(); print("saved")
