# Stage 2b: Duct (socket over the nozzle spigot, riser, R10 bend, run over the battery, outlet flange at the bin).
# Side profiles are fully constrained XZ sketches (arcs + lines) padded / pocketed symmetric about Y = 0.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/b_plate_E.py").read())
import math
grp_v = doc.getObject("Printed_Vacuum")

def profile(s, verts, edges):
    """verts: name -> (x_expr, z_expr) or None (point fixed by an arc + H/V line).
    edges: list of ('L', a, b) or ('A', a, b, cx, cz, r) with the arc running CCW from a to b."""
    P = {}
    for n, xy in verts.items():   # ("free", x, z) = initial position only (fixed by its arc + an H/V line)
        P[n] = V(ev(E(xy[-2])), ev(E(xy[-1])), 0)
    gi = {}; ends = {}
    for k, e in enumerate(edges):
        if e[0] == "L":
            g = s.addGeometry(Part.LineSegment(P[e[1]], P[e[2]]))
            ends[e[1], k] = (g, 1); ends[e[2], k] = (g, 2)
        else:
            _, a, b_, cx, cz, r = e
            C = V(ev(E(cx)), ev(E(cz)), 0); R = ev(E(r))
            a0 = math.atan2(P[a].y - C.y, P[a].x - C.x); a1 = math.atan2(P[b_].y - C.y, P[b_].x - C.x)
            while a1 <= a0: a1 += 2 * math.pi
            g = s.addGeometry(Part.ArcOfCircle(Part.Circle(C, V(0, 0, 1), R), a0, a1))
            ends[a, k] = (g, 1); ends[b_, k] = (g, 2)
            dim(s, "Radius", (g,), E(r))     # centre fixed by the two tangent H/V lines (a fillet)
        gi[k] = g
    # coincidences between consecutive edges
    for n in verts:
        es = [(k, v) for (m, k), v in ends.items() if m == n]
        if len(es) == 2:
            (g1, p1), (g2, p2) = es[0][1], es[1][1]
            isarc = any(edges[k][0] == "A" for k, _ in es)
            s.addConstraint(Sketcher.Constraint("Tangent" if isarc else "Coincident", g1, p1, g2, p2))
    arcpts = {e[1] for e in edges if e[0] == "A"} | {e[2] for e in edges if e[0] == "A"}
    placed = set()
    for k, e in enumerate(edges):
        if e[0] != "L": continue
        a, b_ = e[1], e[2]
        if a in arcpts or b_ in arcpts:
            horiz = abs(P[a].y - P[b_].y) < 1e-6
            s.addConstraint(Sketcher.Constraint("Horizontal" if horiz else "Vertical", gi[k]))
    for n, xy in verts.items():
        if xy[0] != "free" and n not in arcpts and n not in placed:
            (g, p) = [v for (m, k), v in ends.items() if m == n][0]
            place(s, g, p, E(xy[0]), E(xy[1])); placed.add(n)
    return P

old = doc.getObject("Duct")
if old:
    old.removeObjectsFromDocument(); doc.removeObject("Duct")
b = body("Duct", grp_v, "Printed PETG duct: socket over the Nozzle spigot, riser between the encoders, R10 bend, "
         "50 x 7 run over the battery, outlet flange sealing on the bin front wall through a 1.5 mm gasket")
xz = origin_plane(b, "XZ_Plane")
XC = "riser_x - riser_in_d / 2 - duct_bend_r"; ZC = "duct_bottom + duct_wall - duct_bend_r"
XR0, XR1 = "riser_x - riser_in_d / 2", "riser_x + riser_in_d / 2"
ZJ, ZS = "joint_z", "joint_z + spigot_len"
s = sketch(b, "DuctSideSketch", xz)
profile(s, {"A": (XR0 + " - 2 * duct_wall - fit_clear", ZJ), "B": (XR1 + " + 2 * duct_wall + fit_clear", ZJ),
            "C": (XR1 + " + 2 * duct_wall + fit_clear", ZS), "D": (XR1 + " + duct_wall", ZS), "E": ("free", XR1 + " + duct_wall", ZC), "F": ("free", XC, "duct_top"),
            "G": ("bin_x_front + gasket_t", "duct_top"), "H": ("bin_x_front + gasket_t", "duct_bottom"), "I": ("free", XC, "duct_bottom"), "J": ("free", XR0 + " - duct_wall", ZC),
            "K": (XR0 + " - duct_wall", ZS), "L": (XR0 + " - 2 * duct_wall - fit_clear", ZS)},
        [("L", "A", "B"), ("L", "B", "C"), ("L", "C", "D"), ("L", "D", "E"), ("A", "E", "F", XC, ZC, "duct_bend_r + riser_in_d + duct_wall"),
         ("L", "F", "G"), ("L", "G", "H"), ("L", "H", "I"), ("A", "J", "I", XC, ZC, "duct_bend_r - duct_wall"), ("L", "J", "K"),
         ("L", "K", "L"), ("L", "L", "A")])
f = pad(b, "DuctBody", s, E("duct_out_w")); f.SideType = "Symmetric"
# outlet flange (seal face for the gasket on the bin front wall)
pO = datum(b, "OutletFace", "YZ_Plane", E("bin_x_front + gasket_t"))
s = sketch(b, "OutletFlangeSketch", pO)
rect2(s, E("-duct_out_w / 2"), E("duct_out_w / 2"), E("duct_bottom - duct_wall"), E("duct_top"))
pad(b, "OutletFlange", s, E("2 * duct_wall"))
# air passage
s = sketch(b, "PassageSketch", xz)
profile(s, {"P1": (XR0, ZS + " - 1"), "P2": (XR1, ZS + " - 1"), "P3": ("free", XR1, ZC), "P4": ("free", XC, "duct_top - duct_wall"),
            "P5": ("bin_x_front - 1", "duct_top - duct_wall"), "P6": ("bin_x_front - 1", "duct_bottom + duct_wall"), "P7": ("free", XC, "duct_bottom + duct_wall"), "P8": ("free", XR0, ZC)},
        [("L", "P1", "P2"), ("L", "P2", "P3"), ("A", "P3", "P4", XC, ZC, "duct_bend_r + riser_in_d"), ("L", "P4", "P5"),
         ("L", "P5", "P6"), ("L", "P6", "P7"), ("A", "P8", "P7", XC, ZC, "duct_bend_r"), ("L", "P8", "P1")])
f = pocket(b, "Passage", s, E("duct_in_w")); f.SideType = "Symmetric"
# socket for the nozzle spigot
pJ = datum(b, "JointZ", "XY_Plane", E("joint_z"))
s = sketch(b, "SocketSketch", pJ)
rect2(s, E(XR0 + " - duct_wall - fit_clear"), E(XR1 + " + duct_wall + fit_clear"), E("-(duct_in_w / 2 + duct_wall + fit_clear)"), E("duct_in_w / 2 + duct_wall + fit_clear"))
pocket(b, "Socket", s, E("spigot_len"), reversed=True)
doc.recompute()
printed_physics(b)
doc.recompute()
print(b.Name, "valid", b.Shape.isValid(), "solids", len(b.Shape.Solids), "vol cm3 %.1f" % (b.Shape.Volume / 1000), b.Shape.BoundBox, "issues", check_body(b))
for o in b.Group:
    if o.TypeId == "Sketcher::SketchObject": print(o.Name, o.solve(), o.FullyConstrained, len(o.Constraints))
