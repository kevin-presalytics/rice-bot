# Fastening rule 2026-12-02 (design-brief §4), step a: self-tapping screw Params (both models).
# Set DOCN first ('rice_bot' or 'rice_bot_single_level'); adds a Params section after the last used row.
#   python3 tools/fc.py -c "DOCN='rice_bot'; exec(open('/home/kevin/projects/rice-bot/cad/scripts/selftap-build/a_params.py').read())"
# Screw family: PT-style thread-forming screws for thermoplastics (30 deg flank, EJOT PT / WN 1411 type), pan head
# (countersunk where the joint is flush). Boss design from the screw maker's guide (EJOT DELTA PT flyer, "Boss design"):
#   hole d_h = 0.8 x d1 (up to 0.88 x d1 for filled / stronger materials); boss d_T = 2 x d1;
#   insertion (engagement) depth d_i = 2 x d1; hole 0.5 x d1 deeper than the screw tip; entry relief d_C = 1.05 x d1.
import FreeCAD as App, re
doc = App.getDocument(DOCN); S = doc.Params
SRC = ("EJOT DELTA PT flyer, Boss design (https://www.ejot.co.uk/medias/sys_master/images/h61/hae/8882564104222/"
       "EJOT-DELTA-PT-english-Flyer.pdf, archived https://web.archive.org/web/20180107215627/http://www.ejot.co.uk:80/medias/"
       "sys_master/images/h61/hae/8882564104222/EJOT-DELTA-PT-english-Flyer.pdf)")
ROWS = [
    ("# Self-tapping screws for plastics (fastening rule 2026-12-02, design-brief 4): PT-style 30 deg thread-forming, pan head", None, None, None),
    ("st_k_pilot", "0.8", "x d1", "Pilot hole = 0.8 x nominal screw dia (guide: 0.8, up to 0.88 for filled / stronger plastics). " + SRC),
    ("st_k_boss", "2", "x d1", "Boss outer dia = 2 x nominal screw dia. " + SRC),
    ("st_k_engage", "2", "x d1", "Thread engagement (insertion depth) = 2 x nominal screw dia. " + SRC),
    ("st_k_tip", "0.5", "x d1", "Pilot hole runs 0.5 x d1 past the screw tip. " + SRC),
    ("st_m3_d", "3", "mm", "Nominal dia, M3-size PT screw (EJOT K30 / generic PT 3.0)"),
    ("st_m25_d", "2.5", "mm", "Nominal dia, M2.5-size PT screw (K25)"),
    ("st_m2_d", "2", "mm", "Nominal dia, M2-size PT screw (K20)"),
]
for k in ("m3", "m25", "m2"):
    n = "st_%s_d" % k
    ROWS += [("st_%s_pilot" % k, "=st_k_pilot * %s" % n, "mm", "Printed pilot hole for the %s PT screw (0.8 d1). Print a test coupon first" % k.upper()),
             ("st_%s_boss" % k, "=st_k_boss * %s" % n, "mm", "Min boss outer dia around the %s pilot (2 d1)" % k.upper()),
             ("st_%s_wall" % k, "=(st_%s_boss - st_%s_pilot) / 2" % (k, k), "mm", "Min wall around the %s pilot = (boss - pilot) / 2 (insert_walls.py checks it)" % k.upper()),
             ("st_%s_engage" % k, "=st_k_engage * %s" % n, "mm", "Recommended thread engagement, %s (2 d1)" % k.upper()),
             ("st_%s_hole" % k, "=st_%s_engage + st_k_tip * %s" % (k, n), "mm", "Pilot depth where the part allows it: engagement + 0.5 d1 (%s)" % k.upper())]
used = [int(re.sub("[A-Z]", "", c)) for c in S.getUsedCells() if c[0] in "ABCD"]
r = max(used) + 2
if S.getCellFromAlias("st_k_pilot"):
    print("already there", S.getCellFromAlias("st_k_pilot"))
else:
    for name, val, unit, note in ROWS:
        S.set("A%d" % r, "'" + name)
        if val is not None:
            S.set("B%d" % r, val); S.setAlias("B%d" % r, name)
            S.set("C%d" % r, "'" + unit); S.set("D%d" % r, "'" + note)
        r += 1
    doc.recompute()
for k in ("m3", "m25", "m2"):
    print(k, [float(S.get("st_%s_%s" % (k, p))) for p in ("pilot", "boss", "wall", "engage", "hole")])
doc.save()
