# Carriers variant, perfboard update: Params for the top-plate relief over carrier B's power DevKit (stack top 72.15 vs plate underside 71.6).
# Run: cad/alt-carriers/scripts/bk.sh cad/alt-carriers/scripts/cb6_relief.py
import FreeCAD as App, re
doc = App.getDocument("rice_bot_carriers")
exec(open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/sl_lib.py").read())
refresh_aliases()
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c: SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name); SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)
n = "Top-plate underside relief over the power DevKit on carrier B (DevKit JSON x 2.54..54.36, y 10.16..35.56 in B's frame; 1.5 mm margin)"
addp("stk_rel_d", 1.5, "mm", "Relief depth into the top plate (6.9 thick, 5.4 left): DevKit top 72.15 vs plate underside 71.6 -> 0.95 mm clearance")
addp("stk_rel_xa", "=stk_x0 - (35.56 + stk_up_oy - stk_lo_W / 2) - 1.5", "mm", n + ": X min")
addp("stk_rel_xb", "=stk_x0 - (10.16 + stk_up_oy - stk_lo_W / 2) + 1.5", "mm", n + ": X max")
addp("stk_rel_ya", "=stk_y0 + stk_lo_L - (54.36 + stk_up_ox) - 1.5", "mm", n + ": Y min")
addp("stk_rel_yb", "=stk_y0 + stk_lo_L - (2.54 + stk_up_ox) + 1.5", "mm", n + ": Y max")
SH.recompute(); doc.recompute()
print([ (a, SH.get(a)) for a in ("stk_rel_xa","stk_rel_xb","stk_rel_ya","stk_rel_yb")])
doc.save()
