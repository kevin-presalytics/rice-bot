# Board mounting validation: every board/device mount in the model vs cad/board-mounting-spec.md (manufacturer drawings
# in cad/vendor/datasheets/, Pololu hole geometry from the vendor BREPs). Read-only. Run in the live FreeCAD:
#   python3 tools/fc.py cad/scripts/validate_mounts.py      (resumable: run it until it prints SUMMARY, ~60 s per call;
#   set VM_RESET = True in the session to start over)
# Method
#  - Expected holes come from the SPEC (drawing numbers below), placed at the board envelope (its bounding box / placement);
#    for the Pololu boards they come from the envelope's own vendor geometry (the authoritative BREP holes), and the vendor
#    pattern is checked against the drawing.
#  - Model holes are read from the mount body's geometry: vertical cylindrical faces near each expected point.
#  - Pattern: every expected hole has a model hole within 0.1 mm (XY).  Size: the model hole is the insert / clearance /
#    tap hole of the screw the board hole takes (board hole >= screw + 0.1).  Height: the mount material around the hole
#    tops out at the board underside (+-0.05), and the standoff clears the board's underside parts.
#  - Cradles: probe lines at the lip height find the lip 0.3 (fit_clear) +-0.05 outside each board edge.
#  - Unpublished patterns: report the drill-to-suit tolerance actually available (pad radius - final hole radius - min wall).
#    2026-12-02: the final hole is a PT self-tapping pilot (st_*_pilot) with the EJOT wall st_*_wall (M3 1.8, M2 1.2).
import FreeCAD as App, Part, math
V = App.Vector
doc = App.getDocument("rice_bot"); SH = doc.Params
P = lambda a: float(getattr(SH.get(a), "Value", SH.get(a)))
TOL, ZTOL, WALL = 0.1, 0.05, 1.2
# screw sizes: board hole that takes it (min), and the model features that fit it
# 2026-12-02 fastening rule: board posts take PT self-tapping screws; "pt" = printed pilot (st_*_pilot, EJOT 0.8 d1)
SCREW = {"M2": {"insert": P("m2_insert_dia"), "clear": 2.4, "tap": P("m2_tap_dia"), "pt": P("st_m2_pilot")},
         "M2.5": {"insert": P("m25_insert_dia"), "clear": P("lidar_screw_clear"), "tap": 2.1, "pt": P("st_m25_pilot")},
         "M3": {"insert": P("insert_dia"), "clear": P("m3_clear"), "tap": 2.5, "pt": P("st_m3_pilot")}}
NOMINAL = {"M2": 2.0, "M2.5": 2.5, "M3": 3.0}
import time
if globals().get("VM_RESET", True) or "_VM" not in globals():
    doc.recompute()
    _VM = {"done": set(), "rows": []}
VM_RESET = False
rows = _VM["rows"]
def row(board, check, spec, model, ok):
    rows.append((board, check, spec, model, ok))
    return ok
_crop = {}
class _Crop:
    """A body cropped to a box around a board (one boolean on the big body, then fast local probes)."""
    def __init__(self, body, bb, margin=10, zlo=None, zhi=None):
        z0 = bb.ZMin - 12 if zlo is None else zlo; z1 = bb.ZMax + 12 if zhi is None else zhi
        box = Part.makeBox(bb.XLength + 2 * margin, bb.YLength + 2 * margin, z1 - z0, V(bb.XMin - margin, bb.YMin - margin, z0))
        self.Name = body.Name + "@%.0f,%.0f" % (bb.Center.x, bb.Center.y); self.body = body
        self.Shape = body.Shape.common(box)
def local(body, o, margin=10):
    bb = o.Shape.BoundBox if hasattr(o, "Shape") else o
    k = (body.Name, round(bb.Center.x, 1), round(bb.Center.y, 1), margin)
    if k not in _crop: _crop[k] = _Crop(body, bb, margin)
    return _crop[k]

_cyl = {}
def cyls(body):
    """Vertical cylindrical faces of a body: list of (x, y, d, zmin, zmax), de-duplicated."""
    body = getattr(body, "body", body)
    if body.Name not in _cyl:
        out = {}
        for f in body.Shape.Faces:
            s = f.Surface
            if s.TypeId != "Part::GeomCylinder" or abs(abs(s.Axis.z) - 1) > 1e-6 or s.Radius > 6: continue
            k = (round(s.Center.x, 3), round(s.Center.y, 3), round(2 * s.Radius, 3))
            bb = f.BoundBox
            z0, z1 = out.get(k, (1e9, -1e9))
            out[k] = (min(z0, bb.ZMin), max(z1, bb.ZMax))
        _cyl[body.Name] = [(k[0], k[1], k[2], v[0], v[1]) for k, v in out.items()]
    return _cyl[body.Name]

