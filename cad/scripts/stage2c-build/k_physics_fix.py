# Stage 2c: datasheet field for the placeholder bumper springs (no product chosen yet)
for n in ("BumperSpring_L", "BumperSpring_R"):
    doc.getObject(n).Datasheet = "none (placeholder: spring not chosen)"
doc.recompute(); doc.save(); print("ok")
