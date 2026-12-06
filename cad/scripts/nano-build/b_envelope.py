"""Jetson Nano 2 GB dev kit (P3541): simplified ENVELOPE solid from the NVIDIA STEP. HEADLESS (~30 s):

  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/scripts/nano-build/b_envelope.py

Needs the full-model cache from a_import_brep.py (cad/vendor/brep/jetson-nano-2gb.brep + .json). The full model is a
measurement source only; it is NOT put in rice-bot.FCStd (owner, 2026-12-01). The envelope IS the JetsonNano object's
shape (pi-build/c_swap_envelopes.py replaces the Shape, keeping the object and its placement).

Envelope = ONE solid, in the STEP's native frame (mm; carrier PCB underside Z = 0, PCB X -4..96, Y -17..62, ports on
the -Y edge, components +Z):
  - carrier PCB: the vendor board outline (top face outer wire, R0.6 corners) x its thickness (1.57), with the
    4 mounting holes cut at the measured centres / diameters (cylindrical faces through the PCB);
  - one box per significant feature = the bounding box of the vendor solids of that feature (GROUPS below; the STEP
    part number is matched in the solid label or its parent path). A feature that goes through the PCB gets two boxes
    (material above / below the PCB underside), so the standoff clearance under the board stays real. Nothing is
    estimated.
  - Not in the envelope: parts below ~2 mm (passives, silk, pads), and the USB 3.0 Type-A connector, which the v1.1
    model lacks (only its footprint); it is a separate PLACEHOLDER keep-out in the master model.
Writes cad/vendor/brep/jetson-nano-2gb-envelope.brep and prints the face count, the holes and the box list.
Optional: RB_NANO_STL=1 also writes a decimated STL of the full model to cad/vendor/jetson-nano-2gb/ (visual reference).
"""
import json, os
import FreeCAD as App, Part
V = App.Vector
ROOT = "/home/kevin/projects/rice-bot"
FULL = ROOT + "/cad/vendor/brep/jetson-nano-2gb"
OUT = ROOT + "/cad/vendor/brep/jetson-nano-2gb-envelope.brep"
full = Part.read(FULL + ".brep")
recs = json.load(open(FULL + ".json"))
sol = full.Solids
pcb = sol[0]                                   # 600-13542-BASE-A02 (carrier PCB)
assert "600-13542-BASE" in recs[0]["label"]
t_pcb = pcb.BoundBox.ZLength

# feature -> STEP part numbers (vendor solids whose label / parent path contain one of them)
GROUPS = [
    ("module (SO-DIMM + P3448 module + standoffs)", ["080-1656", "142-63448", "155-0746", "PORG_LEAF"], None),
    ("heatsink (+ its screws)", ["110-0111", "155-0717"], None),
    ("module standoff/screw at X 12 (through the PCB)", ["155-0754-000", "155-0754-002"], None),
    ("module standoff/screw at X 76 (through the PCB)", ["155-0754-001", "155-0754-003"], None),
    ("USB-C power", ["064-0473"], None),
    ("HDMI", ["074-0259"], None),
    ("USB 2.0 Type-A x2 (stacked)", ["064-0476"], None),
    ("RJ45 Ethernet", ["065-0743"], None),
    ("USB micro-B", ["064-0472"], None),
    ("40-pin header", ["074-0221"], None),
    ("CSI camera connector J5", ["080-1669"], None),
    ("capacitor 032-1441 #1", ["032-1441-000_1"], None),
    ("capacitor 032-1441 #2", ["032-1441-000_001"], None),
    ("part 064-0400 (vertical, behind the RJ45)", ["064-0400"], None),
    ("header 074-0239 (+Y edge)", ["074-0239"], None),
    ("microSD socket 220-0146 (underside)", ["220-0146"], None),
]

def members(keys, zsel):
    out = []
    for r in recs[1:]:
        txt = r["label"] + " " + " ".join(r["path"])
        if not any(k in txt for k in keys): continue
        if zsel is not None:
            c = (r["bb"][2] + r["bb"][5]) / 2
            if zsel[0] is not None and c < zsel[0]: continue
            if zsel[1] is not None and c > zsel[1]: continue
        out.append(r)
    return out

# 2026-12-01 (late): a feature that goes through the PCB (header pins, module standoff screws, connector pegs) gets
# two boxes: the bbox of its material above the PCB underside (Z 0) and the bbox of its material below (pin tails,
# screw ends), so the standoff posts under the board keep their real clearance (one box carried the housing footprint
# under the board: posts 0.20 from it instead of 0.97 from the real pins).
BIG = 500.0
BELOW = Part.makeBox(2 * BIG, 2 * BIG, BIG, V(-BIG, -BIG, -BIG))
ABOVE = Part.makeBox(2 * BIG, 2 * BIG, BIG, V(-BIG, -BIG, 0))
def bbox_of(shapes):
    bbs = [q.BoundBox for q in shapes]
    return [min(b.XMin for b in bbs), min(b.YMin for b in bbs), min(b.ZMin for b in bbs),
            max(b.XMax for b in bbs), max(b.YMax for b in bbs), max(b.ZMax for b in bbs)]
