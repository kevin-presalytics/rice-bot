# Stage 2c: refresh the expression-driven Mass/Density of the base plates after adding the pillars
# (their Mass expressions kept the old volume until a second recompute), then save.
for o in (doc.BasePlate_Left, doc.BasePlate_Right):
    o.touch()
doc.recompute()
for o in (doc.BasePlate_Left, doc.BasePlate_Right, doc.UpperDeck_Left):
    print(o.Name, "%.1f cm3" % (o.Shape.Volume / 1000), o.Mass.getValueAs("g"))
print([o.Name for o in doc.Objects if not o.isValid()])
doc.save(); print("saved")
