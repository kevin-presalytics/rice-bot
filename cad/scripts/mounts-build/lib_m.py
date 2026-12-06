# Mounting-validation fixes (2026-12-01): helpers on top of stage3-build/lib3.py. exec'd by every script in this folder.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
def addp(name, value, unit, note):
    """Add (or update) a Params row with an alias. New rows go after the last used row."""
    c = SH.getCellFromAlias(name)
    if c:
        r = int(c[1:])
    else:
        r = max(int(re.match(r"[A-Z]+(\d+)", x).group(1)) for x in SH.getUsedCells()) + 1
        SH.set("A%d" % r, name); SH.setAlias("B%d" % r, name)
    SH.set("B%d" % r, value); SH.set("C%d" % r, unit); SH.set("D%d" % r, note)
    ALIASES.add(name)
    return r
def setp(name, value, note=None):
    c = SH.getCellFromAlias(name); SH.set(c, value)
    if note is not None: SH.set("D" + c[1:], note)
def set_part(key, col, value, note=None):
    """Parts table (rows 122-165): col in L W H x y z m; note -> column I."""
    for r in range(122, 170):
        try:
            if SH.get("A%d" % r) == key: break
        except Exception: pass
    else: raise KeyError(key)
    if col: SH.set("BCDEFGH"["LWHxyzm".index(col)] + str(r), value)
    if note is not None: SH.set("I%d" % r, note)
def remove_feature(bd, label):
    f = feat(bd, label)
    if f is None: return
    sk = f.Profile[0] if getattr(f, "Profile", None) else None
    if bd.Tip == f: bd.Tip = f.BaseFeature
    bd.removeObject(f); doc.removeObject(f.Name)
    if sk is not None: bd.removeObject(sk); doc.removeObject(sk.Name)
    if bd.Tip: bd.Tip.Visibility = True
def circle_constraints(sk):
    """{geo index: {'x': (cidx, expr), 'y': (...), 'd': (...)}} for the circles placed by lib.circle()."""
    out = {}
    ee = dict(sk.ExpressionEngine)
    for i, c in enumerate(sk.Constraints):
        key = {"DistanceX": "x", "DistanceY": "y", "Diameter": "d"}.get(c.Type)
        if key is None: continue
        g = c.First if c.Type == "Diameter" else c.Second
        if c.Type != "Diameter" and c.First != -1: continue
        if sk.Geometry[g].TypeId != "Part::GeomCircle": continue
        out.setdefault(g, {})[key] = (i, ee.get("Constraints[%d]" % i, str(c.Value)))
    return out
print("lib_m loaded")