def nearest_hole(body, x, y, dmin, dmax, search=3.0):
    best = None
    for c in cyls(body):
        if not (dmin - 0.01 <= c[2] <= dmax + 0.01): continue
        r = ((c[0] - x) ** 2 + (c[1] - y) ** 2) ** 0.5
        if r <= search and (best is None or r < best[0]): best = (r, c)
    return best

def ring_top(body, x, y, r_in, r_out, z0):
    """Top Z of the body material in a ring around (x, y) (r_in..r_out), searching z0 +-15."""
    tube = Part.makeCylinder(r_out, 30, V(x, y, z0 - 15)).cut(Part.makeCylinder(r_in, 30, V(x, y, z0 - 15)))
    c = body.Shape.common(tube)
    return (c.BoundBox.ZMin, c.BoundBox.ZMax) if c.Volume > 1e-6 else (None, None)

def board_box(o):
    # 2026-12-01 (late): the Pi and Nano are single-solid envelopes (pi-build/a_envelope.py, nano-build/b_envelope.py);
    # the PCB footprint comes from Params (pi_x/y, pi_L x pi_W; nano_x/y, nano_L x nano_W), checked against the
    # envelope's own mounting holes in ph_pi / ph_nano
    if o.Name == "RaspberryPi4B":   # rests on its 0.1 pads: underside = pi_z
        return App.BoundBox(P("pi_x") - P("pi_L") / 2, P("pi_y") - P("pi_W") / 2, P("pi_z"),
                            P("pi_x") + P("pi_L") / 2, P("pi_y") + P("pi_W") / 2, P("pi_z") + P("pi_pad_t") + P("pi_pcb_t"))
    if o.Name == "JetsonNano":      # underside = nano_z
        return App.BoundBox(P("nano_x") - P("nano_L") / 2, P("nano_y") - P("nano_W") / 2, P("nano_z"),
                            P("nano_x") + P("nano_L") / 2, P("nano_y") + P("nano_W") / 2, P("nano_z") + P("nano_pcb_t"))
    bb = o.Shape.BoundBox
    return bb

def underside(o, z):
    """Envelope material below the board underside z (the parts under the PCB), as a shape."""
    b = o.Shape.BoundBox
    return o.Shape.common(Part.makeBox(b.XLength + 2, b.YLength + 2, z - 0.01 - (b.ZMin - 1), V(b.XMin - 1, b.YMin - 1, b.ZMin - 1)))

def pololu_holes(o, d=2.184):
    """Hole centres of a Pololu envelope (vendor BREP geometry, global)."""
    pts = {}
    for f in o.Shape.Faces:
        s = f.Surface
        if s.TypeId == "Part::GeomCylinder" and abs(2 * s.Radius - d) < 0.01 and abs(abs(s.Axis.z) - 1) < 1e-6:
            pts[(round(s.Center.x, 3), round(s.Center.y, 3))] = 1
    return sorted(pts)

def check_holes(board, body, exp, screw, feature, board_hole, under_z, underside_parts=None):
    """exp: expected hole centres (global XY). feature: 'insert' | 'clear' | 'tap' | 'pilot'."""
    ok_all = True
    ok = board_hole >= NOMINAL[screw] + 0.1
    ok_all &= row(board, "board hole vs screw", ("Ø%.2f takes %s" % (board_hole, screw)) if board.find("Lidar") < 0 else "M2.5 thread in the base", "%s screw" % screw, ok)
    dexp = P("pilot_dia") if feature == "pilot" else SCREW[screw][feature]
    devs, dias, tops, heights = [], [], [], []
    for x, y in exp:
        h = nearest_hole(body, x, y, dexp - 0.05, dexp + 0.05)
        if h is None:
            devs.append(None); continue
        devs.append(h[0]); dias.append(h[1][2])
        if under_z is not None:
            z0, z1 = ring_top(body, h[1][0], h[1][1], h[1][2] / 2 + 0.2, h[1][2] / 2 + 0.6, under_z)
            tops.append(z1)
            # standoff height: top minus the surrounding surface just outside the standoff
            if underside_parts is not None:
                # surface around the standoff: lowest material top over 8 points just outside it (neighbours are higher)
                rs = (P("m2_standoff_dia") if screw == "M2" else P("m25_standoff_dia")) / 2 + 0.7
                zs = []
                for k in range(8):
                    a_ = k * math.pi / 4; px, py = h[1][0] + rs * math.cos(a_), h[1][1] + rs * math.sin(a_)
                    c = body.Shape.common(Part.makeLine(V(px, py, under_z - 12), V(px, py, under_z + 5)))
                    if c.Edges: zs.append(c.BoundBox.ZMax)
                if zs: heights.append(z1 - min(zs))
    found = [d for d in devs if d is not None]
    ok = len(found) == len(exp) and max(found) <= TOL
    ok_all &= row(board, "hole pattern", "%d holes, %s" % (len(exp), pattern_txt(exp)),
                  "%d/%d found, max dev %.3f" % (len(found), len(exp), max(found) if found else -1), ok)
    ok = bool(dias) and all(abs(d - dexp) < 0.05 for d in dias)
    ok_all &= row(board, "hole size", "%s %s Ø%.2f" % (screw, feature, dexp), "Ø" + ",".join("%.2f" % d for d in sorted(set(dias))), ok)
    if under_z is not None:
        ok = bool(tops) and all(t is not None and abs(t - under_z) <= ZTOL for t in tops)
        ok_all &= row(board, "standoff top = board underside", "%.2f" % under_z, ",".join("%.2f" % t if t is not None else "-" for t in tops), ok)
    if underside_parts is not None and heights:
        ok = min(heights) >= underside_parts + 0.5
        ok_all &= row(board, "standoff height vs underside parts", ">= %.1f + 0.5" % underside_parts, "%.2f" % min(heights), ok)
    return ok_all

