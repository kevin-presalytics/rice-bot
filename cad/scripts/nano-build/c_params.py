# Jetson Nano vendor model, step c: Params (GUI, run with cad/scripts/stage2a-build/run.sh).
# All values are measured on the NVIDIA P3541 STEP (cad/vendor/brep/jetson-nano-2gb.brep, native frame: carrier PCB
# X -4..96, Y -17..62, underside Z 0, ports on the -Y edge, CSI J5 on the -X edge, holes Ø2.75 at (0,0) (86,0) (0,58)
# (86,58)). In the robot the board is turned 180° about Z: carrier -Y (ports) -> robot +Y (left shell wall),
# carrier -X (CSI J5) -> robot +X (front edge, where the CSI ribbon arrives). The ports-forward orientation (+90°)
# does not fit: the 100 mm port edge would run Y 20..120 into DuctOverBattery (Y < 29.3) and the bin zone.
import FreeCAD as App, re
doc = App.getDocument("rice_bot"); P = doc.Params

def setv(alias, contents):
    cell = P.getCellFromAlias(alias)
    P.set(cell, contents)

# existing aliases
setv("nano_L", "100")            # X: carrier PCB 100 (vendor model)
setv("nano_W", "79")             # Y: carrier PCB 79 (vendor model; the brief's 80 is the rounded kit size)
setv("nano_H", "28.27")          # heatsink top above the PCB underside (vendor model)
setv("nano_x", "-75.75")         # PCB centre; was -76: 0.25 mm each to the e-stop body (rear) and LidarMount (front)
setv("nano_z", "=upper_deck_top + nano_standoff")   # PCB underside on the standoff tops
setv("nano_hole_dx", "86")       # X spacing (vendor model, Ø2.75 holes)
setv("nano_hole_dy", "58")       # Y spacing
setv("nano_insert_hole", "=m25_insert_dia")
for a, note in (("nano_hole_dx", "Nano mounting holes, X spacing: 4 x Ø2.75 (M2.5), measured on the NVIDIA P3541 STEP (2026-12-01)"),
                ("nano_hole_dy", "Nano mounting holes, Y spacing (NVIDIA P3541 STEP)"),
                ("nano_insert_hole", "Nano standoff holes: M2.5 ruthex insert (board holes Ø2.75, NVIDIA STEP)")):
    r = re.sub("[A-Z]", "", P.getCellFromAlias(a))
    if P.getCellFromAlias(a).startswith("B"): P.set("D" + r, "'" + note)

used = P.getUsedCells()
last = max(int(re.sub("[A-Z]", "", c)) for c in used)
NEW = [
    ("nano_pcb_t", "1.57", "mm", "Jetson Nano 2 GB carrier PCB thickness (NVIDIA P3541 STEP)"),
    ("nano_under", "3.25", "mm", "Deepest part under the Nano carrier PCB: microSD socket 220-0146 (NVIDIA P3541 STEP)"),
    ("nano_standoff", "4", "mm", "Nano standoff height: >= nano_under + 0.5 = 3.75, rounded up to the 0.2 mm layer"),
    ("nano_hole_ox", "3", "mm", "Nano hole-pattern centre minus PCB centre, X (holes 4 from the front/CSI edge, 10 from the rear; STEP)"),
    ("nano_hole_oy", "-6.5", "mm", "Nano hole-pattern centre minus PCB centre, Y (holes 4 from the -Y edge, 17 from the +Y port edge; STEP)"),
    ("nano_hs_x", "=nano_x + 2", "mm", "Nano heatsink centre X (heatsink 58.7 x 39.4, top at nano_z + nano_H; STEP)"),
    ("nano_hs_y", "=nano_y - 18.8", "mm", "Nano heatsink centre Y (STEP)"),
    ("nano_cable_ko", "=pi_cable_ko", "mm", "Plug + cable keep-out depth in front of the Nano USB-C and RJ45 (same rule as the Pi)"),
]
for i, (a, v, u, note) in enumerate(NEW):
    if a in [P.getAlias(c) for c in used]:
        setv(a, v); continue
    r = last + 1 + i
    P.set("A%d" % r, "'" + a); P.set("B%d" % r, v); P.set("C%d" % r, "'" + u); P.set("D%d" % r, "'" + note)
    P.setAlias("B%d" % r, a)
doc.recompute()
for a in ["nano_L", "nano_W", "nano_H", "nano_x", "nano_y", "nano_z", "nano_hole_dx", "nano_hole_dy", "nano_insert_hole"] + [n[0] for n in NEW]:
    print(a, P.get(a))
