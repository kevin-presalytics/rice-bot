# Stage 2a: swing arm (trailing arm) + pivot bracket, left modeled, right mirrored.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/b_plate_E.py").read())
for n in ["SwingArm_R", "ArmBracket_R", "SwingArm_L", "ArmBracket_L", "Spring_R", "Spring_L"]:
    o = doc.getObject(n)
    if o:
        if o.TypeId == "PartDesign::Body": o.removeObjectsFromDocument()
        doc.removeObject(n)

# ---------- SwingArm_L ----------
b = body("SwingArm_L", grp_c, "Printed PETG trailing arm, left. Plate on the JGB37 gearbox face (6x M3 low-head), pivot on a shoulder bolt behind the axle")
inner = datum(b, "ArmInnerFace", "XZ_Plane", E("-motor_outer_y"))          # plane at Y = motor_outer_y (normal -Y)
outer = datum(b, "ArmOuterFace", "XZ_Plane", E("-(motor_outer_y + arm_plate_t)"))
s = sketch(b, "FaceDiscSketch", inner); circle(s, "0", E("motor_axis_z"), E("arm_disc_dia"))
pad(b, "FaceDisc", s, E("arm_plate_t"), reversed=True)
s = sketch(b, "ArmBeamSketch", inner); rect2(s, E("pivot_x"), "0", E("pivot_z - arm_band_h / 2"), E("pivot_z + arm_band_h / 2"))
pad(b, "ArmBeam", s, E("arm_plate_t"), reversed=True)
s = sketch(b, "PivotBossSketch", inner); circle(s, E("pivot_x"), E("pivot_z"), E("arm_boss_dia"))
pad(b, "PivotBoss", s, E("arm_plate_t"), reversed=True)
ltop = datum(b, "LedgeTop", "XY_Plane", E("ledge_top"))
s = sketch(b, "SpringLedgeSketch", ltop); rect2(s, E("ledge_x0"), E("ledge_x1"), E("ledge_y_in"), E("motor_outer_y + 1"))
pad(b, "SpringLedge", s, E("ledge_t"), reversed=True)
s = sketch(b, "SpringSeatSketch", ltop); circle(s, E("spring_x"), E("spring_y"), E("spring_od + 1"))
pocket(b, "SpringSeat", s, E("spring_seat"))
pts = [(E("gb_pcd / 2 * cos(%d)" % a), E("motor_axis_z + gb_pcd / 2 * sin(%d)" % a)) for a in range(0, 360, 60)]
s = sketch(b, "GearboxScrewSketch", outer)
for x, y in pts: circle(s, x, y, E("m3_clear"))
pocket(b, "GearboxScrewHoles", s, through=True, symmetric=True)
s = sketch(b, "ScrewHeadSketch", outer)
for x, y in pts: circle(s, x, y, E("gb_head_dia"))
pocket(b, "ScrewHeadCounterbores", s, E("gb_head_depth"), reversed=True)
s = sketch(b, "HubClearanceSketch", outer); circle(s, "0", E("axle_z"), E("hub_clear_dia"))
pocket(b, "HubClearance", s, through=True, symmetric=True)
s = sketch(b, "PivotHoleSketch", outer); circle(s, E("pivot_x"), E("pivot_z"), E("pivot_d + fit_clear"))
pocket(b, "PivotHole", s, through=True, symmetric=True)
doc.recompute()
arm = b

