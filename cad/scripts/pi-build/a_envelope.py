"""Raspberry Pi 4B: simplified ENVELOPE solid from the detailed vendor model. HEADLESS (~5 s):

  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/scripts/pi-build/a_envelope.py

Source: cad/vendor/brep/raspberry-pi-4b.brep (BREP cache of cad/vendor/raspberry-pi-4b.step, FreeCAD-library community
model). The cache is a compound of 89 solids + 1978 loose face shells (the micro-HDMI jacks and part of the USB 3.0
stack exist only as shells). The full model is a measurement source only; it is NOT put in rice-bot.FCStd (owner,
2026-12-01).

Frames: the vendor model has the PCB in its XZ plane. The script works in the BOARD frame = the native frame turned by
the same rotation as the RaspberryPi4B object (yaw -90, pitch 0, roll 90): X 0..56 across the board (X 0 = the
USB-C / micro-HDMI / audio edge), Y -85..0 along it (USB / Ethernet end at -Y), Z up, PCB top Z 0, PCB underside
-1.6, mounting pads -1.7. The envelope is turned back into the NATIVE frame before it is written, so it drops into
the object's existing placement unchanged.

Envelope = ONE solid:
  - PCB: the vendor board outline (outer wire of the PCB top face) from Z -1.7 (underside pads, they sit on the
    standoffs) to 0, with the 4 mounting holes cut at the measured centres / diameter (cylindrical faces of the PCB);
  - one box per significant feature = the bounding box of the vendor solids / shells of that feature (FEATURES below:
    a window on the member's bounding-box CENTRE + the kind of member). A feature that goes through the PCB (header
    pins, jack pegs) gets two boxes: the bbox of its material above the PCB underside and the bbox of its material below
    (the pin tails), so the standoff clearance under the board stays real. Nothing is estimated.
  - Not in the envelope: parts below ~2 mm other than the chips listed (passives, pads, silk).
Writes cad/vendor/brep/raspberry-pi-4b-envelope.brep and prints the face count, the holes and the box list.
"""
import FreeCAD as App, Part
V = App.Vector
ROOT = "/home/kevin/projects/rice-bot"
FULL = ROOT + "/cad/vendor/brep/raspberry-pi-4b.brep"
OUT = ROOT + "/cad/vendor/brep/raspberry-pi-4b-envelope.brep"
ROT = App.Rotation(-90, 0, 90)                 # = RaspberryPi4B.Placement.Rotation (native -> board frame)
M = App.Matrix(ROT.toMatrix())

full = Part.read(FULL)
kids = full.childShapes()
board = []                                     # (index, type, shape in the board frame)
for i, c in enumerate(kids):
    t = c.copy(); t.transformShape(M)
    board.append((i, c.ShapeType, t))
pcb = board[0][2]
assert board[0][1] == "Solid" and abs(pcb.BoundBox.XLength - 56) < 0.01 and abs(pcb.BoundBox.YLength - 85) < 0.01

# feature -> (member kind, window on the member bbox centre: X0, X1, Y0, Y1, Z0, Z1)
FEATURES = [
    ("RJ45 Ethernet",                       "Solid", (36, 56, -90, -70, -5, 20)),
    ("USB 2.0 Type-A x2 (stacked, X 9)",    "Solid", (0, 18, -90, -60, -5, 20)),
    ("USB 3.0 Type-A x2 (stacked, X 27)",   "Any",   (18.5, 35.5, -90, -69, -5, 20)),
    ("40-pin GPIO header",                  "Solid", (49, 56, -60, -6, -5, 15)),
    ("PoE header (2 x 2)",                  "Solid", (43, 49.5, -65, -58, -5, 15)),
    ("CSI camera connector",                "Solid", (0, 23, -49.5, -43, -1, 6)),
    ("DSI display connector",               "Solid", (16, 40, -7, -1, -1, 6)),
    ("micro-HDMI 0 (Y -26)",                "Shell", (-2, 7, -31, -21, -1, 4)),
    ("micro-HDMI 1 (Y -39.5)",              "Shell", (-2, 7, -45, -34.5, -1, 4)),
    ("audio jack",                          "Solid", (-3, 13, -58, -50, -2, 7)),
    ("USB-C power",                         "Solid", (-2, 7, -16, -6, -1, 4)),
    ("SoC BCM2711 (+ lid)",                 "Solid", (25, 40.5, -37, -21, -0.1, 3)),
    ("RAM",                                 "Solid", (25, 40, -50, -39.5, -0.1, 1)),
    ("chip 13 x 11 (X 42.6, Y -12)",        "Solid", (36, 49.5, -18, -6, -0.1, 2)),
    ("chip 8.8 x 8.8 (USB controller)",     "Solid", (19, 29, -64.5, -54.5, -0.1, 1)),
    ("chip 6.8 x 6.8 (Ethernet PHY)",       "Solid", (34, 42, -62.5, -54.5, -0.1, 1.2)),
    ("microSD socket (underside)",          "Solid", (21.5, 34.5, -13, -4.5, -3.2, -1.5)),
    ("microSD card (underside)",            "Solid", (22, 34, -4, 2, -2.9, -1.8)),
]