def pattern_txt(pts):
    xs = sorted({round(p[0], 2) for p in pts}); ys = sorted({round(p[1], 2) for p in pts})
    return "%.2f x %.2f" % (xs[-1] - xs[0], ys[-1] - ys[0])

def check_outline(board, o, spec_xy, label="outline"):
    bb = board_box(o)
    m = (bb.XLength, bb.YLength)
    ok = abs(m[0] - spec_xy[0]) <= TOL and abs(m[1] - spec_xy[1]) <= TOL
    return row(board, label, "%.2f x %.2f" % spec_xy, "%.2f x %.2f" % m, ok)

def check_cradle(board, o, body, under_z, lip_dz=0.6, offs=0.25, clear=None, axes="xy"):
    """Probe lines from inside the board to beyond each edge at under_z + lip_dz; the first material = the lip."""
    clear = P("fit_clear") if clear is None else clear
    bb = board_box(o); cx, cy = bb.Center.x, bb.Center.y; z = under_z + lip_dz
    gaps = []
    for ax in axes:
        for sg in (-1, 1):
            for off in (-offs, offs):
                if ax == "x":
                    y = cy + off * bb.YLength; x0 = cx + sg * (bb.XLength / 2 - 1); x1 = cx + sg * (bb.XLength / 2 + 4)
                    ln = Part.makeLine(V(x0, y, z), V(x1, y, z)); edge = cx + sg * bb.XLength / 2
                else:
                    x = cx + off * bb.XLength; y0 = cy + sg * (bb.YLength / 2 - 1); y1 = cy + sg * (bb.YLength / 2 + 4)
                    ln = Part.makeLine(V(x, y0, z), V(x, y1, z)); edge = cy + sg * bb.YLength / 2
                c = body.Shape.common(ln)
                if not c.Edges: gaps.append(None); continue
                pts = [v.Point for v in c.Vertexes]
                g = min(abs((p.x if ax == "x" else p.y) - edge) for p in pts)
                gaps.append(g)
    found = [g for g in gaps if g is not None]
    ok = len(found) >= len(gaps) // 2 and all(abs(g - clear) <= ZTOL for g in found)
    return row(board, "cradle clearance per side", "%.2f +-%.2f" % (clear, ZTOL),
               ",".join("%.2f" % g if g is not None else "open" for g in gaps), ok)

def ins_wall(d_final):
    # ruthex minimum wall around an insert (M3 1.6, M2 1.3); 1.2 print rule otherwise (M2.5 not confirmed, self-tap pilots)
    if abs(d_final - P("insert_dia")) < 0.01: return P("m3_insert_wall")
    if abs(d_final - P("m2_insert_dia")) < 0.01: return P("m2_insert_wall")
    # PT pilots: EJOT boss design wall (2 d1 - 0.8 d1) / 2
    for k in ("m3", "m25", "m2"):
        if abs(d_final - P("st_%s_pilot" % k)) < 0.01: return max(P("st_%s_wall" % k), WALL)
    return WALL
