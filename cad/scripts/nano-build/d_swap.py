# Jetson Nano vendor model, step d: replace the Envelopes/Compute JetsonNano box by the NVIDIA P3541 model
# (cad/vendor/brep/jetson-nano-2gb.brep, made by a_import_brep.py). GUI, run with cad/scripts/stage2a-build/run.sh.
# Same object name (JetsonNano), same group; Physics / Mounting / BOM properties copied; XA_JetsonNano (exploded view)
# re-pointed. Placement: the BREP origin is the carrier hole at STEP (0, 0) (4 from the CSI edge, 17 from the port edge);
# turned 180° about Z, so it lands at the front-left (+X, +Y) hole of the pattern:
#   X = nano_x + nano_hole_ox + nano_hole_dx / 2,  Y = nano_y + nano_hole_oy + nano_hole_dy / 2,  Z = nano_z (PCB underside)
import json
import FreeCAD as App, Part
ROOT = "/home/kevin/projects/rice-bot"
doc = App.getDocument("rice_bot")
old = doc.getObject("JetsonNano")
GROUPS = ("Physics", "Mounting", "BOM")
props = []
if old is not None and old.TypeId == "Part::Box":
    for p in old.PropertiesList:
        g = old.getGroupOfProperty(p)
        if g in GROUPS:
            t = old.getTypeIdOfProperty(p)
            enum = old.getEnumerationsOfProperty(p) if t == "App::PropertyEnumeration" else None
            props.append((p, t, g, old.getDocumentationOfProperty(p), getattr(old, p), enum))
    _NANO_OLD = dict(props=props, group=[g for g in old.InList if g.isDerivedFrom("App::DocumentObjectGroup")][0].Name,
                     color=old.ViewObject.ShapeAppearance[0].DiffuseColor)
    xa = doc.getObject("XA_JetsonNano")
    _NANO_XA = list(xa.ExpressionEngine)
    for path, _ in _NANO_XA: xa.setExpression(path, None)
    xa.LinkedObject = None
    grp = doc.getObject(_NANO_OLD["group"]); grp.removeObject(old)
    doc.removeObject("JetsonNano")
    print("old box removed; kept", len(props), "properties")

shape = Part.read(ROOT + "/cad/vendor/brep/jetson-nano-2gb.brep")
recs = json.load(open(ROOT + "/cad/vendor/brep/jetson-nano-2gb.json"))
o = doc.addObject("Part::Feature", "JetsonNano")
assert o.Name == "JetsonNano", o.Name
o.Shape = shape
o.Label = "JetsonNano"
o.Label2 = ("NVIDIA vendor STEP cad/vendor/jetson-nano-2gb/675_13541_batuu_dev_kit_top_ass_asm.stp (P3541 dev kit v1.1, "
            "691 solids; BREP cache cad/vendor/brep/jetson-nano-2gb.brep); turned 180 deg about Z: ports face +Y, CSI J5 on "
            "the front edge; USB 3.0 Type-A missing in the model (KeepOuts NanoUSB3_PLACEHOLDER); mass estimate")
for p, t, g, doc_, v, enum in _NANO_OLD["props"]:
    o.addProperty(t, p, g, doc_)
    if enum is not None:
        setattr(o, p, enum)
    setattr(o, p, v)
o.Placement = App.Placement(App.Vector(), App.Rotation(App.Vector(0, 0, 1), 180))
o.setExpression(".Placement.Base.x", "Params.nano_x + Params.nano_hole_ox + Params.nano_hole_dx / 2")
o.setExpression(".Placement.Base.y", "Params.nano_y + Params.nano_hole_oy + Params.nano_hole_dy / 2")
o.setExpression(".Placement.Base.z", "Params.nano_z")
o.setExpression("Mass", "Params.nano_m * 1 g")
o.setExpression("Density", "Params.nano_m / .Shape.Volume * 1000")
doc.getObject(_NANO_OLD["group"]).addObject(o)
xa = doc.getObject("XA_JetsonNano"); xa.LinkedObject = o
for path, ex in _NANO_XA: xa.setExpression(path, ex)

# colours per solid (STEP part number families): carrier PCB green, module PCB darker, heatsink aluminium,
# connectors grey, everything else dark
def col(r):
    txt = r["label"] + " " + " ".join(r["path"])
    if r["i"] == 0: return (0.10, 0.45, 0.15, 1.0)
    if "142-63448" in txt: return (0.05, 0.30, 0.10, 1.0)
    if "110-0111" in txt: return (0.78, 0.78, 0.80, 1.0)
    if any(k in txt for k in ("064-", "065-", "074-", "080-1669", "220-")): return (0.62, 0.62, 0.64, 1.0)
    if "LOGO" in txt: return (0.95, 0.95, 0.95, 1.0)
    return (0.18, 0.18, 0.20, 1.0)
cols = []
for r, s in zip(recs, shape.Solids):
    cols += [col(r)] * len(s.Faces)
if len(cols) == len(o.Shape.Faces):
    o.ViewObject.DiffuseColor = cols
else:
    print("face count mismatch", len(cols), len(o.Shape.Faces))
doc.recompute()
print("JetsonNano", o.Placement, "faces", len(o.Shape.Faces), "solids", len(o.Shape.Solids), "valid", o.isValid())
print("bbox", o.Shape.BoundBox, "PCB", o.Shape.Solids[0].BoundBox)
print("Mass", o.Mass, "Density", o.Density, "MountStatus", o.MountStatus, o.getEnumerationsOfProperty("MountStatus"))
