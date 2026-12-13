# Carriers variant, step 9: small moves that remove the real conflicts found by interference.py (every one is a Params edit or a parametric feature).
#  1. Pi: NOT moved. PiPortCables (20 mm cable bend space beyond the USB/Ethernet edge) overlaps the outer wall and the bumper; moving the Pi +10 mm in Y
#     clears the wall but puts the Pi into WheelWell_R (the Pi has 105 mm between the wheel well and the wall, it needs 113 mm). UNRESOLVED, reported.
#  2. CANable: -0.6 mm in X. Its top-plate rail touched the flat duct C side face by 0.3 mm.
#  3. RiserDuct: a bay (U-wall) in the +Y side of the flat duct C for the hung D36V50F5_B regulator, which the search put inside the duct's height band.
import re
def setp(name, val, note):
    c = SH.getCellFromAlias(name); SH.set(c, str(val))
    row = int(c[1:]); SH.set(("J" if 120 <= row <= 165 else "D") + c[1:], "'" + note)
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c: SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name); SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)
if abs(float(SH.get("pi_org_y")) - (-153.68)) > 1e-6:
    setp("pi_org_y", -153.68, "CARRIERS: layout-search position (a +10 mm try moved the Pi into WheelWell_R and was reverted)")
if abs(float(SH.get("canable_x")) - (-139.41)) > 1e-6:
    setp("canable_x", -139.41, "CARRIERS: layout-search value -138.81 - 0.6 mm: clears the flat duct C side face by 0.3 mm")
addp("d36_sq", 25.4, "mm", "D36V50F5 board outline, square (from the vendor model bounding box)")
addp("bay_clear", 2.0, "mm", "Clearance between the hung D36V50F5_B and the duct C bay walls")
SH.recompute(); doc.recompute(); refresh_aliases()
b = doc.getObject("RiserDuct")
for n in ("D36BayWalls", "D36BayWalls_Sketch", "D36BayWalls_Plane"):      # earlier single-sketch version (overlapping rectangles): replaced by three pads
    if doc.getObject(n) is not None: doc.removeObject(n)
x0, x1 = "dcdc50_b_x - d36_sq / 2 - bay_clear", "dcdc50_b_x + d36_sq / 2 + bay_clear"; yw = "dcdc50_b_y - d36_sq / 2 - bay_clear"
if doc.getObject("D36BayCut") is None:
    feat_pocket(b, "D36BayCut", "top_plate_bot", "top_plate_bot - duct_c_bot", rects((x0 + " - wall", x1 + " + wall", yw + " - wall", "duct_c_y1 + 3")))
else: b.Tip = doc.getObject("D36BayCut")
for nm, r in (("D36BayWallBack", (x0 + " - wall", x1 + " + wall", yw + " - wall", yw)), ("D36BayWallL", (x0 + " - wall", x0, yw, "duct_c_y1")), ("D36BayWallR", (x1, x1 + " + wall", yw, "duct_c_y1"))):
    if doc.getObject(nm) is None: feat_pad(b, nm, "duct_c_bot", "top_plate_bot - duct_c_bot", rects(r))
doc.recompute()
print("RiserDuct", b.Shape.isValid(), len(b.Shape.Solids), round(b.Shape.Volume), check_body(b))
doc.save()
