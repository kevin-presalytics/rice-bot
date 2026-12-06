# Step 3: BOM spreadsheet "BOM" (full data) + "BOM_Print" (compact text for the TechDraw pages),
# exports cad/exports/bom.csv and bom.md, and compares the modeled mass with the Physics total.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
import csv
from urllib.parse import urlparse
COLS = ["Item", "Name", "Qty", "Type", "Material", "Mass each (g)", "Mass total (g)", "Source / supplier part",
        "Datasheet URL", "BOM ref", "Print file (STL path) / notes"]
g = lambda o: o.Mass.getValueAs("g").Value
rows = []
for i, nm in enumerate(PRINTED):
    o = doc.getObject(nm); m = g(o)
    rows.append(["P%02d" % (i + 1), nm, 1, "Printed", o.Material, m, m, "printed in house (PETG)", "", "7.1",
                 "cad/exports/stl/%s.stl" % nm])
for typ, table in (("Bought", BOUGHT), ("Hardware", HARDWARE)):
    for item, name, qty, ref, src, objs, units, note in table:
        if objs:
            os_ = [doc.getObject(n) for n in objs]
            each = sum(g(o) for o in os_) / units
            mat = os_[0].Material
            urls = []
            for o in os_:
                for u in o.Datasheet.split():
                    if u not in urls: urls.append(u)
            rows.append([item, name, qty, typ, mat, each, each * qty, src, " ".join(urls), ref, note])
        else:
            rows.append([item, name, qty, typ, "", None, None, src, "", ref, ("not modeled; " + note if not note.startswith("not modeled") else note)])
tot = {t: sum(r[6] for r in rows if r[3] == t and r[6] is not None) for t in ("Printed", "Bought", "Hardware")}
phys = sum(g(o) for o in doc.Objects if "MassSource" in o.PropertiesList)
BOM_ROWS, BOM_TOT, PHYS_TOT = rows, tot, phys

def fmt(v):
    return "" if v is None else ("%.1f" % v)
def put(sh, r, vals, bold=False):
    for c, v in enumerate(vals):
        a = "%s%d" % (chr(65 + c), r)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            sh.set(a, "%g" % round(v, 2))
        else:
            sh.set(a, "'" + str(v) if v != "" else "")
        if bold: sh.setStyle(a, "bold")
def sheet(name):
    sh = doc.getObject(name)
    if sh is None:
        sh = doc.addObject("Spreadsheet::Sheet", name)
    else:
        sh.clearAll()
    return sh
sh = sheet("BOM")
put(sh, 1, COLS, bold=True)
r = 2
for row in rows:
    put(sh, r, row); r += 1
r += 1
for t in ("Printed", "Bought", "Hardware"):
    put(sh, r, ["", "Total %s (modeled)" % t.lower(), "", t, "", "", tot[t]], bold=True); r += 1
put(sh, r, ["", "TOTAL printed + bought + hardware (modeled)", "", "", "", "", sum(tot.values())], bold=True); r += 1
put(sh, r, ["", "physics_report total (all Physics components)", "", "", "", "", phys]); r += 1
put(sh, r, ["", "printed + bought only (difference to physics = modeled hardware)", "", "", "", "", tot["Printed"] + tot["Bought"]]); r += 1
for c, w in zip("ABCDEFGHIJK", (50, 330, 40, 80, 230, 90, 100, 300, 420, 60, 380)):
    sh.setColumnWidth(c, w)
sh.Label = "BOM"
BOM_LAST_ROW = r - 1

# compact copy for the drawing (URL host only, long text shortened)
def short(s, n):
    s = str(s)
    return s if len(s) <= n else s[:n - 1] + "~"
def hosts(u):
    hs = []
    for x in u.split():
        h = urlparse(x).netloc.replace("www.", "")
        if h and h not in hs: hs.append(h)
    return " ".join(hs)
PCOLS = ["Item", "Name", "Qty", "Type", "Material", "Each g", "Total g", "Source / supplier part", "Datasheet (site)", "Ref", "STL file / notes"]
LIM = (4, 44, 3, 8, 30, 6, 7, 40, 30, 5, 44)
prow = []
for row in rows:
    v = list(row)
    v[5], v[6] = fmt(v[5]), fmt(v[6]); v[2] = str(v[2]); v[8] = hosts(v[8])
    if v[3] == "Printed": v[10] = "stl/%s.stl" % v[1]
    prow.append([short(x, n) for x, n in zip(v, LIM)])
