# Mounting validation, step f (after the first e2 run): M2 standoffs slimmed to the insert + 1.2 walls (a D36V28F5 underside
# part sat 3.2 mm from its hole, inside the 6.6 standoff); drill-to-suit pad tolerance per board, limited by the neighbours.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
addp("m2_standoff_dia", "=m2_insert_dia + 2.4", "mm", "M2 standoffs for the Pololu boards: insert + 1.2 walls (clears their underside parts)")
addp("relay_mount_tol", "0.8", "mm", "Relay pads +-: limited by the duct slot (|Y| 29.6) next to the front pad")
addp("fuse_mount_tol", "1", "mm", "Fuse-block pads +-: limited by the battery tray (5.3 mm from the boss centre)")
addp("fan_driver_mount_tol", "0", "mm", "Fan-driver bosses can't grow: the fan shroud is 0.28 mm from the rear boss (re-place via driver_hole_inset once the driver is chosen)")
doc.recompute()
def set_d(sk, geos, expr):
    cc = circle_constraints(sk)
    for g in geos: sk.setExpression("Constraints[%d]" % cc[g]["d"][0], E(expr))
R, L, S, P = doc.UpperDeck_Right, doc.UpperDeck_Left, doc.PowerShelf, doc.BasePlate_Left
so = feat(R, "BoardStandoffs003").Profile[0]
set_d(so, (4, 5, 6), "m2_standoff_dia"); set_d(so, (7, 8), "standoff_dia + 2 * relay_mount_tol")
sk = feat(L, "D36V50F5BStandoffs").Profile[0]; set_d(sk, list(circle_constraints(sk)), "m2_standoff_dia")
sk = feat(S, "D36V28F5Standoffs").Profile[0]; set_d(sk, list(circle_constraints(sk)), "m2_standoff_dia")
bos = feat(P, "MountBosses").Profile[0]
for g, v in circle_constraints(bos).items():
    x = v["x"][1]
    if "fan_driver" in x: set_d(bos, [g], "boss_dia + 2 * fan_driver_mount_tol")
    elif "fuse" in x: set_d(bos, [g], "boss_dia + 2 * fuse_mount_tol")
doc.recompute()
for b in (R, L, S, P): print(fix_check(b))
doc.save()
