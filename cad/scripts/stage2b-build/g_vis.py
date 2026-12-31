# Stage 2b: colours for the new parts, then iso and top screenshots with KeepOuts hidden.
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import FreeCAD as App, FreeCADGui as Gui
doc = App.getDocument("rice_bot")
App.setActiveDocument("rice_bot"); Gui.ActiveDocument = Gui.getDocument("rice_bot")
def col(n, c, t=0):
    v = doc.getObject(n).ViewObject; v.ShapeColor = c; v.Transparency = t
for n in ["Nozzle", "Duct"]: col(n, (0.15, 0.75, 0.70))
for n in ["Bin", "BinLid"]: col(n, (0.55, 0.85, 1.0))
col("BinLid", (0.55, 0.85, 1.0), 60)
col("FilterFrame", (0.2, 0.4, 0.9)); col("FilterSheet", (0.95, 0.95, 0.95))
col("FanShroud", (0.35, 0.55, 0.35)); col("ExhaustGrille", (0.4, 0.4, 0.4))
for n in ["PowerShelf", "VacNodeMount"]: col(n, (0.95, 0.6, 0.2))
for n in ["Gasket_DuctBin", "Gasket_FanInlet"]: col(n, (0.1, 0.1, 0.1))
col("InletFlap", (0.9, 0.2, 0.2))
doc.KeepOuts.ViewObject.Visibility = False
for o in doc.KeepOuts.OutList: pass
for n in ["FrontZone_Limit", "D_Prism"]:
    if doc.getObject(n): doc.getObject(n).ViewObject.Visibility = False
v = Gui.ActiveDocument.ActiveView
D = RB_WT + "/cad/out/rice-bot/images/"; __import__("os").makedirs(D, exist_ok=True)
v.viewIsometric(); v.fitAll(); v.saveImage(D + "stage2b-iso.png", 1600, 1200, "White")
v.viewTop(); v.fitAll(); v.saveImage(D + "stage2b-top.png", 1600, 1200, "White")
print("ok")