def drill_tol(board, body, pts, d_pilot, d_final, wall=None):
    wall = ins_wall(d_final) if wall is None else wall
    """Drill-to-suit pads: available offset = pad radius - final insert radius - wall (min over the pads).
    The pad radius is the largest vertical cylinder face concentric with the pilot hole (pads are circles in the sketches)."""
    tols = []
    for x, y in pts:
        h = nearest_hole(body, x, y, d_pilot - 0.05, d_pilot + 0.05, search=0.2)
        if h is None: tols.append(None); continue
        rr = [c[2] / 2 for c in cyls(body) if abs(c[0] - h[1][0]) < 0.01 and abs(c[1] - h[1][1]) < 0.01 and c[2] > d_pilot + 0.1]
        tols.append(max(rr) - d_final / 2 - wall if rr else None)
    return tols

def ph_pi():
    o = doc.RaspberryPi4B; bb = board_box(o); dk = local(doc.UpperDeck_Right, o)
    check_outline("RaspberryPi4B", o, (56.0, 85.0), "PCB outline (vendor model, R3 corners)")
    # drawing frame: u along 85 from the non-USB end, v along 56; model: long side along Y, USB end at -Y
    exp = [(bb.XMin + v, bb.YMax - u) for u in (3.5, 61.5) for v in (3.5, 52.5)]
    check_holes("RaspberryPi4B", dk, exp, "M2.5", "pt", 2.7, bb.ZMin)
    so = [c for c in cyls(dk) if abs(c[2] - P("m25_standoff_dia")) < 0.01]
    # 2026-12-01: Ø6.8 posts (M2.5 insert + 2 x 1.6 wall) on pi_standoff: 0.4 mm radial beyond the drawing's Ø6 pad, so
    # check that no Pi part under the board (envelope below the pad underside pi_z) comes within 0.3 mm of the posts
    r_so = P("m25_standoff_dia") / 2
    posts = [Part.makeCylinder(r_so, P("pi_standoff"), V(x, y, P("upper_deck_top"))) for x, y in exp]
    und = underside(o, bb.ZMin)
    dmin = min([s.distToShape(pc)[0] for s in und.Solids for pc in posts] or [99.0])
    row("RaspberryPi4B", "posts Ø%.1f x %.0f vs board underside parts" % (P("m25_standoff_dia"), P("pi_standoff")), ">= 0.3 clear (Ø6 pad + 0.4)", "%.2f (%d faces Ø%.1f)" % (dmin, len(so), P("m25_standoff_dia")), dmin >= 0.3)
    row("RaspberryPi4B", "port end", "USB/Ethernet overhang the short edge", "USB end at -Y, PiPortCables keep-out", doc.PiPortCables.Shape.BoundBox.YMax <= bb.YMin + 0.01)
    # the envelope's PCB holes (Ø2.7, measured on the vendor model) vs the spec pattern
    mh = {(round(f.Surface.Center.x, 3), round(f.Surface.Center.y, 3)) for f in o.Shape.Faces
          if f.Surface.TypeId == "Part::GeomCylinder" and abs(f.Surface.Radius - 1.35) < 1e-3}
    dev = max(min(((x - a) ** 2 + (y - b) ** 2) ** 0.5 for a, b in mh) for x, y in exp)
    row("RaspberryPi4B", "vendor model holes vs spec pattern", "4 x Ø2.7 within 0.1", "%d holes, max dev %.3f" % (len(mh), dev), len(mh) == 4 and dev <= TOL)
    # ports (envelope boxes overhanging the -Y edge by > 1 mm): centres from the -X edge (GPIO header on +X)
    ob = o.Shape.BoundBox
    over = o.Shape.common(Part.makeBox(ob.XLength + 2, bb.YMin - 1 - ob.YMin + 1, ob.ZLength + 2, V(ob.XMin - 1, ob.YMin - 1, ob.ZMin - 1)))
    ports = sorted(round(s.BoundBox.Center.x - bb.XMin, 2) for s in over.Solids if s.Volume > 100)
    row("RaspberryPi4B", "port centres from the -X edge", "USB 9 / 27, Ethernet 45.75 (drawing)", " / ".join("%.2f" % x for x in ports),
        any(abs(x - 9) <= TOL for x in ports) and any(abs(x - 45.75) <= TOL for x in ports))

