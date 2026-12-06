# Mounting validation, step b: Pololu regulator envelopes re-based from the vendor BREPs so that local Z = 0 is the PCB
# underside and the component side faces +Z (the D36V50F5 STEP has its component side at -Z: the old envelopes were upside
# down and their PCB floated 6.1 mm above the standoffs). Local XY origin = board centre.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
B = "/home/kevin/projects/rice-bot/cad/vendor/brep/"
def d50():
    s = Part.read(B + "pololu-d36v50f5.brep")
    m = App.Matrix(); m.rotateX(math.pi); m.move(V(-12.7, 12.7, 1.57))   # component side (-Z in the STEP) up; PCB 0..1.57, centred
    s.transformShape(m); return Part.Compound(s.Solids)   # rigid transform baked into the sub-shapes (analytic surfaces kept); the object Placement stays Params-driven
def d28():
    s = Part.read(B + "pololu-d36v28f5.brep")
    m = App.Matrix(); m.move(V(-8.89, -10.16, 0))   # STEP already component side up, PCB 0..1.57
    s.transformShape(m); return Part.Compound(s.Solids)
for n, f, src in (("D36V50F5_A", d50, "pololu-d36v50f5"), ("D36V50F5_B", d50, "pololu-d36v50f5"), ("D36V28F5", d28, "pololu-d36v28f5")):
    o = doc.getObject(n); pl = o.Placement
    o.Shape = f(); o.Placement = pl
    o.Label2 = ("Vendor STEP cad/vendor/%s.step; centred in XY, local Z = 0 at the PCB underside, component side up "
                "(per the Pololu drawing; mount validation 2026-12-01)" % src)
doc.recompute()
for n in ("D36V50F5_A", "D36V50F5_B", "D36V28F5"):
    o = doc.getObject(n); bb = o.Shape.BoundBox
    holes = sorted({(round(f.Surface.Center.x + 0, 2), round(f.Surface.Center.y, 2)) for f in o.Shape.Faces
                    if f.Surface.TypeId == "Part::GeomCylinder" and abs(f.Surface.Radius - 1.092) < 0.01})
    print(n, o.Placement.Base, "bb z %.2f..%.2f" % (bb.ZMin, bb.ZMax), "holes", holes, "valid", o.isValid())
doc.save()
