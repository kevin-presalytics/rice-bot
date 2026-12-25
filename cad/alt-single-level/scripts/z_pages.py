# Single-level alt: TechDraw pages from the headless page contents (y_drawings.py) + PDF / SVG export. GUI, one page per call:
#   python3 tools/fc.py -c "PAGE = 'exploded'"; python3 tools/fc.py cad/alt-single-level/scripts/z_pages.py
# PAGE in: exploded, envelope, bom-1, bom-2, bom-3. Each page: A3 template (cad/drawings/templates, as the master) + one
# TechDraw Symbol view holding the page content (views, dimensions, balloons, tables), placed 1 : 1 over the sheet.
# PNG previews: pdftoppm -r 110 -png <pdf> <base>  (run from Bash afterwards)
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import os
import FreeCAD as App, FreeCADGui as Gui, TechDrawGui
mdoc = App.getDocument("rice_bot_single_level")
doc = App.newDocument("rice_bot_pkg_tmp")   # temporary: regenerating sheets must not modify the model file
ROOT = RB_WT + "/cad"
B = ROOT + "/out/alt-single-level/build/"
import datetime; DATE = datetime.date.today().isoformat()
COMMON = {"creator": "Rice-Bot CAD (FC 1.1.3)", "approval_person": "-", "legal_owner_1": "", "legal_owner_2": "", "legal_owner_3": "",
          "legal_owner_4": "", "language_code": "EN", "general_tolerances": "-", "date_of_issue": DATE, "revision_index": "A"}
nb = len([f for f in os.listdir(B) if f.startswith("bom-") and f.endswith(".svg")])
SPEC = {"exploded": ("SL_Exploded_Drawing", "A3_RiceBot_NoProjection.svg", "exploded-drawing",
                     dict(title="Rice-Bot SL - Exploded assy", document_type="Exploded assembly, isometric",
                          drawing_number="RB-SL-DRW-001", sheet_number="1 / 1", part_material="see BOM", scale="see note"))}
SPEC["envelope"] = ("SL_Envelope_Drawing", "A3_RiceBot_ThirdAngle.svg", "envelope-drawing",
                    dict(title="Rice-Bot SL - Envelope", document_type="Envelope drawing, third-angle", drawing_number="RB-SL-DRW-002",
                         sheet_number="1 / 1", part_material="-", scale="1 : 2.5 (iso 1 : 5)"))
for k in range(1, nb + 1):
    SPEC["bom-%d" % k] = ("SL_BOM_Sheet_%d" % k, "A3_RiceBot_NoProjection.svg", "bom-sheet-%d" % k,
                          dict(title="Rice-Bot SL - BOM", document_type="BOM (from the CAD model)",
                               drawing_number="RB-SL-DRW-003", sheet_number="%d / %d" % (k, nb), part_material="see Material column", scale="-"))
name, tpl, base, fields = SPEC[PAGE]
grp = doc.getObject("SL_Drawings")
if grp is None:
    grp = doc.addObject("App::DocumentObjectGroup", "SL_Drawings"); grp.Label = "Drawings"
pg = doc.getObject(name)
if pg is None:
    pg = doc.addObject("TechDraw::DrawPage", name)
    t = doc.addObject("TechDraw::DrawSVGTemplate", name + "_Template")
    t.Template = os.path.join(ROOT, "drawings/templates", tpl)
    pg.Template = t; grp.addObject(pg)
pg.Label = name
et = pg.Template.EditableTexts
for k, v in dict(COMMON, **fields).items():
    if k in et: et[k] = v
pg.Template.EditableTexts = et
sym = doc.getObject(name + "_Content")
if sym is None:
    sym = doc.addObject("TechDraw::DrawViewSymbol", name + "_Content"); pg.addView(sym)
sym.Symbol = open(B + PAGE + ".svg").read()
sym.Label2 = "Page content made headless by cad/alt-single-level/scripts/y_drawings.py (re-run it, then this script, after model changes)"
sym.ScaleType = "Custom"; sym.Scale = 1.0
sym.X, sym.Y = 210.0, 148.5
doc.recompute()
pg.ViewObject.doubleClicked()
for i in range(30): Gui.updateGui()
out = ROOT + "/out/alt-single-level/drawings/" + base; os.makedirs(os.path.dirname(out), exist_ok=True)
TechDrawGui.exportPageAsPdf(pg, out + ".pdf")
TechDrawGui.exportPageAsSvg(pg, out + ".svg")
App.closeDocument(doc.Name); Gui.setActiveDocument(mdoc.Name)
print("exported", out)