# ---------- ArmBracket_L ----------
b = body("ArmBracket_L", grp_c, "Printed PETG pivot bracket, left: pivot tower (M3 insert for the shoulder bolt), fixed spring tab, +-travel stops, wheel-drop switch pedestal. 2x M3 from below into inserts")
top = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
ftop = datum(b, "FlangeTop", "XY_Plane", E("plate_top_z + flange_t"))
ttop = datum(b, "TabTop", "XY_Plane", E("ledge_top + spring_len + tab_t"))
tbot = datum(b, "TabBottom", "XY_Plane", E("ledge_top + spring_len"))
tface = datum(b, "TowerOuterFace", "XZ_Plane", E("-(motor_outer_y - fit_clear)"))
YO = "motor_outer_y - fit_clear"
s = sketch(b, "FlangeSketch", top); rect2(s, E("bracket_x0"), E("-(gearbox_dia / 2 + motor_well_clear) - 0.5"), E("flange_y_in"), E(YO))
pad(b, "Flange", s, E("flange_t"))
s = sketch(b, "TowerSketch", ftop); rect2(s, E("bracket_x0"), E("tower_x1"), E("tower_y_in"), E(YO))
pad(b, "PivotTower", s, E("ledge_top + spring_len + tab_t - (plate_top_z + flange_t)"))
s = sketch(b, "SpringTabSketch", ttop); rect2(s, E("tower_x1 - 1"), E("tab_x1"), E("tower_y_in"), E(YO))
pad(b, "SpringTab", s, E("tab_t"), reversed=True)
s = sketch(b, "UpStopSketch", tbot); rect2(s, E("stop_x - 1.5"), E("stop_x + 1.5"), E("stop_y"), E("stop_y + 4"))
pad(b, "UpStop", s, E("spring_len - stop_gap"), reversed=True)
s = sketch(b, "DownStopSketch", ftop); rect2(s, E("stop_x - 1.5"), E("stop_x + 1.5"), E("stop_y"), E("stop_y + 4"))
pad(b, "DownStop", s, E("ledge_top - ledge_t - stop_gap - (plate_top_z + flange_t)"))
s = sketch(b, "SwitchPedestalSketch", ftop)
rect2(s, E("drop_sw_l_x - drop_sw_l_L / 2"), E("drop_sw_l_x + drop_sw_l_L / 2"), E("drop_sw_l_y - drop_sw_l_W / 2"), E("drop_sw_l_y + drop_sw_l_W / 2"))
pad(b, "SwitchPedestal", s, E("drop_sw_l_z - (plate_top_z + flange_t)"))
s = sketch(b, "BaseInsertSketch", top)
circle(s, E("pivot_x"), E("tower_y_in + 5"), E("insert_dia")); circle(s, E("drop_sw_l_x"), E("drop_sw_l_y"), E("insert_dia"))
pocket(b, "BaseInserts", s, E("insert_len"), reversed=True)
s = sketch(b, "PivotInsertSketch", tface); circle(s, E("pivot_x"), E("pivot_z"), E("insert_dia"))
pocket(b, "PivotInsert", s, E("insert_len"), reversed=True)
doc.recompute()
brk = b

# ---------- mirrors and springs ----------
for src, nm in ((arm, "SwingArm_R"), (brk, "ArmBracket_R")):
    m = doc.addObject("Part::Mirroring", nm); m.Source = src; m.Normal = V(0, 1, 0); m.Base = V(0, 0, 0)
    m.Label2 = "Mirror of %s about Y = 0 (edit the left part)" % src.Name
    grp_c.addObject(m); src.Visibility = True
envd = doc.getObject("Env_Drive")
sp = doc.addObject("Part::Cylinder", "Spring_L")
sp.setExpression("Radius", E("spring_od / 2")); sp.setExpression("Height", E("spring_len + spring_seat"))
sp.setExpression(".Placement.Base.x", E("spring_x")); sp.setExpression(".Placement.Base.y", E("spring_y")); sp.setExpression(".Placement.Base.z", E("ledge_top - spring_seat"))
sp.Label2 = "Compression spring D10 placeholder (task: D8-10), approx"
envd.addObject(sp)
spr = doc.addObject("Part::Mirroring", "Spring_R"); spr.Source = sp; spr.Normal = V(0, 1, 0); envd.addObject(spr)
doc.recompute()
for o in (arm, brk):
    printed_physics(o)
    print(o.Name, o.Shape.isValid(), len(o.Shape.Solids), "vol %.1f cm3" % (o.Shape.Volume / 1000), o.Shape.BoundBox, check_body(o))
for n in ("SwingArm_R", "ArmBracket_R"):
    o = doc.getObject(n); printed_physics(o); print(n, o.Shape.isValid(), o.Shape.BoundBox)
doc.recompute()