ptot = [["", "Total printed (modeled)", "", "", "", "", "%.1f" % tot["Printed"], "", "", "", ""],
        ["", "Total bought (modeled)", "", "", "", "", "%.1f" % tot["Bought"], "", "", "", ""],
        ["", "Total hardware (modeled)", "", "", "", "", "%.1f" % tot["Hardware"], "", "", "", ""],
        ["", "TOTAL modeled (= physics_report %.0f g)" % phys, "", "", "", "", "%.1f" % sum(tot.values()), "", "", "", ""]]
sp = sheet("BOM_Print")
sp.Label = "BOM_Print"
PRINT_ROWS = [PCOLS] + prow + ptot
for i, v in enumerate(PRINT_ROWS):
    put(sp, i + 1, [x if x != "" else "" for x in v], bold=(i == 0 or i >= len(PRINT_ROWS) - 4))
# column widths in sheet units (TechDraw uses them as drawing units before the view scale): ~6.6 units/char at TextSize 12
for c, n in zip("ABCDEFGHIJK", LIM):
    w = max(len(str(PRINT_ROWS[k][ord(c) - 65])) for k in range(len(PRINT_ROWS)))
    sp.setColumnWidth(c, int(7.0 * max(w, 3) + 14))
for i in range(len(PRINT_ROWS)):
    sp.setRowHeight(str(i + 1), 20)
doc.recompute()

# exports
with open(os.path.join(ROOT, "cad/exports/bom.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(COLS)
    for row in rows: w.writerow([fmt(x) if isinstance(x, float) or x is None else x for x in row])
    for t in ("Printed", "Bought", "Hardware"): w.writerow(["", "Total %s (modeled)" % t.lower(), "", t, "", "", fmt(tot[t])] + [""] * 4)
    w.writerow(["", "TOTAL modeled", "", "", "", "", fmt(sum(tot.values()))] + [""] * 4)
    w.writerow(["", "physics_report total", "", "", "", "", fmt(phys)] + [""] * 4)
def md(s): return str(s).replace("|", "/")
with open(os.path.join(ROOT, "cad/exports/bom.md"), "w") as f:
    f.write("# Rice-Bot bill of materials (from the CAD model)\n\n")
    f.write("Generated by `cad/scripts/drawings-build/b_bom_sheet.py` from `cad/rice-bot.FCStd` (spreadsheet `BOM`). "
            "Item numbers are stored on the model objects (property group `BOM`: `ItemNo`, `PartName`, `Qty`, `BomRef`). "
            "P = printed (PETG, mass = modeled volume x 1.27 g/cm3 x print_fill 0.55), B = bought, H = hardware. "
            "`BOM ref` = row in [hardware/bom.md](../../hardware/bom.md) (`-` = not listed there yet). "
            "Masses come from the model's `Physics` properties; 'not modeled' items have no mass in the model. "
            "Off-robot items (Qi pad, PD adapter, gamepad, filament, bench tools) are not listed.\n\n")
    f.write("| " + " | ".join(COLS) + " |\n|" + "---|" * len(COLS) + "\n")
    for row in rows:
        v = [fmt(x) if isinstance(x, float) or x is None else x for x in row]
        v[8] = " ".join("[%s](%s)" % (urlparse(u).netloc.replace("www.", ""), u) for u in str(v[8]).split())
        f.write("| " + " | ".join(md(x) for x in v) + " |\n")
    f.write("\n| Totals (modeled) | g |\n|---|---|\n")
    for t in ("Printed", "Bought", "Hardware"): f.write("| %s | %.1f |\n" % (t, tot[t]))
    f.write("| **Total** | **%.1f** |\n| physics_report total | %.1f |\n" % (sum(tot.values()), phys))
    f.write("\nPrinted + bought = %.1f g; the %.1f g difference to physics_report is the modeled hardware (H06 screw heads, H12/H13 springs).\n"
            % (tot["Printed"] + tot["Bought"], phys - tot["Printed"] - tot["Bought"]))
print("items", len(rows), {t: sum(1 for r in rows if r[3] == t) for t in tot}, "not modeled", sum(1 for r in rows if r[6] is None))
print("totals", {k: round(v, 1) for k, v in tot.items()}, "sum %.1f, physics %.1f, diff %.2f" % (sum(tot.values()), phys, sum(tot.values()) - phys))
print("print sheet width units", sum(sp.getColumnWidth(c) for c in "ABCDEFGHIJK"), "rows", len(PRINT_ROWS))
