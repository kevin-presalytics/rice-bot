# Step 4b: TechDraw page "Exploded_Drawing" (A3 landscape): isometric view of Exploded_Assembly. Run e_exploded_balloons.py
# after the view has finished its hidden-line computation (it runs in the background; the script there waits for it).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
import TechDraw
TPL = os.path.join(ROOT, "cad/drawings/templates")
DATE = "2026-12-01"
def make_page(name, tpl_file, fields):
    pg = doc.getObject(name)
    if pg is None:
        pg = doc.addObject("TechDraw::DrawPage", name)
        t = doc.addObject("TechDraw::DrawSVGTemplate", name + "_Template")
        t.Template = os.path.join(TPL, tpl_file)
        pg.Template = t
    pg.Label = name
    et = pg.Template.EditableTexts
    for k, v in fields.items():
        if k in et: et[k] = v
    pg.Template.EditableTexts = et
    pg.KeepUpdated = True
    return pg
def links():
    return [l for s in doc.getObjectsByLabel("Exploded_Assembly")[0].Group for l in s.Group]
COMMON = {"creator": "Rice-Bot CAD (FreeCAD 1.1.3)", "approval_person": "-", "legal_owner_1": "", "legal_owner_2": "",
          "legal_owner_3": "", "legal_owner_4": "", "language_code": "EN", "general_tolerances": "-", "date_of_issue": DATE,
          "revision_index": "A"}
if __name__ == "__main__" or True:
    pg = make_page("Exploded_Drawing", "A3_RiceBot_NoProjection.svg",
                   dict(COMMON, title="Rice-Bot — Exploded assembly", document_type="Exploded assembly, isometric",
                        drawing_number="RB-DRW-001", sheet_number="1 / 1", part_material="see BOM (bom.md)"))
    v = doc.getObject("ExplodedIso")
    if v is None:
        v = doc.addObject("TechDraw::DrawViewPart", "ExplodedIso")
        pg.addView(v)
    v.Label = "ExplodedIso"
    v.Source = links()
    v.Direction = App.Vector(1, -1, 1)
    v.XDirection = App.Vector(1, 1, 0)
    v.ScaleType = "Custom"
    v.HardHidden = False; v.SmoothVisible = False; v.SeamVisible = False
    v.CoarseView = True    # polygon HLR, no face finding: the precise mode took ~40 min per redraw on this assembly
    # projected extents (view coordinates, unscaled) from the link shapes' box corners
    import Part, itertools
    pts = []
    for l in v.Source:
        b = Part.getShape(l).BoundBox
        for x, y, z in itertools.product((b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax)):
            pts.append(v.projectPoint(App.Vector(x, y, z)))
    w = max(p.x for p in pts) - min(p.x for p in pts); h = max(p.y for p in pts) - min(p.y for p in pts)
    EXT = (w, h)
    s = min(190.0 / w, 255.0 / h)
    s = [k for k in (0.25, 0.3, 0.4, 0.5, 0.6) if k <= s][-1]
    v.Scale = s
    v.X, v.Y = 145, 150      # page mm: centre of the area left of the parts list
    pg.Template.EditableTexts = dict(pg.Template.EditableTexts, scale="1 : %g" % (1 / s))
    doc.recompute()
    print("projected extents %.0f x %.0f, scale %g" % (w, h, s))