def ctr(b): return ((b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2)
def inwin(b, w):
    c = ctr(b)
    return w[0] <= c[0] <= w[1] and w[2] <= c[1] <= w[3] and w[4] <= c[2] <= w[5]

# Through-hole parts (headers, jacks, the USB/Ethernet pegs) cross the PCB: one box would carry the housing footprint
# under the board, where only the pin tails are (and the standoff posts stand). So a feature that crosses the PCB
# underside Z_CUT gets two boxes: the bbox of its material above Z_CUT and the bbox of its material below.
Z_CUT = -1.6                                   # PCB underside (board frame)
BIG = 500.0
BELOW = Part.makeBox(2 * BIG, 2 * BIG, BIG, V(-BIG, -BIG, Z_CUT - BIG))
ABOVE = Part.makeBox(2 * BIG, 2 * BIG, BIG, V(-BIG, -BIG, Z_CUT))
def bbox_of(shapes):
    bbs = [q.BoundBox for q in shapes]
    return [min(b.XMin for b in bbs), min(b.YMin for b in bbs), min(b.ZMin for b in bbs),
            max(b.XMax for b in bbs), max(b.YMax for b in bbs), max(b.ZMax for b in bbs)]
def split(mem):
    b = bbox_of([s for _, s in mem])
    if not (b[2] < Z_CUT - 1e-3 and b[5] > Z_CUT + 1e-3):
        return [("", [s for _, s in mem])]
    up, dn = [], []
    for _, s in mem:
        if s.BoundBox.ZMin >= Z_CUT - 1e-6: up.append(s)
        elif s.BoundBox.ZMax <= Z_CUT + 1e-6: dn.append(s)
        else:
            a = s.common(ABOVE); c = s.common(BELOW)
            if a.Faces: up.append(a)
            if c.Faces: dn.append(c)
    return [(" (above PCB underside)", up), (" (below PCB underside)", dn)]

used, boxes, report = {}, [], []
for name, kind, w in FEATURES:
    mem = [(i, s) for i, t, s in board[1:] if (kind == "Any" or t == kind) and inwin(s.BoundBox, w)]
    assert mem, name
    for i, _ in mem:
        assert i not in used, (name, i, used[i])
        used[i] = name
    for side, part in split(mem):
        b = bbox_of(part)
        if -0.05 < b[2] < 0.05: b[2] = 0.0     # chips seated on the PCB top: touch it
        boxes.append(Part.makeBox(b[3] - b[0], b[4] - b[1], b[5] - b[2], V(b[0], b[1], b[2])))
        report.append((name + side, len(mem), b))

# what is left out: every unassigned member, with its size (should all be small: passives, pads)
left = [(i, s.BoundBox) for i, t, s in board[1:] if i not in used]
big = [(i, bb) for i, bb in left if max(bb.XLength, bb.YLength) >= 2.0 and (bb.ZMax > 0.6 or bb.ZMin < -2.2)]
print("unassigned members: %d, of which >= 2 mm and > 0.6 mm proud: %d %s" % (len(left), len(big), big[:10]))

# PCB: vendor outline (outer wire of the top face, Z 0) from the pad underside -1.7 to the top 0; measured holes
top = [f for f in pcb.Faces if f.Surface.TypeId == "Part::GeomPlane" and abs(f.BoundBox.ZMin) < 1e-3
       and abs(f.BoundBox.ZMax) < 1e-3 and f.Area > 3000]
assert len(top) == 1, [(f.Area) for f in top]
z_pad = pcb.BoundBox.ZMin                      # -1.7
outline = Part.Face(top[0].OuterWire)
slab = outline.extrude(V(0, 0, z_pad))
holes = {}
for f in pcb.Faces:
    s = f.Surface
    if s.TypeId == "Part::GeomCylinder" and abs(abs(s.Axis.z) - 1) < 1e-6 and 2.5 <= 2 * s.Radius <= 3.0:
        holes[(round(s.Center.x, 3), round(s.Center.y, 3))] = round(2 * s.Radius, 3)
print("PCB holes 2.5..3.0:", holes)
assert len(holes) == 4, holes
env = slab.fuse(boxes).removeSplitter()
for (x, y), d in holes.items():
    env = env.cut(Part.makeCylinder(d / 2, 30, V(x, y, -15)))   # keep the holes open through any box
env = env.removeSplitter()
print("solids", len(env.Solids), "valid", env.isValid(), [round(s.Volume, 1) for s in env.Solids])
assert len(env.Solids) == 1 and env.isValid()
env = env.Solids[0]

pb = pcb.BoundBox
print("PCB outline %.2f x %.2f, pads/PCB underside %.2f, X %.2f..%.2f Y %.2f..%.2f" % (pb.XLength, pb.YLength, z_pad, pb.XMin, pb.XMax, pb.YMin, pb.YMax))
xs = sorted({k[0] for k in holes}); ys = sorted({k[1] for k in holes})
print("hole pattern %.3f x %.3f; hole centres %s" % (xs[-1] - xs[0], ys[-1] - ys[0], sorted(holes)))
for n, k, b in report:
    print("%-58s %4d members  X %6.2f..%6.2f  Y %7.2f..%7.2f  Z %6.2f..%6.2f" % (n, k, b[0], b[3], b[1], b[4], b[2], b[5]))
print("envelope (board frame): faces %d, volume %.0f mm3, bbox %s" % (len(env.Faces), env.Volume, env.BoundBox))

native = env.copy(); native.transformShape(M.inverse(), True)     # copy=True: bake the rotation into the geometry
assert native.Placement.isIdentity(), native.Placement               # (no shape Location in the BREP)
native.exportBrep(OUT)
print("written", OUT, "native bbox", native.BoundBox)
print("full model: %d solids, %d shells, %d faces" % (len(full.Solids), len(kids) - len(full.Solids), len(full.Faces)))