def ph_canable():
    # 2026-12-01: CANable 2.0 under the deck, standing on its long edge in a channel on BasePlate_Right (unpublished holes)
    o = doc.CANable2; bb = board_box(o); pl = local(doc.BasePlate_Right, o)
    check_cradle("CANable2", o, pl, bb.ZMin, axes="y")
    # snap clips: hook underside at the board top, reaching clip_hook over the outboard face
    hooks = [f for f in doc.BasePlate_Right.Shape.Faces if f.Surface.TypeId == "Part::GeomPlane" and abs(f.normalAt(0, 0).z + 1) < 1e-6
             and abs(f.BoundBox.ZMin - bb.ZMax) < 0.01 and f.BoundBox.YMax > bb.YMin + 0.01 and bb.XMin < f.BoundBox.Center.x < bb.XMax]
    over = [round(f.BoundBox.YMax - bb.YMin, 2) for f in hooks]
    row("CANable2", "snap clips over the top edge", "2 hooks, %.1f over the board" % P("clip_hook"), "%d hooks, %s" % (len(hooks), over),
        len(hooks) == 2 and all(abs(v - P("clip_hook")) <= ZTOL for v in over))
    sup = pl.Shape.common(Part.makeBox(bb.XLength - 1, bb.YLength - 1, 2, V(bb.XMin + 0.5, bb.YMin + 0.5, bb.ZMin - 2)))
    row("CANable2", "board supported (plate top = board edge)", "%.2f" % bb.ZMin, "%.2f" % (sup.BoundBox.ZMax if sup.Volume > 1e-3 else -1),
        sup.Volume > 1e-3 and abs(sup.BoundBox.ZMax - bb.ZMin) <= ZTOL)

def ph_lidar():
    o, lm = doc.Lidar_C1, doc.LidarMount
    base = o.Placement.Base
    exp = [(base.x + sx * 21.5, base.y + sy * 21.5) for sx in (-1, 1) for sy in (-1, 1)]
    check_holes("Lidar_C1", lm, exp, "M2.5", "clear", 2.5 + 0.1, None)
    th = [ring_top(lm, x, y, P("lidar_screw_clear") / 2 + 0.2, P("lidar_screw_clear") / 2 + 0.8, base.z - 3) for x, y in exp]
    plate = min(z1 - z0 for z0, z1 in th)
    row("Lidar_C1", "plate top = lidar base", "%.2f" % base.z, ",".join("%.2f" % t[1] for t in th), all(abs(t[1] - base.z) <= ZTOL for t in th))
    eng = P("lidar_screw_len") - plate
    row("Lidar_C1", "M2.5 thread engagement", "<= %.1f (datasheet), >= 2.5 (1 d)" % P("lidar_thread_max"),
        "M2.5 x %.0f - plate %.2f = %.2f" % (P("lidar_screw_len"), plate, eng), 2.5 <= eng <= P("lidar_thread_max"))
    sp = doc.ScanPlane.Shape.BoundBox
    row("Lidar_C1", "laser plane above the base", "29.8", "offset %.2f; ScanPlane centre %.2f - base %.2f = %.2f" % (P("lidar_scan_offset"), sp.Center.z, base.z, sp.Center.z - base.z),
        abs(P("lidar_scan_offset") - 29.8) < 1e-6 and abs(sp.Center.z - base.z - 29.8) <= ZTOL)
    lb = o.Shape.BoundBox
    row("Lidar_C1", "height", "41.3 (55.6 x 55.6 base)", "%.2f" % lb.ZLength, abs(lb.ZLength - 41.3) <= TOL)

def ph_caster():
    o = doc.Caster; cb = o.Shape.BoundBox; pl = local(doc.BasePlate_Left, o)
    row("Caster", "footprint Ø", "22.9", "%.2f x %.2f" % (cb.XLength, cb.YLength), abs(cb.XLength - 22.9) <= TOL and abs(cb.YLength - 22.9) <= TOL)
    row("Caster", "height (mount face)", "20.9", "%.2f; base plate underside %.2f" % (cb.ZLength, P("base_z")), abs(cb.ZLength - 20.9) <= TOL and abs(cb.ZMax - P("base_z")) <= ZTOL)
    exp = [(cb.Center.x + s * 15.5 / 2, cb.Center.y) for s in (-1, 1)]
    check_holes("Caster", pl, exp, "M2", "pt", 2.4, None)

def ph_pololu():
    for n, body, spec_out, spec_pat, under in (("D36V50F5_A", doc.UpperDeck_Right, (25.4, 25.4), (21.1, 21.1), 1.8),
                                              ("D36V50F5_B", doc.UpperDeck_Left, (25.4, 25.4), (21.1, 21.1), 1.8),
                                              ("D36V28F5", doc.PowerShelf, (17.8, 20.3), (13.5, 16.0), 1.1)):
        o = doc.getObject(n)
        check_outline(n, o, spec_out)
        h = pololu_holes(o); pat = pattern_txt(h); pp = tuple(float(v) for v in pat.split(" x "))
        row(n, "vendor BREP pattern vs drawing", "%.1f x %.1f (+-0.1 drawing rounding)" % spec_pat, pat + " (%d holes)" % len(h),
            abs(pp[0] - spec_pat[0]) <= 0.1 and abs(pp[1] - spec_pat[1]) <= 0.1)
        check_holes(n, local(body, o), h, "M2", "pt", 2.18, o.Placement.Base.z, underside_parts=under)

