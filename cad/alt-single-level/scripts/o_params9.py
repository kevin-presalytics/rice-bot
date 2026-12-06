# Single-level alt, step o: cup / hatch / camera / bumper parameters; IMU and vac CAN board re-spaced (cradle walls).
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
addp("imu_y", 41, "mm", "IMU centre Y (hanging cradle clears the lidar cup wall)")
addp("vac_can_y", 60, "mm", "Vac-node CAN board centre Y (cradle clears the IMU cradle)")
addp("m25_cbore_d", 5, "mm", "M2.5 head counterbore (head 4.5 + 0.5), C1 screws from below the cup floor")
addp("m25_cbore_depth", 2.5, "mm", "M2.5 counterbore depth: 1.5 floor left, M2.5 x 5 screws -> 3.5 into the C1 (max 4)")
addp("cup_cable_w", 12, "mm", "PLACEHOLDER C1 cable notch width in the cup's right wall (connector position to verify)")
addp("cup_cable_h", 10, "mm", "PLACEHOLDER C1 cable notch height above the cup floor")
addp("gasket_t", 1.5, "mm", "Foam gasket (bin rim / hatch seal rim, fan box top)")
addp("finger_d", 20, "mm", "Bin hatch finger recess diameter")
addp("cam_plate_z0", -8, "mm", "Camera back plate bottom (board coords): stays above the nozzle (z 49.2)")
addp("bumper_notch_z", 47, "mm", "Bumper camera notch bottom: below the lens (z 48.9)")
doc.recompute(); print([o.Name for o in doc.Objects if not o.isValid()]); doc.save()
