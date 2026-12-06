# Step 3b: TechDraw pages BOM_Sheet, BOM_Sheet_2, BOM_Sheet_3 (A3 landscape) showing BOM_Print in chunks, each with
# its own header row. Run after b_bom_sheet.py in the same session (uses PRINT_ROWS, put()).
exec(open(os.path.join("/home/kevin/projects/rice-bot/cad/scripts/drawings-build", "d_exploded_page.py")).read().split("if __name__")[0])
exec(open(os.path.join(HERE, "b_bom_sheet.py")).read().split("# exports")[0].split("sh = sheet(\"BOM\")")[0])
hdr, body = PRINT_ROWS[0], PRINT_ROWS[1:]
CH = 35   # 2026-12-02: 104 body rows -> 3 sheets
chunks = [body[i:i + CH] for i in range(0, len(body), CH)]
sp = doc.BOM_Print
sp.clearAll()
r = 1; ranges = []
for ch in chunks:
    put(sp, r, hdr, bold=True); r0 = r; r += 1
    for row in ch:
        put(sp, r, row, bold=row[1].startswith("Total") or row[1].startswith("TOTAL")); r += 1
    ranges.append((r0, r - 1))
widths = {}
for c in "ABCDEFGHIJK":
    k = ord(c) - 65
    w = max(len(str(x[k])) for x in PRINT_ROWS)
    sp.setColumnWidth(c, int(6.6 * max(w, 3) + 14)); widths[c] = sp.getColumnWidth(c)
for i in range(1, r): sp.setRowHeight(str(i), 20)
doc.recompute()
S = 0.22
W = sum(widths.values()) * S
for n, (a, b) in enumerate(ranges):
    name = "BOM_Sheet" if n == 0 else "BOM_Sheet_%d" % (n + 1)
    pg = make_page(name, "A3_RiceBot_NoProjection.svg",
                   dict(COMMON, title="Rice-Bot — Bill of materials", document_type="BOM (from the CAD model, sheet BOM)",
                        drawing_number="RB-DRW-003", sheet_number="%d / %d" % (n + 1, len(ranges)), part_material="see Material column",
                        scale="-"))
    vname = "BOMView_%d" % (n + 1)
    v = doc.getObject(vname)
    if v is None:
        v = doc.addObject("TechDraw::DrawViewSpreadsheet", vname); pg.addView(v)
    v.Source = sp; v.CellStart = "A%d" % a; v.CellEnd = "K%d" % b
    v.TextSize = 12; v.Font = "Sans"; v.ScaleType = "Custom"; v.Scale = S * 96 / 25.4   # sheet sizes are pixels (96 dpi)
    H = (b - a + 1) * 20 * S
    v.X, v.Y = 30 + W / 2, 279 - H / 2
    print(name, "rows", a, b, "size %.0f x %.0f mm" % (W, H))
doc.recompute()
