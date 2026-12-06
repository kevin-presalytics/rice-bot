"""Jetson Nano 2 GB dev kit (P3541): NVIDIA STEP -> BREP cache. HEADLESS (~2 min):

  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/scripts/nano-build/a_import_brep.py

Source: cad/vendor/jetson-nano-2gb/675_13541_batuu_dev_kit_top_ass_asm.stp (NVIDIA Jetson Download Center,
Jetson_Nano_2GB_DevKit_P3541_3D_STEP_Model_nv.zip; Creo assembly, 691 solids after import).
Import.insert builds an App::Part tree; every leaf solid is placed with the product of its parents' placements
(Part.getShape(leaf) alone does NOT apply the App::Part parents) and the compound is written in the STEP's native
frame (mm): carrier PCB underside Z = 0, PCB X -4..96, Y -17..62, ports on the -Y edge, components +Z.
Writes cad/vendor/brep/jetson-nano-2gb.brep and jetson-nano-2gb.json (solid index -> STEP part label, parent
path, volume, bounding box; used for colouring and for the connector analysis).
Note: the v1.1 model has no USB 3.0 Type-A connector solid (only its footprint, centre X 38.6); see
KeepOuts/Compute/NanoUSB3_PLACEHOLDER.
"""
import FreeCAD as App, Part, Import, json, time
ROOT = "/home/kevin/projects/rice-bot"
SRC = ROOT + "/cad/vendor/jetson-nano-2gb/675_13541_batuu_dev_kit_top_ass_asm.stp"
OUT = ROOT + "/cad/vendor/brep/jetson-nano-2gb"
t = time.time()
doc = App.newDocument("nano_import")
Import.insert(SRC, doc.Name)
print("import %.0f s, %d objects" % (time.time() - t, len(doc.Objects)))
recs, shapes = [], []
def walk(o, pl, path):
    if o.TypeId == "App::Link":
        walk(o.LinkedObject, pl.multiply(o.LinkPlacement), path + [o.Label]); return
    if o.TypeId == "App::Part":
        for c in o.Group:
            walk(c, pl.multiply(o.Placement), path + [o.Label])
        return
    if hasattr(o, "Shape") and o.Shape.Solids:
        s0 = o.Shape.copy(); s0.Placement = pl.multiply(o.Placement)
        for s in s0.Solids:
            shapes.append(s); bb = s.BoundBox
            recs.append(dict(i=len(shapes) - 1, label=o.Label, path=path[-3:], vol=s.Volume,
                             bb=[bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax]))
for r in doc.Objects:
    if r.TypeId in ("App::Part", "App::Link") and not r.InList:
        walk(r, App.Placement(), [])
comp = Part.makeCompound(shapes)
print("solids", len(shapes), "bbox", comp.BoundBox)
comp.exportBrep(OUT + ".brep")
json.dump(recs, open(OUT + ".json", "w"))
print("done %.0f s" % (time.time() - t))
