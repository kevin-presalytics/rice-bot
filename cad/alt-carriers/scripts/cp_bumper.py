# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Carriers variant, step 4: the floating front bumper at R 258. Each half is 253 mm long in Y, so it is split into an inner and an outer piece
# at y = +-bumper_seam_y (each piece fits the 220 x 220 bed). 4 pieces: Bumper_L (inner), Bumper_LO (outer), Bumper_R, Bumper_RO (mirrors).
# Splices: BumperSplice (centre, as before) + BumperSplice_L / _R (inner-outer seams). Load sl_lib.py and ca_lib.py first.
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/cp_bumper.py
import re
refresh_aliases()
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c:
        SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name)
    SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)
addp("bumper_seam_y", 126, "mm", "CARRIERS R258: bumper inner/outer split line (each half is 253 long, bed 220); pieces 126 and 127.7 long")
addp("bseam_boss_dy", 9, "mm", "Splice boss offset from the seam (each side)")
doc.recompute(); refresh_aliases()
grp_u = doc.getObject("Printed_Upper")
SKIN_IN = "front_offset - wall"
for n in ("Bumper_R", "Bumper_RO", "Bumper_L", "Bumper_LO", "BumperSplice", "BumperSplice_L", "BumperSplice_R"): remove_body(n)

def piece(name, ylo, yhi, inner):
    b = body(name, grp_u, "Printed PETG floating bumper, left %s piece (right = mirror). Skin covers the flat front and the corner arc up to "
             "bumper_top (below the top-plate top); %s" % ("inner" if inner else "outer", "guide tab with a slot rides on a pin in BumperGuide_L; camera notch in the centre" if inner else "joined to the inner piece by BumperSplice_L"))
    pB = datum(b, "BumperBottom", "XY_Plane", E("bumper_bottom"))
    pN = datum(b, "NotchBottom", "XY_Plane", E("bumper_notch_z"))
    pT = datum(b, "TabBottom", "XY_Plane", E("plate_top_z + guide_blk_h + fit_clear"))
    pS = datum(b, "SpliceBossFace", "YZ_Plane", E("%s - splice_boss_len" % SKIN_IN))
    s = sketch(b, "SkinOutlineSketch", pB); clip_rect(s, "bumper_end_x", "front_offset", ylo, yhi, "turn_radius")
    pad(b, "SkinBlank", s, E("bumper_top - bumper_bottom"))
    s = sketch(b, "HollowSketch", pB)
    clip_rect(s, "bumper_end_x - 1", SKIN_IN, ("%s - 1" % ylo) if ylo != "0" else "-1", ("%s + 1" % yhi) if yhi != "turn_radius + 5" else yhi, "turn_radius - wall")
    pocket(b, "Hollow", s, through=True, symmetric=True)
    s = sketch(b, "CornerReliefSketch", pB); rect_r(s, "bumper_end_x - 1", SKIN_IN, "%s - 1" % ylo if ylo != "0" else "-1", "turn_radius + 5")
    pocket(b, "CornerRelief", s, E("bumper_corner_z0 - bumper_bottom"), reversed=True)
    if inner:
        s = sketch(b, "CameraNotchSketch", pN); rect_r(s, SKIN_IN + " - 1", "front_offset + 1", "-1", "bumper_notch_hw")
        pocket(b, "CameraNotch", s, E("bumper_top - bumper_notch_z + 1"), reversed=True)
        s = sketch(b, "GuideTabSketch", pT); rect_r(s, "guide_blk_x0", SKIN_IN + " + 0.5", "bumper_guide_y - guide_blk_hw", "bumper_guide_y + guide_blk_hw")
        pad(b, "GuideTab", s, E("bumper_tab_t"))
        s = sketch(b, "GuideSlotSketch", pT)
        rect_r(s, "guide_pin_x - guide_pin_d / 2 - fit_clear", "guide_pin_x + guide_pin_d / 2 + fit_clear + bumper_travel",
               "bumper_guide_y - guide_pin_d / 2 - fit_clear", "bumper_guide_y + guide_pin_d / 2 + fit_clear")
        pocket(b, "GuideSlot", s, through=True, symmetric=True)
        bosses = [("splice_y", "splice_z"), ("bumper_seam_y - bseam_boss_dy", "splice_z")]
    else:
        bosses = [("bumper_seam_y + bseam_boss_dy", "splice_z")]
    s = sketch(b, "SpliceBossSketch", pS); circles(s, bosses, "boss_dia")
    pad(b, "SpliceBoss", s, E("splice_boss_len + 0.5"))
    s = sketch(b, "SplicePilotSketch", pS); circles(s, bosses, "st_m3_pilot")      # PT screws (fastening rule: not an often-opened joint)
    pocket(b, "SplicePilot", s, E("st_m3_hole"), reversed=True)
    doc.recompute()
    return b
bl = piece("Bumper_L", "0", "bumper_seam_y", True)
blo = piece("Bumper_LO", "bumper_seam_y", "turn_radius + 5", False)
br = mirror_y(bl, "Bumper_R", grp_u); bro = mirror_y(blo, "Bumper_RO", grp_u)
def splice(name, ys, pts):
    b = body(name, grp_u, "Printed PETG splice plate behind the skin (2 M3 PT screws into the pieces' pilot holes)")
    pS = datum(b, "SpliceBack", "YZ_Plane", E("%s - splice_boss_len - splice_t" % SKIN_IN))
    s = sketch(b, "SplicePlateSketch", pS); rect_r(s, ys[0], ys[1], "splice_z - 8", "splice_z + 8")
    pad(b, "SplicePlate", s, E("splice_t"))
    s = sketch(b, "SpliceHoleSketch", pS); circles(s, pts, "m3_clear")
    pocket(b, "SpliceHoles", s, through=True, symmetric=True)
    return b
b0 = splice("BumperSplice", ("-(splice_y + 6)", "splice_y + 6"), [("splice_y", "splice_z"), ("-splice_y", "splice_z")])
b1 = splice("BumperSplice_L", ("bumper_seam_y - bseam_boss_dy - 6", "bumper_seam_y + bseam_boss_dy + 6"), [("bumper_seam_y - bseam_boss_dy", "splice_z"), ("bumper_seam_y + bseam_boss_dy", "splice_z")])
b2 = mirror_y(b1, "BumperSplice_R", grp_u)
doc.recompute()
for b in (bl, blo, b0, b1): print(finish(b))
for b in (br, bro, b2): printed_physics(b)
doc.recompute()
for n in ("Bumper_L", "Bumper_LO", "Bumper_R", "Bumper_RO", "BumperSplice", "BumperSplice_L", "BumperSplice_R"):
    o = doc.getObject(n); bb = o.Shape.BoundBox
    print(n, o.Shape.isValid(), "x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
doc.save()
