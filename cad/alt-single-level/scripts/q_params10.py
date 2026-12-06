# Single-level alt, step q: fixes from the first full interference run.
import FreeCAD as App, re
doc = App.getDocument("rice_bot_single_level"); P = doc.Params
def addp(name, val, unit, note):
    c = P.getCellFromAlias(name)
    if c:
        P.set(c, str(val)); r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
        P.set(("D" if col == "B" else "J") + r, "'" + note); return
    r = max(int(re.sub("[A-Z]", "", c)) for c in P.getUsedCells()) + 1
    P.set("A%d" % r, "'" + name); P.set("B%d" % r, str(val)); P.setAlias("B%d" % r, name)
    P.set("C%d" % r, "'" + unit); P.set("D%d" % r, "'" + note)
addp("ina226_y", -62, "mm", "INA226 centre Y: out of the right swing-arm zone (top 65.5), next to the battery")
addp("qi_board_y", -131.2, "mm", "Qi receiver centre Y: cradle clears the Nano fan-air keep-out")
addp("bumper_notch_z", 43, "mm", "Bumper camera notch bottom: clears the camera view cone (z 43.7 at the skin)")
addp("frame_short", 0.5, "mm", "Lip-less hanging frames stop this far above the board bottom (board held by foam tape)")
doc.recompute(); print([o.Name for o in doc.Objects if not o.isValid()]); doc.save()
