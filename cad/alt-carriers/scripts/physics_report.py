# ADAPTED COPY of cad/scripts/physics_report.py for the single-level alternative (document rice_bot_carriers); the master script is unchanged.
# Physics report: every component with a Physics property group -> mass, modeled volume, effective density,
# global CoM and inertia about its CoM (shape scaled to the stated mass), plus totals; flags missing properties.
# Run: python3 tools/fc.py cad/scripts/physics_report.py   (rice-bot.FCStd open)
import FreeCAD as App, Part
V = App.Vector
doc = App.getDocument(getattr(__import__("builtins"), "RB_DOC", "rice_bot_carriers"))
PROPS = ["Mass", "MassSource", "Material", "Density", "Datasheet", "SimCollision"]
HELPERS = {"WheelBlank_L", "WheelRecess_L"}           # construction solids, not components

def gshape(o):
    s = Part.getShape(o) if o.TypeId == "App::Link" else o.Shape.copy()
    if o.TypeId != "App::Link":
        s.Placement = o.getGlobalPlacement()
    return s

def inertia(shape, mass_g):
    """CoM and inertia tensor (g mm^2) about the CoM, with the stated mass spread uniformly over the solids."""
    sol = shape.Solids
    vt = sum(x.Volume for x in sol)
    rho = mass_g / vt
    com = V(0, 0, 0)
    for x in sol: com = com + x.CenterOfMass * (x.Volume / vt)
    I = [[0.0] * 3 for _ in range(3)]
    for x in sol:
        M = x.MatrixOfInertia; m = x.Volume * rho
        A = [[M.A11, M.A12, M.A13], [M.A21, M.A22, M.A23], [M.A31, M.A32, M.A33]]
        d = x.CenterOfMass - com; dv = [d.x, d.y, d.z]; d2 = d.x ** 2 + d.y ** 2 + d.z ** 2
        for i in range(3):
            for j in range(3):
                I[i][j] += A[i][j] * rho + m * ((d2 if i == j else 0.0) - dv[i] * dv[j])
    return com, I, vt

rows, missing = [], []
for o in doc.Objects:
    if "MassSource" not in o.PropertiesList:
        continue
    miss = [p for p in PROPS if p not in o.PropertiesList or (isinstance(getattr(o, p), str) and not getattr(o, p).strip())]
    m = o.Mass.getValueAs("g").Value
    if m <= 0: miss.append("Mass=0")
    s = gshape(o)
    com, I, vol = inertia(s, m)
    rows.append((o.Name, m, vol / 1000, o.Density, com, I, o.MassSource, o.SimCollision))
    if miss: missing.append((o.Name, miss))
# solids that should carry physics but don't
have = {r[0] for r in rows}
def walk(g):
    for c in g.Group:
        if c.TypeId in ("App::DocumentObjectGroup", "App::Part"):
            yield from walk(c)
        elif c.Name not in have and c.Name not in HELPERS and hasattr(c, "Shape") and c.Shape.Solids:
            if c.TypeId == "Part::Mirroring" and c.Source and c.Source.Name in have and False:
                continue
            yield c.Name
no_phys = [n for grp in ("Envelopes", "Printed") if doc.getObject(grp) for n in walk(doc.getObject(grp))]

print("%-24s %8s %9s %7s  %-24s %s" % ("component", "mass g", "vol cm3", "rho", "CoM (x, y, z) mm", "Ixx Iyy Izz (g mm^2) about CoM"))
for n, m, v, rho, c, I, src, sc in sorted(rows, key=lambda r: -r[1]):
    print("%-24s %8.1f %9.1f %7.3f  (%6.1f %6.1f %6.1f)  %.3g %.3g %.3g" % (n, m, v, rho, c.x, c.y, c.z, I[0][0], I[1][1], I[2][2]))
mt = sum(r[1] for r in rows)
cg = V(0, 0, 0)
for r in rows: cg = cg + r[4] * (r[1] / mt)
IT = [[0.0] * 3 for _ in range(3)]
for n, m, v, rho, c, I, src, sc in rows:
    d = c - cg; dv = [d.x, d.y, d.z]; d2 = d.x ** 2 + d.y ** 2 + d.z ** 2
    for i in range(3):
        for j in range(3):
            IT[i][j] += I[i][j] + m * ((d2 if i == j else 0.0) - dv[i] * dv[j])
n_ds = sum(1 for r in rows if not r[6].startswith("estimate") and not r[6].startswith("computed") and not r[6].startswith("sum"))
n_pr = sum(1 for r in rows if r[6].startswith("computed"))
print("\nTOTAL %d components: %.0f g; CoM (%.1f, %.1f, %.1f) mm" % (len(rows), mt, cg.x, cg.y, cg.z))
print("inertia about the total CoM (kg m^2): Ixx %.4g Iyy %.4g Izz %.4g  Ixy %.3g Ixz %.3g Iyz %.3g" %
      tuple(x * 1e-9 for x in (IT[0][0], IT[1][1], IT[2][2], IT[0][1], IT[0][2], IT[1][2])))
print("mass sources: %d datasheet/product page, %d printed (computed), %d estimates" % (n_ds, n_pr, len(rows) - n_ds - n_pr))
print("wheel share with the caster at X %.0f: %.1f %%" % (float(doc.Params.get("caster_x")), 100 * (1 - cg.x / float(doc.Params.get("caster_x")))))
reserved = [(n, m) for n, m in [("bin reserve (bin_m; 0 since stage 2b, the bin is modeled)", float(doc.Params.get("bin_m")))] if m > 0]
print("reserved masses not on a solid yet:", reserved)
print("FLAGS missing/empty properties:", missing)
print("FLAGS solids without Physics:", no_phys)
PHYS = (rows, mt, cg, IT)
