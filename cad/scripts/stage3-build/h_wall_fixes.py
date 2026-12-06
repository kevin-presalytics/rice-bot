# Stage 3 B: fixes for the wall-thickness failures found by validate_parts.py (walls < 1.2 mm).
# - insert caps: every blind M3-insert pocket now leaves insert_floor (1.2) of material instead of 1.0 / 0.8 / 1.1
# - slivers: base-plate seam strip between the riser opening and the right motor well, rear-left riser strip between the lidar
#   opening and the Nano window, the lidar leg counterbores (0.35 mm walls; the low-head screws now sit on the arm top)
# - positions: bumper-guide inserts / spring bore, switch-mount inserts, ToF-mount inserts, the DRV8874 tie slots (0.6 mm apart
#   from the SN65 slots), swing-arm disc rim around the counterbores, standoffs around M3 inserts
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
rows = [("insert_floor", "1.2", "mm", "Material left beyond a blind heat-set insert pocket (>= 1.2 wall rule; was 1.0 / 0.8)"),
        ("tof_ins_dx", "5.4", "mm", "ToF mount inserts +-X from the sensor centre (1.3 mm web to the cable slot; was 5.0)"),
        ("tie_drv_dx", "-5.2", "mm", "DRV8874 tie slots shifted -X along the board (1.2 mm from the SN65 slots, clear of deck pillar 2)")]
for i, (nm, v, u, n) in enumerate(rows):
    r = 516 + i; SH.set("A%d" % r, nm); SH.set("B%d" % r, v); SH.setAlias("B%d" % r, nm); SH.set("C%d" % r, u); SH.set("D%d" % r, n); ALIASES.add(nm)
doc.recompute()
def setp(a, v, note=None):
    c = SH.getCellFromAlias(a); SH.set(c, v)
    if note: SH.set("D" + c[1:], note)
setp("seam_boss_h", "=insert_len + insert_floor - deck / 2")
setp("tray_boss_h", "=insert_len + insert_floor")
setp("tof_mount_t", "=insert_len + insert_floor", "Mount block between the plate underside and the board (derived; stage 3: + insert_floor)")
setp("lug_t", "=insert_len + insert_floor", "Shell lug thickness (M3 insert from below; stage 3: derived, was 6.5)")
setp("cam_foot_t", "=insert_len + insert_floor", "Feet thickness (M3 insert from below; stage 3: derived, was 6.5)")
setp("splice_boss_len", "=insert_len + insert_floor - wall", "Splice insert bosses behind the skin (boss + skin = insert_len + insert_floor)")
setp("standoff_dia", "6.6", "PLACEHOLDER board standoff boss diameter on the deck (stage 3: 6 -> 6.6, 1.2 mm around the relay's M3 inserts)")
setp("guide_blk_x0", "24.5", "Guide block on the base plate: X range (stage 3: 26 -> 24.5, room for the base inserts)")
setp("guide_scr_dx", "3.3", "Guide block base inserts: X from the block rear (1.2 mm wall)")
setp("spring_x0", "33.3", "Spring bore floor X (1.2 mm from the pin insert; spring runs to the bumper skin)")
setp("swm_x0", "27", "Switch mount block rear X (stage 3; deck pillar 1 at (29, 45) is clear because the block starts at Y 51)")
setp("swm_scr_dx", "3.3"); setp("swm_scr_dy", "6.7")
# arm_disc_dia: tried +3.6 and +2.8 for a 1.2 mm rim; both hit the deck at full up-travel, so it stays gearbox_dia + 2 (open item)
doc.recompute()
for nm, ex in (("InsertBosses", "insert_len + insert_floor - (lower_board_z - plate_top_z)"), ("BridgeBosses", "insert_len + insert_floor - bridge_t"),
               ("LapBosses", "insert_len + insert_floor - deck / 2")):
    doc.getObject(nm).setExpression("Length", E(ex))
