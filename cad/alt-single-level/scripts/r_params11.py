# Single-level alt, step r: Qi board clear of the Nano fan-air keep-out; Nano grille follows the Nano.
import FreeCAD as App
doc = App.getDocument("rice_bot_single_level")
P=doc.Params
for a,v in (('qi_board_y','-134.2'),('nano_grille_y0','=nano_org_y - 62'),('nano_grille_y1','=nano_org_y - 26')):
    P.set(P.getCellFromAlias(a), v)
doc.recompute(); doc.save(); print(P.get('nano_grille_y0'), P.get('nano_grille_y1'), doc.NanoFanAir.Shape.BoundBox)
