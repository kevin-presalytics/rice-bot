"""Create (or refresh) the six subsystem containers of the carriers model (ADR 0015): Subassemblies/Sub_<Name> = App::Part with IDENTITY
placement that HOLDS the real parts of that subsystem (no links). A part belongs to the container named by its Subsystem property
(CHS DRV VAC PWR ELE SEN, group "Part"); printed or bought is the PartSource property, not a place in the tree.
Moved with a part: its holder (DriveUnit_L / DriveUnit_R / Camera_IMX219) and the objects its shape depends on (FreeCAD adds those
to the same container, because a link may not cross the scope of an App::Part). Nothing moves in space: the containers are identity.
GUI session (visibility is stored in the saved file):  python3 tools/fc.py cad/alt-carriers/scripts/sub_build.py
Needs subassemblies.json (sub_manifest.py) for the summary numbers on the containers. Idempotent: a part already in its container stays.
A new part: create it, give it PartSource / Subsystem / Verified (mt_props.py), run this script. Does NOT save the document.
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
    grp.Label2 = "Six functional subassemblies (App::Part, identity placement) holding the real parts; manifest: cad/alt-carriers/subassemblies.json"
def top_of(o):
    """The object that sits in the container: the solid itself, or the holder (DriveUnit_L / Camera_IMX219) of a child solid."""
    while True:
        h = next((x for x in o.InList if x.TypeId == "App::Part" and o in x.Group and not x.Name.startswith("Sub_")), None)
        if h is None: return o
        o = h
tops = {c: [] for c in NAME}
for o in parts(doc):
    t = top_of(o)
    if t not in tops[o.Subsystem]: tops[o.Subsystem].append(t)
for c in tops:        # App::Link to a holder (DriveUnit_R) goes with the holder
    for l in doc.Objects:
        if l.TypeId == "App::Link" and l.LinkedObject in tops[c] and l not in tops[c]: tops[c].append(l)
moved = 0
for c, f, n in SUBS:
    part = doc.getObject("Sub_" + n)
    if part is None:
        part = doc.addObject("App::Part", "Sub_" + n); part.Label = n; grp.addObject(part)
    assert part.Placement.isIdentity()
    part.Label = n          # labels are unique in a document: a clash (an old group with the same label) would add a number
    s = M["summary"][c]
    for pn, typ, val, doc_ in (("Code", "App::PropertyString", c, "subsystem code (drawing numbers RB-<code>-nnn)"),
                               ("DrawingPrefix", "App::PropertyString", "RB-%s" % c, "drawing number prefix"),
                               ("SolidCount", "App::PropertyInteger", s["solids"], "modeled solids in this subsystem"),
                               ("PrintedCount", "App::PropertyInteger", s["printed"], "printed parts"),
                               ("ModeledMassG", "App::PropertyFloat", s["mass_g"], "BOM mass of the subsystem, g (printed + bought + hardware)")):
        if pn not in part.PropertiesList: part.addProperty(typ, pn, "Subsystem", doc_)
        setattr(part, pn, val)
    part.Label2 = "%s: %d solids, %d printed, %.0f g (BOM). Holds the parts; filter with sub_lib.parts(doc, source=, subsystem=); see subassemblies.json" % (n, s["solids"], s["printed"], s["mass_g"])
    for t in tops[c]:
        if t in part.Group: continue
        for g in [p for p in t.InList if p.TypeId == "App::DocumentObjectGroup" and t in p.Group]: g.removeObject(t)   # one place in the tree
        part.addObject(t); moved += 1       # FreeCAD adds the objects the part depends on to the same container
doc.recompute()
# checks: identity placements, one place in the tree, every tagged part inside the container of its Subsystem
bad = []
for c, f, n in SUBS:
    part = doc.getObject("Sub_" + n)
    if not part.Placement.isIdentity(): bad.append(part.Name)
    for t in tops[c]:
        if t not in part.Group: bad.append(t.Name)
for o in doc.Objects:
    if o.TypeId in ("App::DocumentObjectGroup", "App::Part"):
        for ch in o.Group:
            lo = ch.LinkedObject if ch.TypeId == "App::Link" else ch
            if o.TypeId == "App::DocumentObjectGroup" and not _is_sub(ch) and (source_of(lo) is not None or any(source_of(x) for x in getattr(lo, "Group", []))): bad.append(ch.Name + " in " + o.Name)   # a part (or holder) in a plain group
print("moved:", moved, "parts in containers:", sum(len(doc.getObject("Sub_" + n).Group) for c, f, n in SUBS), "bad:", bad)
# GUI: every container shown (Space on a container hides / shows exactly that subsystem)
for c, f, n in SUBS:
    doc.getObject("Sub_" + n).ViewObject.Visibility = True
grp.ViewObject.Visibility = True
