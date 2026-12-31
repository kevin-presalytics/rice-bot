# Carriers variant: screenshots (GUI session). PNG 1600 px wide, white background. Writes to cad/alt-carriers/images/.
#   python3 tools/fc.py -c "SHOTS=['iso']; exec(open('<this file>').read())"   (SHOTS = names to render; default all)
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import os, FreeCAD as App, FreeCADGui as Gui
from PySide import QtWidgets
D_IMG = RB_WT + "/cad/out/alt-carriers/images/"; os.makedirs(D_IMG, exist_ok=True)
_DN = getattr(_rb_b, "RB_DOC", "rice_bot_carriers")
doc = App.getDocument(_DN); Gui.setActiveDocument(_DN)
mw = Gui.getMainWindow(); mdi = mw.findChild(QtWidgets.QMdiArea)
for w in mdi.subWindowList():
    if w.windowTitle().startswith(_DN) and "Drawing" not in w.windowTitle() and "SL_" not in w.windowTitle(): mdi.setActiveSubWindow(w); break
VIS = RB_WT + "/cad/alt-carriers/scripts/v_vis.py"
_sl = {}; exec(open(RB_WT + "/cad/alt-carriers/scripts/sub_lib.py").read(), _sl)     # parts() / part_shapes()
TOPN = ["TopPlate_%s" % t for t in ("RR", "RC", "RL", "FR", "FC", "FL")] + ["BinHatch"]
def leaves():
    """The top-level object of every part (the part itself, or its holder / link: DriveUnit_L, DriveUnit_R, Camera_IMX219), found by property."""
    out = []
    for _o, top, _s in _sl["part_shapes"](doc):
        if top.ViewObject is not None and top not in out: out.append(top)
    return out
def vis(hide=(), only=None):
    exec(open(VIS).read(), {"HIDE": set()})
    for o in leaves():
        if only is not None: o.ViewObject.Visibility = bool(only(o.Name))
        elif o.Name in hide: o.ViewObject.Visibility = False
def shot(name, view="Isometric", hide=(), only=None, focus=None, w=1600, h=1100):
    vis(hide, only); v = Gui.ActiveDocument.ActiveView
    getattr(v, "view" + view)()
    v.fitAll()
    if focus:
        Gui.Selection.clearSelection()
        for n in focus: Gui.Selection.addSelection(doc.getObject(n))
        Gui.SendMsgToActiveView("ViewSelection"); Gui.Selection.clearSelection()
    Gui.updateGui(); v.saveImage(os.path.join(D_IMG, name + ".png"), w, h, "White"); print("saved", name)
_pn = [o.Name for o in _sl["parts"](doc)]
STACK = [n for n in _pn if n.startswith(("CarrierLower", "CarrierUpper", "Riser"))]
VACC = [n for n in _pn if n.startswith("CarrierVac")]
HUB = [n for n in _pn if n.startswith("CanHub")]
HANGERS = {"RaspberryPi4B", "DRV8874_L", "DRV8874_R", "D36V50F5_A", "D36V50F5_B", "D36V28F5", "IMU_ICM42688", "INA226", "FET_Fan", "INA180_Fan", "QiReceiverBoard", "WS7040_Driver",
           "Charger25Click", "CANable2", "LidarCup", "Lidar_C1", "BinHatch"} | set(VACC)
def under(n): return n in HANGERS or n.startswith("TopPlate_") or n.startswith("Bumper")
SH_ = globals().get("SHOTS") or ["iso", "top-plate-hidden", "top-plate-underside", "stack-closeup", "stack-closeup-top", "vac-carrier-closeup", "hub-closeup", "side-right", "front"]
if "iso" in SH_: shot("iso")
if "top-plate-hidden" in SH_: shot("top-plate-hidden", "Isometric", hide=TOPN)
if "top-plate-hidden-top" in SH_: shot("top-plate-hidden-top", "Top", hide=TOPN)
if "top-plate-underside" in SH_: shot("top-plate-underside", "Bottom", only=lambda n: n in HANGERS or n.startswith("TopPlate_"))
if "stack-closeup" in SH_: shot("stack-closeup", "Isometric", hide=TOPN, focus=STACK)
if "stack-closeup-top" in SH_: shot("stack-closeup-top", "Top", hide=TOPN, focus=STACK)
if "vac-carrier-closeup" in SH_: shot("vac-carrier-closeup", "Bottom", only=lambda n: n in set(VACC) or n.startswith("TopPlate_") or n in HUB, focus=VACC)
if "hub-closeup" in SH_: shot("hub-closeup", "Isometric", hide=TOPN, focus=HUB + ["BasePlate_FC"])
if "side-right" in SH_: shot("side-right", "Right")
if "front" in SH_: shot("front", "Front")
vis()
