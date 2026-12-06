# Stage 2c: base-plate screw holes for the shell lugs (screws from below into inserts in the lugs).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
def plate_top(bd):
    return [o for o in bd.Group if o.TypeId == "PartDesign::Plane" and o.Label.startswith("PlateTop")][0]
for bd, angs in ((doc.BasePlate_Left, ["lugp_1", "lugp_2", "lugp_3", "lugp_4"]), (doc.BasePlate_Right, ["-lugp_1", "lugp_5", "lugp_6", "lugp_7"])):
    for o in [o for o in bd.Group if o.Label in ("ShellScrewHoles", "ShellScrewHoleSketch")]:
        bd.removeObject(o); doc.removeObject(o.Name)
    s = sketch(bd, "ShellScrewHoleSketch", plate_top(bd)); circles(s, [lugpt(a) for a in angs], "m3_clear")
    pocket(bd, "ShellScrewHoles", s, through=True)
doc.recompute()
for bd in (doc.BasePlate_Left, doc.BasePlate_Right): print(fix_check(bd))