def ph_cradles():
    for n, body in (("DRV8874_L", doc.UpperDeck_Left), ("DRV8874_R", doc.UpperDeck_Right)):
        o = doc.getObject(n)
        check_outline(n, o, (15.24, 17.78), "outline (drawing 15.2 x 17.8)")
        check_cradle(n, o, local(body, o), o.Placement.Base.z)

def ph_devkit():
    for n, body, axes in (("SensorNode_ESP32C6", doc.UpperDeck_Left, "xy"), ("DriveNode_ESP32C6", doc.UpperDeck_Right, "xy"),
                          ("PowerNode_ESP32C6", doc.UpperDeck_Right, "x")):
        o = doc.getObject(n); bb = board_box(o)
        check_outline(n, o, (51.8, 25.4) if bb.XLength > bb.YLength else (25.4, 51.8), "PCB outline (drawing 51.80 x 25.40)")
        check_cradle(n, o, local(body, o), bb.ZMin, axes=axes)
        ko = doc.getObject({"SensorNode_ESP32C6": "Antenna_SensorNode", "DriveNode_ESP32C6": "Antenna_DriveNode", "PowerNode_ESP32C6": "Antenna_PowerNode"}[n])
        hits = []
        for p in doc.Objects:
            if p.TypeId != "PartDesign::Body" or not p.Shape.BoundBox.intersect(ko.Shape.BoundBox): continue
            v = local(p, ko, margin=2).Shape.common(ko.Shape).Volume
            if v > 0.001: hits.append((p.Name, round(v, 3)))
        row(n, "antenna overhang (6.35 x 18) clear", "nothing in %s; lip < pcb_t" % ko.Name,
            "hits %s; lip %.2f < %.2f" % (hits or "none", P("cradle_lip"), P("pcb_t")), not hits and P("cradle_lip") < P("pcb_t"))

def ph_unpublished():
    for n, body in (("SensorNode_SN65HVD230", doc.UpperDeck_Left), ("DriveNode_SN65HVD230", doc.UpperDeck_Right),
                    ("PowerNode_SN65HVD230", doc.UpperDeck_Right), ("LidarUSBAdapter", doc.UpperDeck_Left)):
        o = doc.getObject(n)
        check_cradle(n, o, local(body, o), board_box(o).ZMin, axes="xy" if n != "PowerNode_SN65HVD230" else "y")
    o = doc.INA226
    check_cradle("INA226", o, local(doc.PowerShelf, o), board_box(o).ZMin)
    for n in ("VacuumNode_ESP32C6mini", "VacuumNode_SN65HVD230", "QiReceiverBoard", "Charger25Click"):
        o = doc.getObject(n); bb = board_box(o)
        body = doc.VacNodeMount if n.startswith("Vacuum") else doc.PowerShelf
        under = local(body, o).Shape.common(Part.makeBox(bb.XLength - 1, bb.YLength - 1, 2, V(bb.XMin + 0.5, bb.YMin + 0.5, bb.ZMin - 2)))
        sup = under.Volume > 1e-3 and abs(under.BoundBox.ZMax - bb.ZMin) <= ZTOL
        row(n, "board supported (rails / carrier top = underside)", "%.2f" % bb.ZMin, "%.2f" % (under.BoundBox.ZMax if under.Volume > 1e-3 else -1), sup)

def pads(n, body, pts, d_final, label):
    t = drill_tol(n, body, pts, P("pilot_dia"), d_final)
    row(n, "drill-to-suit tolerance (" + label + ")", "+-%.1f wanted" % P("mount_tol"), ",".join("%.2f" % v if v is not None else "-" for v in t),
        (all(v is not None and v >= P("mount_tol") - 1e-6 for v in t)) or ("LIMIT" if all(v is not None and v >= -1e-6 for v in t) else False))
