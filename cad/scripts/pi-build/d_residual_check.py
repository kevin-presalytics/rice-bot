"""Residual check for the board envelopes. HEADLESS (~2 min):

  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/scripts/pi-build/d_residual_check.py

The envelopes leave out only low parts (passives, pads, labels; see b_coverage.py). This places that residual
(full vendor model minus envelope) where the board sits in the saved model and tests it against every other
component that full_interference.py checks (same baseline visibility, keep-outs excluded): any overlap there would be
a clash that the envelope hides.
"""
import json, os
import FreeCAD as App, Part
ROOT = "/home/kevin/projects/rice-bot"
doc = App.openDocument(ROOT + "/cad/rice-bot.FCStd")
base = json.load(open(ROOT + "/cad/macros/ricebot_views.json"))["baseline"]
EXCL = {"KeepOuts", "Reference", "Construction", "Exploded_Assembly"}
def groups(o):
    out, todo = set(), list(o.InList)
    while todo:
        g = todo.pop()
        if g.isDerivedFrom("App::DocumentObjectGroup"):
            out.add(g.Label); todo += g.InList
    return out
comps = []
for o in doc.Objects:
    if not o.isDerivedFrom("Part::Feature") or not base.get(o.Name, False): continue
    if o.TypeId.startswith(("Sketcher::", "PartDesign::Plane", "PartDesign::Line", "PartDesign::Point")): continue
    if groups(o) & EXCL: continue
    if not o.Shape.Solids: continue
    if o.isDerivedFrom("PartDesign::Feature") and o.getParentGeoFeatureGroup() is not None: continue   # body features
    comps.append(o)
print("components", len(comps))
for name, full_f, env_f in (("RaspberryPi4B", "raspberry-pi-4b.brep", "raspberry-pi-4b-envelope.brep"),
                            ("JetsonNano", "jetson-nano-2gb.brep", "jetson-nano-2gb-envelope.brep")):
    o = doc.getObject(name)
    full = Part.read(ROOT + "/cad/vendor/brep/" + full_f); env = Part.read(ROOT + "/cad/vendor/brep/" + env_f)
    res = [s.cut(env) for s in full.Solids]
    res = Part.makeCompound([r for r in res if r.Volume > 1e-6])
    res.Placement = o.Placement
    rb = res.BoundBox
    hits = []
    for c in comps:
        if c.Name == name or not c.Shape.BoundBox.intersect(rb): continue
        v = c.Shape.common(res).Volume
        if v > 1e-4: hits.append((c.Name, round(v, 4)))
    print("%s: residual %d pieces, %.1f mm3, bbox %s; overlaps with other components: %s" % (name, len(res.Solids), res.Volume, rb, hits))
