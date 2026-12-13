# Shared tile helpers for ca_base.py / ca_top.py (PRE = "bp" or "tp"). Original header: base plate as 6 tiles (R 258 does not fit the 220 x 220 bed in 4 pieces). Tiles from Params bp_*; run once per tile:
#   STEP='ca_base'; PIECE='FC'  (first letter R rear / F front column, second letter R right / C centre / L left row)
# Needs sl_lib.py, ca_lib.py, ca_items.py loaded (bkrun.sh does that). Every sketch is fully constrained and Params-driven.
refresh_aliases()
BIG = "turn_radius + 10"
def tile_exprs(piece):
    col, row = piece[0], piece[1]
    xa, xb = ("-(%s)" % BIG, PRE + "_s1") if col == "R" else (PRE + "_s1", "plate_front_x")
    a1, a2 = (PRE + "_a1", PRE + "_a2") if col == "R" else (PRE + "_b1", PRE + "_b2")
    ya, yb = {"R": ("-(%s)" % BIG, a1), "C": (a1, a2), "L": (a2, BIG)}[row]
    return xa, xb, ya, yb
def tnum(t): return tuple(ev(E(v)) for v in t)
def pt_in(t, x, y, r, m=0.3):
    a = tnum(t); X_, Y_ = ev(E(str(x))), ev(E(str(y)))
    return a[0] + r + m <= X_ <= a[1] - r - m and a[2] + r + m <= Y_ <= a[3] - r - m
def pts_on(t, pts, r): return [(x, y) for x, y in pts if pt_in(t, x, y, r)]
def rect_in(t, r4, strict=True):
    a = tnum(t); b = tuple(ev(E(str(v))) for v in r4)
    inside = a[0] <= b[0] and b[1] <= a[1] and a[2] <= b[2] and b[3] <= a[3]
    overlap = b[0] < a[1] - 0.01 and b[1] > a[0] + 0.01 and b[2] < a[3] - 0.01 and b[3] > a[2] + 0.01
    if strict and overlap and not inside: raise RuntimeError("rectangle %s crosses the seam of this tile" % (r4,))
    return inside if strict else overlap
def cut_overlap(t, r4): return rect_in(t, r4, strict=False)
def has_wall(t):
    a = tnum(t); x1 = min(a[1], 6.0); R_in = 255.6
    for i in range(41):
        for j in range(41):
            x = a[0] + (x1 - a[0]) * i / 40; y = a[2] + (a[3] - a[2]) * j / 40
            if math.hypot(x, y) > R_in - 0.1 and math.hypot(x, y) < 258: return True
    return False

PILLARS = lambda: [("lug_rc * cos(pillar_%d)" % i, "lug_rc * sin(pillar_%d)" % i) for i in range(1, int(ev(E("n_pillars"))) + 1)]
POSTS = lambda: [("sp_%d_x" % i, "sp_%d_y" % i) for i in range(1, int(ev(E("n_posts"))) + 1)]
def strap_pts():
    out = []
    for i in range(1, int(ev(E("n_straps"))) + 1):
        c, p, ax = "bs_%d_c" % i, "bs_%d_p" % i, int(ev(E("bs_%d_ax" % i)))
        out += [("%s + strap_scr_dx" % c, p), ("%s - strap_scr_dx" % c, p)] if ax == 0 else [(p, "%s + strap_scr_dx" % c), (p, "%s - strap_scr_dx" % c)]
    return out

