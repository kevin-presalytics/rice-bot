# Mounting validation, step g: remove the duplicate D36V28F5 standoff set left in PowerShelf by an interrupted run of
# d_shelf.py, and give the new features labels that are unique in the document (FreeCAD renames duplicate labels).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
S, L = doc.PowerShelf, doc.UpperDeck_Left
for f in ("RegulatorInserts001", "RegulatorStandoffs001"):
    o = doc.getObject(f)
    if o:
        sk = o.Profile[0]; S.removeObject(o); doc.removeObject(o.Name); S.removeObject(sk); doc.removeObject(sk.Name)
o = doc.getObject("TieSlotSketch002")
if o and not [x for x in o.InList if x.TypeId != "PartDesign::Body"]: S.removeObject(o); doc.removeObject(o.Name)
REN = {"RegulatorStandoffs002": "D36V28F5Standoffs", "RegulatorStandoffSketch002": "D36V28F5StandoffSketch",
       "RegulatorInserts002": "D36V28F5Inserts", "RegulatorInsertSketch002": "D36V28F5InsertSketch",
       "TieSlots002": "ShelfTieSlots", "TieSlotSketch003": "ShelfTieSlotSketch", "RegStandoffTop": "D36V28F5StandoffTop"}
for n, lab in REN.items():
    o = doc.getObject(n)
    if o: o.Label = lab
for old, lab in (("RegulatorStandoffs", "D36V50F5BStandoffs"), ("RegulatorStandoffSketch", "D36V50F5BStandoffSketch"),
                 ("RegulatorInserts", "D36V50F5BInserts"), ("RegulatorInsertSketch", "D36V50F5BInsertSketch")):
    o = feat(L, old)
    if o: o.Label = lab
doc.recompute()
print("shelf:", [o.Label for o in S.Group if o.TypeId != "PartDesign::Plane"][-12:], "tip", S.Tip.Label)
print(fix_check(S)); print(fix_check(L))
doc.save()
