# Shared helpers for the drawings / BOM build scripts (exec'd by each script).
import FreeCAD as App, os
ROOT = "/home/kevin/projects/rice-bot"
HERE = os.path.join(ROOT, "cad/scripts/drawings-build")
doc = App.getDocument("rice_bot")
exec(open(os.path.join(HERE, "bom_items.py")).read())
def add_prop(o, typ, name, group, value=None):
    if name not in o.PropertiesList:
        o.addProperty(typ, name, group)
    if value is not None:
        setattr(o, name, value)
