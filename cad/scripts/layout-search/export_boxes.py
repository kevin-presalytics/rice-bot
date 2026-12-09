import FreeCAD as App, json
doc = App.openDocument("/home/kevin/projects/rice-bot/cad/alt-single-level/rice-bot-single-level.FCStd")
out={}
def walk(o,path):
    if o.isDerivedFrom("App::DocumentObjectGroup") or o.TypeId=="App::Part":
        for c in o.Group: walk(c,path+[o.Label]); 
        return
    if hasattr(o,"Shape") and not o.Shape.isNull() and o.Shape.Volume>0 and path and path[0] in("Envelopes","Printed","KeepOuts"):
        b=o.Shape.BoundBox
        out[path[0]+"/"+o.Label]=[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]
for o in doc.Objects:
    if not o.InList: walk(o,[])
json.dump(out,open("boxes.json","w"))
