# quick envelope-level check (bought parts + carriers, no printed parts): pairs with a common volume > 1 mm3
import FreeCAD as App
doc = App.getDocument("rice_bot_carriers")
items = []
def walk(g, path):
    for o in g.Group:
        if o.TypeId == "App::DocumentObjectGroup": walk(o, path + [o.Name])
        elif hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Volume > 0 and "Seals" not in path:
            items.append((path[0], o))
for n in ("Envelopes", "KeepOuts"): walk(doc.getObject(n), [n])
print(len(items), "solids")
hits = []
for i in range(len(items)):
    ki, a = items[i]; ba = a.Shape.BoundBox
    for j in range(i + 1, len(items)):
        kj, b = items[j]
        if ki == "KeepOuts" and kj == "KeepOuts": continue
        bb = b.Shape.BoundBox
        if not ba.intersect(bb) : continue
        try: v = a.Shape.common(b.Shape).Volume
        except Exception: v = -1
        if v > 1.0: hits.append((a.Name, b.Name, round(v, 1)))
for h in hits: print(h)
print("hits", len(hits))
