# Single-level alt, step i: moves found by the keep-out check + plate split / support / strap parameters.
import FreeCAD as App, re
doc = App.getDocument("rice_bot_single_level"); P = doc.Params
def setp(a, v, note=None):
    c = P.getCellFromAlias(a); P.set(c, str(v))
    if note:
        r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        P.set(("D" if col == "B" else "J") + r, "'" + note)
def addp(name, val, unit, note):
    if P.getCellFromAlias(name): setp(name, val, note); return
    r = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)
# keep-out fixes
setp("pi_org_y", -202.9, "Pi hole origin Y (0.4 outboard of the right wheel-well keep-out)")
setp("estop_x", -51, "E-stop axis X (body clears the left wheel-well keep-out by 0.0+)")
setp("sensor_can_x", 23); setp("sensor_can_y", 57.5, "Sensor-node CAN board, hanging, in front of the vac CAN board (out of the swing-arm zone)")
setp("qi_board_x", -118); setp("qi_board_y", -130, "Qi receiver board hanging over the Nano carrier's rear half (out of the swing-arm zone), near the charger")
setp("nano_org_y", -53, "Nano hole origin Y (3 mm right: room for the battery side rib)")
setp("canable_y", -155.5, "CANable centre Y (follows the Nano 3 mm right)")
# plate split
setp("seam_x_sl", -130, "Base plate split X, LEFT half (front piece x -130..42 = 172, rear -218..-130 = 88)")
addp("seam_x_base_r", -155, "mm", "Base plate split X, RIGHT half (front piece x -155..42 = 197 x 218: fits 220 x 220)")
addp("seam_x_top_l", -140, "mm", "Top plate split X, left half (behind the D36V28, through the bin hatch)")
addp("seam_x_top_r", -95, "mm", "Top plate split X, right half (between the Qi board and the Nano fan grille)")
# supports
for i, a in enumerate([94, 118, 146, 174, 206, 226, 246, 266]):
    addp("pillar_%d" % (i + 1), a, "deg", "Wall pillar polar angle (free column, see scripts/README); M3 insert at the top for a top-plate screw")
addp("pillar_d", 10, "mm", "Wall pillar diameter (on lug_rc)")
for nm, x, y, note in [("post_f", 38, 32, "front posts (+-Y), between the nozzle lugs and the bumper-switch mounts"),
                       ("post_rc", -205, 10, "rear-centre posts (+-Y), behind the bin / relay"),
                       ("post_pi", -46, -130, "post next to the Pi (front-right top piece)"),
                       ("post_rr", -106, -170, "post behind the CANable (rear-right top piece)")]:
    addp(nm + "_x", x, "mm", "Top-plate support " + note); addp(nm + "_y", y, "mm", "Top-plate support " + note)
# seam straps (under the base plate, inserts in the strap, flush countersunk M3 from the top)
addp("strap_t_sl", "=insert_len + insert_floor", "mm", "Seam strap thickness under the base plate (takes the M3 insert): floor clearance 14.05 under the straps")
addp("strap_half_l", 12, "mm", "Seam strap half length (across the seam)")
addp("strap_scr_dx", 6, "mm", "Strap screw offset from the seam")
addp("csk_d", 6.3, "mm", "Countersink diameter for M3 flat-head screws (ISO 10642 head 6.0 + 0.3)")
for nm, v, note in [("strap_y1_x", -10, "y-seam strap X (between the wheels)"), ("strap_y2_x", -100, "y-seam strap X (under the battery)"),
                    ("strap_y3_x", -205, "y-seam strap X (rear)"), ("strap_l1_y", 20, "left x-seam strap Y"), ("strap_l2_y", 60, "left x-seam strap Y"),
                    ("strap_r1_y", -30, "right x-seam strap Y (under the relay)"), ("strap_r2_y", -120, "right x-seam strap Y")]:
    addp(nm, v, "mm", "Seam strap: " + note)
# battery retention ribs (integral to the base plate)
addp("batt_rib_t", 2, "mm", "Battery retention rib thickness (rear rib, right side rib)")
addp("batt_rib_h", 15, "mm", "Battery retention rib height (= master tray_wall_h)")
addp("wheel_top_clear", 3, "mm", "Top-plate wheel pocket: clearance over the wheel at full bump (= WheelWell keep-out)")
doc.recompute()
print([o.Name for o in doc.Objects if not o.isValid()], doc.JetsonNano.Shape.BoundBox, doc.CANable2.Shape.BoundBox)
doc.save()
