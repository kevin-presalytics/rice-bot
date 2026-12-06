# Stage 3 A4: alignment features on the seams.
# - Front covers (seam Y = 0): Shell_FrontRight becomes a Body whose BaseFeature is the mirror of Shell_FrontLeft (so it can carry
#   features of its own) + SeamTongues under the left skin (a pure mirror would put a second, clashing tongue on the left piece).
# - Front/rear step (X = shell_step_x): StepTongues on both rear covers, forward under the front-cover skin.
# - Base-plate lap and deck lap: printed pins on the lower ledge (left pieces) into through holes in the upper ledge (right pieces).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
grp_s = doc.Printed_Shell
FZ = "front_zone_max_z"
# ---- front-right cover: Body on a mirror base ----
old = doc.getObject("Shell_FrontRight")
if old is not None and old.TypeId == "Part::Mirroring":
    doc.removeObject("Shell_FrontRight")
    doc.recompute()
remove_body("Shell_FrontRight")
if doc.getObject("Shell_FrontRight_Mirror"): doc.removeObject("Shell_FrontRight_Mirror")
m = doc.addObject("Part::Mirroring", "Shell_FrontRight_Mirror")
m.Source = doc.Shell_FrontLeft; m.Normal = V(0, 1, 0); m.Base = V(0, 0, 0)
m.Label2 = "Mirror of Shell_FrontLeft about the XZ plane: base feature of the Shell_FrontRight body (edit Shell_FrontLeft)"
b = body("Shell_FrontRight", grp_s, "Printed PETG front cover, right half: mirror of Shell_FrontLeft (BaseFeature) plus the seam tongues "
         "that reach under the left skin (edit the shared shape in Shell_FrontLeft)")
b.BaseFeature = m
m.Visibility = False
doc.recompute()
pt = datum(b, "TongueBottom", "XY_Plane", E("%s - wall - tongue_t" % FZ))
s = sketch(b, "SeamTongueSketch", pt)
rect_r(s, "ftongue_x0", "ftongue_x1", "-0.5", "tongue_w")
rect_r(s, "ftongue2_x0", "ftongue2_x1", "-0.5", "tongue_w")
pad(b, "SeamTongues", s, E("tongue_t"))
doc.recompute()
printed_physics(b)
doc.Shell_FrontLeft.Visibility = True
# ---- rear covers: step tongues forward under the front skin ----
for nm, sg in (("Shell_RearLeft", ""), ("Shell_RearRight", "-")):
    bd = doc.getObject(nm)
    for o in [o for o in bd.Group if o.Label.startswith("StepTongue")]:
        bd.removeObject(o); doc.removeObject(o.Name)
    p = relabel(datum(bd, "StepTongueBottom", "XY_Plane", E("%s - wall - tongue_t" % FZ)), "StepTongueBottom")
    s = relabel(sketch(bd, "StepTongueSketch", p), "StepTongueSketch")
    ya, yb = ("step_tongue_y0", "step_tongue_y1") if sg == "" else ("-step_tongue_y1", "-step_tongue_y0")
    rect_r(s, "shell_step_x - 0.5", "shell_step_x + step_tongue_len", ya, yb)
    relabel(pad(bd, "StepTongues", s, E("tongue_t")), "StepTongues")
# ---- lap pins: base plate (left = lower ledge) and deck (left = lower ledge) ----
def pins(lower, upper, pts, ledge_top_e, upper_top_e, tag):
    for bd in (lower, upper):
        for o in [o for o in bd.Group if o.Label.startswith(tag)]:
            bd.removeObject(o); doc.removeObject(o.Name)
    p = relabel(datum(lower, tag + "LedgeTop", "XY_Plane", E(ledge_top_e)), tag + "LedgeTop")
    s = relabel(sketch(lower, tag + "PinSketch", p), tag + "PinSketch"); circles(s, pts, "align_pin_d")
    relabel(pad(lower, tag + "Pins", s, E("align_pin_h")), tag + "Pins")
    p = relabel(datum(upper, tag + "HoleTop", "XY_Plane", E(upper_top_e)), tag + "HoleTop")
    s = relabel(sketch(upper, tag + "PinHoleSketch", p), tag + "PinHoleSketch"); circles(s, pts, "align_hole_d")
    relabel(pocket(upper, tag + "PinHoles", s, E("deck / 2")), tag + "PinHoles")
pins(doc.BasePlate_Left, doc.BasePlate_Right, [("plate_pin1_x", "seam_y"), ("plate_pin2_x", "seam_y")], "base_z + deck / 2", "plate_top_z", "LapAlign")
pins(doc.UpperDeck_Left, doc.UpperDeck_Right, [("deck_pin1_x", "deck_seam_y"), ("deck_pin2_x", "deck_seam_y")], "deck_bottom + deck / 2", "upper_deck_top", "DeckLapAlign")
doc.recompute()
for o in (doc.Shell_FrontLeft, b, doc.Shell_RearLeft, doc.Shell_RearRight, doc.BasePlate_Left, doc.BasePlate_Right, doc.UpperDeck_Left, doc.UpperDeck_Right):
    print(fix_check(o))
print("tree:", [o.Name for o in b.Group], "base:", b.BaseFeature.Name)
doc.save()
