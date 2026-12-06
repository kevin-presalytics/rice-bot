# Stage 2c: floating front bumper (left half modelled, right = mirror), splice plate, guide blocks, springs.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
for a, v, n in [("guide_blk_x0", "26", None), ("guide_blk_hw", "8", "Guide block half-width (Y): pin insert, spring bore and 2 base inserts"),
                ("guide_pin_x", "30", "Guide pin (M3 shoulder screw into an insert in the block) X; spring bore in front of it"),
                ("splice_boss_len", "4.4", "Splice insert bosses behind the skin (boss + skin >= insert_len)")]:
    c = SH.getCellFromAlias(a); SH.set(c, v)
    if n: SH.set("D" + c[1:], n)
rows = [("guide_scr_dx", "2.5", "mm", "Guide block base inserts: X from the block rear"), ("guide_scr_dy", "5", "mm", "Guide block base inserts: +-Y from the guide line"),
        ("spring_x0", "33", "mm", "Spring bore floor X (spring runs to the bumper skin)")]
for i, (nm, v, u, n) in enumerate(rows):
    r = 455 + i; SH.set("A%d" % r, nm); SH.set("B%d" % r, v); SH.setAlias("B%d" % r, nm); SH.set("C%d" % r, u); SH.set("D%d" % r, n); ALIASES.add(nm)
doc.recompute()
grp_u = doc.getObject("Printed_Upper")
SKIN_IN = "front_offset - wall"
# ---------------- Bumper_L ----------------
remove_body("Bumper_R"); remove_body("Bumper_L")
b = body("Bumper_L", grp_u, "Printed PETG floating bumper, left half (right half = mirror). Skin covers the flat front and the corner arc; "
         "guide tab with a slot rides on a pin in BumperGuide_L; camera notch in the centre; splice bosses at Y = +-splice_y")
pB = datum(b, "BumperBottom", "XY_Plane", E("bumper_bottom"))
pN = datum(b, "NotchBottom", "XY_Plane", E("bumper_notch_z"))
pT = datum(b, "TabBottom", "XY_Plane", E("plate_top_z + guide_blk_h + fit_clear"))
pS = datum(b, "SpliceBossFace", "YZ_Plane", E("%s - splice_boss_len" % SKIN_IN))
s = sketch(b, "SkinOutlineSketch", pB); arc_region(s, "turn_radius", "bumper_end_x", "front_offset", "0")
pad(b, "SkinBlank", s, E("bumper_top - bumper_bottom"))
s = sketch(b, "HollowSketch", pB); arc_region(s, "turn_radius - wall", "bumper_end_x - 1", SKIN_IN, "-1")
pocket(b, "Hollow", s, through=True, symmetric=True)
s = sketch(b, "CornerReliefSketch", pB); rect_r(s, "bumper_end_x - 1", SKIN_IN, "-1", "turn_radius + 5")
pocket(b, "CornerRelief", s, E("bumper_corner_z0 - bumper_bottom"), reversed=True)
s = sketch(b, "CameraNotchSketch", pN); rect_r(s, SKIN_IN + " - 1", "front_offset + 1", "-1", "bumper_notch_hw")
pocket(b, "CameraNotch", s, E("bumper_top - bumper_notch_z + 1"), reversed=True)
s = sketch(b, "GuideTabSketch", pT); rect_r(s, "guide_blk_x0", SKIN_IN + " + 0.5", "bumper_guide_y - guide_blk_hw", "bumper_guide_y + guide_blk_hw")
pad(b, "GuideTab", s, E("bumper_tab_t"))
s = sketch(b, "GuideSlotSketch", pT)
rect_r(s, "guide_pin_x - guide_pin_d / 2 - fit_clear", "guide_pin_x + guide_pin_d / 2 + fit_clear + bumper_travel",
       "bumper_guide_y - guide_pin_d / 2 - fit_clear", "bumper_guide_y + guide_pin_d / 2 + fit_clear")
pocket(b, "GuideSlot", s, through=True, symmetric=True)
s = sketch(b, "SpliceBossSketch", pS); circles(s, [("splice_y", "splice_z")], "boss_dia")
pad(b, "SpliceBoss", s, E("splice_boss_len + 0.5"))
s = sketch(b, "SpliceInsertSketch", pS); circles(s, [("splice_y", "splice_z")], "insert_dia")
pocket(b, "SpliceInsert", s, E("insert_len"), reversed=True)
doc.recompute(); bl = b
br = mirror_y(bl, "Bumper_R", grp_u)
# ---------------- BumperSplice ----------------
remove_body("BumperSplice")
b = body("BumperSplice", grp_u, "Printed PETG splice plate joining the two bumper halves behind the camera notch (2 M3 into the halves' inserts)")
pS = datum(b, "SpliceBack", "YZ_Plane", E("%s - splice_boss_len - splice_t" % SKIN_IN))
s = sketch(b, "SplicePlateSketch", pS); rect_r(s, "-(splice_y + 6)", "splice_y + 6", "splice_z - 8", "splice_z + 8")
pad(b, "SplicePlate", s, E("splice_t"))
s = sketch(b, "SpliceHoleSketch", pS); circles(s, [("splice_y", "splice_z"), ("-splice_y", "splice_z")], "m3_clear")
pocket(b, "SpliceHoles", s, through=True, symmetric=True)
doc.recompute(); sp = b
# ---------------- BumperGuide_L ----------------
remove_body("BumperGuide_R"); remove_body("BumperGuide_L")
b = body("BumperGuide_L", grp_u, "Printed PETG bumper guide block on the base plate: pin insert (M3 shoulder screw) on top, return-spring bore "
         "facing the bumper, 2 M3 inserts from below (screws through the base plate)")
