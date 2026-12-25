# ADAPTED COPY of cad/scripts/validate_parts.py for the single-level alternative (document rice_bot_carriers); the master script is unchanged.
# Validation of every printed part (stage 3). Read-only. Run repeatedly until it prints the table (it is resumable: each call
# works ~60 s and keeps its results in the FreeCAD session):
#   while ! python3 tools/fc.py cad/scripts/validate_parts.py | tee /tmp/vp.txt | grep -q "^SUMMARY"; do :; done
# Set VP_RESET = True (python3 tools/fc.py -c "VP_RESET = True") to start over.
# Checks per part:
#  1. shape valid, closed (every shell closed), exactly one solid
#  2. every sketch of the part (a mirror's source body) fully constrained
#  3. print orientation recorded (Print group: PrintOrientation, PrintRotation) and fits print_x x print_y x print_z in it
#  4. minimum wall thickness >= 1.2 mm. Method: ray casting against a 0.05 mm mesh of the part. About 3000 points are sampled
#     on the BRep faces in proportion to area (at least 3 per face, so small faces such as insert-hole floors are always hit);
#     from each, a ray runs along the inward normal to the first facet facing the other way (normal dot < -0.9, i.e. within
#     ~25 deg of anti-parallel) = the opposite wall. Reports the minimum, the area thinner than 1.2 mm and where (model coordinates, 5 mm cells). Wedges where faces meet at an angle (e.g. a
#     flared nozzle lip, chamfers) are not walls and are ignored by the near-anti-parallel rule. Fails if > 2 mm2 is thinner than 1.2 mm.
#  5. overhang in the print orientation: down-facing area steeper than 45 deg from vertical, not on the bed. Horizontal ceilings
#     are counted as bridges when rays just under them hit walls on both sides along X or Y within bridge_max (20 mm).
#     "Needs supports" if sloped overhang + unbridged ceilings > 50 mm2.
#  6. screw / insert holes: every circle in a pocket sketch is classified by its diameter expression; holes in "...Insert..."
#     pockets must use an insert alias, "...ScrewHole..." pockets a clearance alias, and the aliases must hold the standard
#     values (M3 clearance 3.4, M3 insert 4.0 ruthex RX-M3x5.7 (was 4.2), M2.5 insert 3.6 PLACEHOLDER, M2 insert 3.2 ruthex RX-M2x4,
#     M2.5 clearance 2.9). 2026-12-02 fastening rule: "...Pilot..." pockets must use a PT self-tapping pilot alias
#     (st_m3_pilot 2.4, st_m25_pilot 2.0, st_m2_pilot 1.6 = 0.8 d1, EJOT; m2_tap_dia = st_m2_pilot).
#     Insert and pilot walls vs the minimum: insert_walls.py.
#  7. Physics group complete (Mass > 0, MassSource, Material, Density, Datasheet, SimCollision)
import time
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
exec(open(RB_WT + "/cad/alt-carriers/scripts/printlib.py").read())
HOLE = {"Params.m3_clear": ("M3 clearance", 3.4), "Params.insert_dia": ("M3 insert", 4.0), "Params.m25_insert_dia": ("M2.5 insert", 3.6),
        "Params.m2_insert_dia": ("M2 insert", 3.2), "Params.caster_insert_dia": ("M2 insert", 3.2), "Params.m2_tap_dia": ("M2 PT pilot", 1.6),
        "Params.st_m3_pilot": ("M3 PT pilot", 2.4), "Params.st_m25_pilot": ("M2.5 PT pilot", 2.0), "Params.st_m2_pilot": ("M2 PT pilot", 1.6),
        "Params.lidar_screw_clear": ("M2.5 clearance", 2.9), "Params.align_hole_d": ("pin hole", 3.6),
        "Params.gb_head_dia": ("M3 low-head counterbore", 6.3), "Params.pivot_d + Params.fit_clear": ("D4 shoulder pivot", 4.3)}
# mount validation: drill-to-suit pilot holes for unpublished hole patterns (their alias = pilot_dia until the board is measured,
# then the insert size); the expected size is read from Params
for _a in ("nano_insert_hole", "imu_insert_hole", "relay_insert_hole", "fuse_insert_hole", "fan_driver_insert_hole"):
    _v = float(getattr(doc.Params.get(_a), "Value", doc.Params.get(_a)))
    _std = {round(float(doc.Params.get(k)), 3): n for k, n in (("insert_dia", "M3 insert"), ("m25_insert_dia", "M2.5 insert"), ("m2_insert_dia", "M2 insert"))}
    # 2026-12-01: once a board is measured its alias equals an insert size: count it with that insert
    HOLE["Params." + _a] = ("pilot" if abs(_v - float(doc.Params.get("pilot_dia"))) < 1e-6 else _std.get(round(_v, 3), "insert (%s)" % _a), _v)
