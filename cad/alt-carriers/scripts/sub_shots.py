# Subsystem package images (GUI). Builds a TEMPORARY document from the model's shapes (the model is not touched) and saves
# packages/<name>/images/: iso-highlight.png (this subsystem coloured, the rest of the robot ghosted), iso-only.png (this subsystem alone, fitted),
# top.png, side-right.png (seen from -Y), front.png (seen from +X) (orthographic, subsystem alone, fitted).
#   python3 tools/fc.py -c "SUB = 'DRV'"; python3 tools/fc.py cad/alt-carriers/scripts/sub_shots.py
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import json, os, re
import FreeCAD as App, FreeCADGui as Gui, Part
from PySide import QtWidgets
ROOT = RB_WT + "/cad/alt-carriers"
exec(open(ROOT + "/scripts/sub_lib.py").read())
SUB = globals()["SUB"]
M = load_manifest(); src = getdoc()
IMG = ROOT + "/../out/alt-carriers/packages/%s/images/" % M["subsystems"][SUB]["folder"]; os.makedirs(IMG, exist_ok=True)
COLOR = {"CHS": (0.80, 0.80, 0.84), "DRV": (0.35, 0.35, 0.40), "VAC": (0.25, 0.65, 0.80), "PWR": (0.90, 0.60, 0.10), "ELE": (0.15, 0.55, 0.25), "SEN": (0.20, 0.35, 0.80)}
tmp = App.newDocument("rice_bot_sub_tmp")
def mk(key, shp, mine):
    o = tmp.addObject("Part::Feature", re.sub(r"\W", "_", key)); o.Shape = shp
    vo = o.ViewObject
    if mine:
        vo.ShapeColor = COLOR[SUB]; vo.LineColor = (0.05, 0.05, 0.05)
    else:
        vo.ShapeColor = (0.75, 0.75, 0.78); vo.LineColor = (0.8, 0.8, 0.8); vo.Transparency = 90
    return o
objs = []
for key, holder, shp in comps(src):
    mine = M["solids"][key]["subsystem"] == SUB
    objs.append((mk(key, shp, mine), mine))
tmp.recompute(); Gui.setActiveDocument(tmp.Name)
mdi = Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
for w in mdi.subWindowList():
    if w.windowTitle().startswith(tmp.Name): mdi.setActiveSubWindow(w); break
v = Gui.ActiveDocument.ActiveView
def save(name, fn):
    getattr(v, fn)(); v.fitAll(); Gui.updateGui(); v.saveImage(IMG + name + ".png", 1600, 1100, "White"); print("saved", name)
save("iso-highlight", "viewIsometric")
for o, mine in objs:
    if not mine: o.ViewObject.Visibility = False
Gui.updateGui()
for name, fn in (("iso-only", "viewIsometric"), ("top", "viewTop"), ("side-right", "viewFront"), ("front", "viewRight")):
    save(name, fn)
App.closeDocument(tmp.Name); Gui.setActiveDocument(src.Name)
