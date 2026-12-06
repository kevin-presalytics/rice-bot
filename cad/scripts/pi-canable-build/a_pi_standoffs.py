# Owner decision 2026-12-01: the Pi 4B on 10 mm printed standoffs (clears the microSD card over the duct riser and the
# Ethernet jack over WheelWell_R). Only the Pi posts and the Pi move; board_standoff (other boards) is unchanged.
# The 3 mm posts of StandoffSketch003 stay; PiStandoffExtension pads the Pi posts up to pi_standoff, and
# PiStandoffInserts cuts the M2.5 insert holes from the new top (same depth rule as before: post + deck - insert_floor).
import FreeCAD as App, Sketcher, Part
doc = App.getDocument("rice_bot"); sh = doc.Params
def setp(alias, val, note, unit="mm"):
    c = sh.getCellFromAlias(alias)
    if c is None:
        r = 557
        while sh.getContents("A%d" % r): r += 1
        sh.set("A%d" % r, alias); sh.set("C%d" % r, unit); c = "B%d" % r; sh.setAlias(c, alias)
    sh.set(c, str(val)); sh.set("D" + c[1:], note)
setp("pi_standoff", 10, "Pi 4B standoff height (owner, 2026-12-01): microSD clears the duct riser top, Ethernet jack clears WheelWell_R; other boards keep board_standoff")
setp("m25_insert_wall", 1.6, "Min wall around the M2.5 insert in the Pi posts (owner: >= 1.6, as M3; ruthex M2.5 dims still to confirm)")
setp("m25_standoff_dia", "=m25_insert_dia + 2 * m25_insert_wall", "M2.5 standoffs (Pi): insert + 2 x 1.6 = 6.8 (was 6.0 = the Pi drawing's Ø6 pad; 0.4 mm radial beyond the pad, clear of the board's underside parts: validate_mounts)")
sh.set("G123", "=upper_deck_top + pi_standoff")
sh.recompute()
b = doc.UpperDeck_Right
xy = doc.StandoffTop001.AttachmentSupport[0][0]
pl = b.newObject("PartDesign::Plane", "PiStandoffTop")
pl.AttachmentSupport = [(xy, "")]; pl.MapMode = "FlatFace"
pl.setExpression(".AttachmentOffset.Base.z", "Params.pi_z")
pl.ViewObject.Visibility = False
HOLES = [("Params.pi_x - Params.pi_hole_dx / 2", "Params.pi_y + Params.pi_W / 2 - Params.pi_hole_edge"),
         ("Params.pi_x - Params.pi_hole_dx / 2", "Params.pi_y + Params.pi_W / 2 - Params.pi_hole_edge - Params.pi_hole_dy"),
         ("Params.pi_x + Params.pi_hole_dx / 2", "Params.pi_y + Params.pi_W / 2 - Params.pi_hole_edge"),
         ("Params.pi_x + Params.pi_hole_dx / 2", "Params.pi_y + Params.pi_W / 2 - Params.pi_hole_edge - Params.pi_hole_dy")]
def circles(name, support, dia_expr):
    sk = b.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(support, "")]; sk.MapMode = "FlatFace"
    doc.recompute()
    for i, (ex, ey) in enumerate(HOLES):
        g = sk.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 2), False)
        c0 = sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, g, 3, 1.0))
        c1 = sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, g, 3, 1.0))
        c2 = sk.addConstraint(Sketcher.Constraint("Diameter", g, 3.0))
        sk.setExpression("Constraints[%d]" % c0, ex); sk.setExpression("Constraints[%d]" % c1, ey); sk.setExpression("Constraints[%d]" % c2, dia_expr)
    sk.ViewObject.Visibility = False
    return sk
s1 = circles("PiStandoffExtSketch", doc.StandoffTop001, "Params.m25_standoff_dia")
pad = b.newObject("PartDesign::Pad", "PiStandoffExtension")
pad.Profile = s1; pad.setExpression("Length", "Params.pi_standoff - Params.board_standoff")
s2 = circles("PiStandoffInsertSketch", pl, "Params.m25_insert_dia")
pk = b.newObject("PartDesign::Pocket", "PiStandoffInserts")
pk.Profile = s2; pk.setExpression("Length", "Params.pi_standoff + Params.deck - Params.insert_floor")
doc.recompute()
print("tip", b.Tip.Name, "valid", b.isValid(), pad.isValid(), pk.isValid(), "dof", s1.solve(), s2.solve(),
      "fully constrained", s1.FullyConstrained if hasattr(s1, "FullyConstrained") else "?", s2.FullyConstrained if hasattr(s2, "FullyConstrained") else "?")
print("pi_z", sh.get("pi_z"), "Pi PCB bb", doc.RaspberryPi4B.Shape.Solids[0].BoundBox)
