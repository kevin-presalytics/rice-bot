# Carriers variant: quick local interference of the carrier envelopes (+ their keep-outs) against everything else (full run: interference.py).
# Run in the GUI session after sl_lib.py + ca_lib.py (see run.py) or standalone: python3 tools/fc.py this file
import FreeCAD as App, Part
doc = App.getDocument("rice_bot_carriers")
exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/ca_lib.py").read().split("print(")[0])
mine, others, kos = [], [], []
walk_solids(doc.getObject("Env_Carriers"), mine)
for g in ("Envelopes", "Printed"):
    for o in doc.getObject(g).Group:
        if o.Name == "Env_Carriers": continue
        if o.TypeId == "App::DocumentObjectGroup": walk_solids(o, others)
        elif hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Solids: others.append((o.Name, o.Shape))
walk_solids(doc.getObject("KeepOuts"), kos)
cko = [(n, s) for n, s in kos if n.startswith(("Antenna_Carrier", "USB_Carrier"))]
oko = [(n, s) for n, s in kos if not n.startswith(("Antenna_Carrier", "USB_Carrier"))]
mine = [(n, s) for n, s in mine if n.startswith(("Carrier", "Riser", "CanHub"))]
def test(A, B, tol=0.5, tag=""):
    out = []
    for na, sa in A:
        ba = sa.BoundBox
        for nb, sb in B:
            if na == nb or not ba.intersect(sb.BoundBox): continue
            try: v = sa.common(sb).Volume
            except Exception: v = -1
            if v > tol or v < 0: out.append((na, nb, round(v, 2)))
    return out
print("carrier parts vs other solids:"); [print("  ", r) for r in test(mine, others)]
print("carrier parts vs other keep-outs:"); [print("  ", r) for r in test(mine, oko)]
print("carrier keep-outs vs everything (own-carrier parts included):"); [print("  ", r) for r in test(cko, others + mine)]
print("carrier keep-outs vs other keep-outs:"); [print("  ", r) for r in test(cko, oko)]
