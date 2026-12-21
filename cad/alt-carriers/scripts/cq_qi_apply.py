# Carriers variant: move the hung Qi receiver board out of MotorTravel_L / SwingArmZone_L (found by cq_qi_move.py: nearest free spot, 100 mm).
import re
def addp(name, val, unit, note):
    c = SH.getCellFromAlias(name); SH.set(c, str(val))
    row = int(c[1:]); col = "J" if 120 <= row <= 165 else "D"          # parts-table rows keep their notes in column J (D is the height H)
    SH.set(col + c[1:], "'" + note)
SH.set("D154", "6")                                                       # repair: an earlier run overwrote qi_board_H with a note
addp("qi_board_x", 8.15, "mm", "CARRIERS: moved from x -19.85, y 75.49 (layout-search position) to the nearest free spot: at the search position the board (bottom z 63.1 with hang_z 69.1; the search used a 71.0 ceiling) overlapped MotorTravel_L and SwingArmZone_L by 1.4 / 2.4 mm in Z")
addp("qi_board_y", 171.49, "mm", "CARRIERS: moved (see qi_board_x); the board is wired to the coil (qi_coil) by 2 leads, about 200 mm")
SH.recompute(); doc.recompute()
b = doc.getObject("QiReceiverBoard").Shape.BoundBox
print("QiReceiverBoard", [round(v, 1) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)])
doc.save()
