import FreeCAD as App, json
V=App.Vector
doc = App.openDocument("/home/kevin/projects/rice-bot/cad/alt-single-level/rice-bot-single-level.FCStd")
res={}
for o in doc.Objects:
    if o.Label in ("Bin","FanBox","RiserDuct","BinHatch") and hasattr(o,"Shape") and o.Shape.Volume>0:
        b=o.Shape.BoundBox; pts=[]
        z=(b.ZMin+b.ZMax)/2
        for zz in (b.ZMin+2,z,b.ZMax-2):
            x=b.XMin
            while x<=b.XMax:
                y=b.YMin
                while y<=b.YMax:
                    if o.Shape.isInside(V(x,y,zz),0.01,True): pts.append((x,y))
                    y+=3
                x+=3
        res[o.Label]=pts
json.dump(res,open("occ.json","w"))
print({k:len(v) for k,v in res.items()})
