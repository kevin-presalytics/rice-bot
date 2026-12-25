"""Cross-subsystem contacts measured on the model: every pair of solids in DIFFERENT subsystems whose minimum distance is <= GAP mm
(0 = touching: a mounting face or a seat; > 0 = close fit). Writes cad/out/alt-carriers/build/interfaces-geom.json. Headless or GUI:
  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/alt-carriers/scripts/sub_geom.py   (about 1-2 min)
"""
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import os
exec(open(os.environ.get("RB_CARRIERS", RB_WT + "/cad/alt-carriers") + "/scripts/sub_lib.py").read())
import time
GAP = 2.0; TOUCH = 0.05
doc = getdoc(); M = load_manifest()
C = comps(doc); t0 = time.time(); out = []; n = 0
for i in range(len(C)):
    ka, ha, sa = C[i]; ca = M["solids"][ka]["subsystem"]
    bi = sa.BoundBox; bi.enlarge(GAP)
    for j in range(i + 1, len(C)):
        kb, hb, sb = C[j]; cb = M["solids"][kb]["subsystem"]
        if ca == cb or not bi.intersect(sb.BoundBox): continue
        n += 1
        try:
            d, pts, info = sa.distToShape(sb)
        except Exception:
            continue
        if d <= GAP:
            p = pts[0][0] if pts else sa.BoundBox.Center
            out.append({"a": ka, "b": kb, "sa": ca, "sb": cb, "dist": round(d, 3), "at": [round(p.x, 1), round(p.y, 1), round(p.z, 1)]})
json.dump(out, open(ROOT + "/../out/alt-carriers/build/interfaces-geom.json", "w"), indent=0)
print("pairs measured", n, "close/touching", len(out), "touching", sum(1 for o in out if o["dist"] <= TOUCH), "%.0f s" % (time.time() - t0))