def split(m):
    shapes = [sol[r["i"]] for r in m]
    b = bbox_of(shapes)
    if not (b[2] < -1e-3 and b[5] > 1e-3):
        return [("", shapes)]
    up, dn = [], []
    for s in shapes:
        if s.BoundBox.ZMin >= -1e-6: up.append(s)
        elif s.BoundBox.ZMax <= 1e-6: dn.append(s)
        else:
            a = s.common(ABOVE); c = s.common(BELOW)
            if a.Volume > 1e-9: up.append(a)
            if c.Volume > 1e-9: dn.append(c)
    return [(" (above PCB underside)", up), (" (below PCB underside)", dn)]

boxes, report = [], []
for name, keys, zsel in GROUPS:
    m = members(keys, zsel)
    assert m, name
    for side, part in split(m):
        b = bbox_of(part)
        # parts seated on solder paste float 0.08 off the PCB in the STEP (CSI J5 on top, microSD socket below): touch it
        if -0.2 < b[5] < 0: b[5] = 0.0
        if t_pcb < b[2] < t_pcb + 0.2: b[2] = t_pcb
        boxes.append(Part.makeBox(b[3] - b[0], b[4] - b[1], b[5] - b[2], V(b[0], b[1], b[2])))
        report.append((name + side, len(m), b))

# PCB from the vendor outline + measured mounting holes (cylinders through the PCB, Ø >= 2.5)
top = [f for f in pcb.Faces if f.Surface.TypeId == "Part::GeomPlane" and abs(f.BoundBox.ZMin - t_pcb) < 1e-3][0]
board = Part.Face(top.OuterWire).extrude(V(0, 0, -t_pcb))
holes = {}
for f in pcb.Faces:
    s = f.Surface
    if s.TypeId == "Part::GeomCylinder" and abs(abs(s.Axis.z) - 1) < 1e-6 and 2 * s.Radius >= 2.5:
        holes[(round(s.Center.x, 3), round(s.Center.y, 3))] = round(2 * s.Radius, 3)
# carrier mounting holes = the 4 Ø2.75 holes on the outer rectangle (the other Ø2.75 pair at Y 58.5 holds the module
# standoffs, the Ø3.25 pair are the RJ45 pegs: both are covered by their part boxes)
mount = []
for k in sorted(holes):
    if abs(holes[k] - 2.75) < 0.01 and min(abs(k[1] - 0.0), abs(k[1] - 58.0)) < 0.01:
        mount.append(k)
print("holes >= 2.5:", holes)
assert len(mount) == 4, mount
for (x, y) in mount:
    board = board.cut(Part.makeCylinder(holes[(x, y)] / 2, t_pcb + 2, V(x, y, -1)))

env = board.fuse(boxes).removeSplitter()
# keep the mounting holes open through any box that covers them (none should; checked here)
for (x, y) in mount:
    env = env.cut(Part.makeCylinder(holes[(x, y)] / 2, t_pcb + 2, V(x, y, -1)))
env = env.removeSplitter()
print("solids", len(env.Solids), "valid", env.isValid(), [round(s.Volume, 1) for s in env.Solids])
assert len(env.Solids) == 1 and env.isValid()
env = env.Solids[0]
env.exportBrep(OUT)
pb = pcb.BoundBox
print("PCB %.2f x %.2f x %.2f, X %.2f..%.2f Y %.2f..%.2f" % (pb.XLength, pb.YLength, t_pcb, pb.XMin, pb.XMax, pb.YMin, pb.YMax))
for (x, y) in mount: print("mount hole (%.3f, %.3f) d %.3f" % (x, y, holes[(x, y)]))
for n, k, b in report: print("%-68s %3d solids  X %7.2f..%7.2f  Y %7.2f..%7.2f  Z %6.2f..%6.2f" % (n, k, b[0], b[3], b[1], b[4], b[2], b[5]))
print("envelope: faces %d, volume %.0f mm3, bbox %s" % (len(env.Faces), env.Volume, env.BoundBox))
print("full model: %d solids, %d faces" % (len(sol), len(full.Faces)))
if os.environ.get("RB_NANO_STL"):
    import Mesh, MeshPart
    m = MeshPart.meshFromShape(Shape=full, LinearDeflection=0.2, AngularDeflection=0.5)
    m.write(ROOT + "/cad/vendor/jetson-nano-2gb/jetson-nano-2gb-full-reference.stl")
    print("STL facets", m.CountFacets)
