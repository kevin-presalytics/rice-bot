# Single-level alt, step u: fixes from validate_parts / insert_walls (1.2 mm minimum wall).
import FreeCAD as App, re
doc = App.getDocument("rice_bot_single_level"); P = doc.Params
def setp(a, v, note):
    c = P.getCellFromAlias(a); P.set(c, str(v)); r = re.sub("[A-Z]", "", c); col = re.sub("[0-9]", "", c)
    P.set(("D" if col == "B" else "J") + r, "'" + note)
setp("clip_t", 1.2, "Snap clip / cradle lip thickness (>= 1.2 wall rule, as the master clip_hook_t)")
setp("power_node_y", -189.9, "Power node centre Y: 1.8 gap to the drive node = 0.3 + 1.2 divider + 0.3")
setp("dcdc28_x", -122, "D36V28F5 centre X (its M2 insert keeps 1.3+ wall to the bin hatch opening)")
setp("dcdc50_b_x", -99.5, "D36V50F5_B centre X (follows the D36V28 shift)")
setp("dcdc50_a_x", -72.5, "D36V50F5_A centre X (follows the D36V28 shift)")
doc.recompute(); print([o.Name for o in doc.Objects if not o.isValid()]); doc.save()
