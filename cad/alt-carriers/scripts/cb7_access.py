# Carriers variant: plug reach (mating plug adds 15 mm beyond the connector on its open side = straight up from the board face, ASSUMED vertical entry),
# DevKit lift-out (10 mm above the socket top, ASSUMED), antenna zones, clearances. Read-only. Run: python3 tools/fc.py this file
import FreeCAD as App, Part
doc = App.getDocument("rice_bot_carriers")
exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/ca_lib.py").read().split("print(")[0])
allo = []
for g in ("Envelopes", "Printed"):
    for o in doc.getObject(g).Group:
        if o.TypeId == "App::DocumentObjectGroup": walk_solids(o, allo)
        elif hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Solids: allo.append((o.Name, o.Shape))
carr = [(n, s) for n, s in allo if n.startswith(("Carrier", "Riser", "CanHub"))]
oth = [(n, s) for n, s in allo if not n.startswith(("Carrier", "Riser", "CanHub", "Envelopes", "Printed", "Env_", "D_Prism", "BasePlate", "TopPlate")) or n.startswith(("BasePlate_", "TopPlate_"))]
oth = [(n, s) for n, s in oth if n not in ("Envelopes", "Printed") and not n.startswith(("Env_", "Printed_")) and s.BoundBox.ZMax < 200]
def blockers(prefix_name, box, down):
    hits = []
    for n, s in carr + oth:
        if n == prefix_name or (n.startswith(prefix_name.split("_")[0] + "_") and (n.endswith("_Board") and False)): continue
        if not box.BoundBox.intersect(s.BoundBox): continue
        if n.startswith(prefix_name.rsplit("_", 1)[0] + "_Header") : continue
        v = box.common(s).Volume
        if v > 0.5: hits.append((n, round(v)))
    return hits
print("PLUGS (15 mm straight out of the board face)")
for pre, down in (("CarrierLower", False), ("CarrierUpper", False), ("CarrierVac", True)):
    for n, s in carr:
        import re
        if not re.match(pre + r"_(XH|GH)\d+$", n): continue
        b = s.BoundBox
        z0, z1 = (b.ZMin - 15, b.ZMin) if down else (b.ZMax, b.ZMax + 15)
        box = Part.makeBox(b.XLength, b.YLength, 15, App.Vector(b.XMin, b.YMin, z0))
        h = [x for x in blockers(n, box, down) if x[0] != n]
        print("  %-22s %s" % (n, "free" if not h else "BLOCKED by " + ", ".join("%s %d mm3" % x for x in h[:4])))
print("DEVKIT LIFT-OUT (10 mm clear above / below the DevKit)")
for n, s in carr:
    if re.match(r"Carrier(Lower|Upper)_DevKit_\w+$", n) or n == "CarrierVac_SuperMini_Vac":
        b = s.BoundBox; down = n.startswith("CarrierVac")
        z0, z1 = (b.ZMin - 10, b.ZMin) if down else (b.ZMax, b.ZMax + 10)
        box = Part.makeBox(b.XLength, b.YLength, 10, App.Vector(b.XMin, b.YMin, z0))
        h = [x for x in blockers(n, box, down) if "_Header" not in x[0]]
        gap = None
        print("  %-30s %s" % (n, "free" if not h else "BLOCKED by " + ", ".join("%s %d mm3" % x for x in h[:4])))
print("CLEARANCES (mm, min distance)")
def dist(a, bn):
    sa = dict(allo)[a] if a in dict(allo) else doc.getObject(a).Shape
    best = (1e9, None)
    for n, s in allo:
        if not n.startswith(bn): continue
        d = sa.distToShape(s)[0]
        if d < best[0]: best = (d, n)
    return best
for a in ("CarrierUpper_DevKit_Power",):
    print("  B tallest DevKit top z %.2f vs plate underside z 71.60 (no relief); relief ceiling %.2f" % (doc.getObject(a).Shape.BoundBox.ZMax, 71.6 + float(doc.Params.get("stk_rel_d"))))
sh = {n: s for n, s in allo}
def mind(sa, names, label):
    best = (1e9, None)
    for n in names:
        d = sa.distToShape(sh[n])[0]
        if d < best[0]: best = (d, n)
    print("  %-38s %.2f to %s" % (label, best[0], best[1]))
for who, grp in (("CarrierVac_Board", None), ("CanHub", None)):
    sa = sh[who]
    for tag, names in (("Bin", ["Bin", "BinHatch"]), ("FanBox", ["FanBox"]), ("Fan blower", ["WS7040_Blower"]), ("RiserDuct", ["RiserDuct"]), ("TopPlate", [n for n in sh if n.startswith("TopPlate_") and n.count("_") == 1]),
                       ("Battery", ["Battery_4S_LFP"]), ("BasePlate", [n for n in sh if n.startswith("BasePlate_") and n.count("_") == 1])):
        mind(sa, names, "%s -> %s" % (who, tag))
# vacuum carrier parts only (not board) to neighbours
parts = Part.makeCompound([s for n, s in carr if n.startswith("CarrierVac_") and not n.endswith("Board")])
for tag, names in (("Bin", ["Bin"]), ("FanBox", ["FanBox"]), ("RiserDuct", ["RiserDuct"]), ("Battery", ["Battery_4S_LFP"]), ("SwingArm_L", ["SwingArm_L", "ArmBracket_L"])):
    mind(parts, names, "CarrierVac parts -> %s" % tag)
print("ANTENNA keep-outs vs everything: see cb3_local_check")
