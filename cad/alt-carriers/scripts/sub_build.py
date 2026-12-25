"""Create (or refresh) the six subsystem assemblies in the carriers model: Subassemblies/<Subsystem> = App::Part with IDENTITY
placement holding one App::Link per top-level object of that subsystem (links keep the target's own placement, nothing moves).
The originals stay where they are (Envelopes/, Printed/), so every script that walks those groups is unchanged.
GUI session (visibility is stored in the saved file):  python3 tools/fc.py cad/alt-carriers/scripts/sub_build.py
Needs subassemblies.json (sub_manifest.py). Idempotent: existing links are reused. Does NOT save the document.
"""
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import os
exec(open(os.environ.get("RB_CARRIERS", RB_WT + "/cad/alt-carriers") + "/scripts/sub_lib.py").read())
import FreeCADGui as Gui
doc = getdoc(); M = load_manifest()
assert os.path.dirname(os.path.abspath(doc.FileName)) == ROOT, doc.FileName      # never touch the other worktree's copy
grp = doc.getObject("Subassemblies")
if grp is None:
    grp = doc.addObject("App::DocumentObjectGroup", "Subassemblies"); grp.Label = "Subassemblies"
    grp.Label2 = "Six functional subassemblies (App::Part, identity placement) of App::Link to the parts; manifest: cad/alt-carriers/subassemblies.json"
by_sub = {c: [] for c in NAME}
for o, c in M["objects"].items(): by_sub[c].append(o)
for c, f, n in SUBS:
    part = doc.getObject("Sub_" + n)
    if part is None:
        part = doc.addObject("App::Part", "Sub_" + n); part.Label = n; grp.addObject(part)
    assert part.Placement.isIdentity()
    s = M["summary"][c]
    for pn, typ, val, doc_ in (("Code", "App::PropertyString", c, "subsystem code (drawing numbers RB-<code>-nnn)"),
                               ("DrawingPrefix", "App::PropertyString", "RB-%s" % c, "drawing number prefix"),
                               ("SolidCount", "App::PropertyInteger", s["solids"], "modeled solids in this subsystem"),
                               ("PrintedCount", "App::PropertyInteger", s["printed"], "printed parts"),
                               ("ModeledMassG", "App::PropertyFloat", s["mass_g"], "BOM mass of the subsystem, g (printed + bought + hardware)")):
        if pn not in part.PropertiesList: part.addProperty(typ, pn, "Subsystem", doc_)
        setattr(part, pn, val)
    part.Label2 = "%s: %d solids, %d printed, %.0f g (BOM). Links to the parts in Envelopes/ and Printed/; see subassemblies.json" % (n, s["solids"], s["printed"], s["mass_g"])
    have = {l.LinkedObject.Name: l for l in part.Group if l.TypeId == "App::Link"}
    for on in sorted(by_sub[c]):
        if on in have: continue
        tgt = doc.getObject(on); assert tgt is not None, on
        lk = doc.addObject("App::Link", "Lnk_" + on); lk.LinkedObject = tgt; lk.LinkTransform = True
        lk.Label = on + " [link]"; part.addObject(lk)
doc.recompute()
# checks: identity placements, every link shows the shape of its target
bad = []
for c, f, n in SUBS:
    part = doc.getObject("Sub_" + n)
    for lk in part.Group:
        if lk.TypeId != "App::Link": continue
        a = Part.getShape(lk); b = Part.getShape(lk.LinkedObject)
        if a.isNull() or not a.BoundBox.Center.isEqual(b.BoundBox.Center, 1e-4) or abs(a.Volume - b.Volume) > 1e-3 * max(1, abs(b.Volume)):
            bad.append(lk.Name)
print("links:", sum(len(doc.getObject("Sub_" + n).Group) for c, f, n in SUBS), "bad:", bad)
# GUI: parts and links hidden by default (the originals are shown); toggle a subsystem to isolate it
for c, f, n in SUBS:
    part = doc.getObject("Sub_" + n)
    if part.ViewObject is not None: part.ViewObject.Visibility = False
    for lk in part.Group:
        if lk.ViewObject is not None: lk.ViewObject.Visibility = False
grp.ViewObject.Visibility = True
