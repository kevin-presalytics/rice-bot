# Single-level alt: screenshots (GUI). Writes PNGs to SHOT_DIR (default: cad/alt-carriers/images/all).
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import os, FreeCAD as App, FreeCADGui as Gui
from PySide import QtWidgets
D = globals().get("SHOT_DIR", RB_WT + "/cad/out/alt-carriers/images/all"); os.makedirs(D, exist_ok=True)
mw = Gui.getMainWindow(); mdi = mw.findChild(QtWidgets.QMdiArea)
_name = getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers")
_label = App.getDocument(_name).Label          # the 3D window is titled "<label> : 1" (several copies of the model may be open)
Gui.setActiveDocument(_name)
for w in mdi.subWindowList():
    if w.windowTitle() == _label + " : 1[*]" or w.windowTitle() == _label + " : 1": mdi.setActiveSubWindow(w); break
else: raise SystemExit("no 3D window titled %r: open the model in the GUI" % (_label + " : 1"))
V = RB_WT + "/cad/alt-carriers/scripts/v_vis.py"
TOP = ("TopPlate_FL", "TopPlate_FR", "TopPlate_RL", "TopPlate_RR", "BinHatch")
def vis(hide=()):
    g = {"HIDE": hide}; exec(open(V).read(), g)
def shot(name, view, hide=(), rot=None):
    vis(hide); v = Gui.ActiveDocument.ActiveView
    getattr(v, "view" + view)()
    if rot: v.setCameraOrientation(rot)
    v.fitAll(); Gui.updateGui()
    v.saveImage(os.path.join(D, name + ".png"), 1600, 1100, "White")
shot("iso", "Isometric")
shot("top-plate-hidden", "Top", TOP)
shot("side-right", "Right")
shot("front", "Front")
# top-plate underside with the hanging boards: everything else hidden, seen from below
import FreeCAD
keep = set(TOP) | {"RaspberryPi4B", "DRV8874_L", "DRV8874_R", "D36V50F5_A", "D36V50F5_B", "D36V28F5", "IMU_ICM42688", "INA226",
                   "SensorNode_ESP32C6", "SensorNode_SN65HVD230", "VacuumNode_ESP32C6mini", "VacuumNode_SN65HVD230", "QiReceiverBoard", "WS7040_Driver",
                   "LidarCup", "Lidar_C1"}
doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
_sl = {}; exec(open(RB_WT + "/cad/alt-carriers/scripts/sub_lib.py").read(), _sl)     # part_shapes(): the top-level object of every part, found by property (ADR 0015)
hide = [t.Name for _o, t, _s in _sl["part_shapes"](doc) if t.Name not in keep] + ["DriveUnit_L", "DriveUnit_R", "Camera_IMX219", "Bumper_R"]
shot("top-plate-underside", "Bottom", hide)
shot("iso-top-plate-hidden", "Isometric", TOP)
vis()
print("shots in", D, os.listdir(D))
