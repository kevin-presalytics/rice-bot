# Mounting validation, step e: base-plate fuse-block and fan-driver bosses -> drill-to-suit pads + pilots (products not
# chosen); camera standoffs -> pads (+-cam_mount_tol, limited by the deck camera notch); DevKitC-1 antenna keep-outs.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
setp("cam_mount_tol", "0.75", "Camera standoff pads +-: 0.75 is the most that fits (bottom pads reach |Y| 13.5 = plate edge, 0.5 inside the deck camera notch hw 14); the IMX219-120 hole pattern is unpublished")
doc.recompute()
P = doc.BasePlate_Left
bos, ins = feat(P, "MountBosses").Profile[0], feat(P, "MountInserts").Profile[0]
n = 0
for sk, kind in ((bos, "boss"), (ins, "ins")):
    for g, v in circle_constraints(sk).items():
        x = v["x"][1]
        tag = "fan_driver" if "fan_driver" in x else ("fuse" if "fuse" in x else None)
        if tag is None: continue
        sk.setExpression("Constraints[%d]" % v["d"][0], E("boss_dia + 2 * mount_tol" if kind == "boss" else "%s_insert_hole" % tag)); n += 1
print("plate circles edited", n)
C = doc.CameraBracket
so = feat(C, "BoardStandoffs002").Profile[0]
for g, v in circle_constraints(so).items(): so.setExpression("Constraints[%d]" % v["d"][0], E("cam_boss_dia + 2 * cam_mount_tol"))
doc.recompute()
for b in (P, C): print(fix_check(b))
# antenna keep-outs (thin WROOM-1 overhang beyond the PCB end; also the RF keep-out marker)
ko = doc.getObject("KO_CAN_Nodes")
if ko is None:
    ko = doc.addObject("App::DocumentObjectGroup", "KO_CAN_Nodes"); ko.Label = "CAN_Nodes"; doc.KeepOuts.addObject(ko)
for k, nm, end in (("sensor_node", "Antenna_SensorNode", "+x"), ("drive_node", "Antenna_DriveNode", "+x"), ("power_node", "Antenna_PowerNode", "-y")):
    o = doc.getObject(nm) or doc.addObject("Part::Box", nm)
    if o not in ko.Group: ko.addObject(o)
    p = "Params.%s_" % k
    if end == "+x":
        o.setExpression("Length", "Params.devkit_ant_len"); o.setExpression("Width", "Params.devkit_ant_w")
        o.setExpression(".Placement.Base.x", "%sx + %sL / 2" % (p, p)); o.setExpression(".Placement.Base.y", "%sy - Params.devkit_ant_w / 2" % p)
    else:
        o.setExpression("Length", "Params.devkit_ant_w"); o.setExpression("Width", "Params.devkit_ant_len")
        o.setExpression(".Placement.Base.x", "%sx - Params.devkit_ant_w / 2" % p); o.setExpression(".Placement.Base.y", "%sy - %sW / 2 - Params.devkit_ant_len" % (p, p))
    o.setExpression("Height", "Params.devkit_ant_t"); o.setExpression(".Placement.Base.z", "%sz + Params.pcb_t" % p)
    o.Label2 = ("WROOM-1 antenna overhang of the ESP32-C6-DevKitC-1 (%s end): devkit_ant_w x devkit_ant_len x devkit_ant_t on the PCB top "
                "(Espressif DevKitC-1 v1.2 drawing, WROOM-1 STEP). Nothing may enter it; keep metal away from it" % end)
    if o.ViewObject: o.ViewObject.ShapeColor = (0.95, 0.3, 0.3); o.ViewObject.Transparency = 60
doc.recompute()
print([(o.Name, o.Shape.BoundBox) for o in ko.Group])
doc.save()
