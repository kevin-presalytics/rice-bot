# Stage 2b: temporary Y = 0 cross-section (keeps Y >= 0) for the air-path screenshot, then removes the temporaries.
# Also re-shoots iso/top with every KeepOut child hidden. Visibility is restored at the end.
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import FreeCAD as App, FreeCADGui as Gui, Part
doc = App.getDocument("rice_bot"); V = App.Vector
v = Gui.ActiveDocument.ActiveView
D = RB_WT + "/cad/out/rice-bot/images/"; __import__("os").makedirs(D, exist_ok=True)
def walk(g):
    for o in g.Group:
        if o.TypeId in ("App::DocumentObjectGroup", "App::Part"):
            yield o; yield from walk(o)
        else:
            yield o
ko = list(walk(doc.KeepOuts)); kovis = {o.Name: o.ViewObject.Visibility for o in ko}
for o in ko: o.ViewObject.Visibility = False
v.viewIsometric(); v.fitAll(); v.saveImage(D + "stage2b-iso.png", 1600, 1200, "White")
v.viewTop(); v.fitAll(); v.saveImage(D + "stage2b-top.png", 1600, 1200, "White")
# section
shown = [o for o in doc.Objects if o.ViewObject and o.ViewObject.Visibility and o.TypeId != "Spreadsheet::Sheet"]
for o in shown: o.ViewObject.Visibility = False
half = Part.makeBox(600, 300, 400, V(-300, 0, -50))
tmp = []
for grp in ("Envelopes", "Printed"):
    for o in walk(doc.getObject(grp)):
        if o not in shown or not hasattr(o, "Shape") or o.TypeId in ("App::Part", "App::DocumentObjectGroup") or not o.Shape.Solids:
            continue
        s = Part.getShape(o) if o.TypeId == "App::Link" else o.Shape.copy()
        if o.TypeId != "App::Link": s.Placement = o.getGlobalPlacement()
        c = s.common(half)
        if c.Volume < 1e-3: continue
        t = doc.addObject("Part::Feature", "TmpSec_" + o.Name); t.Shape = c
        try: t.ViewObject.ShapeColor = o.ViewObject.ShapeColor
        except Exception: pass
        tmp.append(t)
v.viewFront(); v.fitAll(); v.saveImage(D + "stage2b-section-xz.png", 1600, 1000, "White")
for t in tmp: doc.removeObject(t.Name)
for o in shown: o.ViewObject.Visibility = True
for o in ko: o.ViewObject.Visibility = kovis[o.Name]
print("section parts", len(tmp))
