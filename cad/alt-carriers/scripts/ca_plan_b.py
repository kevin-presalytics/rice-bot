#!/usr/bin/env python3
"""Offline planner (pure python): tiles of the base and top plate, wall pillars, support posts, seam straps. Input ca_plan_in.json (from ca_plan_a.py),
output ca_plan_out.json (written to Params by ca_plan_c.py). Python 3, no FreeCAD."""
import json, math, os
D = os.path.dirname(os.path.abspath(__file__)) + "/"
d = json.load(open(D + "ca_plan_in.json"))
R, XFRONT = d["R"], d["XFRONT"]; LIM = 218.0; M = 3.5
obs = [tuple(b) for b in d["obs"]]
IGN = {"ExhaustHole", "EStopWindow", "Ports", "WheelPockets", "Lidar", "NanoGrille"}   # openings: a seam may cross them
def hard(items): return [tuple(b) for k, lst in items.items() if k not in IGN for b, m in lst if m]
def allb(items): return [tuple(b) for lst in items.values() for b, m in lst]
def ext(r):
    xa, xb, ya, yb = r
    ymin = 0 if ya <= 0 <= yb else min(abs(ya), abs(yb)); xmin = 0 if xa <= 0 <= xb else min(abs(xa), abs(xb))
    xa2 = max(xa, -math.sqrt(max(R * R - ymin * ymin, 0))); xb2 = min(xb, math.sqrt(max(R * R - ymin * ymin, 0)))
    ya2 = max(ya, -math.sqrt(max(R * R - xmin * xmin, 0))); yb2 = min(yb, math.sqrt(max(R * R - xmin * xmin, 0)))
    return xb2 - xa2, yb2 - ya2
def margin(v, axis, boxes, region):
    m = 99
    for b in boxes:
        if axis == 0:
            if b[3] < region[2] or b[2] > region[3]: continue
            lo, hi = b[0], b[1]
        else:
            if b[1] < region[0] or b[0] > region[1]: continue
            lo, hi = b[2], b[3]
        if lo < v < hi: return -1
        m = min(m, abs(v - lo), abs(v - hi))
    return m
def best_cuts(region, axis, boxes):
    lo, hi = (region[0], region[1]) if axis == 0 else (region[2], region[3])
    free = [(c, margin(c, axis, boxes, region)) for c in range(int(lo) + 40, int(hi) - 40)]
    free = [(c, m) for c, m in free if m >= M]
    best = None
    for c1, m1 in free:
        for c2, m2 in free:
            if c2 < c1 + 40: continue
            rs = [(lo, c1), (c1, c2), (c2, hi)]
            rects = [(a, b, region[2], region[3]) if axis == 0 else (region[0], region[1], a, b) for a, b in rs]
            ex = [ext(r) for r in rects]
            if any(w > LIM or h > LIM for w, h in ex): continue
            sz = [e[axis] for e in ex]
            score = (max(sz) - min(sz)) * 0.2 - min(m1, m2, 12)
            if best is None or score < best[0]: best = (score, c1, c2)
    return best
def plan_tiles(boxes):
    best = None
    for o in ("x", "y"):
        a1 = 0 if o == "x" else 1
        for s1 in range(-int(R) + 40, int(XFRONT) - 40 if o == "x" else int(R) - 40):
            if margin(s1, a1, boxes, (-R, XFRONT, -R, R)) < M: continue
            regs = [(-R, s1, -R, R), (s1, XFRONT, -R, R)] if o == "x" else [(-R, XFRONT, -R, s1), (-R, XFRONT, s1, R)]
            if any(ext(rg)[a1] > LIM for rg in regs): continue
            sols = []
            for rg in regs:
                bc = best_cuts(rg, 1 - a1, boxes)
                if not bc: break
                sols.append(bc)
            if len(sols) < 2: continue
            score = sum(b[0] for b in sols) + 0.05 * abs(s1 - (-110 if o == "x" else 0))
            if best is None or score < best[0]: best = (score, o, s1, sols)
    return best