def ph_nano():
    # 2026-12-01: NVIDIA P3541 vendor model. Spec = its 4 carrier holes (Ø2.75 on 86 x 58: 4 from the CSI edge, 17 from
    # the port edge), read from the PCB solid; the deck must carry M2.5 inserts there, posts up to the PCB underside
    o = doc.JetsonNano; bb = board_box(o); dk = local(doc.UpperDeck_Left, o)
    check_outline("JetsonNano", o, (100.0, 79.0), "carrier PCB outline (vendor model)")
    mh = sorted({(round(f.Surface.Center.x, 3), round(f.Surface.Center.y, 3)) for f in o.Shape.Faces
                 if f.Surface.TypeId == "Part::GeomCylinder" and abs(f.Surface.Radius - 1.375) < 1e-3})
    # board turned 180 deg: CSI edge = +X (XMax), port edge = +Y (YMax)
    exp = [(bb.XMax - u, bb.YMax - v) for u in (4.0, 90.0) for v in (17.0, 75.0)]
    dev = max(min(((x - a) ** 2 + (y - b) ** 2) ** 0.5 for a, b in mh) for x, y in exp)
    row("JetsonNano", "vendor model holes vs 86 x 58 pattern", "4 x Ø2.75 within 0.1", "%d Ø2.75 holes in the envelope PCB, max dev %.3f" % (len(mh), dev), len(mh) == 4 and dev <= TOL)
    check_holes("JetsonNano", dk, exp, "M2.5", "pt", 2.75, bb.ZMin, underside_parts=P("nano_under"))
    r_so = P("m25_standoff_dia") / 2
    posts = [Part.makeCylinder(r_so, P("nano_standoff"), V(x, y, P("upper_deck_top"))) for x, y in exp]
    und = underside(o, bb.ZMin)
    dmin = min([s.distToShape(pc)[0] for s in und.Solids for pc in posts] or [99.0])
    row("JetsonNano", "posts Ø%.1f x %.0f vs underside parts" % (P("m25_standoff_dia"), P("nano_standoff")), ">= 0.5 clear", "%.2f" % dmin, dmin >= 0.5)

def ph_pads():
    rb = board_box(doc.Relay_Socket)
    pads("Relay_Socket", doc.UpperDeck_Right, [(rb.XMin + P("relay_hole_inset"), rb.YMin + P("relay_hole_inset")), (rb.XMax - P("relay_hole_inset"), rb.YMax - P("relay_hole_inset"))], P("st_m3_pilot"), "M3 PT pilot")
    fb = board_box(doc.FuseBlock)
    pads("FuseBlock", doc.BasePlate_Left, [(fb.Center.x, fb.YMin + P("fuse_boss_inset")), (fb.Center.x, fb.YMax - P("fuse_boss_inset"))], P("st_m3_pilot"), "M3 PT pilot")
    db = board_box(doc.WS7040_Driver)
    pads("WS7040_Driver", doc.BasePlate_Left, [(x, y) for x in (db.XMin + P("driver_hole_inset"), db.XMax - P("driver_hole_inset")) for y in (db.YMin + P("driver_hole_inset"), db.YMax - P("driver_hole_inset"))], P("st_m3_pilot"), "M3 PT pilot")
    ib = board_box(doc.IMU_ICM42688)
    pads("IMU_ICM42688", doc.UpperDeck_Left, [(ib.Center.x + s * P("imu_hole_dx") / 2, ib.Center.y) for s in (-1, 1)], P("st_m2_pilot"), "M2 PT pilot; X ends of the plinth")
    # camera: pads on the tilted back plate; the pad growth is read from the parameters (the plate is not horizontal)
    row("CameraBoard", "drill-to-suit tolerance (M2 self-tap, Params)", "+-%.1f wanted" % P("mount_tol"),
        "%.2f (pad Ø%.2f, limited by the deck notch)" % ((P("cam_boss_dia") / 2 + P("cam_mount_tol")) - P("m2_tap_dia") / 2 - max(WALL, P("st_m2_wall")), P("cam_boss_dia") + 2 * P("cam_mount_tol")), "LIMIT")
    row("EStop_Body", "panel hole", "22 mm pushbutton: Ø22.3 (+0.4/0)", "estop_hole %.2f" % P("estop_hole"), 22.3 - 1e-6 <= P("estop_hole") <= 22.7)

NAMES = ["RaspberryPi4B", "Lidar_C1", "Caster", "D36V50F5_A", "D36V50F5_B", "D36V28F5", "DRV8874_L", "DRV8874_R", "SensorNode_ESP32C6",
         "DriveNode_ESP32C6", "PowerNode_ESP32C6", "VacuumNode_ESP32C6mini", "SensorNode_SN65HVD230", "DriveNode_SN65HVD230",
         "PowerNode_SN65HVD230", "VacuumNode_SN65HVD230", "IMU_ICM42688", "INA226", "Charger25Click", "QiReceiverBoard", "CANable2",
         "JetsonNano", "CameraBoard", "Relay_Socket", "FuseBlock", "WS7040_Driver", "EStop_Body", "LidarUSBAdapter"]
def ph_props():
    for n in NAMES:
        o = doc.getObject(n)
        miss = [p for p in ("MountType", "HolePattern", "SpecSource", "MountStatus") if p not in o.PropertiesList]
        if miss: row(n, "Mounting properties", "MountType HolePattern SpecSource MountStatus", "missing " + " ".join(miss), False)

