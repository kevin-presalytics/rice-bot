# Stage 2a: printed-part parameters (rows 167+) and the few stage-1 values that move.
rows = [
 ("# Printed parts (stage 2a). PETG; brief section 4", None, None, None),
 ("fit_clear", "0.3", "mm", "Clearance for fits (brief section 4)"),
 ("insert_dia", "4.2", "mm", "Hole for M3 heat-set inserts (brief section 4)"),
 ("insert_len", "5.7", "mm", "PLACEHOLDER: typical M3 heat-set insert length; check the purchased inserts"),
 ("m3_clear", "3.4", "mm", "M3 clearance hole (brief section 4)"),
 ("boss_dia", "8", "mm", "PLACEHOLDER insert/screw boss diameter"),
 ("petg_density", "1.27", "g/cm3", "PETG solid density (brief section 5)"),
 ("petg_fill", "0.45", "", "ASSUMED effective fill factor (40% infill + 3 perimeters), per the stage 2a task"),
 ("plate_inset", "=wall + fit_clear", "mm", "Base plate edge inset from the D outline: shell wall + fit"),
 ("plate_r", "=turn_radius - plate_inset", "mm", "Base plate rear-arc radius (derived)"),
 ("plate_front_x", "=front_offset - bumper_depth", "mm", "Base plate front edge: behind the bumper zone (derived)"),
 ("seam_y", "-45", "mm", "Base plate split line (lengthwise; a front/rear split can't fit 220 x 220, see notes)"),
 ("lap_w", "16", "mm", "PLACEHOLDER lap-joint overlap width (each ledge = deck/2 thick)"),
 ("seam_boss_h", "=insert_len + 1 - deck / 2", "mm", "Boss height on the upper lap ledge so an insert fits (derived)"),
 ("motor_well_clear", "2.5", "mm", "PLACEHOLDER clearance around the gearbox where the motor dips through the plate"),
 ("wheel_well_clear", "3", "mm", "Wheel well clearance around the wheel (task)"),
 ("caster_hole_pitch", "15.5", "mm", "Caster mounting holes on Y = 0, from the Pololu #955 STEP (holes D2.41)"),
 ("caster_insert_dia", "3.2", "mm", "PLACEHOLDER hole for M2 heat-set inserts (caster screws M2 from below)"),
 ("cable_slot_w", "4", "mm", "PLACEHOLDER cable pass-through width"),
 ("cable_slot_l", "10", "mm", "PLACEHOLDER cable pass-through length"),
 ("fan_boss_r", "=fan_L / 2 + fit_clear + boss_dia / 2 + 0.7", "mm", "Radius of the 4 fan-clamp bosses around the blower (derived)"),
 ("fan_boss_ang", "50", "deg", "PLACEHOLDER fan-clamp boss angle from +X (+-, and 180 -+); keeps clear of the outlet and the tray"),
 ("fuse_boss_inset", "5", "mm", "PLACEHOLDER fuse-block ear hole inset from its Y ends (hole pattern unknown)"),
 ("driver_hole_inset", "3.5", "mm", "PLACEHOLDER fan-driver board hole inset from the corners (pattern unknown)"),
 ("# Battery tray", None, None, None),
 ("tray_wall_h", "15", "mm", "PLACEHOLDER tray wall height"),
 ("tray_lug_t", "2", "mm", "Front lug thickness: fits between the battery and MotorTravel (X -19.5)"),
 ("tray_lug_y", "35", "mm", "Front lugs start at |Y| = this (clear of DuctRiser |Y| 29 and the encoders)"),
 ("tray_boss_h", "=insert_len + 1", "mm", "Tray screw bosses (insert from below)"),
 ("tray_rear_boss_x", "=battery_x - battery_L / 2 - fit_clear - wall - 2.3", "mm", "Rear tray bosses X (derived)"),
 ("tray_rear_boss_y", "30", "mm", "Rear tray bosses |Y| (between the fan bosses and the seam)"),
 ("tray_side_boss_x", "-30", "mm", "Side tray bosses X (in front of the fuse block)"),
 ("strap_w", "20", "mm", "PLACEHOLDER hook-and-loop strap width; slots strap_w + 2 x 3"),
 ("strap_y", "37", "mm", "Strap slot inner edge |Y| (strap clear of the duct, |Y| 22.5)"),
 ("# Swing arms (trailing arm, left modeled, right mirrored)", None, None, None),
 ("arm_plate_t", "4", "mm", "Arm plate on the gearbox face; fits inside the hub's D12 boss length (STEP)"),
 ("gb_pcd", "31", "mm", "JGB37 face holes PCD approx (brief); 6x M3 at 0, 60, ... deg (orientation approx)"),
 ("gb_head_dia", "6.3", "mm", "Counterbore for low-head M3 screws (DIN 7984 head 5.5 + clearance) PLACEHOLDER"),
 ("gb_head_depth", "2", "mm", "Counterbore depth (DIN 7984 head height 2) PLACEHOLDER"),
 ("hub_boss_dia", "12", "mm", "Pololu 6 mm hub inner boss diameter, from the STEP"),
 ("hub_clear_dia", "13", "mm", "Arm hole around the hub boss (0.5 radial)"),
 ("arm_disc_dia", "=gearbox_dia + 2", "mm", "Arm face disc on the gearbox"),
 ("arm_band_h", "14", "mm", "PLACEHOLDER arm beam height"),
 ("pivot_x", "-44", "mm", "Arm pivot behind the axle"),
 ("pivot_z", "=motor_axis_z", "mm", "Pivot height (beam is horizontal)"),
 ("pivot_d", "4", "mm", "PLACEHOLDER shoulder-bolt shoulder D4 (M3 thread) into an insert in the bracket"),
 ("arm_boss_dia", "14", "mm", "PLACEHOLDER pivot boss on the arm"),
 ("ledge_x0", "-34", "mm", "Spring ledge rear X"),
 ("ledge_x1", "-21", "mm", "Spring ledge front X (gearbox at -18.5)"),
 ("ledge_y_in", "84", "mm", "Spring ledge inner |Y| (over the wheel-drop switch)"),
 ("ledge_t", "4", "mm", "Spring ledge thickness"),
 ("ledge_top", "=pivot_z + arm_band_h / 2", "mm", "Spring ledge top Z (derived)"),
 ("spring_od", "10", "mm", "PLACEHOLDER compression spring OD (task: 8-10)"),
 ("spring_len", "10", "mm", "PLACEHOLDER installed spring length"),
 ("spring_seat", "1.5", "mm", "Spring seat recess depth in the ledge"),
 ("spring_x", "-27.5", "mm", "Spring axis X"),
 ("spring_y", "98", "mm", "Spring axis |Y|"),
 ("stop_x", "-23.5", "mm", "Travel-stop posts X (3 x 4 posts)"),
 ("stop_y", "104", "mm", "Travel-stop posts inner |Y|"),
 ("stop_gap", "=susp_travel * (stop_x - pivot_x) / (0 - pivot_x)", "mm", "Stop gap at the posts for +-susp_travel at the wheel (derived)"),
 ("drop_sw_gap", "3", "mm", "PLACEHOLDER lever gap: switch top to ledge underside"),
 ("bracket_x0", "-50", "mm", "Arm bracket rear X"),
 ("tower_x1", "-38", "mm", "Pivot tower front X"),
 ("tower_y_in", "92", "mm", "Pivot tower inner |Y|"),
 ("flange_y_in", "80", "mm", "Bracket flange inner |Y|"),
 ("flange_t", "3", "mm", "Bracket flange thickness"),
 ("tab_t", "4", "mm", "Fixed spring tab thickness"),
 ("tab_x1", "-20.6", "mm", "Fixed tab front X"),
 ("# ToF cliff-sensor mounts", None, None, None),
 ("tof_mount_t", "=insert_len + 1", "mm", "Mount block between the plate underside and the board (derived)"),
]
r = 167
for name, val, unit, note in rows:
    SH.set("A%d" % r, "'" + name if name.startswith("#") else name)
    if val is not None:
        SH.set("B%d" % r, val)
        SH.setAlias("B%d" % r, name)
        SH.set("C%d" % r, unit)
        SH.set("D%d" % r, note)
    r += 1
