# compare the moved objects with the search result boxes (newboxes.json, produced from the search's own transform)
import FreeCAD as App, json
doc = App.getDocument("rice_bot_carriers")
nb = json.load(open("/tmp/claude-1000/s/095044800100/scratchpad/newboxes.json"))
bad = 0
for n, b in sorted(nb.items()):
    o = doc.getObject(n)
    if o is None: print("no object", n); continue
    bb = o.Shape.BoundBox
    got = [bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax]
    d = max(abs(g - e) for g, e in zip(got, b))
    if d > 0.6: bad += 1; print("MISMATCH %-26s d=%.1f got %s exp %s" % (n, d, [round(v, 1) for v in got], [round(v, 1) for v in b]))
print("checked", len(nb), "mismatches", bad)
