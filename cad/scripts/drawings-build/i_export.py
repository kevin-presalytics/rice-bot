# Step 6: export a TechDraw page to cad/drawings/<base>.pdf and .svg. Set PAGE and BASE in the session first:
#   python3 tools/fc.py -c "PAGE='BOM_Sheet'; BASE='bom-sheet-1'"; python3 tools/fc.py cad/scripts/drawings-build/i_export.py
# The page window is opened first (an unopened page exports without its template and with stale positions).
# Note: after an export TechDraw redraws the page (recomputes its views); heavy views keep FreeCAD busy for a while.
# PNG previews: pdftoppm -r 150 -png cad/drawings/<base>.pdf cad/drawings/<base>
import FreeCAD as App, FreeCADGui as Gui, TechDrawGui
doc = App.getDocument("rice_bot")
pg = doc.getObject(PAGE)
pg.ViewObject.doubleClicked()
for i in range(30): Gui.updateGui()
out = "/home/kevin/projects/rice-bot/cad/drawings/" + BASE
TechDrawGui.exportPageAsPdf(pg, out + ".pdf")
if globals().get("EXPORT_SVG", True):
    TechDrawGui.exportPageAsSvg(pg, out + ".svg")
print("exported", out)
