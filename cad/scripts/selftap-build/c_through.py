# Fastening rule 2026-12-02, step c: pilots in thin lugs (the old insert pocket left only insert_floor below it) go
# through the lug, so the PT screw gets the whole lug thickness (insert_len + insert_floor = 6.9 >= 2 d1 engagement).
# ThroughAll when nothing else of the part lies further along the axis, else depth = old depth + insert_floor + fit_clear.
# Set DOCN first. Re-runnable.
import FreeCAD as App, Part
V = App.Vector
doc = App.getDocument(DOCN); S = doc.Params
FLOOR = float(S.get("insert_floor"))
log = []
for f in doc.Objects:
    if f.TypeId != "PartDesign::Pocket" or "PT self-tapping" not in f.Label2 or f.Type != "Length": continue
    ex = dict(f.ExpressionEngine).get("Length", "")
    if "st_" in ex: continue
    sk = f.Profile[0]; b = f.getParentGeoFeatureGroup()
    gp = sk.getGlobalPlacement(); n = gp.Rotation.multVec(V(0, 0, 1)); d = n * (1 if f.Reversed else -1)
    L0 = f.Length.Value; beyond = False; floors = []
    base = f.BaseFeature.Shape if f.BaseFeature else b.Shape
    for g in sk.Geometry:
        if g.TypeId != "Part::GeomCircle": continue
        c = gp.multVec(g.Center); p0 = c + d * (L0 + 0.01)
        com = Part.makeLine(p0, p0 + d * 150).common(base)
        segs = sorted(((min((v.Point - p0).Length for v in e.Vertexes), e.Length) for e in com.Edges))
        floors.append(segs[0][1] if segs and segs[0][0] < 0.02 else 0.0)
        if len([s for s in segs if s[0] > 0.05]) > 0: beyond = True
    if max(floors) > FLOOR + 0.15: log.append("skip %s %s floors %s" % (b.Name, f.Name, floors)); continue
    if beyond:
        f.setExpression("Length", "%s + Params.insert_floor + Params.fit_clear" % ex); how = "old + floor + fit_clear"
    else:
        f.setExpression("Length", None); f.Type = "ThroughAll"; how = "ThroughAll"
    f.Label2 = f.Label2 + "; through the lug (full lug thickness engaged)"
    log.append("%-16s %-22s %s (floors %s)" % (b.Name, f.Label, how, [round(x, 2) for x in floors]))
doc.recompute()
print("\n".join(log)); print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
