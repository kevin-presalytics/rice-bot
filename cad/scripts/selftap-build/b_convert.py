# Fastening rule 2026-12-02, step b: turn heat-set insert pockets into PT self-tapping pilot holes, except the KEEP list
# (joints opened often). Set DOCN and KEEP (pocket feature Names) first. Re-runnable: already converted pockets are skipped.
#   python3 tools/fc.py -c "DOCN='...'; KEEP={...}; exec(open('/home/kevin/projects/rice-bot/cad/scripts/selftap-build/b_convert.py').read())"
# Per pocket: the hole-diameter expressions move from the insert alias to the pilot alias of the same screw size; the
# depth becomes st_<size>_hole (engagement 2 d1 + 0.5 d1) when the part leaves >= insert_floor of material below it,
# otherwise the old depth stays (shorter engagement, reported by insert_walls.py). Labels: "Insert" -> "Pilot".
import FreeCAD as App, Part, re
V = App.Vector
doc = App.getDocument(DOCN); S = doc.Params
P = lambda a: float(S.get(a))
SIZE = {"insert_dia": "m3", "m2_insert_dia": "m2", "caster_insert_dia": "m2", "m25_insert_dia": "m25", "nano_insert_hole": "m25"}
PAT = re.compile(r"\bParams\.(%s)\b" % "|".join(SIZE))
FLOOR = P("insert_floor")
log = []
for sk in list(doc.Objects):
    if sk.TypeId != "Sketcher::SketchObject": continue
    hits = [(p, e) for p, e in sk.ExpressionEngine if PAT.search(e)]
    if not hits: continue
    feats = [u for u in sk.InList if u.TypeId == "PartDesign::Pocket"]
    if not feats or any(f.Name in KEEP for f in feats): continue
    f = feats[0]; b = f.getParentGeoFeatureGroup()
    sizes = {SIZE[PAT.search(e).group(1)] for _, e in hits}
    if len(sizes) != 1: raise RuntimeError("mixed sizes in %s" % sk.Name)
    sz = sizes.pop()
    # material left below the current pocket bottom (min over the holes), before the change
    gp = sk.getGlobalPlacement(); n = gp.Rotation.multVec(V(0, 0, 1)); d = n * (1 if f.Reversed else -1)
    L0 = f.Length.Value; floors = []
    for g in sk.Geometry:
        if g.TypeId != "Part::GeomCircle": continue
        c = gp.multVec(g.Center); p0 = c + d * (L0 + 0.01)
        com = Part.makeLine(p0, p0 + d * 30).common(b.Shape); fl = 0.0
        for e in com.Edges:
            if min((v.Point - p0).Length for v in e.Vertexes) < 0.02: fl = e.Length
        floors.append(fl)
    for p, e in hits:
        sk.setExpression(p, PAT.sub("Params.st_%s_pilot" % sz, e))
    hole = P("st_%s_hole" % sz); old = dict(f.ExpressionEngine).get("Length", "%.2f" % L0)
    if f.Type == "Length" and min(floors) - (hole - L0) >= FLOOR - 0.01:
        f.setExpression("Length", "Params.st_%s_hole" % sz); depth = "st_%s_hole" % sz
    else:
        depth = "kept %s (floor %.2f)" % (old.replace("Params.", ""), min(floors)) if f.Type == "Length" else f.Type
    for o in (f, sk):
        o.Label = o.Label.replace("Inserts", "Pilots").replace("Insert", "Pilot")
    f.Label2 = "PT self-tapping screw pilot, %s size (fastening rule 2026-12-02): st_%s_pilot" % (sz.upper().replace("M25", "M2.5"), sz)
    log.append("%-16s %-22s -> %-22s %-4s x%d  depth %s" % (b.Name, f.Name, f.Label, sz, len(floors), depth))
doc.recompute()
print("\n".join(log))
print("converted", len(log), "invalid:", [o.Name for o in doc.Objects if not o.isValid()])
