# Stage 2a: base plate, split lengthwise at seam_y into BasePlate_Left (Y > seam) and BasePlate_Right.
import re, math
ALIASES = set()
for c in SH.getUsedCells():
    a = SH.getAlias(c)
    if a: ALIASES.add(a)
def E(s):
    """Prefix Params aliases in an expression: 'deck / 2' -> 'Params.deck / 2'."""
    if isinstance(s, (int, float)): return s
    return re.sub(r"(?<![\w.])([A-Za-z_]\w*)(?![\w(])", lambda m: "Params." + m.group(1) if m.group(1) in ALIASES else m.group(1), s)

grp_c = doc.getObject("Printed_Chassis")
