# Fastening rule 2026-12-02, step d (master only): snap-in retention for the hole-less boards that sat in plain cradles,
# on rails or with cable ties. Each gets two snap arms (cradle_wall thick, clip_w wide) rising from the support next to the
# board (0.3 fit_clear gap), with a clip_hook_t lip reaching clip_hook (0.5) over the board top (envelope top + fit_clear):
# same Params as the existing power-node clips. Arms sit on the ends of the axis given below (the long sides for the
# DevKitC-1 nodes: their ends carry the USB plug and the antenna overhang). Tie slots stay (optional).
# The power node and its SN65 already have snap clips (SnapClipPosts / SnapClipHooks); the CANable has its clips.
# Run (lib.py + lib2c.py loaded): cad/scripts/stage2a-build/run.sh cad/scripts/selftap-build/d_snaps.py
import FreeCAD as App, Part
if not SH.getCellFromAlias("drv_H"):
    S_ = doc.Params; import re as _re
    r = max(int(_re.sub("[A-Z]", "", c)) for c in S_.getUsedCells() if c[0] in "ABCD") + 1
    S_.set("A%d" % r, "'drv_H"); S_.set("B%d" % r, "2.8"); S_.setAlias("B%d" % r, "drv_H"); S_.set("C%d" % r, "'mm")
    S_.set("D%d" % r, "'DRV8874 carrier envelope height above drv_*_z (PCB + parts, from the DRV8874_L/_R envelopes, Pololu drv887x-dim.pdf); sets the snap-lip height")
    doc.recompute(); ALIASES.add("drv_H")
# key, (x, y, L, W, z, H) aliases, clip axis, support top (arm root)
BOARDS = [("sensor_node", None, "y", "upper_deck_top"), ("drive_node", None, "y", "upper_deck_top"),
          ("sensor_can", None, "x", "upper_deck_top"), ("drive_can", None, "x", "upper_deck_top"),
          ("drv_l", ("drv_l_x", "drv_l_y", "drv_L", "drv_W", "drv_l_z", "drv_H"), "y", "upper_deck_top"),
          ("drv_r", ("drv_r_x", "drv_r_y", "drv_L", "drv_W", "drv_r_z", "drv_H"), "y", "upper_deck_top"),
          ("lidar_adapter", None, "x", "upper_deck_top"),
          ("ina226", None, "x", "lower_shelf_top"), ("qi_board", None, "x", "lower_shelf_top"), ("charger", None, "y", "lower_shelf_top"),
          ("vac_node", None, "y", "plate_top_z"), ("vac_can", None, "y", "plate_top_z")]
def nm(k): return "".join(w.capitalize() for w in k.split("_"))
def support_body(x, y, z):
    p = App.Vector(x, y, z - 0.3)
    for b in doc.Objects:
        if b.TypeId == "PartDesign::Body" and b.Shape.Solids and b.Shape.BoundBox.isInside(p) and b.Shape.isInside(p, 1e-6, True):
            return b
done = {}
for k, al, ax, root in BOARDS:
    x, y, L, W, z, H = al or tuple("%s_%s" % (k, s) for s in ("x", "y", "L", "W", "z", "H"))
    b = support_body(ev(E(x)), ev(E(y)), ev(E(root)))
    if b is None: print("no support under", k); continue
    if [f for f in b.Group if f.Label == nm(k) + "SnapArms"]: continue
    c, n = (x, L) if ax == "x" else (y, W)
    o = y if ax == "x" else x
    arms = [("%s - %s / 2 - fit_clear - cradle_wall" % (c, n), "%s - %s / 2 - fit_clear" % (c, n)),
            ("%s + %s / 2 + fit_clear" % (c, n), "%s + %s / 2 + fit_clear + cradle_wall" % (c, n))]
    lips = [("%s - %s / 2 - fit_clear" % (c, n), "%s - %s / 2 + clip_hook" % (c, n)),
            ("%s + %s / 2 - clip_hook" % (c, n), "%s + %s / 2 + fit_clear" % (c, n))]
    cr = ("%s - clip_w / 2" % o, "%s + clip_w / 2" % o)
    rr = (lambda a: (a[0], a[1]) + cr) if ax == "x" else (lambda a: cr + (a[0], a[1]))
    top = "%s + %s + fit_clear" % (z, H)
    pl = datum(b, nm(k) + "SnapArms_Plane", "XY_Plane", E(root)); s = sketch(b, nm(k) + "SnapArms_Sketch", pl)
    for a in arms: rect_r(s, *rr(a))
    f1 = pad(b, nm(k) + "SnapArms", s, E("%s + clip_hook_t - (%s)" % (top, root)))
    pl = datum(b, nm(k) + "SnapLips_Plane", "XY_Plane", E(top)); s = sketch(b, nm(k) + "SnapLips_Sketch", pl)
    for a in lips: rect_r(s, *rr(a))
    f2 = pad(b, nm(k) + "SnapLips", s, E("clip_hook_t"))
    for f in (f1, f2): f.Label = f.Name
    done.setdefault(b.Name, []).append(k)
doc.recompute()
for bn, ks in done.items():
    b = doc.getObject(bn); s_ = b.Shape
    for sk in [f for f in b.Group if f.TypeId == "Sketcher::SketchObject" and "Snap" in f.Name]:
        sk.solve()
        if not sk.FullyConstrained: print("not fully constrained", sk.Name)
    print(bn, ks, "valid", s_.isValid(), "solids", len(s_.Solids))
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
doc.save()
