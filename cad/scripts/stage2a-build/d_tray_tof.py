# Stage 2a: battery tray (walls, front lugs, strap slots, 4 insert bosses) and ToF cliff-sensor mounts.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/b_plate_E.py").read())
for n in ["BatteryTray", "ToFMount_R", "ToFMount_L"]:
    o = doc.getObject(n)
    if o:
        if o.TypeId == "PartDesign::Body": o.removeObjectsFromDocument()
        doc.removeObject(n)
BX0, BX1 = "battery_x - battery_L / 2 - fit_clear", "battery_x + battery_L / 2 + fit_clear"
YI, YO = "battery_W / 2 + fit_clear", "battery_W / 2 + fit_clear + wall"
b = body("BatteryTray", grp_c, "Printed PETG battery tray: U-frame around the 130x70x35 pack (open at the front for the duct riser), strap slots, 4x M3 from below")
top = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
mid = datum(b, "BatteryMidplane", "YZ_Plane", E("battery_x"))
s = sketch(b, "RearWallSketch", top); rect2(s, E("%s - wall" % BX0), E(BX0), E("-(%s)" % YO), E(YO))
pad(b, "RearWall", s, E("tray_wall_h"))
s = sketch(b, "SideWallSketch", top)
rect2(s, E("%s - wall" % BX0), E("%s + tray_lug_t" % BX1), E(YI), E(YO))
rect2(s, E("%s - wall" % BX0), E("%s + tray_lug_t" % BX1), E("-(%s)" % YO), E("-(%s)" % YI))
pad(b, "SideWalls", s, E("tray_wall_h"))
s = sketch(b, "FrontLugSketch", top)
rect2(s, E(BX1), E("%s + tray_lug_t" % BX1), E("tray_lug_y"), E(YI))
rect2(s, E(BX1), E("%s + tray_lug_t" % BX1), E("-(%s)" % YI), E("-tray_lug_y"))
pad(b, "FrontLugs", s, E("tray_wall_h"))
BOSS = [("tray_rear_boss_x", "tray_rear_boss_y"), ("tray_rear_boss_x", "-tray_rear_boss_y"),
        ("tray_side_boss_x", "%s + 2" % YO), ("tray_side_boss_x", "-(%s + 2)" % YO)]
s = sketch(b, "TrayBossSketch", top)
for x, y in BOSS: circle(s, E(x), E(y), E("boss_dia"))
pad(b, "TrayBosses", s, E("tray_boss_h"))
s = sketch(b, "TrayInsertSketch", top)
for x, y in BOSS: circle(s, E(x), E(y), E("insert_dia"))
pocket(b, "TrayInserts", s, E("insert_len"), reversed=True)
s = sketch(b, "StrapSlotSketch", mid)      # sketch x = Y, y = Z
rect2(s, E("strap_y"), E("strap_y + strap_w + 2"), E("plate_top_z + 3"), E("plate_top_z + 6"))
rect2(s, E("-(strap_y + strap_w + 2)"), E("-strap_y"), E("plate_top_z + 3"), E("plate_top_z + 6"))
pocket(b, "StrapSlots", s, through=True, symmetric=True)
doc.recompute(); tray = b

b = body("ToFMount_L", grp_c, "Printed PETG ToF cliff-sensor mount, left front corner: block under the plate, 2x M3 from the top into inserts; board (18x13) faces down")
bot = datum(b, "PlateBottom", "XY_Plane", E("base_z"))
s = sketch(b, "MountBlockSketch", bot)
rect2(s, E("tof_l_x - tof_l_L / 2 - 1"), E("tof_l_x + tof_l_L / 2 + 1"), E("tof_l_y - tof_l_W / 2 - 1"), E("tof_l_y + tof_l_W / 2 + 1"))
pad(b, "MountBlock", s, E("tof_mount_t"), reversed=True)
s = sketch(b, "MountInsertSketch", bot)
circle(s, E("tof_l_x - (tof_l_L / 2 - 4)"), E("tof_l_y"), E("insert_dia")); circle(s, E("tof_l_x + (tof_l_L / 2 - 4)"), E("tof_l_y"), E("insert_dia"))
pocket(b, "MountInserts", s, E("insert_len"))
s = sketch(b, "CableSlotSketch", bot)
rect2(s, E("tof_l_x - cable_slot_w / 2"), E("tof_l_x + cable_slot_w / 2"), E("tof_l_y - cable_slot_l / 2"), E("tof_l_y + cable_slot_l / 2"))
pocket(b, "CableSlot", s, through=True, symmetric=True)
doc.recompute(); tof = b
m = doc.addObject("Part::Mirroring", "ToFMount_R"); m.Source = tof; m.Normal = V(0, 1, 0); m.Label2 = "Mirror of ToFMount_L about Y = 0"
grp_c.addObject(m); tof.Visibility = True
doc.recompute()
for o in (tray, tof, m):
    printed_physics(o)
doc.recompute()
for o in (tray, tof, m):
    print(o.Name, o.Shape.isValid(), len(o.Shape.Solids), "vol %.1f cm3" % (o.Shape.Volume / 1000), o.Shape.BoundBox, check_body(o) if o.TypeId == "PartDesign::Body" else "")
    if o.TypeId == "PartDesign::Body":
        for f in o.Group:
            if f.isDerivedFrom("PartDesign::FeatureAddSub") and f.BaseFeature and f.Shape.Volume - f.BaseFeature.Shape.Volume > -0.01 and f.isDerivedFrom("PartDesign::Pocket"):
                print("  pocket removed nothing:", f.Label)
doc.save(); print("saved")