def to_tiles(pl):
    _, o, s1, sols = pl; T = {}
    if o == "x":
        for (cn, xa, xb), (sc, c1, c2) in zip([("R", -R, s1), ("F", s1, XFRONT)], sols):
            for rn, ya, yb in (("R", -R, c1), ("C", c1, c2), ("L", c2, R)): T[cn + rn] = (xa, xb, ya, yb)
    else:
        for (rn, ya, yb), (sc, c1, c2) in zip([("R", -R, s1), ("L", s1, R)], sols):
            for cn, xa, xb in (("R", -R, c1), ("C", c1, c2), ("F", c2, XFRONT)): T[cn + rn] = (xa, xb, ya, yb)
    return T
def seams_of(pl):
    """seam segments: (axis, pos, lo, hi); axis 0 = vertical line x = pos"""
    _, o, s1, sols = pl; out = []
    if o == "x":
        out.append((0, s1, -R, R))
        for (xa, xb), (sc, c1, c2) in zip([(-R, s1), (s1, XFRONT)], sols):
            out += [(1, c1, xa, xb), (1, c2, xa, xb)]
    else:
        out.append((1, s1, -R, XFRONT))
        for (ya, yb), (sc, c1, c2) in zip([(-R, s1), (s1, R)], sols):
            out += [(0, c1, ya, yb), (0, c2, ya, yb)]
    return out
bpl = plan_tiles(hard(d["base"])); tpl = plan_tiles(hard(d["top"]))
print("base plan", bpl); print("top plan", tpl)
assert bpl and tpl
TB, TT = to_tiles(bpl), to_tiles(tpl); SLB, SLT = seams_of(bpl), seams_of(tpl)
for nm, T in (("base", TB), ("top", TT)): print(nm, {k: tuple(round(v) for v in ext(r)) for k, r in T.items()})
def near_seam(p, r, SL, m=5.0):
    for ax, pos, lo, hi in SL:
        q = (p[0], p[1]) if ax == 0 else (p[1], p[0])
        if lo - m < q[1] < hi + m and abs(q[0] - pos) < r + m: return True
    return False
def hit(p, r, boxes, m=0.0): return any(b[0] - r - m < p[0] < b[1] + r + m and b[2] - r - m < p[1] < b[3] + r + m for b in boxes)
BI, TI = allb(d["base"]), allb(d["top"])
# pillars
LUG, PR_ = d["lug_rc"], d["pil_r"]; ang_ok = []; a = 91.0
while a <= 269.0:
    p = (LUG * math.cos(math.radians(a)), LUG * math.sin(math.radians(a)))
    if not hit(p, PR_, obs, 2.0) and not hit(p, PR_, BI, 3.0) and not near_seam(p, PR_, SLB) and not near_seam(p, 3.3, SLT) and p[0] < 4: ang_ok.append(round(a, 1))
    a += 0.5
pill = [ang_ok[0]]; STEP = math.degrees(98.0 / LUG)
while True:
    nxt = [x for x in ang_ok if pill[-1] + 2 < x <= pill[-1] + STEP]
    if not nxt:
        nxt = [x for x in ang_ok if x > pill[-1] + STEP]
        if not nxt: break
        pill.append(nxt[0]); continue
    pill.append(nxt[-1])
    if pill[-1] >= 266: break
print("pillars", pill)
# posts
sup = [(LUG * math.cos(math.radians(a)), LUG * math.sin(math.radians(a))) for a in pill] + [tuple(c) for c in d["cups"]]
S_pts = [(x, y) for x in range(-int(R), 40, 6) for y in range(-int(R), int(R), 6) if math.hypot(x, y) < R - 14]
PR = d["post_r"]
cand = [p for p in S_pts if not hit(p, PR, obs, 3.0) and not hit(p, PR, BI, 3.0) and not hit(p, 3.3, TI, 2.0) and not near_seam(p, PR, SLB) and not near_seam(p, 3.3, SLT) and math.hypot(*p) < R - 22]
posts = []; gap = 0
while len(posts) < 18:
    gap, p = max(((min(math.hypot(q[0] - c[0], q[1] - c[1]) for c in sup + posts), q) for q in S_pts), key=lambda t: t[0])
    if gap <= 70 or not cand: break
    best = max(cand, key=lambda c: min(math.hypot(c[0] - s_[0], c[1] - s_[1]) for s_ in sup + posts) - 0.6 * math.hypot(c[0] - p[0], c[1] - p[1]))
    posts.append(best); cand = [c for c in cand if math.hypot(c[0] - best[0], c[1] - best[1]) > 45]
