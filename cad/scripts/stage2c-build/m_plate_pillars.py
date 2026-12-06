# Stage 2c: deck pillars on the base plates (print flat with the pillars up, no supports); M3 inserts in the pillar tops.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
SH.set("D" + SH.getCellFromAlias("pillar_dia")[1:], "Printed pillars on the base plates up to the deck (M3 insert in the top, low-head screw from the deck top)")
def mir(y): return "-(%s)" % y
PILLARS = {"L": [("pil1_x", "pil1_y"), ("pil2_x", "pil2_y"), ("pil3_x", "pil3_y"), ("pil4l_x", "pil4l_y"), ("pil5l_x", "pil5l_y")],
           "R": [("pil1_x", mir("pil1_y")), ("pil2_x", mir("pil2_y")), ("pil3_x", mir("pil3_y")), ("pil4r_x", "pil4r_y"), ("pil5r_x", "pil5r_y")]}
def plate_top(bd):
    return [o for o in bd.Group if o.TypeId == "PartDesign::Plane" and o.Label.startswith("PlateTop")][0]
for bd, sd in ((doc.BasePlate_Left, "L"), (doc.BasePlate_Right, "R")):
    for o in [o for o in bd.Group if o.Label.startswith(("DeckPillar", "DeckUnderside"))]:
        bd.removeObject(o); doc.removeObject(o.Name)
    s = sketch(bd, "DeckPillarSketch", plate_top(bd)); circles(s, PILLARS[sd], "pillar_dia")
    pad(bd, "DeckPillars", s, E("deck_bottom - plate_top_z"))
    du = datum(bd, "DeckUnderside", "XY_Plane", E("deck_bottom"))
    s = sketch(bd, "DeckPillarInsertSketch", du); circles(s, PILLARS[sd], "insert_dia")
    pocket(bd, "DeckPillarInserts", s, E("insert_len"))
    bd.Label2 = bd.Label2.split(" Stage 2c:")[0] + " Stage 2c: carries the deck pillars (M3 inserts in their tops)."
doc.recompute()
for bd in (doc.BasePlate_Left, doc.BasePlate_Right): print(fix_check(bd))
