# Fastening rule 2026-12-02, step f (master): object descriptions follow the new fasteners (Label2, HolePattern, MountType).
import FreeCAD as App
doc = App.getDocument("rice_bot")
R = [("M2 from below into M2 heat-set inserts in BasePlate_Left", "PT M2 x 6 from below into printed pilot holes (st_m2_pilot) in BasePlate_Left"),
     ("M2 inserts in Ø5.6 x 3 standoffs", "PT M2 self-tapping screws into pilot holes in Ø5.6 x 3 standoffs"),
     ("drill M2 insert holes to suit, or foam tape", "drill the M2 PT pilot (st_m2_pilot) to suit, or foam tape"),
     ("2x M3 from below into inserts", "2x PT M3 x 10 from below into pilot holes"),
     ("2x M3 from the top into inserts", "2x PT M3 x 10 from the top into pilot holes"),
     ("3 legs with M3 inserts (screws from belo", "3 legs with M3 PT pilot holes (screws from belo"),
     ("(4x M3 low-head from the top into inserts)", "(4x PT M3 x 8 from the top into pilot holes; heads in the plate counterbores)"),
     ("screwed (M3) into deck-boss inserts", "screwed (PT M3 x 16) into deck-boss pilot holes"),
     ("(2 M3 inserts per side, screws from below the deck)", "(2 M3 PT pilot holes per side, screws from below the deck)"),
     ("(2 M3 into the halves' inserts)", "(2 PT M3 x 8 into the halves' pilot holes)"),
     ("2 M3 inserts from below (screws through the base plate)", "2 M3 PT pilot holes (screws from below through the base plate)"),
     ("board standoffs with inserts", "board standoffs with PT pilot holes"),
     ("(2 M3 inserts from below), switch on top with 2 M2 inserts", "(2 M3 PT pilot holes, screws from below), switch on top with 2 M2 PT pilot holes"),
     ("M2.5 heat-set inserts in Ø6.0 x 3 standoffs", "PT M2.5 x 8 into pilot holes in the printed posts"),
     ("posts on UpperDeck_Left with M2.5 ruthex inserts", "posts on UpperDeck_Left with PT M2.5 x 6 into pilot holes"),
     ("tie slots (UpperDeck_Le", "2 snap arms on the long sides, tie slots optional (UpperDeck_Le"),
     ("tie slots (UpperDeck_Ri", "2 snap arms on the long sides, tie slots optional (UpperDeck_Ri"),
     ("cradle sized to the 20 x 15 placeholder + tie slots", "cradle sized to the 20 x 15 placeholder, 2 snap arms at the X ends, tie slots optional"),
     ("lip, tie slots (UpperDeck_", "lip, 2 snap arms on the Y sides, tie slots optional (UpperDeck_"),
     ("cradle + tie slots on UpperDeck_Left", "cradle + 2 snap arms at the X ends on UpperDeck_Left, tie slots optional"),
     ("on PowerShelf, 2 tie slots", "on PowerShelf, 2 snap arms at the X ends, tie slots optional"),
     ("on PowerShelf, 1 tie at the -X end", "on PowerShelf, 2 snap arms at the X ends, tie optional"),
     ("rails over the Qi board + tie through t", "rails over the Qi board + 4 snap arms on the X ends at the rails; tie through t"),
     ("carrier rail + tie channel under VacNodeMount", "carrier rail + 2 snap arms on the Y sides, tie channel optional, on VacNodeMount")]
n = 0
for o in doc.Objects:
    for p in ("Label2", "HolePattern", "MountType", "PrintOrientation"):
        if p in o.PropertiesList and isinstance(getattr(o, p), str):
            v = getattr(o, p); w = v
            for a, b in R: w = w.replace(a, b)
            if w != v: setattr(o, p, w); n += 1
doc.getObject("BasePlate_Left").Label2 = doc.BasePlate_Left.Label2.replace("(M3 inserts in their tops)", "(M3 inserts in their tops: the deck is lifted for service)")
doc.getObject("BasePlate_Right").Label2 = doc.BasePlate_Right.Label2.replace("(M3 inserts in their tops)", "(M3 inserts in their tops: the deck is lifted for service)")
print("texts changed", n)
doc.recompute(); doc.save()
