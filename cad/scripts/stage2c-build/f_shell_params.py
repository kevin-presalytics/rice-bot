# Stage 2c: shell lug / post positions (from the free-space search) and the single deck lap screw.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
c = SH.getCellFromAlias("deck_lap_x1")
r = int(c[1:]); SH.setAlias(c, ""); [SH.set("%s%d" % (k, r), "") for k in "ABCD"]
SH.set("D" + SH.getCellFromAlias("deck_lap_x0")[1:], "Deck lap screw X (M3 from below into an insert boss on the right piece); the camera-bracket screws also clamp the lap")
SH.set("D" + SH.getCellFromAlias("lug_w")[1:], "Shell screw lugs: diameter (M3 insert from below, screw through the plate / deck)")
rows = [("lug_rc", "=turn_radius - wall - lug_w / 2 + 1", "mm", "Lug centre radius (1 mm into the shell wall; derived)"),
        ("lugp_1", "94", "deg", "Base-plate lugs: front-left cover (front-right = mirror at -94)"),
        ("lugp_2", "108", "deg", "Base-plate lugs: rear-left cover"), ("lugp_3", "138", "deg", ""), ("lugp_4", "162", "deg", ""),
        ("lugp_5", "198", "deg", "Base-plate lugs: rear-right cover"), ("lugp_6", "228", "deg", ""), ("lugp_7", "252", "deg", ""),
        ("lugd_1", "108", "deg", "Deck lugs: rear-left cover"), ("lugd_2", "156", "deg", ""),
        ("lugd_3", "204", "deg", "Deck lugs: rear-right cover"), ("lugd_4", "244", "deg", ""),
        ("post_dia", "8", "mm", "Front-cover posts down to the deck (M3 insert in the foot, screw from below the deck)"),
        ("post1_x", "15", "mm", "Front-cover posts (left; right = mirror)"), ("post1_y", "20", "mm", ""),
        ("post2_x", "31", "mm", ""), ("post2_y", "112", "mm", ""),
        ("tongue_w", "6", "mm", "Rear-cover seam alignment tongue (left piece, under the right piece's top skin)"),
        ("tongue_t", "2", "mm", "")]
for i, (nm, v, u, n) in enumerate(rows):
    rr = 458 + i; SH.set("A%d" % rr, nm); SH.set("B%d" % rr, v); SH.setAlias("B%d" % rr, nm); SH.set("C%d" % rr, u); SH.set("D%d" % rr, n)
doc.recompute()
print("rows 458-%d" % (458 + len(rows) - 1), SH.get("lug_rc"))
