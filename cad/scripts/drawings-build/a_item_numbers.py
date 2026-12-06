# Step 2: stable item numbers on every BOM line (property group "BOM": ItemNo, PartName, Qty, BomRef).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
n = 0
def tag(o, item, name, qty, ref):
    global n
    add_prop(o, "App::PropertyString", "ItemNo", "BOM", item)
    add_prop(o, "App::PropertyString", "PartName", "BOM", name)
    add_prop(o, "App::PropertyInteger", "Qty", "BOM", qty)
    add_prop(o, "App::PropertyString", "BomRef", "BOM", ref)
    n += 1
for i, nm in enumerate(PRINTED):
    tag(doc.getObject(nm), "P%02d" % (i + 1), nm, 1, "7.1")
for item, name, qty, ref, src, objs, units, note in BOUGHT + HARDWARE:
    for nm in objs:
        tag(doc.getObject(nm), item, name, qty, ref)
# the right drive unit is a Link of the left one: it stands for one unit of each drive item
tag(doc.DriveUnit_R, "B13 B14 B15 H06", "Right drive unit (link of DriveUnit_L: motor, hub, wheel, 4 screw heads)", 1, "4.1 4.2")
doc.recompute()
missing = [o.Name for o in doc.Objects if "MassSource" in o.PropertiesList and "ItemNo" not in o.PropertiesList]
print("tagged", n, "objects; Physics components without ItemNo:", missing)
