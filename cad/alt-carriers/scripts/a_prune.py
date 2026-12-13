# Single-level alt, step a: remove objects of the master that don't apply to the single-level concept
# (drawings, BOM sheet, exploded links, two-level printed parts). Run once on the fresh copy.
import FreeCAD as App
# Run headless: ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd a_prune.py
# (bulk deletes in the GUI crashed FreeCAD on 2026-12-01)
F = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/rice-bot-carriers.FCStd"
doc = App.openDocument(F)
def kill(o):
    """Delete an object; for a PartDesign Body also its features and origin (by name, safely)."""
    if o is None:
        return
    name = o.Name
    names = [name]
    if o.isDerivedFrom("PartDesign::Body"):
        names += [f.Name for f in o.Group]
        if o.Origin:
            names += [o.Origin.Name] + [f.Name for f in o.Origin.OriginFeatures]
    for n in names:
        if doc.getObject(n):
            doc.removeObject(n)
# TechDraw: annotations first, then views, then templates, pages last
# (deleting a page before its views segfaults FreeCAD 1.1)
def td_rank(o):
    t = o.TypeId
    if "Page" in t: return 3
    if "Template" in t: return 2
    if any(k in t for k in ("Dimension", "Balloon", "Leader", "RichAnno", "Cosmetic", "Hatch", "Weld", "Tile")): return 0
    return 1
for rank in (0, 1, 2, 3):
    for o in [o for o in doc.Objects if o.TypeId.startswith("TechDraw::") and td_rank(o) == rank]:
        if rank == 3: o.Views = []
        doc.removeObject(o.Name)
kill(doc.getObject("BOM"))
names = [o.Name for o in doc.Objects if o.Name.startswith(("XA_", "XG_"))]
for n in names + ["Exploded_Assembly"]:
    if doc.getObject(n): doc.removeObject(n)
# two-level printed parts replaced by the single-level concept solids
for n in ['Shell_FrontRight', 'Shell_FrontRight_Mirror', 'Bumper_R', 'BasePlate_Left', 'BasePlate_Right', 'UpperDeck_Left', 'UpperDeck_Right',
          'Shell_FrontLeft', 'Shell_RearLeft', 'Shell_RearRight', 'LidarMount', 'Duct', 'Bin', 'BinLid', 'FilterFrame',
          'FanShroud', 'Nozzle', 'BatteryTray', 'PowerShelf', 'VacNodeMount', 'CameraBracket', 'Bumper_L', 'BumperSplice',
          'InletFlap', 'Gasket_DuctBin', 'Gasket_FanInlet', 'FrontZone_Limit',
          'CSIRibbon_Run', 'CSIRibbon_ToNano', 'CSIRibbon_IntoJ5', 'NozzleZone', 'DuctRiser', 'DuctOverBattery', 'FilterZone', 'BinZone']:
    kill(doc.getObject(n))
doc.recompute()
bad = [o.Name for o in doc.Objects if not o.isValid()]
print("objects", len(doc.Objects), "invalid", bad[:20])

doc.save()
print("saved", F)
