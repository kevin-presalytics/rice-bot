"""Full-assembly pairwise interference check (headless).

Run:  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/scripts/full_interference.py
Env:  RB_DOC (default cad/rice-bot.FCStd), RB_TOL (mm^3, default 1.0)

Components = every solid-bearing object that is visible in the saved default view
(cad/macros/ricebot_views.json "baseline"), excluding KeepOuts, Reference, Construction,
datums, sketches and groups. Objects inside App::Part containers / Links (drive units,
camera) are taken with their global placement. Every pair whose bounding boxes overlap is
tested with a boolean common; volume > RB_TOL is reported.

Writes cad/interference-report.md and cad/interference-report.csv.
"""
import csv
import json
import os
import time

import FreeCAD as App
import Part

ROOT = "/home/kevin/projects/rice-bot"
DOC = os.environ.get("RB_DOC", os.path.join(ROOT, "cad/rice-bot.FCStd"))
TOL = float(os.environ.get("RB_TOL", "1.0"))
EXCL_GROUPS = {"KeepOuts", "Reference", "Construction", "_Exploded_TEMP", "Exploded_Assembly"}
SKIP_TYPES = ("Sketcher::", "PartDesign::Plane", "PartDesign::Line", "PartDesign::Point",
              "PartDesign::CoordinateSystem", "App::Origin", "App::Plane", "App::Line",
              "App::DocumentObjectGroup", "Spreadsheet::", "TechDraw::", "PartDesign::ShapeBinder",
              "PartDesign::SubShapeBinder")

doc = App.openDocument(DOC)
doc.recompute()
base = json.load(open(os.path.join(ROOT, "cad/macros/ricebot_views.json")))["baseline"]


def group_path(o):
    path, cur, seen = [], o, set()
    while cur is not None and cur.Name not in seen:
        seen.add(cur.Name)
        parents = [p for p in cur.InList if p.isDerivedFrom("App::DocumentObjectGroup")
                   or p.isDerivedFrom("App::Part")]
        cur = parents[0] if parents else None
        if cur is not None:
            path.append(cur.Label)
    return path


def visible(o, path_objs):
    if not base.get(o.Name, False):
        return False
    return all(base.get(p.Name, True) for p in path_objs)


comps = []
containers = [o for o in doc.Objects if o.isDerivedFrom("App::Part") and not o.isDerivedFrom("PartDesign::Body")]
inside_container = set()
for c in containers:
    for ch in c.Group:
        inside_container.add(ch.Name)

for o in doc.Objects:
    if o.TypeId.startswith(SKIP_TYPES) or o.isDerivedFrom("App::Part"):
        continue
    if o.Name in inside_container:
        continue  # handled via container below
    # skip PartDesign features inside bodies (the Body carries the shape)
    if o.isDerivedFrom("PartDesign::Feature") and not o.isDerivedFrom("PartDesign::Body"):
        continue
    if not hasattr(o, "Shape") or o.Shape.isNull() or not o.Shape.Solids:
        continue
    gp = group_path(o)
    if EXCL_GROUPS & set(gp):
        continue
    if not base.get(o.Name, False):
        continue
    if o.isDerivedFrom("App::Link"):
        continue  # links to containers handled below
    comps.append((o.Label, "/".join(reversed(gp)), o.Shape.copy()))


def add_container(top, sub_prefix, label_suffix, gp):
    tgt = top.getLinkedObject(True)
    for ch in tgt.Group:
        if ch.TypeId.startswith(SKIP_TYPES) or not base.get(ch.Name, False):
            continue
        if not hasattr(ch, "Shape") or ch.Shape.isNull() or not ch.Shape.Solids:
            continue
        try:
            s = Part.getShape(top, sub_prefix + ch.Name + ".", needSubElement=True, transform=True)
        except Exception:
            continue
        if s.isNull() or not s.Solids:
            continue
        comps.append((ch.Label + label_suffix, gp, s))


for c in containers:
    gp = group_path(c)
    if EXCL_GROUPS & set(gp) or not base.get(c.Name, False):
        continue
    add_container(c, "", "", "/".join(reversed(gp)) + "/" + c.Label)
for lk in [o for o in doc.Objects if o.isDerivedFrom("App::Link")]:
    tgt = lk.getLinkedObject(True)
    if not tgt.isDerivedFrom("App::Part"):
        continue
    gp = group_path(lk)
    if EXCL_GROUPS & set(gp) or not base.get(lk.Name, False):
        continue
    add_container(lk, "", " [" + lk.Label + "]", "/".join(reversed(gp)) + "/" + lk.Label)

print("components:", len(comps))
t0 = time.time()
hits, checked = [], 0
for i in range(len(comps)):
    ni, gi, si = comps[i]
    bi = si.BoundBox
    for j in range(i + 1, len(comps)):
        nj, gj, sj = comps[j]
        if not bi.intersect(sj.BoundBox):
            continue
        checked += 1
        try:
            v = si.common(sj).Volume
        except Exception as e:
            hits.append((ni, gi, nj, gj, -1.0, "boolean failed: %s" % e))
            continue
        if v > TOL:
            hits.append((ni, gi, nj, gj, round(v, 2), ""))
hits.sort(key=lambda h: -h[4])
dt = time.time() - t0
print("bbox-overlapping pairs checked:", checked, "in %.0f s" % dt)
print("interferences > %.1f mm3: %d" % (TOL, len([h for h in hits if h[4] > 0])))
for h in hits:
    print("  %-34s %-34s %10s  %s" % (h[0], h[2], h[4], h[5]))

with open(os.path.join(ROOT, "cad/interference-report.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["part_a", "group_a", "part_b", "group_b", "volume_mm3", "note"])
    w.writerows(hits)
with open(os.path.join(ROOT, "cad/interference-report.md"), "w") as f:
    f.write("# Full-assembly interference report\n\n")
    f.write("Generated by `cad/scripts/full_interference.py` on `%s`.\n\n" % os.path.basename(DOC))
    f.write("- Components checked: %d (everything visible in the default view, excluding keep-outs/reference/construction)\n" % len(comps))
    f.write("- Pairs with overlapping bounding boxes (boolean-tested): %d\n" % checked)
    f.write("- Tolerance: %.1f mm³\n- Interferences found: %d\n\n" % (TOL, len(hits)))
    if hits:
        f.write("| Part A | Group A | Part B | Group B | Overlap (mm³) | Note |\n|---|---|---|---|---|---|\n")
        for h in hits:
            f.write("| %s | %s | %s | %s | %s | %s |\n" % h)
print("report written")
