# Mounting validation, step j: insert pockets in the deck standoffs leave insert_floor (1.2, the wall rule) under them
# instead of 1.0 (validate_parts flagged the new D36V50F5_B pockets; the D36V50F5_A and Pi pockets used the same depth).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
for bd, lab in ((doc.UpperDeck_Left, "D36V50F5BInserts"), (doc.UpperDeck_Right, "StandoffInserts002"), (doc.UpperDeck_Right, "StandoffInserts001")):
    feat(bd, lab).setExpression("Length", E("board_standoff + deck - insert_floor"))
doc.recompute()
for b in (doc.UpperDeck_Left, doc.UpperDeck_Right): print(fix_check(b))
doc.save()