# every top-plate tile needs >= 3 non-collinear screws: add posts inside tiles that lack them
S3 = [(x, y) for x in range(-int(R), 40, 3) for y in range(-int(R), int(R), 3)]
cand_all = [p for p in S3 if not hit(p, PR, obs, 1.5) and not hit(p, PR, BI, 1.5) and not hit(p, 3.3, TI, 1.0) and not near_seam(p, PR, SLB, 1.5) and not near_seam(p, 3.3, SLT, 2.0) and math.hypot(*p) < R - 14]
def inside(t, p, m=7): return t[0] + m <= p[0] <= t[1] - m and t[2] + m <= p[1] <= t[3] - m
def noncol(pts): return len(pts) >= 3 and any(abs((q[0]-pts[0][0])*(r[1]-pts[0][1]) - (q[1]-pts[0][1])*(r[0]-pts[0][0])) > 400 for q in pts for r in pts)
for _ in range(6):
    changed = False
    for nm, t in TT.items():
        have = [p for p in sup + posts if inside(t, p)]
        if noncol(have): continue
        c = [p for p in cand_all if inside(t, p) and all(math.hypot(p[0]-q[0], p[1]-q[1]) > 20 for q in posts)]
        if not c: print("NO POST CANDIDATE in top tile", nm); continue
        best = max(c, key=lambda p: min([math.hypot(p[0]-q[0], p[1]-q[1]) for q in have] or [99]))
        posts.append(best); changed = True; print("extra post for top tile", nm, best)
    if not changed: break
print("posts", len(posts), [(round(x, 1), round(y, 1)) for x, y in posts], "largest distance of the plate from a support", round(gap, 1))
# straps
CUTS = [tuple(b) for b in d["cuts"]]; PADB = BI + CUTS
PLACED = []
def ok(bx, m=1.0):
    g = (bx[0] - m, bx[1] + m, bx[2] - m, bx[3] + m)
    return not any(g[0] < b[1] and g[1] > b[0] and g[2] < b[3] and g[3] > b[2] for b in PADB + PLACED)
def lay(ax, c, lo, hi):
    cands = []; p = lo + 12
    while p <= hi - 12:
        if ax == 1: bx = (p - 6, p + 6, c - 12, c + 12); h = [(p, c + 6), (p, c - 6)]
        else: bx = (c - 12, c + 12, p - 6, p + 6); h = [(c + 6, p), (c - 6, p)]
        if ok(bx) and all(ok((q[0] - 3.4, q[0] + 3.4, q[1] - 3.4, q[1] + 3.4), 0.5) for q in h) and all(math.hypot(*q) < R - 8 for q in h): cands.append(p)
        p += 2
    if not cands: return []
    cur = cands[0]; out = [cur]
    while True:
        nxt = [p for p in cands if cur + 40 <= p <= cur + 85]
        if not nxt:
            nxt = [p for p in cands if p > cur + 85]
            if nxt: out.append(nxt[0]); cur = nxt[0]; continue
            break
        cur = nxt[-1]; out.append(cur)
    tail = [p for p in cands if p > out[-1] + 30]
    if tail: out.append(tail[-1])
    return out
straps = []
PLACED = []
for ax, pos, lo, hi in SLB:
    h = math.sqrt(max(R * R - pos * pos, 0)); lo2, hi2 = max(lo, -h), min(hi, h, XFRONT if ax == 1 else 1e9)
    ps = lay(ax, pos, lo2, hi2)
    if not ps: print("NO STRAP POSITION on seam", ax, pos, lo2, hi2)
    for p in ps:
        straps.append((ax, pos, p)); PLACED.append((pos - 12, pos + 12, p - 6, p + 6) if ax == 0 else (p - 6, p + 6, pos - 12, pos + 12))
print("straps", len(straps), [(a, round(c), round(p)) for a, c, p in straps])
json.dump({"base_plan": [bpl[1], bpl[2], bpl[3]], "top_plan": [tpl[1], tpl[2], tpl[3]], "base_tiles": TB, "top_tiles": TT, "pillars": pill, "posts": posts, "straps": straps, "gap": gap}, open(D + "ca_plan_out.json", "w"), indent=1)
