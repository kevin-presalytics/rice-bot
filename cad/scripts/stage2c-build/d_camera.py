# Stage 2c: camera bracket. Back plate parallel to the IMX219 board (tilted camera_tilt), 4 M2 standoffs,
# two cheeks and feet on the deck (M3 inserts, screws from below the deck). The CSI ribbon leaves the board's lower edge,
# passes under the back plate and runs back over the deck to the Nano (keep-out KeepOuts/Sensors/CSIRibbon).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
r = 454
SH.set("A%d" % r, "cam_boss_dia"); SH.set("B%d" % r, "4.5"); SH.setAlias("B%d" % r, "cam_boss_dia"); SH.set("C%d" % r, "mm"); SH.set("D%d" % r, "Camera board standoff bosses")
ALIASES.add("cam_boss_dia"); doc.recompute()
grp_u = doc.getObject("Printed_Upper")
remove_body("CameraBracket")
b = body("CameraBracket", grp_u, "Printed PETG camera bracket: back plate at camera_tilt behind the IMX219 board (4 M2 standoffs, hole pattern "
         "21 x 12.5 APPROX), cheeks and feet on the deck (2 M3 inserts per side, screws from below the deck)")
yz = origin_plane(b, "YZ_Plane")
cp = b.newObject("PartDesign::Plane", "CameraPlane")
cp.AttachmentSupport = [(yz, "")]; cp.MapMode = "FlatFace"
cp.AttachmentOffset = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), 10))
cp.setExpression(".AttachmentOffset.Base.x", E("cam_y")); cp.setExpression(".AttachmentOffset.Base.y", E("cam_z"))
cp.setExpression(".AttachmentOffset.Base.z", E("cam_x")); cp.setExpression(".AttachmentOffset.Rotation.Angle", E("camera_tilt"))
cp.Visibility = False
bf = datum_on(b, "PlateFrontFace", cp, E("-(cam_board_t / 2 + cam_standoff)"))
s = sketch(b, "BackPlateSketch", bf)
rect_r(s, "-cam_plate_hw", "cam_plate_hw", "cam_plate_z0", "cam_plate_zs")
rect_r(s, "-(cam_cheek_y0 + cam_cheek_t)", "cam_cheek_y0 + cam_cheek_t", "cam_plate_zs", "cam_plate_z1")
pad(b, "BackPlate", s, E("cam_plate_t"), reversed=True)
HOLES = [("%scam_hole_w / 2" % a, "%scam_hole_h / 2" % c) for a in ("", "-") for c in ("", "-")]
s = sketch(b, "StandoffSketch", bf); circles(s, HOLES, "cam_boss_dia")
pad(b, "BoardStandoffs", s, E("cam_standoff"))
s = sketch(b, "BoardScrewSketch", bf); circles(s, HOLES, "m2_tap_dia")
pocket(b, "BoardScrewHoles", s, through=True, symmetric=True)
cl = datum(b, "CheekLeft", "XZ_Plane", E("-cam_cheek_y0"))
cr = datum(b, "CheekRight", "XZ_Plane", E("cam_cheek_y0"))
for nm, pl, rv in (("CheekL", cl, True), ("CheekR", cr, False)):
    s = sketch(b, nm + "Sketch", pl); rect_r(s, "cam_cheek_x0", "cam_cheek_x1", "upper_deck_top", "cam_cheek_top")
    pad(b, nm, s, E("cam_cheek_t"), reversed=rv)
dt = datum(b, "DeckTop", "XY_Plane", E("upper_deck_top"))
s = sketch(b, "FeetSketch", dt)
rect_r(s, "cam_foot_x0", "cam_foot_x1", "cam_cheek_y0", "cam_foot_y1"); rect_r(s, "cam_foot_x0", "cam_foot_x1", "-cam_foot_y1", "-cam_cheek_y0")
pad(b, "Feet", s, E("cam_foot_t"))
CS = [(x, y) for x in ("cam_scr1_x", "cam_scr2_x") for y in ("cam_scr_y", "-cam_scr_y")]
s = sketch(b, "FootInsertSketch", dt); circles(s, CS, "insert_dia")
pocket(b, "FootInserts", s, E("insert_len"), reversed=True)
doc.recompute()
printed_physics(b)
print(fix_check(b))
