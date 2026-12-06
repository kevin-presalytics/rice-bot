# Single-level alt, step w2: close the bin's +Y wall. CavityMain (Bin), RimHollowMain (BinHatch) and Seal_BinRim_HoleMain
# ran to bin_y1_sl, which left the bin open on +Y beside the lobe (x -182.6..-165 and -140..-135.4, full height). They now
# end at bin_y1_sl - bin_wall; the lobe cavity starts 1 mm lower, so main cavity and lobe stay connected.
import FreeCAD as App
doc = App.getDocument("rice_bot_single_level")
OLD = "Params.bin_y1_sl - (Params.bin_y0_sl + Params.bin_wall)"
NEW = "Params.bin_y1_sl - Params.bin_wall - (Params.bin_y0_sl + Params.bin_wall)"
for sk in ("CavityMain_Sketch", "RimHollowMain_Sketch"):
    s = doc.getObject(sk)
    for k, e in list(s.ExpressionEngine):
        if e == OLD: s.setExpression(k, NEW); print("set", sk, k)
doc.Seal_BinRim_HoleMain.setExpression("Width", "Params.bin_y1_sl - Params.bin_y0_sl - 2 * Params.bin_wall")
doc.recompute()
bad = [o.Name for o in doc.Objects if not o.isValid()]
print("invalid", bad)
import Part
for n in ("Bin", "BinHatch", "Seal_BinRim"):
    sh = doc.getObject(n).Shape; print(n, "solids", len(sh.Solids), "vol %.1f" % sh.Volume)
sl = doc.Bin.Shape.slice(App.Vector(0, 0, 1), 50); print("bin wires at z50", [round(w.Length, 1) for w in sl])
s = doc.Seal_BinRim; rho = float(doc.Params.get("seal_density"))
s.Mass = App.Units.Quantity("%.4f g" % (s.Shape.Volume / 1000.0 * rho))
for n in ("Bin", "BinHatch"):
    o = doc.getObject(n); print(n, "mass", o.Mass, "Label2/physics source", o.MassSource[:60])
if not bad: doc.save(); print("saved")
