# Carriers variant, step 10: Pi USB-C power cable keep-out (ASSUMED port position) and the CAN stub lengths (hub -> every carrier and the CANable, <= 300 mm of cable).
import json, re
refresh_aliases()
def addp(name, val, unit, note):
    try: c = SH.getCellFromAlias(name)
    except Exception: c = None
    if c: SH.set(c, str(val)); SH.set("D" + c[1:], "'" + note); return
    r = max(int(re.sub("[A-Z]", "", u)) for u in SH.getUsedCells()) + 1
    SH.set("A%d" % r, "'" + name); SH.set("B%d" % r, str(val)); SH.setAlias("B%d" % r, name); SH.set("C%d" % r, "'" + unit); SH.set("D%d" % r, "'" + note)
addp("pi_usbc_from_end", 11.2, "mm", "ASSUMED (Pi 4B mechanical drawing, from memory, not read here): USB-C power port centre 11.2 mm from the board end opposite the USB-A / Ethernet end")
addp("pi_usbc_ko_w", 14, "mm", "ASSUMED: USB-C plug overmould width 14 mm (keep-out width)")
addp("pi_usbc_ko_d", 20, "mm", "ASSUMED: plug length 12 + bend 8 beyond the board edge")
SH.recompute(); doc.recompute(); refresh_aliases()
if doc.getObject("PiUSBC_PowerCable") is None:
    o = doc.addObject("Part::Box", "PiUSBC_PowerCable"); doc.getObject("KO_Carriers").addObject(o)
    # rotated Pi: the board spans x [pi_org_x - 56, pi_org_x], y [pi_org_y - 85, pi_org_y]; the port is on the long edge at x = pi_org_x (front side), near the far end y = pi_org_y
    o.setExpression(".Placement.Base.x", "Params.pi_org_x"); o.setExpression(".Placement.Base.y", "Params.pi_org_y - Params.pi_usbc_from_end - Params.pi_usbc_ko_w / 2")
    o.setExpression(".Placement.Base.z", "Params.pi_org_z - 16.34"); o.setExpression("Length", "Params.pi_usbc_ko_d * 1 mm"); o.setExpression("Width", "Params.pi_usbc_ko_w * 1 mm")
    o.setExpression("Height", "Params.pi_org_z + Params.pi_pcb_t - (Params.pi_org_z - 16.34)")
    o.Label2 = "Pi USB-C power cable keep-out | ASSUMED port position (pi_usbc_*): front long edge, 11.2 mm from the end opposite the USB-A/Ethernet end"
    o.ViewObject.ShapeColor = (0.9, 0.2, 0.2); o.ViewObject.Transparency = 70
doc.recompute()
b = doc.PiUSBC_PowerCable.Shape.BoundBox
print("PiUSBC_PowerCable", [round(v, 1) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)])
# CAN stubs: hub port -> JST-GH port of each carrier / CANable terminal. Cable length = axis-aligned (Manhattan) run + 20 mm for strain relief and the plug bend (ASSUMED routing).
def c(n): bb = doc.getObject(n).Shape.BoundBox; return bb.Center
tgt = [("CanHub_Port1", "CarrierLower_GH41", "stack lower carrier, drive node"), ("CanHub_Port2", "CarrierLower_GH42", "stack lower carrier, sensor node"),
       ("CanHub_Port3", "CarrierUpper_GH41", "stack upper carrier, power node"), ("CanHub_Port4", "CarrierVac_GH41", "vacuum carrier, vacuum node"),
       ("CanHub_Port5", "CANableTerminalAccess", "CANable 2 screw terminal (Pi side)")]
out = []
for a, bn, what in tgt:
    pa, pb = c(a), c(bn); d = pb - pa
    straight = d.Length; manh = abs(d.x) + abs(d.y) + abs(d.z); cable = manh + 20.0
    out.append(dict(port=a, to=bn, what=what, straight=round(straight, 1), manhattan=round(manh, 1), cable=round(cable, 1), ok=cable <= 300.0))
    print("%-13s -> %-22s straight %6.1f  routed %6.1f  cable %6.1f  %s" % (a, bn, straight, manh, cable, "OK" if cable <= 300 else "OVER 300"))
json.dump(out, open("/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/can-stubs.json", "w"), indent=1)
doc.save()
