# Single-level alt, step w3: refresh self-referencing Mass expressions after w2 (Bin, BinHatch), check the bin ring.
import FreeCAD as App
doc = App.getDocument("rice_bot_single_level")
for n in ("Bin", "BinHatch"):
    o = doc.getObject(n); o.touch()
doc.recompute()
for n in ("Bin", "BinHatch"):
    o = doc.getObject(n)
    print(n, "vol %.1f" % o.Shape.Volume, "mass %.2f g" % o.Mass.getValueAs("g").Value,
          "expected %.2f" % (o.Shape.Volume * float(doc.Params.get("petg_density")) * float(doc.Params.get("print_fill")) / 1000))
print("bin wires at z29.5 (below the filter window)", [round(w.Length, 1) for w in doc.Bin.Shape.slice(App.Vector(0, 0, 1), 29.5)])
bad = [o.Name for o in doc.Objects if not o.isValid()]; print("invalid", bad)
if not bad: doc.save(); print("saved")
