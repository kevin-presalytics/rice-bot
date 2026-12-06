import FreeCAD as App
doc = App.getDocument("rice_bot"); doc.recompute(); doc.save()
print("saved; invalid:", [o.Name for o in doc.Objects if not o.isValid()], "touched:", [o.Name for o in doc.Objects if "Touched" in o.State])
