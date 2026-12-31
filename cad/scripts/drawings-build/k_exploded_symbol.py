# Step 4c: Exploded_Drawing from the headless projection (j_exploded_svg.py): a TechDraw Symbol view "ExplodedIso" with
# the SVG, balloons (ItemNo) on it, and the parts list. Replaces the earlier live part view (too slow to redraw).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
import json
pg = doc.Exploded_Drawing
SC = 0.35
data = json.load(open(os.path.join(ROOT, "cad/out/rice-bot/build/exploded-anchors.json")))
svg = open(os.path.join(ROOT, "cad/out/rice-bot/build/exploded-iso.svg")).read()
for o in list(pg.Views):
    if o.TypeId == "TechDraw::DrawViewBalloon" or o.Name.startswith("ExplodedIso"): doc.removeObject(o.Name)
doc.recompute()
v = doc.addObject("TechDraw::DrawViewSymbol", "ExplodedIsoSymbol")
v.Label = "ExplodedIso"
v.Label2 = "Hidden-line projection of Exploded_Assembly made headless by j_exploded_svg.py (re-run it, then this script, after model changes)"
v.Symbol = svg
pg.addView(v)
v.ScaleType = "Custom"; v.Scale = SC
v.X, v.Y = 142, 148
doc.recompute()
pts = [list(a) for a in data["anchors"]]
xs = [p[2] for p in pts]; xmid = 0.0
left = sorted([p for p in pts if p[2] < xmid], key=lambda p: -p[3])
right = sorted([p for p in pts if p[2] >= xmid], key=lambda p: -p[3])
NR = 24   # the right column stops above the title block
while len(right) != NR:
    a, b = (right, left) if len(right) > NR else (left, right)
    mv = min(a, key=lambda p: abs(p[2])); a.remove(mv); b.append(mv)
    left.sort(key=lambda p: -p[3]); right.sort(key=lambda p: -p[3])
YTOP = 280.0
def place(col, xpage, ybot):
    n = len(col)
    for i, (item, nm, qx, qy) in enumerate(col):
        ypage = YTOP - i * (YTOP - ybot) / max(n - 1, 1)
        b = doc.addObject("TechDraw::DrawViewBalloon", "Balloon_" + item)
        b.SourceView = v
        pg.addView(b)
        b.Text = item
        b.OriginX, b.OriginY = qx, qy
        b.X, b.Y = (xpage - v.X.Value) / SC, (ypage - v.Y.Value) / SC
        b.BubbleShape = "Circular"; b.KinkLength = 2.0
        b.Label = "Balloon_%s_%s" % (item, nm)
        b.ViewObject.Fontsize = 3.2
place(left, 30.0, 18.0)
place(right, 258.0, 76.0)
pg.Template.EditableTexts = dict(pg.Template.EditableTexts, scale="1 : %g" % round(1 / SC, 2))
exec(open(os.path.join(HERE, 'e_exploded_balloons.py')).read().split('(A,B | C,D)\n')[1].split('sv = doc.getObject')[0])   # refresh the parts-list sheet
pv = doc.PartsListView
pv.CellEnd = "D%d" % (half + 1); pv.Y = 285 - (half + 1) * 20 * 0.2 / 2   # 2026-12-02: list grows with the BOM
pv.X = 409 - (42 + 300) * 2 * 0.2 / 2
doc.recompute()
print("symbol view + %d balloons (left %d, right %d)" % (len(pts), len(left), len(right)))
