# Single-level alt, step k: mount detail parameters (channels, clips, ledges, e-stop panel), fuse block raised over the ToF screw heads.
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
setp("fuse_y", 179, "Fuse block centre Y (cradle clears the wheel well)")
setp("fuse_z", "=plate_top_z + board_standoff", "Fuse block on end ledges, 3 mm up: the ToF-mount screw heads sit under it")
addp("chan_h", 6, "mm", "Edge-standing board channel wall height (CANable, lidar USB adapter; master CANable channel = 6)")
addp("clip_t", 1, "mm", "Snap clip lip thickness")
addp("clip_over", 0.5, "mm", "Snap clip overlap over the board edge (master: 0.5)")
addp("clip_dx", 10, "mm", "Snap clip offset from the board centre along the board")
addp("clip_w", 6, "mm", "Snap clip arm width")
addp("ledge_w", 2, "mm", "Cradle support ledge width under the board ends")
addp("estop_panel_t", 3, "mm", "E-stop mounting panel thickness (22.3 mm hole; 22 mm e-stops take 1..6 mm panels)")
addp("estop_panel_y", "=estop_face_y - estop_head_H", "mm", "E-stop panel front face Y (= head back face)")
addp("estop_foot_dx", 18, "mm", "E-stop panel feet X offset from the e-stop axis (M3 inserts from below)")
doc.recompute(); print([o.Name for o in doc.Objects if not o.isValid()], P.get("estop_panel_y"), doc.FuseBlock.Shape.BoundBox)
doc.save()