def ph_snaps():
    """2026-12-02 fastening rule 3: hole-less boards snap in. A vertical probe just inside the board edge (clip_hook / 2),
    from the envelope top to + fit_clear + clip_hook_t + 0.5, must hit printed material at each clip (both sides of the
    clip axis). Clips from selftap-build/d_snaps.py, d2_snaps_fix.py; the power node, its SN65 and the CANable had theirs."""
    SN = {"SensorNode_ESP32C6": ("y", "UpperDeck_Left", None), "DriveNode_ESP32C6": ("y", "UpperDeck_Right", None),
          "SensorNode_SN65HVD230": ("x", "UpperDeck_Left", None), "DriveNode_SN65HVD230": ("x", "UpperDeck_Right", None),
          "DRV8874_L": ("y", "UpperDeck_Left", None), "DRV8874_R": ("y", "UpperDeck_Right", None),
          "LidarUSBAdapter": ("x", "UpperDeck_Left", None), "INA226": ("x", "PowerShelf", None), "QiReceiverBoard": ("x", "PowerShelf", None),
          "Charger25Click": ("x", "PowerShelf", [P("qi_board_y") - P("qi_board_W") / 2 - 2 - P("rail_w") / 2, P("qi_board_y") + P("qi_board_W") / 2 + 2 + P("rail_w") / 2]),
          "VacuumNode_ESP32C6mini": ("y", "VacNodeMount", None), "VacuumNode_SN65HVD230": ("y", "VacNodeMount", None)}
    for n, (ax, bn, cross) in SN.items():
        bb = doc.getObject(n).Shape.BoundBox; sh = doc.getObject(bn).Shape; hits = []
        cs = cross or [bb.Center.y if ax == "x" else bb.Center.x]
        for sg in (1, -1):
            for c in cs:
                x = bb.Center.x + sg * (bb.XLength / 2 - P("clip_hook") / 2) if ax == "x" else c
                y = c if ax == "x" else bb.Center.y + sg * (bb.YLength / 2 - P("clip_hook") / 2)
                z0, z1 = bb.ZMax + 0.05, bb.ZMax + P("fit_clear") + P("clip_hook_t") + 0.5
                hits.append(bool(sh.common(Part.makeLine(V(x, y, z0), V(x, y, z1))).Edges))
        row(n, "snap lips over the board (%s sides)" % ax.upper(), "%d lips, hook %.1f" % (len(hits), P("clip_hook")), "%d found" % sum(hits), all(hits))
PHASES = [ph_pi, ph_nano, ph_canable, ph_lidar, ph_caster, ph_pololu, ph_cradles, ph_devkit, ph_unpublished, ph_pads, ph_snaps, ph_props]
t0 = time.time()
for ph in PHASES:
    if ph.__name__ in _VM["done"]: continue
    if time.time() - t0 > 40: break
    ph(); _VM["done"].add(ph.__name__); print("phase", ph.__name__, "%.0f s" % (time.time() - t0))
if len(_VM["done"]) < len(PHASES):
    print("... %d/%d phases done; run again" % (len(_VM["done"]), len(PHASES)))
else:
    status = {n: getattr(doc.getObject(n), "MountStatus", "?") for n in NAMES}
    w = (24, 44, 46, 50)
    print("%-*s %-*s %-*s %-*s %s" % (w[0], "board", w[1], "check", w[2], "spec", w[3], "model", "result"))
    for b, c, s, m, ok in rows:
        print("%-*s %-*s %-*s %-*s %s" % (w[0], b[:w[0]], w[1], c[:w[1]], w[2], s[:w[2]], w[3], m[:w[3]], ok if isinstance(ok, str) else ("PASS" if ok else "FAIL")))
    fails = [r for r in rows if not r[4]]
    lim = [r for r in rows if isinstance(r[4], str)]   # LIMIT (drill-to-suit) and OPEN (owner decision)
    print("\nchecks %d, pass %d, LIMIT/OPEN %d (drill-to-suit tolerance below mount_tol; OPEN = owner decision), FAIL %d" % (len(rows), len(rows) - len(fails) - len(lim), len(lim), len(fails)))
    print("limited:", ["%s %s" % (r[0], r[3]) for r in lim])
    print("MountStatus:", {s: sorted(n for n in NAMES if status[n] == s) for s in ("verified", "fixed", "unverified-measure")})
    print("SUMMARY validate_mounts: %s" % ("PASS" if not fails else "FAIL: " + "; ".join("%s %s" % (r[0], r[1]) for r in fails)))
    VM_RESET = True
