# Stage 2c: lidar mount (plate >= 4 under the C1, web in front of it, foot over the duct to 2 legs on deck bosses).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
# deck: wheel notches run to the front edge (no thin strip in front of the wheels)
for nm in ("UpperDeck_Left", "UpperDeck_Right"):
    sk = [o for o in doc.getObject(nm).Group if o.Name.startswith("WheelNotchSketch")][0]
    for i, c in enumerate(sk.Constraints):
        pass
    # rebuild the notch rectangle: delete geometry and redraw
    sk.deleteAllGeometry()
    w0, w1 = "wheel_inner_y - wheel_well_clear", "deck_r + 5"
    yy = (w0, w1) if nm.endswith("Left") else ("-(%s)" % w1, "-(%s)" % w0)
    rect_r(sk, "-(wheel_dia / 2 + wheel_well_clear)", "deck_front_x + 5", *yy)
doc.recompute()
grp_u = doc.getObject("Printed_Upper")
remove_body("LidarMount")
b = body("LidarMount", grp_u, "Printed PETG lidar mount: plate (lidar_plate_t) under the RPLIDAR C1 with 4 M2.5 screws into its base, "
         "ribs under the plate, a web in front of the C1 and a foot over the duct to 2 legs screwed (M3) into deck-boss inserts")
pF = datum(b, "FootBottom", "XY_Plane", E("lidar_foot_z0"))
pFt = datum(b, "FootTop", "XY_Plane", E("lidar_foot_z0 + lidar_foot_t"))
pP = datum(b, "PlateBottom", "XY_Plane", E("lidar_base_z - lidar_plate_t"))
pB = datum(b, "LegBottom", "XY_Plane", E("upper_deck_top + deck_boss_h"))
xr, xw, xwf = "lidar_x - lidar_size / 2", "lidar_web_x0", "lidar_web_x0 + lidar_web_t"
s = sketch(b, "PlateSketch", pP); rect_r(s, xr, xwf, "-lidar_size / 2", "lidar_size / 2")
pad(b, "Plate", s, E("lidar_plate_t"))
s = sketch(b, "WebSketch", pF); rect_r(s, xw, xwf, "-lidar_size / 2", "lidar_size / 2")
pad(b, "Web", s, E("lidar_base_z - lidar_plate_t - lidar_foot_z0"))
s = sketch(b, "FootSketch", pF)
rect_r(s, xwf, "lidar_leg_x + lidar_leg_dia / 2", "-lidar_size / 2", "lidar_size / 2")
rect_r(s, "lidar_leg_x - lidar_leg_dia / 2", "lidar_leg_x + lidar_leg_dia / 2", "lidar_size / 2", "lidar_leg_y + lidar_leg_dia / 2")
rect_r(s, "lidar_leg_x - lidar_leg_dia / 2", "lidar_leg_x + lidar_leg_dia / 2", "-(lidar_leg_y + lidar_leg_dia / 2)", "-lidar_size / 2")
pad(b, "Foot", s, E("lidar_foot_t"))
s = sketch(b, "RibSketch", pF)
for y0, y1 in (("lidar_rib_y_in", "lidar_rib_y_in + lidar_rib_t"), ("lidar_size / 2 - lidar_rib_t", "lidar_size / 2")):
    rect_r(s, xr, xw, y0, y1); rect_r(s, xr, xw, "-(%s)" % y1, "-(%s)" % y0)
pad(b, "Ribs", s, E("lidar_base_z - lidar_plate_t - lidar_foot_z0"))
LEGS = [("lidar_leg_x", "lidar_leg_y"), ("lidar_leg_x", "-lidar_leg_y")]
s = sketch(b, "LegSketch", pB); circles(s, LEGS, "lidar_leg_dia")
pad(b, "Legs", s, E("lidar_foot_z0 - upper_deck_top - deck_boss_h"))
s = sketch(b, "LegScrewHoleSketch", pB); circles(s, LEGS, "m3_clear")
pocket(b, "LegScrewHoles", s, through=True, symmetric=True)
s = sketch(b, "LegScrewHeadSketch", pFt); circles(s, LEGS, "gb_head_dia")
pocket(b, "LegScrewCounterbores", s, E("gb_head_depth"))
LH = [("lidar_x %s lidar_hole_pitch / 2" % a, "%slidar_hole_pitch / 2" % c) for a in "-+" for c in ("", "-")]
s = sketch(b, "LidarScrewHoleSketch", pP); circles(s, LH, "lidar_screw_clear")
pocket(b, "LidarScrewHoles", s, through=True, symmetric=True)
doc.recompute()
printed_physics(b)
print(fix_check(b))
for nm in ("UpperDeck_Left", "UpperDeck_Right"): print(fix_check(doc.getObject(nm)))