doc.LapBossTop.setExpression(".AttachmentOffset.Base.z", E("upper_deck_top + insert_len + insert_floor - deck / 2"))
for nm in ("StandoffInserts0", "StandoffInserts1", "StandoffInserts001", "StandoffInserts002", "StandoffInserts2"):
    doc.getObject(nm).setExpression("Length", E("board_standoff + deck - insert_floor"))
sk = [f for f in doc.ToFMount_L.Group if f.Label.startswith("MountInsertSketch")][0]
for k, e in list(sk.ExpressionEngine):
    if "tof_l_L / 2 - 4" in e:
        sk.setExpression(k, e.replace("(Params.tof_l_L / 2 - 4)", "Params.tof_ins_dx").replace("Params.tof_l_L / 2 - 4", "Params.tof_ins_dx"))
print("tof expr", [e for k, e in sk.ExpressionEngine])
feat(doc.LidarMount, "LegScrewCounterbores").Suppressed = True
# base-plate seam slivers (X range of the right motor well, Y between the riser opening and the motor well)
for bd in (doc.BasePlate_Left, doc.BasePlate_Right):
    for o in [o for o in bd.Group if o.Label.startswith("SeamSliverTrim")]:
        bd.removeObject(o); doc.removeObject(o.Name)
    s = relabel(sketch(bd, "SeamSliverTrimSketch", datum_by_prefix(bd, "PlateTop")), "SeamSliverTrimSketch")
    rect_r(s, "-(gearbox_dia / 2 + motor_well_clear)", "gearbox_dia / 2 + motor_well_clear",
           "-(motor_inner_y - motor_well_clear) - 0.5", "-(duct_width / 2 + fit_clear) + 0.5")
    relabel(pocket(bd, "SeamSliverTrim", s, through=True), "SeamSliverTrim")
# rear-left riser strip between the lidar opening (|Y| <= lidar_open_hw) and the Nano window
bd = doc.Shell_RearLeft
for o in [o for o in bd.Group if o.Label.startswith("RiserSliverTrim")]:
    bd.removeObject(o); doc.removeObject(o.Name)
s = relabel(sketch(bd, "RiserSliverTrimSketch", datum_by_prefix(bd, "RiserFace")), "RiserSliverTrimSketch")
rect_r(s, "lidar_open_hw - 0.5", "nano_y - nano_W / 2 + 0.5", "front_zone_max_z - wall", "shell_top_z - wall")
relabel(pocket(bd, "RiserSliverTrim", s, E("wall + 1")), "RiserSliverTrim")
doc.recompute()
for o in (doc.BasePlate_Left, doc.BasePlate_Right, doc.Shell_RearLeft, doc.ToFMount_L, doc.LidarMount, doc.BumperGuide_L, doc.SwitchMount_L,
          doc.SwingArm_L, doc.UpperDeck_Left, doc.UpperDeck_Right, doc.CameraBracket, doc.Bumper_L, doc.BatteryTray, doc.VacNodeMount, doc.Nozzle,
          doc.Shell_FrontLeft, doc.Shell_RearRight, doc.Shell_FrontRight, doc.BumperSplice):
    print(fix_check(o))
bad = [o.Name for o in doc.Objects if not o.isValid()]
print("invalid objects:", bad)
doc.save()
# second pass (after re-validation): base inserts / foot inserts 0.9 mm from the block / foot sides
setp("guide_blk_hw", "8.3", "Guide block half-width (Y): pin insert, spring bore and 2 base inserts (stage 3: 8 -> 8.3, 1.2 mm walls)")
setp("cam_foot_y1", "23.3", "Feet outer |Y| (stage 3: 23 -> 23.3, 1.2 mm around the foot inserts)")
doc.recompute(); doc.save()
print("second pass:", fix_check(doc.BumperGuide_L), fix_check(doc.CameraBracket), fix_check(doc.Bumper_L))
setp("cam_foot_x0", "22.2", "Bracket feet X range on the deck (stage 3: 22.5 -> 22.2, 1.2 mm behind the rear foot inserts)")
doc.recompute(); doc.save()
