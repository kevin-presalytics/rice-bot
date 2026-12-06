# Jetson Nano vendor model, step e: keep-outs that follow the real board (GUI, run with stage2a-build/run.sh).
# STEP-frame numbers below are from the NVIDIA P3541 model (cad/vendor/brep/jetson-nano-2gb.json bounding boxes).
# The board is turned 180° about Z, so a STEP point (xf, yf, zf) lands at
#   X = nano_org_x - xf,  Y = nano_org_y - yf,  Z = nano_z + zf
# with nano_org_x/y = the STEP origin (the front-left mounting hole) in the robot frame.
import FreeCAD as App, re
doc = App.getDocument("rice_bot"); P = doc.Params

def add_alias(a, v, u, note):
    used = P.getUsedCells()
    if a in [P.getAlias(c) for c in used]:
        P.set(P.getCellFromAlias(a), v); return
    r = max(int(re.sub("[A-Z]", "", c)) for c in used) + 1
    P.set("A%d" % r, "'" + a); P.set("B%d" % r, v); P.set("C%d" % r, "'" + u); P.set("D%d" % r, "'" + note)
    P.setAlias("B%d" % r, a)
add_alias("nano_org_x", "=nano_x + nano_hole_ox + nano_hole_dx / 2", "mm", "Robot X of the Nano STEP origin = its front-left mounting hole (board turned 180 deg)")
add_alias("nano_org_y", "=nano_y + nano_hole_oy + nano_hole_dy / 2", "mm", "Robot Y of the Nano STEP origin (front-left mounting hole)")
doc.recompute()
n = doc.JetsonNano
n.setExpression(".Placement.Base.x", "Params.nano_org_x")
n.setExpression(".Placement.Base.y", "Params.nano_org_y")

# heatsink air (and the 40 mm fan's space) over the real heatsink centre, not the board centre
fa = doc.NanoFanAir
fa.setExpression(".Placement.Base.x", "Params.nano_hs_x - Params.nano_air_size / 2")
fa.setExpression(".Placement.Base.y", "Params.nano_hs_y - Params.nano_air_size / 2")
sk = doc.NanoIntakeSketch
for path, ex in list(sk.ExpressionEngine):
    if "nano_x" in ex or "nano_y" in ex:
        sk.setExpression(path, ex.replace("Params.nano_x", "Params.nano_hs_x").replace("Params.nano_y", "Params.nano_hs_y"))
fa.Label2 = "Free air above the Nano heatsink (40 mm fan + 10 mm), centred on the vendor-model heatsink (nano_hs_x/y)"

ko = doc.getObject("KO_Compute")
def box(name, label2, x, y, z, L, W, H, color=(1.0, 0.6, 0.0)):
    o = doc.getObject(name) or doc.addObject("Part::Box", name)
    if o not in ko.Group: ko.addObject(o)
    o.Label2 = label2
    o.setExpression(".Placement.Base.x", x); o.setExpression(".Placement.Base.y", y); o.setExpression(".Placement.Base.z", z)
    o.setExpression("Length", L); o.setExpression("Width", W); o.setExpression("Height", H)
    o.ViewObject.ShapeColor = color; o.ViewObject.Transparency = 70
    return o
# USB 3.0 Type-A: missing in the v1.1 STEP (NVIDIA README). X from its footprint's shell-tab pads (STEP x 31.55..45.65),
# rear at the signal pads (y -2.23), front flush with the stacked USB 2.0 next to it (y -18.06): PLACEHOLDER;
# height = the stacked USB 2.0 top (17.73), an upper bound for a single-deck receptacle: PLACEHOLDER.
box("NanoUSB3_PLACEHOLDER", "PLACEHOLDER: Nano USB 3.0 Type-A, missing in NVIDIA's v1.1 STEP; X from its footprint pads, "
    "depth to the pads, front and height (upper bound) from the stacked USB 2.0 beside it",
    "Params.nano_org_x - 45.65", "Params.nano_org_y + 2.23", "Params.nano_z + 1.57", "14.1", "15.83", "16.16")
# plug + cable zones of the two ports in use (USB-C 5 V in, RJ45 to the Pi); cross-section = the receptacle face
# (STEP), depth nano_cable_ko (= pi_cable_ko). The plug overmold is larger than the receptacle: PLACEHOLDER section.
box("NanoUSBC_Plug", "Plug + cable zone in front of the Nano USB-C power input (receptacle face, depth nano_cable_ko)",
    "Params.nano_org_x - 6.97", "Params.nano_org_y + 17.81", "Params.nano_z + 0.66", "9.84", "Params.nano_cable_ko", "4.16")
box("NanoRJ45_Plug", "Plug + cable zone in front of the Nano RJ45 (Ethernet to the Pi; receptacle face, depth nano_cable_ko)",
    "Params.nano_org_x - 81.85", "Params.nano_org_y + 18.14", "Params.nano_z + 1.57", "17.8", "Params.nano_cable_ko", "13.75")
# CSI ribbon: the camera connector J5 (vertical, top entry; STEP x -2.4..3.0, y 17.8..40.2, top z 9.35) is on the
# front edge, 52..75 mm along Y; the ribbon run is extended to it and drops into J5 from above
r = doc.CSIRibbon_ToNano
r.setExpression("Width", "Params.nano_org_y - 17.8 - -Params.csi_ribbon_w / 2")
r.Label2 = "CSI ribbon over the lidar foot to the Nano camera connector J5 (front edge, vendor model) (PLACEHOLDER route)"
kos = doc.getObject("KO_Sensors")
o = doc.getObject("CSIRibbon_IntoJ5") or doc.addObject("Part::Box", "CSIRibbon_IntoJ5")
if o not in kos.Group: kos.addObject(o)
o.Label2 = "CSI ribbon from the run down into the Nano J5 (vertical connector, top entry; J5 from the vendor model)"
o.setExpression(".Placement.Base.x", "Params.nano_org_x - 3.0")
o.setExpression(".Placement.Base.y", "Params.nano_org_y - 40.2")
o.setExpression(".Placement.Base.z", "Params.nano_z + 9.35")
o.setExpression("Length", "Params.shell_step_x - (Params.nano_org_x - 3.0)")
o.setExpression("Width", "22.4")
o.setExpression("Height", "Params.cam_cheek_top + 0.5 - (Params.nano_z + 9.35)")
o.ViewObject.ShapeColor = r.ViewObject.ShapeColor; o.ViewObject.Transparency = r.ViewObject.Transparency
doc.recompute()
for nm in ("JetsonNano", "NanoFanAir", "NanoUSB3_PLACEHOLDER", "NanoUSBC_Plug", "NanoRJ45_Plug", "CSIRibbon_ToNano", "CSIRibbon_IntoJ5", "Shell_RearLeft"):
    ob = doc.getObject(nm); print(nm, ob.isValid(), ob.Shape.BoundBox if nm != "JetsonNano" else ob.Placement)
