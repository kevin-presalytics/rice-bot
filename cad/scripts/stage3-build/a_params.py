# Stage 3: new Params rows (477+; note: the clip rows pcb_t..clip_relief were first added at rows 511-515 by a separate call, this file is the record) for the bumper-switch mounts, plate corner trim, cable-tie slots, seam alignment and lidar gussets.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
rows = [
    ("# Stage 3 (final)", None, None, None),
    ("bsw_gap", "1.5", "mm", "Bumper switch: free gap between the bumper skin and the lever tip at rest"),
    ("bsw_pretravel", "1", "mm", "PLACEHOLDER lever-tip pretravel to the operating point (switch not chosen: read PT at the lever tip from its datasheet)"),
    ("bsw_trip", "=bsw_gap + bsw_pretravel", "mm", "Bumper travel at which the switch trips (derived; target 1.5-4)"),
    ("bsw_lever_free", "4.1", "mm", "PLACEHOLDER lever-tip free height above the switch body face (switch not chosen); needs PT + OT >= bumper_travel - bsw_gap"),
    ("bsw_lever_len", "17", "mm", "PLACEHOLDER lever length along Y (envelope)"),
    ("bsw_lever_w", "3", "mm", "PLACEHOLDER lever width (Z) (envelope)"),
    ("bsw_lever_m", "0.2", "g", "PLACEHOLDER estimate, lever mass (stamped steel strip)"),
    ("bsw_stop_x", "=front_offset - wall - bumper_travel", "mm", "Hard-stop face of the switch mount: the skin lands on it at bumper_travel (derived)"),
    ("bsw_hole_pitch", "9.5", "mm", "PLACEHOLDER switch mounting-hole pitch (along Y), common 20 x 10 lever microswitch; verify"),
    ("m2_insert_len", "4", "mm", "PLACEHOLDER M2 heat-set insert length"),
    ("swm_x0", "31", "mm", "Switch mount block rear X (clear of deck pillar 1 at (29, 45))"),
    ("swm_scr_dx", "2.5", "mm", "Switch mount base inserts (M3 from below): X from the block rear"),
    ("swm_scr_dy", "7.5", "mm", "Switch mount base inserts: +-Y from the switch centre"),
    ("bumper_trim_r", "=plate_r", "mm", "Plate front-corner trim: arc of this radius about (-bumper_travel, 0), so the bumper corners clear the plate at full travel"),
    ("tie_slot_w", "4", "mm", "PLACEHOLDER cable-tie slot length (tie width 2.5-3.6 + clearance)"),
    ("tie_slot_t", "2", "mm", "PLACEHOLDER cable-tie slot width (tie thickness + clearance)"),
    ("tie_gap", "0.5", "mm", "Gap between a cradle wall and its tie slot"),
    ("align_pin_d", "3", "mm", "Printed alignment pins on the lower lap ledges (base plate, deck)"),
    ("align_pin_h", "1.6", "mm", "Alignment pin height (upper ledge is deck/2 = 2 thick, through hole)"),
    ("align_hole_d", "=align_pin_d + 2 * fit_clear", "mm", "Hole for the alignment pins (derived)"),
    ("plate_pin1_x", "26", "mm", "Base-plate lap pins X (between the motor well and the seam screw at 36)"),
    ("plate_pin2_x", "-128", "mm", "Base-plate lap pin 2 X (between the seam screws at -101 and -155)"),
    ("deck_pin1_x", "15.75", "mm", "Deck lap pins X (between the lap screw at 6 and the camera screws at 25.5 / 36)"),
    ("deck_pin2_x", "30.75", "mm", ""),
    ("ftongue_x0", "-14", "mm", "Front-cover seam tongue (right piece, under the left skin): X range"),
    ("ftongue_x1", "-4", "mm", ""),
    ("ftongue2_x0", "6", "mm", "Second front tongue X range (behind post 1; 44..47 entered BumperZone)"),
    ("ftongue2_x1", "14", "mm", ""),
    ("step_tongue_len", "6", "mm", "Rear-cover tongues forward under the front-cover skin at the step"),
    ("step_tongue_y0", "120", "mm", "Step tongues |Y| range (outside the Nano window and the lidar opening)"),
    ("step_tongue_y1", "140", "mm", ""),
    ("lidar_gusset_y0", "=deck_slot_hw + 0.4", "mm", "Lidar leg gussets: inner |Y| (clear of the duct slot)"),
    ("pcb_t", "1.6", "mm", "PLACEHOLDER board thickness for the snap clips"),
    ("clip_w", "5", "mm", "Snap clip width (power node and its SN65: no room for tie slots)"),
    ("clip_hook", "0.5", "mm", "Snap clip hook overhang over the board edge (post strain ~3.6 % at 5 mm post length)"),
    ("clip_hook_t", "1.2", "mm", "Snap clip hook thickness (>= 1.2 wall rule)"),
    ("clip_relief", "0.5", "mm", "Gap that frees the clip post from the cradle wall and ledge"),
    ("petg_E", "1500", "MPa", "ASSUMED effective Young's modulus of printed PETG (solid ~2000; 3 perimeters + 40 % infill), for the stiffness estimates"),
]
r0 = 477
for i, (nm, v, u, n) in enumerate(rows):
    r = r0 + i
    SH.set("A%d" % r, ("'" + nm) if v is None else nm)
    if v is None: continue
    SH.set("B%d" % r, v); SH.setAlias("B%d" % r, nm); SH.set("C%d" % r, u); SH.set("D%d" % r, n); ALIASES.add(nm)
# bumper switches: X derived from the lever geometry, Y 60 -> 61 (block clears deck pillar 1)
SH.set("E131", "=front_offset - wall - bsw_gap - bsw_lever_free - bump_sw_l_L / 2"); SH.set("F131", "61")
SH.set("E132", "=bump_sw_l_x"); SH.set("F132", "=-bump_sw_l_y")
SH.set("I131", "'Bumper microswitch approx; mass PLACEHOLDER; stage 3: X from the lever gap (bsw_*), Y 60 -> 61")
SH.set("I132", "'Bumper microswitch approx; mass PLACEHOLDER; mirror of bump_sw_l")
c = SH.getCellFromAlias("bumper_corner_z0")
SH.set("D" + c[1:], "UNUSED since stage 3: the CornerRelief pocket is suppressed and the corners come down to bumper_bottom (plate corners trimmed)")
doc.recompute()
print("rows %d-%d" % (r0, r0 + len(rows) - 1), "bump_sw_l_x", SH.get("bump_sw_l_x"), "trip", SH.get("bsw_trip"), "stop_x", SH.get("bsw_stop_x"))
