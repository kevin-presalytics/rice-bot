# ruthex heat-set inserts (owner's choice, 2026-12-01): Params for hole sizes, lengths and minimum walls, and the
# bosses whose wall around an insert was below the ruthex minimum (found by cad/scripts/insert_walls.py).
import FreeCAD as App
doc = App.getDocument("rice_bot"); sh = doc.Params
SRC = "ruthex, 3DJake RUT-GE-KASTEN-001 (https://www.3djake.com/ruthex/m2-m3-m4-m5-threaded-insert-assortment-box)"
def setp(alias, val, note):
    c = sh.getCellFromAlias(alias)
    if c is None:
        r = 557
        while sh.getContents("A%d" % r): r += 1
        sh.set("A%d" % r, alias); sh.set("C%d" % r, "mm"); c = "B%d" % r; sh.setAlias(c, alias)
    row = c[1:]
    sh.set(c, str(val)); sh.set("D" + row, note)
setp("insert_dia", 4.0, "Hole for M3 heat-set inserts: ruthex RX-M3x5.7 (OD 4.6, hole 4.0, L 5.7, min wall 1.6), " + SRC + "; was 4.2")
setp("insert_len", 5.7, "M3 heat-set insert length: ruthex RX-M3x5.7, " + SRC + ". Blind pockets are insert_len deep (no extra margin), insert_floor beyond")
setp("caster_insert_dia", 3.2, "Hole for M2 heat-set inserts: ruthex RX-M2x4 (OD 3.6, hole 3.2, L 4.0, min wall 1.3), " + SRC)
setp("m2_insert_len", 4, "M2 heat-set insert length: ruthex RX-M2x4, " + SRC + " (blind pockets m2_insert_len deep, as for M3)")
setp("m25_insert_dia", 3.6, "Hole for M2.5 heat-set inserts (Pi, Nano): ruthex RX-M2.5x5.7, PLACEHOLDER, ruthex M2.5 dims to confirm")
setp("m3_insert_wall", 1.6, "Min wall around an M3 insert: ruthex RX-M3x5.7, " + SRC)
setp("m2_insert_wall", 1.3, "Min wall around an M2 insert: ruthex RX-M2x4, " + SRC)
setp("m2_standoff_dia", "=m2_insert_dia + 2 * m2_insert_wall", "M2 standoffs for the Pololu boards: insert + 2 x ruthex min wall (5.6 -> 5.8, 2026-12-01)")
setp("guide_scr_dx", "=insert_dia / 2 + m3_insert_wall", "Guide block base inserts: X from the block rear (ruthex M3 min wall; was 3.3)")
setp("guide_blk_hw", "=guide_scr_dy + insert_dia / 2 + m3_insert_wall", "Guide block half-width (Y): ruthex M3 min wall outside the base inserts (was 8.3)")
setp("spring_x0", "=guide_pin_x + insert_dia / 2 + m3_insert_wall", "Spring bore floor X: ruthex M3 min wall in front of the pin insert (was 33.3)")
setp("swm_scr_dx", "=insert_dia / 2 + m3_insert_wall", "Switch mount base inserts (M3 from below): X from the block rear (ruthex M3 min wall; was 3.3)")
setp("cam_foot_x0", "=cam_scr2_x - insert_dia / 2 - m3_insert_wall", "Bracket feet rear X: ruthex M3 min wall behind the rear foot inserts (was 22.2)")
setp("cam_foot_y1", "=cam_scr_y + insert_dia / 2 + m3_insert_wall", "Feet outer |Y|: ruthex M3 min wall around the foot inserts (was 23.3)")
setp("tof_ins_dx", 5.6, "ToF mount inserts +-X from the sensor centre: 1.6 mm web (ruthex M3 min wall) to the cable slot (was 5.4)")
sh.recompute()
for a in ("insert_dia", "m2_standoff_dia", "guide_scr_dx", "guide_blk_hw", "spring_x0", "swm_scr_dx", "cam_foot_x0", "cam_foot_y1", "tof_ins_dx", "cam_scr2_x", "cam_scr_y"):
    print(a, sh.get(a))
