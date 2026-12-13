# Carriers variant: the bumper splice holes use PT pilots (fastening rule), not inserts. Edits the existing sketches in place.
for b in ("Bumper_L", "Bumper_LO"):
    o = doc.getObject(b)
    for f in o.Group:
        if f.Name.startswith("SpliceInsertSketch"):
            for k, e in list(f.ExpressionEngine):
                if "insert_dia" in e: f.setExpression(k, e.replace("insert_dia", "st_m3_pilot"))
        if f.Name.startswith("SpliceInsert") and not f.Name.endswith("Sketch"):
            for k, e in list(f.ExpressionEngine):
                if "insert_len" in e: f.setExpression(k, e.replace("insert_len", "st_m3_hole"))
doc.recompute()
for n in ("Bumper_L", "Bumper_LO", "Bumper_R", "Bumper_RO"): print(n, doc.getObject(n).Shape.isValid(), len(doc.getObject(n).Shape.Solids))
doc.save()
