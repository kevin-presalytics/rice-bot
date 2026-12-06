# Fastening rule 2026-12-02, step d2: fixes after d_snaps.py. (1) The charger's Y-end arms stood off the shelf: its clips
# move to the long (X) sides, rising from the shelf at the two charger-rail positions (4 arms, clear of the Qi board).
# (2) The vacuum-node / vacuum-CAN clips belong to VacNodeMount (the carrier), not to BasePlate_Right.
import FreeCAD as App
def drop(b, prefixes):
    objs = [o for o in b.Group if any(o.Name.startswith(p) for p in prefixes)]
    feats = [o for o in objs if o.TypeId == "PartDesign::Pad"]
    for f in feats:
        if b.Tip == f: b.Tip = f.BaseFeature
    for f in feats:
        nxt = [o for o in b.Group if getattr(o, "BaseFeature", None) == f]
        for o in nxt: o.BaseFeature = f.BaseFeature
    for o in sorted(objs, key=lambda o: 0 if o.TypeId == "PartDesign::Pad" else (1 if o.TypeId == "Sketcher::SketchObject" else 2)):
        b.removeObject(o); doc.removeObject(o.Name)
drop(doc.PowerShelf, ("ChargerSnap",))
drop(doc.BasePlate_Right, ("VacNodeSnap", "VacCanSnap"))
doc.recompute()
def snap(b, name, axis_c, n, cross, root, top):
    arms = [("%s - %s / 2 - fit_clear - cradle_wall" % (axis_c, n), "%s - %s / 2 - fit_clear" % (axis_c, n)),
            ("%s + %s / 2 + fit_clear" % (axis_c, n), "%s + %s / 2 + fit_clear + cradle_wall" % (axis_c, n))]
    lips = [("%s - %s / 2 - fit_clear" % (axis_c, n), "%s - %s / 2 + clip_hook" % (axis_c, n)),
            ("%s + %s / 2 - clip_hook" % (axis_c, n), "%s + %s / 2 + fit_clear" % (axis_c, n))]
    pl = datum(b, name + "SnapArms_Plane", "XY_Plane", E(root)); s = sketch(b, name + "SnapArms_Sketch", pl)
    for a in arms:
        for cr in cross: rect_r(s, *cross_rect(a, cr))
    f1 = pad(b, name + "SnapArms", s, E("%s + clip_hook_t - (%s)" % (top, root)))
    pl = datum(b, name + "SnapLips_Plane", "XY_Plane", E(top)); s = sketch(b, name + "SnapLips_Sketch", pl)
    for a in lips:
        for cr in cross: rect_r(s, *cross_rect(a, cr))
    f2 = pad(b, name + "SnapLips", s, E("clip_hook_t"))
    for f in (f1, f2): f.Label = f.Name
# charger: arms on its X sides (axis x), at the two rail centres (cross = Y)
cross_rect = lambda a, cr: (a[0], a[1], "%s - clip_w / 2" % cr, "%s + clip_w / 2" % cr)
snap(doc.PowerShelf, "Charger", "charger_x", "charger_L",
     ["qi_board_y - qi_board_W / 2 - 2 - rail_w / 2", "qi_board_y + qi_board_W / 2 + 2 + rail_w / 2"], "lower_shelf_top", "charger_z + charger_H + fit_clear")
# vacuum boards: arms on the Y sides (axis y), on the carrier (root = carrier underside = plate top)
cross_rect = lambda a, cr: ("%s - clip_w / 2" % cr, "%s + clip_w / 2" % cr, a[0], a[1])
for k in ("vac_node", "vac_can"):
    snap(doc.VacNodeMount, "".join(w.capitalize() for w in k.split("_")), "%s_y" % k, "%s_W" % k, ["%s_x" % k], "plate_top_z",
         "%s_z + %s_H + fit_clear" % (k, k))
doc.recompute()
for b in (doc.PowerShelf, doc.VacNodeMount, doc.BasePlate_Right):
    for sk in [f for f in b.Group if f.TypeId == "Sketcher::SketchObject" and "Snap" in f.Name]:
        sk.solve()
        if not sk.FullyConstrained: print("not fully constrained", sk.Name)
    print(b.Name, "valid", b.Shape.isValid(), "solids", len(b.Shape.Solids), "tip", b.Tip.Name)
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
doc.save()
