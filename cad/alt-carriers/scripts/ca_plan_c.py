# Carriers variant, step 5c: write the plan (ca_plan_out.json from ca_plan_b.py) into Params.
import json, re
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c:
        SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name)
    SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)
P_ = json.load(open(D + "ca_plan_out.json"))
for prefix, key in (("bp", "base_plan"), ("tp", "top_plan")):
    o, s1, sols = P_[key]
    addp(prefix + "_o", 0 if o == "x" else 1, "-", "Tiling: 0 = first seam is vertical (x = %s_s1: rear / front columns, each cut into 3 rows); 1 = first seam is horizontal (y = %s_s1)" % (prefix, prefix))
    addp(prefix + "_s1", s1, "mm", "CARRIERS first seam (ca_plan_b.py: clear of every plate feature by 3.5 mm; every piece <= 218 mm both ways)")
    addp(prefix + "_a1", sols[0][1], "mm", "second-level seam 1, first region (rear column / right band)"); addp(prefix + "_a2", sols[0][2], "mm", "second-level seam 2, first region")
    addp(prefix + "_b1", sols[1][1], "mm", "second-level seam 1, second region (front column / left band)"); addp(prefix + "_b2", sols[1][2], "mm", "second-level seam 2, second region")
for i, a in enumerate(P_["pillars"]): addp("pillar_%d" % (i + 1), a, "deg", "CARRIERS R258 wall pillar angle (ca_plan_b.py: free of every part, opening and seam)")
addp("n_pillars", len(P_["pillars"]), "-", "Number of wall pillars")
for i, (x, y) in enumerate(P_["posts"]):
    addp("sp_%d_x" % (i + 1), round(x, 1), "mm", "CARRIERS R258 support post X (ca_plan_b.py: free spot farthest from the other supports)"); addp("sp_%d_y" % (i + 1), round(y, 1), "mm", "support post Y")
addp("n_posts", len(P_["posts"]), "-", "Number of interior support posts")
for i, (ax, pos, p) in enumerate(P_["straps"]):
    addp("bs_%d_c" % (i + 1), round(pos, 1), "mm", "Seam strap %d: seam coordinate (%s)" % (i + 1, "x = const" if ax == 0 else "y = const"))
    addp("bs_%d_p" % (i + 1), round(p, 1), "mm", "Seam strap %d: position along the seam (ca_plan_b.py)" % (i + 1))
    addp("bs_%d_ax" % (i + 1), ax, "-", "Seam strap %d: 0 = across an x seam, 1 = across a y seam" % (i + 1))
addp("n_straps", len(P_["straps"]), "-", "Number of seam straps")
SH.recompute(); doc.recompute()
print("plan written", len(P_["pillars"]), "pillars", len(P_["posts"]), "posts", len(P_["straps"]), "straps")