INSERT_ALIASES = {"Params.insert_dia", "Params.m25_insert_dia", "Params.m2_insert_dia", "Params.caster_insert_dia",
                  "Params.nano_insert_hole", "Params.imu_insert_hole", "Params.relay_insert_hole", "Params.fuse_insert_hole", "Params.fan_driver_insert_hole"}
PILOT_ALIASES = {"Params.st_m3_pilot", "Params.st_m25_pilot", "Params.st_m2_pilot", "Params.m2_tap_dia"}
CLEAR_ALIASES = {"Params.m3_clear", "Params.lidar_screw_clear", "Params.m2_tap_dia"}
PROPS = ["Mass", "MassSource", "Material", "Density", "Datasheet", "SimCollision"]
BRIDGE_MAX = 20.0

def sketches(o):
    out = []
    for bd in source_body(o):
        out += [f for f in bd.Group if f.TypeId == "Sketcher::SketchObject"]
    return out

def holes(o):
    """[(feature label, alias expression, diameter)] for every circle in a pocket sketch of the part."""
    res = []; seen = set()
    for bd in source_body(o):
        for f in bd.Group:
            if f.TypeId != "PartDesign::Pocket" or not f.Profile or getattr(f, "Suppressed", False): continue
            sk = f.Profile[0]; ee = dict(sk.ExpressionEngine); gp = sk.getGlobalPlacement()
            for i, c in enumerate(sk.Constraints):
                if c.Type == "Diameter":
                    # 2026-12-01: one hole per position: a later pocket that re-cuts the same hole (Pi posts extended
                    # from 3 to 10 mm, PiStandoffInserts over StandoffInserts) is not a second insert
                    g = sk.Geometry[c.First]; p_ = gp.multVec(g.Center) if hasattr(g, "Center") else None
                    key = (ee.get("Constraints[%d]" % i, ""), round(p_.x, 2), round(p_.y, 2)) if p_ is not None else None
                    if key is not None and key in seen: continue
                    if key is not None: seen.add(key)
                    res.append((f.Label, ee.get("Constraints[%d]" % i, ""), c.Value))
    return res

def hole_check(o):
    counts, bad = {}, []
    for lab, ex, d in holes(o):
        if ex in HOLE:
            nm, std = HOLE[ex]
            counts[nm] = counts.get(nm, 0) + 1
            if abs(d - std) > 1e-6: bad.append("%s %s = %.2f (std %.2f)" % (lab, nm, d, std))
            if "Insert" in lab and ex not in INSERT_ALIASES: bad.append("%s uses %s" % (lab, ex))
            if "ScrewHole" in lab and ex not in CLEAR_ALIASES: bad.append("%s uses %s" % (lab, ex))
            if "Pilot" in lab and ex not in PILOT_ALIASES and HOLE[ex][0] != "pilot": bad.append("%s uses %s" % (lab, ex))
        elif "Insert" in lab or "ScrewHole" in lab or "Pilot" in lab:
            bad.append("%s: unknown hole size %s (%.2f)" % (lab, ex, d))
    return counts, bad