print("last row", r - 1)
# stage-1 values that move
SH.set("B45", "78"); SH.set("D45", "Swing-arm space inner Y; 66 -> 78 in stage 2a (battery-tray side bosses at |Y| 66-74)")
# wheel-drop switches: under the arm's spring ledge
SH.set("E133", "-27"); SH.set("F133", "90"); SH.set("G133", "=ledge_top - ledge_t - drop_sw_gap - drop_sw_l_H")
SH.set("E134", "-27"); SH.set("F134", "-90"); SH.set("G134", "=ledge_top - ledge_t - drop_sw_gap - drop_sw_r_H")
SH.set("I133", "Wheel-drop microswitch under the left arm's spring ledge (stage 2a) approx; mass PLACEHOLDER")
SH.set("I134", "Wheel-drop microswitch under the right arm's spring ledge (stage 2a) approx; mass PLACEHOLDER")
# ToF: rotated 90 deg (18 along X) and lifted onto a mount under the plate, clear of the wheel wells
for row, ys in ((129, "155.5"), (130, "-155.5")):
    SH.set("B%d" % row, "18"); SH.set("C%d" % row, "13"); SH.set("E%d" % row, "32"); SH.set("F%d" % row, ys)
    SH.set("G%d" % row, "=base_z - tof_mount_t - %s" % ("tof_l_H" if row == 129 else "tof_r_H"))
    SH.set("I%d" % row, "ToF cliff sensor 18x13x3 approx (rotated: 18 along X), facing down, on a printed mount; mass PLACEHOLDER")
doc.recompute()
for a in ["stop_gap", "ledge_top", "tof_l_z", "drop_sw_l_z", "plate_r", "plate_front_x", "seam_boss_h", "tray_rear_boss_x", "fan_boss_r", "arm_zone_y_in"]:
    print(a, round(ev("Params." + a), 3))
print("errors:", [o.Name for o in doc.Objects if not o.isValid()])