pP = datum(b, "PlateTop", "XY_Plane", E("plate_top_z"))
pTop = datum(b, "BlockTop", "XY_Plane", E("plate_top_z + guide_blk_h"))
pF = datum(b, "BlockFront", "YZ_Plane", E("guide_blk_x1"))
s = sketch(b, "BlockSketch", pP); rect_r(s, "guide_blk_x0", "guide_blk_x1", "bumper_guide_y - guide_blk_hw", "bumper_guide_y + guide_blk_hw")
pad(b, "Block", s, E("guide_blk_h"))
s = sketch(b, "PinInsertSketch", pTop); circles(s, [("guide_pin_x", "bumper_guide_y")], "insert_dia")
pocket(b, "PinInsert", s, E("insert_len"))
BS = [("guide_blk_x0 + guide_scr_dx", "bumper_guide_y - guide_scr_dy"), ("guide_blk_x0 + guide_scr_dx", "bumper_guide_y + guide_scr_dy")]
s = sketch(b, "BaseInsertSketch", pP); circles(s, BS, "insert_dia")
pocket(b, "BaseInserts", s, E("insert_len"), reversed=True)
s = sketch(b, "SpringBoreSketch", pF); circles(s, [("bumper_guide_y", "plate_top_z + guide_blk_h / 2")], "bumper_spring_d + 2 * fit_clear")
pocket(b, "SpringBore", s, E("guide_blk_x1 - spring_x0"))
doc.recompute(); gl = b
gr = mirror_y(gl, "BumperGuide_R", grp_u)
for o in (bl, br, sp, gl, gr): printed_physics(o)
doc.recompute()
# ---------------- springs (bought placeholders) ----------------
env_s = doc.Env_Sensors
for nm, sgn in (("BumperSpring_L", ""), ("BumperSpring_R", "-")):
    o = doc.getObject(nm)
    if o: doc.removeObject(nm)
    c = doc.addObject("Part::Cylinder", nm); env_s.addObject(c)
    c.setExpression("Radius", E("bumper_spring_d / 2")); c.setExpression("Height", E("%s - spring_x0" % SKIN_IN))
    c.Placement = App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), 90))
    c.setExpression(".Placement.Base.x", E("spring_x0")); c.setExpression(".Placement.Base.y", E("%sbumper_guide_y" % sgn))
    c.setExpression(".Placement.Base.z", E("plate_top_z + guide_blk_h / 2"))
    c.Label2 = "Bumper return spring PLACEHOLDER D5 (spring not chosen), installed between the guide block bore and the bumper skin"
    add_physics(c, source="estimate (placeholder spring, not chosen)", material="spring steel", datasheet="", collision="cylinder",
                mass_expr=E("bumper_spring_m * 1 g"), density=1.0)
    c.ViewObject.ShapeColor = (0.7, 0.7, 0.75)
doc.recompute()   # the shape must exist before the Density expression refers to it
for nm in ("BumperSpring_L", "BumperSpring_R"):
    doc.getObject(nm).setExpression("Density", E("bumper_spring_m / .Shape.Volume * 1000"))
# ---------------- base-plate screw holes for the guide blocks ----------------
def plate_top(bd):
    return [o for o in bd.Group if o.TypeId == "PartDesign::Plane" and o.Label.startswith("PlateTop")][0]
for bd, sg in ((doc.BasePlate_Left, ""), (doc.BasePlate_Right, "-")):
    for f in ("BumperGuideScrewHoles",):
        o = doc.getObject(f + ("" if sg == "" else "001"))
    old = [o for o in bd.Group if o.Label in ("BumperGuideScrewHoles", "BumperGuideScrewHoleSketch")]
    for o in old: bd.removeObject(o); doc.removeObject(o.Name)
    s = sketch(bd, "BumperGuideScrewHoleSketch", plate_top(bd))
    circles(s, [(x, "%s(%s)" % (sg, y)) for x, y in BS], "m3_clear")
    pocket(bd, "BumperGuideScrewHoles", s, through=True)
doc.recompute()
for o in (bl, br, sp, gl, gr, doc.BasePlate_Left, doc.BasePlate_Right):
    print(o.Name, o.Shape.isValid(), "vol %.1f" % (o.Shape.Volume / 1000), o.Shape.BoundBox, check_body(o) if o.TypeId == "PartDesign::Body" else "")
