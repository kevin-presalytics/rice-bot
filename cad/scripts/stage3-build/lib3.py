# Stage 3 helpers: loads stage2a lib.py and stage2c lib2c.py, plus small helpers. exec'd by every stage 3 script.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2a-build/lib.py").read())
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
def feat(bd, label):
    """Feature of a body by its Label (Names carry numeric suffixes)."""
    r = [o for o in bd.Group if o.Label == label]
    return r[0] if r else None
def datum_by_prefix(bd, prefix):
    return [o for o in bd.Group if o.TypeId == "PartDesign::Plane" and o.Label.startswith(prefix)][0]
def relabel(o, label):
    o.Label = label
    return o
