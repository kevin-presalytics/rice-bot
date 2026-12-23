# Re-issue the six full-model sheets (CA_Drawings in the model) with the date of issue TODAY, without regenerating their content:
#   python3 tools/fc.py cad/alt-carriers/scripts/z_redate.py     (GUI; saves the document, PDF + SVG next to it; PNG: pdftoppm)
import os
import FreeCAD as App, FreeCADGui as Gui, TechDrawGui
TODAY = "2026-12-20"
doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
D = "/home/kevin/projects/rice-bot.worktrees/subassemblies/cad/alt-carriers/drawings/"
assert os.path.dirname(os.path.abspath(doc.FileName)) == os.path.dirname(os.path.dirname(D.rstrip("/"))) + "/alt-carriers", doc.FileName
BASE = {"CA_Exploded_Drawing": "exploded-drawing", "CA_Envelope_Drawing": "envelope-drawing"}
for k in range(1, 5): BASE["CA_BOM_Sheet_%d" % k] = "bom-sheet-%d" % k
for name, base in BASE.items():
    pg = doc.getObject(name)
    et = pg.Template.EditableTexts; et["date_of_issue"] = TODAY; pg.Template.EditableTexts = et
    doc.recompute(); pg.ViewObject.doubleClicked()
    for i in range(30): Gui.updateGui()
    TechDrawGui.exportPageAsPdf(pg, D + base + ".pdf"); TechDrawGui.exportPageAsSvg(pg, D + base + ".svg")
    print("re-issued", name)
doc.save()
