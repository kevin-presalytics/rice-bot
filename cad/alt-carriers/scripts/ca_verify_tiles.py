# Carriers variant: check that every plate feature landed on exactly one tile, each tile fits the 220 x 220 bed, and each top tile has >= 3 non-collinear screws.
PRE = "bp"; exec(open(D + "ca_items.py").read()); exec(open(D + "ca_tiles.py").read())
def count(pre, pts, r, tiles="RR RC RL FR FC FL".split()):
    global PRE
    PRE = pre; n = {}
    for tl in tiles:
        t = tile_exprs(tl); n[tl] = len(pts_on(t, pts, r))
    return n
def report(label, pts, r, pre):
    n = count(pre, pts, r); tot = sum(n.values())
    print("%-14s %-3s expected %2d placed %2d %s" % (label, pre, len(pts), tot, "" if tot == len(pts) else "  <-- MISSING"), {k: v for k, v in n.items() if v})
report("pillars", PILLARS(), 5, "bp"); report("posts", POSTS(), 5, "bp"); report("nano", NANO, 3, "bp"); report("caster", CASTER, 3, "bp")
report("stack bosses", STK, 4, "bp"); report("hub posts", HUBP, 2.9, "bp"); report("M3 clear", M3_CLEAR, 2, "bp"); report("strap holes", strap_pts(), 3.2, "bp")
SCR = [("lug_rc * cos(pillar_%d)" % i, "lug_rc * sin(pillar_%d)" % i) for i in range(1, int(ev(E("n_pillars"))) + 1)] + POSTS() + [("cup_ear_x0", "cup_ear_y"), ("cup_ear_x0", "-cup_ear_y"), ("cup_ear_x1", "cup_ear_y"), ("cup_ear_x1", "-cup_ear_y")]
report("top screws", SCR, 4, "tp"); report("Pi", PI_ROT, 3.4, "tp"); report("Pololu+CV", POLOLU_ROT + CV_HOLES, 2.9, "tp")
for pre in ("bp", "tp"):
    PRE = pre
    for tl in "RR RC RL FR FC FL".split():
        t = tile_exprs(tl); a = tnum(t)
        o = doc.getObject(("BasePlate_" if pre == "bp" else "TopPlate_") + tl); bb = o.Shape.BoundBox
        sc = [(ev(E(str(x))), ev(E(str(y)))) for x, y in SCR if pt_in(t, x, y, 4)] if pre == "tp" else []
        nc = ""
        if pre == "tp":
            ok = any(abs((q[0]-sc[0][0])*(r[1]-sc[0][1]) - (q[1]-sc[0][1])*(r[0]-sc[0][0])) > 1.0 for q in sc for r in sc) if len(sc) >= 3 else False
            nc = "screws %d %s" % (len(sc), "non-collinear" if ok else "<-- NOT >=3 non-collinear")
        print("%s_%s  %5.1f x %5.1f mm %s %s" % (pre, tl, bb.XLength, bb.YLength, "ok" if bb.XLength <= 220 and bb.YLength <= 220 else "<-- TOO BIG", nc))
