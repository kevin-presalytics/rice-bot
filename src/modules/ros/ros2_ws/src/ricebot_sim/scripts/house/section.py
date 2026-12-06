import os, sys
import FreeCAD as App, Part
out = open("/tmp/claude-1000/house/section.txt", "w"); sys.stdout = out
doc = App.openDocument("/tmp/claude-1000/house/house.FCStd")
FF = 2705.1
Z = FF + 50
skip = {"BuildingPart", "BuildingPart002", "BuildingPart003", "ElevationBuildingShape", "Roof", "GableRoof_Front"}
svg = []
xs, ys = [], []
items = []
for o in doc.Objects:
    if o.Name in skip or not hasattr(o, "Shape") or o.Shape.isNull() or not o.Shape.Solids:
        continue
    bb = o.Shape.BoundBox
    if not (bb.ZMin <= Z <= bb.ZMax):
        continue
    sec = o.Shape.slice(App.Vector(0, 0, 1), Z)
    if not sec:
        continue
    items.append(o)
    print(f"{o.Name:36s} {o.Label:40s} solids={len(o.Shape.Solids)} wires={len(sec)}")
    col = "#000" if "Wall" in o.TypeId or o.Name.startswith("Wall") else ("#c60" if "Door" in o.Label or "Window" in o.Name else "#06c")
    for w in sec:
        pts = w.discretize(Deflection=5)
        d = "M " + " L ".join(f"{p.x:.0f},{-p.y:.0f}" for p in pts)
        svg.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="25"/>')
    c = o.Shape.BoundBox.Center
    svg.append(f'<text x="{c.x:.0f}" y="{-c.y:.0f}" font-size="160" fill="#a00">{o.Label[:24]}</text>')
# exterior wall volume check
w = doc.getObject("Wall001")
print("ext wall solids", len(w.Shape.Solids), "volume m3", w.Shape.Volume / 1e9)
open("/tmp/claude-1000/house/section.svg", "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1000 -8500 20000 9500" width="2400" height="1140">'
    f'<rect x="-1000" y="-8500" width="20000" height="9500" fill="white"/>' + "".join(svg) + "</svg>")
out.close(); os._exit(0)
