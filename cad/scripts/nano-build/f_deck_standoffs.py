# Jetson Nano vendor model, step f: real Nano standoffs on UpperDeck_Left (GUI, run with stage2a-build/run.sh).
#  - StandoffSketch: the 4 Ø10.6 drill-to-suit Nano pads are removed (the IMU circles stay, expressions re-bound).
#  - StandoffInsertSketch0 / StandoffInserts0 (Ø1.5 Nano pilots) are deleted.
#  - New: NanoStandoffSketch (DeckTop) -> NanoStandoffs pad, nano_standoff high, Ø m25_standoff_dia (insert 3.6 + 2 x 1.6);
#         NanoStandoffTop datum (DeckTop + nano_standoff = the PCB underside) -> NanoInsertSketch -> NanoStandoffInserts
#         (M2.5 ruthex, Ø nano_insert_hole, depth standoff + deck - insert_floor).
# Hole centres: (nano_x + nano_hole_ox +- nano_hole_dx/2, nano_y + nano_hole_oy +- nano_hole_dy/2) (vendor model).
import FreeCAD as App, Sketcher
V = App.Vector
doc = App.getDocument("rice_bot")
body = doc.UpperDeck_Left
sk = doc.StandoffSketch
if len(sk.Geometry) == 6:
    imu = {}
    for path, ex in list(sk.ExpressionEngine):
        k = int(path.split("[")[1].rstrip("]"))
        if k >= 12: imu[(sk.Constraints[k].Type, sk.Constraints[k].Second if sk.Constraints[k].First == -1 else sk.Constraints[k].First)] = ex
        sk.setExpression(path, None)
    sk.delGeometries([0, 1, 2, 3])
    for k, c in enumerate(sk.Constraints):
        g = c.Second if c.First == -1 else c.First
        ex = imu.get((c.Type, g + 4))
        if ex: sk.setExpression("Constraints[%d]" % k, ex)
    print("StandoffSketch now", len(sk.Geometry), "circles; fully constrained:", sk.FullyConstrained if hasattr(sk, "FullyConstrained") else "?")
for n in ("StandoffInserts0", "StandoffInsertSketch0"):
    o = doc.getObject(n)
    if o is not None:
        body.removeObject(o); doc.removeObject(n); print("removed", n)
deck_top = doc.DeckTop
CX = "Params.nano_x + Params.nano_hole_ox"; CY = "Params.nano_y + Params.nano_hole_oy"
PTS = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
def circles(s, dia_expr):
    for i, (sx, sy) in enumerate(PTS):
        s.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 1.0), False)
    for i, (sx, sy) in enumerate(PTS):
        s.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, i, 3, 1.0))
        s.setExpression("Constraints[%d]" % (len(s.Constraints) - 1), "%s %s Params.nano_hole_dx / 2" % (CX, "+" if sx > 0 else "-"))
        s.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, i, 3, 1.0))
        s.setExpression("Constraints[%d]" % (len(s.Constraints) - 1), "%s %s Params.nano_hole_dy / 2" % (CY, "+" if sy > 0 else "-"))
        s.addConstraint(Sketcher.Constraint("Diameter", i, 1.0))
        s.setExpression("Constraints[%d]" % (len(s.Constraints) - 1), dia_expr)
import Part
if doc.getObject("NanoStandoffs") is None:
    s1 = body.newObject("Sketcher::SketchObject", "NanoStandoffSketch")
    s1.AttachmentSupport = [(deck_top, "")]; s1.MapMode = "FlatFace"
    circles(s1, "Params.m25_standoff_dia")
    doc.recompute()
    pad = body.newObject("PartDesign::Pad", "NanoStandoffs")
    pad.Profile = s1; pad.setExpression("Length", "Params.nano_standoff")
    s1.Visibility = False
    doc.recompute()
    pl = body.newObject("PartDesign::Plane", "NanoStandoffTop")
    pl.AttachmentSupport = [(deck_top, "")]; pl.MapMode = "FlatFace"
    pl.setExpression(".AttachmentOffset.Base.z", "Params.nano_standoff")
    pl.Visibility = False
    s2 = body.newObject("Sketcher::SketchObject", "NanoInsertSketch")
    s2.AttachmentSupport = [(pl, "")]; s2.MapMode = "FlatFace"
    circles(s2, "Params.nano_insert_hole")
    doc.recompute()
    pk = body.newObject("PartDesign::Pocket", "NanoStandoffInserts")
    pk.Profile = s2; pk.setExpression("Length", "Params.nano_standoff + Params.deck - Params.insert_floor")
    s2.Visibility = False
doc.recompute()
for n in ("StandoffSketch", "NanoStandoffSketch", "NanoInsertSketch"):
    s = doc.getObject(n); print(n, "DoF solve", s.solve(), "fully constrained", getattr(s, "FullyConstrained", "?"))
print("Tip", body.Tip.Name, "valid", body.isValid(), "solids", len(body.Shape.Solids))
print("deck top", deck_top.Placement.Base.z, "standoff top", doc.NanoStandoffTop.Placement.Base.z, "nano_z", doc.Params.nano_z)
