import FreeCAD as App
import os, sys
out = open("/tmp/claude-1000/house/list.txt", "w")
sys.stdout = out
doc = App.openDocument("/tmp/claude-1000/house/house.FCStd")
print("objects:", len(doc.Objects))
for o in doc.Objects:
    if not hasattr(o, "Shape") or o.Shape.isNull():
        continue
    bb = o.Shape.BoundBox
    if bb.ZMax < 2600 or bb.ZMin > 3200:   # roughly the first-floor band (FF at 2705)
        continue
    vis = getattr(o, "Visibility", None)
    print(f"{o.Name:34s} {o.TypeId:22s} {o.Label[:40]:40s} vis={vis} X {bb.XMin:8.0f}..{bb.XMax:8.0f} Y {bb.YMin:7.0f}..{bb.YMax:7.0f} Z {bb.ZMin:6.0f}..{bb.ZMax:6.0f}")
out.close()
os._exit(0)
