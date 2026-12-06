# Single-level alt, fastening rule 2026-12-02: object descriptions (Label2, PrintOrientation) follow the new fasteners.
import FreeCAD as App
doc = App.getDocument("rice_bot_single_level")
R = [("2x M3 from below", "2x M3 PT self-tapping screws from below"),
     ("2x M3 from the top into inserts", "2x M3 PT self-tapping screws from the top into pilot holes"),
     ("2 M3 inserts from below", "2 M3 PT pilot holes (screws from below)"),
     ("switch on top with 2 M2 inserts", "switch on top with 2 M2 PT pilot holes"),
     ("two feet with M3 inserts", "two feet with M3 PT pilot holes"),
     ("insert openings up", "pilot openings up"),
     ("2 M3 inserts from the top, flush countersunk M3 x 8 from the top", "2 M3 through pilot holes, flush countersunk PT M3 x 10 from the top"),
     ("2 M3 into the halves' inserts", "2 PT M3 x 8 into the halves' pilot holes")]
n = 0
for o in doc.Objects:
    for p in ("PrintOrientation", "Label2"):
        if p in o.PropertiesList and isinstance(getattr(o, p), str):
            v = getattr(o, p); w = v
            for a, b in R: w = w.replace(a, b)
            if w != v: setattr(o, p, w); n += 1
doc.recompute(); doc.save(); print("texts changed", n)
