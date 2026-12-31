# quick envelope-level check (bought parts + carriers, no printed parts): pairs with a common volume > 1 mm3
import FreeCAD as App
doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
exec(open((getattr(__import__("builtins"), "RB_WT", None) or __import__("os").environ["RB_WT"]) + "/cad/alt-carriers/scripts/ca_lib.py").read().split("print(")[0])      # part_solids, walk_solids
class _It:                                     # (name, shape) as an object with .Name / .Shape
    def __init__(s, n, sh): s.Name, s.Shape = n, sh
items = [("Envelopes", _It(n, sh)) for n, sh in part_solids(doc, source=ENV_SOURCES) if sh.Volume > 0 and not n.startswith("Seal_")]   # bought parts + stand-ins (no seals)
_ko = []; walk_solids(doc.getObject("KeepOuts"), _ko)
items += [("KeepOuts", _It(n, sh)) for n, sh in _ko if sh.Volume > 0]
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
