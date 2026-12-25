# Single-level alt: TechDraw pages from the headless page contents (y_drawings.py) + PDF / SVG export. GUI, one page per call:
#   python3 tools/fc.py -c "PAGE = 'exploded'"; python3 tools/fc.py cad/alt-carriers/scripts/z_pages.py
# PAGE in: exploded, envelope, bom-1, bom-2, bom-3 ... Each page: A3 template (cad/drawings/templates, as the master) + one
# TechDraw Symbol view holding the page content (views, dimensions, balloons, tables), placed 1 : 1 over the sheet.
# PNG previews: pdftoppm -r 110 -png <pdf> <base>  (run from Bash afterwards)
#
# Subsystem packages: set SUB = 'CHS' | 'DRV' | 'VAC' | 'PWR' | 'ELE' | 'SEN' as well (and run y_drawings.py with Y_SUB=<code> first).
# The page is then built in a TEMPORARY document (rice_bot_pkg_tmp, never saved, closed at the end), so the model is not touched,
# and exported to cad/out/alt-carriers/packages/<folder>/drawings/. Title block: subsystem name, drawing number RB-<code>-001 (views) / 002 (exploded) / 003 (BOM).
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import json, os
import FreeCAD as App, FreeCADGui as Gui, TechDrawGui
import datetime; TODAY = datetime.date.today().isoformat()   # date of issue in the title block
DATE = TODAY
SUB = globals().get("SUB", None)
mdoc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
ROOT = RB_WT + "/cad"
if SUB:
    MAN = json.load(open(ROOT + "/alt-carriers/subassemblies.json"))
    SN = MAN["subsystems"][SUB]["name"]; FD = ROOT + "/out/alt-carriers/packages/" + MAN["subsystems"][SUB]["folder"]
    B = FD + "/build/"; OUTD = FD + "/drawings/"; os.makedirs(OUTD, exist_ok=True)
else:
    B = ROOT + "/out/alt-carriers/build/"; OUTD = ROOT + "/out/alt-carriers/drawings/"; os.makedirs(OUTD, exist_ok=True)
COMMON = {"creator": "Rice-Bot CAD (FC 1.1.3)", "approval_person": "-", "legal_owner_1": "", "legal_owner_2": "", "legal_owner_3": "",
          "legal_owner_4": "", "language_code": "EN", "general_tolerances": "-", "date_of_issue": DATE, "revision_index": "A"}
nb = len([f for f in os.listdir(B) if f.startswith("bom-") and f.endswith(".svg")])
if SUB:
    pre = "RB-%s" % SUB
    try:
        _ev = json.load(open(B + "envelope-values.json")); SCALE_TXT = "1 : %g (iso 1 : %g)" % (round(1 / _ev["scale"], 2), round(1 / _ev["iso_scale"], 2))
    except Exception:
        SCALE_TXT = "see note"
    SPEC = {"exploded": ("%s_Exploded" % SUB, "A3_RiceBot_NoProjection.svg", "exploded-drawing",
                         dict(title="Rice-Bot %s - Exploded" % SN, document_type="Exploded assembly",
                              drawing_number=pre + "-002", sheet_number="1 / 1", part_material="see BOM", scale="see note")),
            "envelope": ("%s_Views" % SUB, "A3_RiceBot_ThirdAngle.svg", "views-drawing",
                         dict(title="Rice-Bot %s - Views" % SN, document_type="Views, third-angle",
                              drawing_number=pre + "-001", sheet_number="1 / 1", part_material="-", scale=SCALE_TXT))}
    for k in range(1, nb + 1):
        SPEC["bom-%d" % k] = ("%s_BOM_%d" % (SUB, k), "A3_RiceBot_NoProjection.svg", "bom-sheet-%d" % k,
                              dict(title="Rice-Bot %s - BOM" % SN, document_type="BOM (from the model)",
                                   drawing_number=pre + "-003", sheet_number="%d / %d" % (k, nb), part_material="see Material column", scale="-"))
    doc = App.newDocument("rice_bot_pkg_tmp")
else:
    doc = App.newDocument("rice_bot_pkg_tmp")   # temporary too: regenerating sheets must not modify the model file
    SPEC = {"exploded": ("CA_Exploded_Drawing", "A3_RiceBot_NoProjection.svg", "exploded-drawing",
                         dict(title="Rice-Bot R258 - Exploded assy", document_type="Exploded assembly, isometric",
                              drawing_number="RB-CA-DRW-001", sheet_number="1 / 1", part_material="see BOM", scale="see note"))}
    SPEC["envelope"] = ("CA_Envelope_Drawing", "A3_RiceBot_ThirdAngle.svg", "envelope-drawing",
                        dict(title="Rice-Bot R258 - Envelope", document_type="Envelope drawing, third-angle", drawing_number="RB-CA-DRW-002",
                             sheet_number="1 / 1", part_material="-", scale="1 : 2.5 (iso 1 : 5)"))
    for k in range(1, nb + 1):
        SPEC["bom-%d" % k] = ("CA_BOM_Sheet_%d" % k, "A3_RiceBot_NoProjection.svg", "bom-sheet-%d" % k,
                              dict(title="Rice-Bot R258 - BOM", document_type="BOM (from the CAD model)",
                                   drawing_number="RB-CA-DRW-003", sheet_number="%d / %d" % (k, nb), part_material="see Material column", scale="-"))
name, tpl, base, fields = SPEC[PAGE]
grp = doc.getObject("CA_Drawings")
if grp is None:
    grp = doc.addObject("App::DocumentObjectGroup", "CA_Drawings"); grp.Label = "Drawings"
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
sym.Label2 = "Page content made headless by cad/alt-carriers/scripts/y_drawings.py (re-run it, then this script, after model changes)"
sym.ScaleType = "Custom"; sym.Scale = 1.0
sym.X, sym.Y = 210.0, 148.5
doc.recompute()
pg.ViewObject.doubleClicked()
for i in range(30): Gui.updateGui()
out = OUTD + base
TechDrawGui.exportPageAsPdf(pg, out + ".pdf")
TechDrawGui.exportPageAsSvg(pg, out + ".svg")
App.closeDocument(doc.Name); Gui.setActiveDocument(mdoc.Name)
print("exported", out, "date", DATE)
