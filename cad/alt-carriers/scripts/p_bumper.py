# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Single-level alt, step p: floating front bumper (left half modelled, right = mirror) + splice plate.
# Same recipe as the master (cad/scripts/stage2c-build/e_bumper.py); guide blocks, springs and switch mounts are carried over.
# Load sl_lib.py first.
refresh_aliases()
grp_u = doc.getObject("Printed_Upper")
SKIN_IN = "front_offset - wall"
remove_body("Bumper_R"); remove_body("Bumper_L"); remove_body("BumperSplice")
b = body("Bumper_L", grp_u, "Printed PETG floating bumper, left half (right half = mirror). Skin covers the flat front and the corner arc up to "
         "bumper_top (below the top-plate top); guide tab with a slot rides on a pin in BumperGuide_L; camera notch in the centre")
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
b = body("BumperSplice", grp_u, "Printed PETG splice plate joining the two bumper halves behind the camera notch (2 M3 into the halves' inserts)")
pS = datum(b, "SpliceBack", "YZ_Plane", E("%s - splice_boss_len - splice_t" % SKIN_IN))
s = sketch(b, "SplicePlateSketch", pS); rect_r(s, "-(splice_y + 6)", "splice_y + 6", "splice_z - 8", "splice_z + 8")
pad(b, "SplicePlate", s, E("splice_t"))
s = sketch(b, "SpliceHoleSketch", pS); circles(s, [("splice_y", "splice_z"), ("-splice_y", "splice_z")], "m3_clear")
pocket(b, "SpliceHoles", s, through=True, symmetric=True)
doc.recompute()
print(finish(bl), finish(b)); printed_physics(br); doc.recompute(); print("Bumper_R", br.TypeId, br.Shape.isValid(), br.Shape.BoundBox)
doc.save()
