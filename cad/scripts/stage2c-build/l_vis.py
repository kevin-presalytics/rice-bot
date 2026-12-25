# Stage 2c: colours for the new parts and the screenshots (KeepOuts hidden). Front = looking from +X, right = from -Y.
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import FreeCAD as App, FreeCADGui as Gui
doc = App.getDocument("rice_bot")
App.setActiveDocument("rice_bot"); Gui.ActiveDocument = Gui.getDocument("rice_bot")
def col(n, c, t=0):
    v = doc.getObject(n).ViewObject; v.ShapeColor = c; v.Transparency = t; v.Visibility = True
for n in ("UpperDeck_Left", "UpperDeck_Right"): col(n, (0.93, 0.78, 0.35))
col("UpperDeck_Right", (0.85, 0.68, 0.28))
for n in ("LidarMount", "CameraBracket", "BumperGuide_L", "BumperGuide_R"): col(n, (0.95, 0.55, 0.15))
for n in ("Bumper_L", "Bumper_R", "BumperSplice"): col(n, (0.22, 0.22, 0.27))
for n in ("Shell_FrontLeft", "Shell_FrontRight", "Shell_RearLeft", "Shell_RearRight"): col(n, (0.86, 0.88, 0.91))
col("Shell_FrontRight", (0.80, 0.83, 0.87)); col("Shell_RearRight", (0.80, 0.83, 0.87))
for n in ("BumperSpring_L", "BumperSpring_R"): col(n, (0.7, 0.7, 0.75))
for n in ("Bumper_L", "Shell_FrontLeft", "BumperGuide_L"):   # mirror sources stay visible (they are real parts)
    doc.getObject(n).ViewObject.Visibility = True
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
shot("stage2c-iso.png", "viewIsometric"); shot("stage2c-front.png", "viewRight"); shot("stage2c-top.png", "viewTop"); shot("stage2c-right.png", "viewFront")
SHELLS = ("Shell_FrontLeft", "Shell_FrontRight", "Shell_RearLeft", "Shell_RearRight")
for n in SHELLS: doc.getObject(n).ViewObject.Visibility = False
shot("stage2c-iso-shell-hidden.png", "viewIsometric")
for n in SHELLS: doc.getObject(n).ViewObject.Visibility = True
v.viewIsometric(); v.fitAll()
doc.save(); print("ok")
