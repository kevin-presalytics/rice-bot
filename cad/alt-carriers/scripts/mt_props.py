"""Model-tree step 3 (ADR 0015): give every solid of the carriers model the properties PartSource / Subsystem / Verified (group "Part").

GUI session (the model must be open, RB_DOC/RB_WT set as in cad/scripts/regen.py), then save it yourself:
  python3 tools/fc.py cad/alt-carriers/scripts/mt_props.py
Idempotent. Reads only existing data: subassemblies.json (subsystem), printlib.printed_parts() and bom_items_sl.py (BOM item type
P / B / H), each object's Label2 / MassSource / Datasheet and the BOM source / note text. Moves and deletes nothing.

PartSource (named PartSource on ALL parts, not Source: Part::Mirroring already owns a property Source = the mirrored object, so one name for all)
           printed | bought | hardware | assumed-envelope
             printed            = a PartDesign Body / Part::Mirroring (the printed parts of the old Printed/ tree)
             hardware           = BOM item H.. (screw heads, springs)
             bought             = BOM item B.. whose size comes from a vendor model or datasheet (Verified)
             assumed-envelope   = BOM item B.. that is only a stand-in: the text says ASSUMED / PLACEHOLDER / approx / not chosen ...
Verified   True only for a vendor STEP model or a datasheet size (Label2 "Vendor STEP ...", or the BOM note "vendor model"; the lidar
           also has the datasheet). Printed parts: False (their size is our own design, not a datasheet value; see the report).
Subsystem  CHS DRV VAC PWR ELE SEN, from subassemblies.json.
Children of the drive unit seen through DriveUnit_R (keys Name@DriveUnit_R) are the same document objects as the _L children: they
inherit. The holders DriveUnit_L / DriveUnit_R / Camera_IMX219 carry no properties (they hold no solid of their own).
"""
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]
import re
exec(open(RB_WT + "/cad/alt-carriers/scripts/sub_lib.py").read())
doc = getdoc(); M = load_manifest()
assert os.path.realpath(doc.FileName).startswith(os.path.realpath(RB_WT) + "/"), doc.FileName
exec(open(RB_WT + "/cad/alt-carriers/scripts/printlib.py").read())
exec(open(RB_WT + "/cad/alt-carriers/scripts/bom_items_sl.py").read())

SOURCES = ["printed", "bought", "hardware", "assumed-envelope"]
SUBSYS = ["CHS", "DRV", "VAC", "PWR", "ELE", "SEN"]
printed = set(o.Name for o in printed_parts())
item_of, item_txt = {}, {}
for it, nm, q, ref, src, objs, units, note in BOUGHT + HARDWARE:
    for x in objs:
        assert x not in item_of, x
        item_of[x] = it; item_txt[x] = src + " | " + note
EVID = re.compile(r"ASSUMED|PLACEHOLDER|approx|not chosen|unverified|not fixed|PROPOSED|not weighed|verify", re.I)
VENDOR = re.compile(r"vendor STEP|vendor model", re.I)
decided, ambiguous = {}, []
keys = [k for k in M["solids"] if "@" not in k]
for n in keys:
    o = doc.getObject(n); sub = M["solids"][n]["subsystem"]
    txt = " | ".join([o.Label2, str(getattr(o, "MassSource", "")), str(getattr(o, "Datasheet", "")), item_txt.get(n, "")])
    if n in printed:
        src, ver, why = "printed", False, ""
    elif item_of.get(n, "?")[0] == "H":
        src, ver, why = "hardware", False, "hardware item %s: dimensions are a placeholder or a standard head, not a datasheet value" % item_of[n]
    elif item_of.get(n, "?")[0] == "B":
        ver = bool(VENDOR.search(o.Label2 + " | " + item_txt.get(n, ""))) and not re.search(r"ASSUMED|PLACEHOLDER", re.sub(r"\w*PLACEHOLDER\w*", "", o.Label2))   # a keep-out NAME with PLACEHOLDER (Jetson USB 3.0) is not an assumption of this envelope
        why = ""
        if ver: src = "bought"
        else:
            src = "assumed-envelope"
            if not EVID.search(txt): why = "no explicit ASSUMED/approx text on the object or its BOM row; stand-in by the section 13 table (approx)"
    else:
        raise AssertionError("no BOM item for " + n)
    decided[n] = (src, sub, ver)
    if why: ambiguous.append((n, src, ver, why))

# the keys with @ must give the same subsystem as the object they show
for k, v in M["solids"].items():
    if "@" in k: assert decided[k.split("@")[0]][1] == v["subsystem"], k

def addprop(o, typ, name, doc_):
    if name not in o.PropertiesList: o.addProperty(typ, name, "Part", doc_)
def srcname(o):
    """The property is PartSource on every part (Part::Mirroring owns Source = the mirrored object; one name for all, ADR 0015)."""
    return "PartSource"
for n, (src, sub, ver) in decided.items():
    o = doc.getObject(n); SN = srcname(o)
    addprop(o, "App::PropertyEnumeration", SN, "where the part comes from; assumed-envelope = stand-in whose size is only assumed")
    addprop(o, "App::PropertyEnumeration", "Subsystem", "subassembly: CHS chassis, DRV drivetrain, VAC vacuum, PWR power, ELE electronics, SEN sensing")
    addprop(o, "App::PropertyBool", "Verified", "True only if the dimensions come from a datasheet or a vendor model")
    if list(o.getEnumerationsOfProperty(SN) or []) != SOURCES: setattr(o, SN, SOURCES)
    if list(o.getEnumerationsOfProperty("Subsystem") or []) != SUBSYS: o.Subsystem = SUBSYS
    setattr(o, SN, src); o.Subsystem = sub; o.Verified = ver
doc.recompute()
from collections import Counter
print("objects", len(decided), Counter(v[0] for v in decided.values()), Counter(v[1] for v in decided.values()), "verified", sum(v[2] for v in decided.values()))
print("AMBIGUOUS", ambiguous)
print("VERIFIED", sorted(n for n, v in decided.items() if v[2]))