def bridges(m):
    """Split horizontal down-facing area into bridged / unbridged (see header)."""
    zmin = m.BoundBox.ZMin; fs = list(m.Facets)
    hz = [f for f in fs if f.Normal[2] < -0.985 and min(p[2] for p in f.Points) > zmin + 0.05]
    step = max(1, len(hz) // 400); br = ub = 0.0
    for f in hz[::step]:
        c = (V(*f.Points[0]) + V(*f.Points[1]) + V(*f.Points[2])) * (1.0 / 3); c.z -= 0.3
        spans = []
        for ax in (V(1, 0, 0), V(0, 1, 0)):
            ds = []
            for d in (ax, -ax):
                hh = ray_hits(m, c, d)
                ds.append(hh[0][0] if hh else 1e9)
            spans.append(sum(ds))
        a = sum(g_.Area for g_ in hz[hz.index(f):hz.index(f) + step]) if step > 1 else f.Area
        if min(spans) <= BRIDGE_MAX: br += a
        else: ub += a
    return br, ub

def validate(o):
    r = {"name": o.Name}
    s = gshape(o)
    r["valid"] = s.isValid(); r["solids"] = len(s.Solids); r["closed"] = all(sh.isClosed() for sh in s.Shells) and len(s.Shells) > 0
    sk = sketches(o); [x.solve() for x in sk]
    r["sketches"] = len(sk); r["underconstrained"] = [x.Label for x in sk if not x.FullyConstrained]
    r["orient"] = getattr(o, "PrintOrientation", "")
    if "PrintRotation" in o.PropertiesList:
        ps = print_shape(o); b = ps.BoundBox
        r["dims"] = (b.XLength, b.YLength, b.ZLength)
        r["fits"] = b.XLength <= gP("print_x") + 1e-6 and b.YLength <= gP("print_y") + 1e-6 and b.ZLength <= gP("print_z") + 1e-6
        m = mesh_of(ps, 0.1, 0.3)
        tot, hor = overhang(m)
        br, ub = bridges(m)
        r["overhang"] = (tot, tot - hor, hor, br, ub)
        r["supports"] = (tot - hor) + ub > 50.0
        tmin, thin, pts, n = wall_thickness(s)
        r["wall"] = (tmin, thin, n)
        cl = {}
        for t, p, nr in pts:
            k = (5 * round(p.x / 5), 5 * round(p.y / 5), 5 * round(p.z / 5)); cl[k] = min(cl.get(k, 9), t)
        r["thin_at"] = sorted(cl.items(), key=lambda kv: kv[1])[:8]
    else:
        r["dims"] = None; r["fits"] = False; r["overhang"] = None; r["supports"] = None; r["wall"] = None
    r["holes"], r["hole_bad"] = hole_check(o)
    r["phys_missing"] = [p for p in PROPS if p not in o.PropertiesList or (isinstance(getattr(o, p), str) and not getattr(o, p).strip())]
    if "Mass" in o.PropertiesList and o.Mass.getValueAs("g").Value <= 0: r["phys_missing"].append("Mass=0")
    r["mass"] = o.Mass.getValueAs("g").Value if "Mass" in o.PropertiesList else 0.0
    r["vol"] = s.Volume / 1000
    fails = []
    if not (r["valid"] and r["closed"] and r["solids"] == 1): fails.append("shape")
    if r["underconstrained"]: fails.append("sketch")
    if not r["fits"] or not r["orient"]: fails.append("fit/orientation")
    if r["wall"] is None or r["wall"][1] > 2.0: fails.append("wall")
    if r["hole_bad"]: fails.append("holes")
    if r["phys_missing"]: fails.append("physics")
    r["fails"] = fails
    return r

if globals().get("VP_RESET") or "VP" not in globals():
    VP = {}; VP_RESET = False
t0 = time.time()
todo = [o for o in printed_parts() if o.Name not in VP]
for o in todo:
    if time.time() - t0 > 55: break
    VP[o.Name] = validate(o)
left = [o.Name for o in printed_parts() if o.Name not in VP]
if left:
    print("partial: %d done, %d left (run again)" % (len(VP), len(left)))
else:
    print("%-17s %-5s %-6s %-12s %-24s %-9s %-26s %-8s %s" % ("part", "shape", "sketch", "fit (mm)", "wall min / thin area", "overhang", "sloped/ceil(bridged/unbr.)", "support", "holes"))
    for o in printed_parts():
        r = VP[o.Name]
        d = r["dims"]; w = r["wall"]; oh = r["overhang"]
        print("%-17s %-5s %-6s %-12s %-24s %-9s %-26s %-8s %s%s" % (
            o.Name, "ok" if "shape" not in r["fails"] else "FAIL", "ok" if not r["underconstrained"] else "FAIL(%d)" % len(r["underconstrained"]),
            ("%.0fx%.0fx%.0f" % d) if d else "-", ("%.2f / %.1f mm2%s" % (w[0], w[1], " FAIL" if w[1] > 2 else "")) if w else "-",
            ("%.0f" % oh[0]) if oh else "-", ("%.0f / %.0f (%.0f/%.0f)" % (oh[1], oh[2], oh[3], oh[4])) if oh else "-",
            "yes" if r["supports"] else "no", ", ".join("%s x%d" % kv for kv in sorted(r["holes"].items())),
            ("  HOLE ISSUES: " + "; ".join(r["hole_bad"])) if r["hole_bad"] else ""))
        if r["phys_missing"]: print("    physics missing:", r["phys_missing"])
        if r["wall"] and r["wall"][1] > 2.0: print("    thin at (x, y, z) -> t:", ", ".join("(%d, %d, %d) %.2f" % (k + (t,)) for k, t in r["thin_at"]))
        if r["underconstrained"]: print("    under-constrained sketches:", r["underconstrained"])
    nf = sum(1 for r in VP.values() if r["fails"])
    agg = {}
    for r in VP.values():
        for k, v in r["holes"].items(): agg[k] = agg.get(k, 0) + v
    print("hole totals over all parts:", ", ".join("%s %d" % kv for kv in sorted(agg.items())))
    print("SUMMARY %d parts: %d pass, %d fail %s; %d need supports: %s" % (len(VP), len(VP) - nf, nf,
          [(r["name"], r["fails"]) for r in VP.values() if r["fails"]], sum(1 for r in VP.values() if r["supports"]),
          [r["name"] for r in VP.values() if r["supports"]]))
