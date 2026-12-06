import re
P=doc.Params
def setp(a, v):
    P.set(P.getCellFromAlias(a), str(v))
def addp(name, val, unit, note):
    if P.getCellFromAlias(name): setp(name, val); return
    r = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)
setp("canable_x", -94.5)
addp("seam_x_sl", -72, "mm", "Base/top plate split X (front pieces x -72..42 = 114, rear x -218..-72 = 146; both fit 220 x 220)")
addp("well_motor_hx", 17, "mm", "Base-plate motor well half-length X: motor at -5 mm travel cuts the plate at +-14.8 (measured) + 2")
addp("well_motor_y0", 31, "mm", "Motor well inner Y (encoder end 33 - 2)")
addp("well_motor_y1", 117.5, "mm", "Motor well outer Y (hub 118.7; overlaps the wheel well)")
addp("well_wheel_hx", 36, "mm", "Wheel well half-length X (wheel 33.8 measured in the plate slab + 2)")
addp("well_wheel_y0", 116, "mm", "Wheel well inner Y")
addp("well_wheel_y1", 147.5, "mm", "Wheel well outer Y (wheel 144.7 + 2.8)")
addp("pillar_angles_l", "'94, 118, 146, 174", "deg", "Wall pillars (left), free columns found by search (cad/alt-single-level/scripts/README)")
addp("seam_boss_h_sl", "=insert_len + insert_floor - deck", "mm", "Boss on the base plate over each strap screw so an M3 insert fits (2.9)")
addp("strap_t", 3, "mm", "Seam strap thickness under the base plate")
addp("strap_w", 12, "mm", "Seam strap width")
addp("cradle_wall", 1.6, "mm", "Board cradle wall (= ruthex min wall rule 1.6)")
addp("cradle_h", 3, "mm", "Board cradle wall height above the plate (boards without mounting holes)")
addp("cbore_d", 6.5, "mm", "Counterbore for M3 screw heads in the top plate (head 5.5 + 1)")
addp("cbore_depth", 3, "mm", "Counterbore depth (head flush under the scan-clearance plane)")
doc.recompute(); print(P.get('seam_x_sl'), [o.Name for o in doc.Objects if not o.isValid()])
doc.save()
