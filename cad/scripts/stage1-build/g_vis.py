import FreeCAD as App, FreeCADGui as Gui
doc = App.getDocument("rice_bot")
App.setActiveDocument("rice_bot"); Gui.ActiveDocument = Gui.getDocument("rice_bot")
for n in ["D_Prism", "CameraCone", "WheelBlank_L", "WheelRecess_L"]:
    doc.getObject(n).ViewObject.Visibility = False
doc.FrontZone_Limit.ViewObject.ShapeColor = (1.0, 0.6, 0.0); doc.FrontZone_Limit.ViewObject.Transparency = 85
doc.D_Outline.ViewObject.LineColor = (0.0, 0.0, 0.0); doc.D_Outline.ViewObject.LineWidth = 3
doc.TurningCircle.ViewObject.LineColor = (0.3, 0.3, 0.3)
for o in doc.Objects:
    if o.TypeId == "Spreadsheet::Sheet": continue
doc.recompute(); doc.save()
print("ok", Gui.ActiveDocument.Document.Name)
