# Stage 2c: fixes found by the interference probe, keep-outs for the CSI ribbon and the power switch / charge port,
# and removal of the stage-2b ExhaustGrille placeholder (the grille is now in Shell_RearLeft).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
SH.set("G156", "=estop_panel_z - wall - estop_body_H")
SH.set("I156", "e-stop body D28x50 below the panel approx; stage 2c: top at the panel underside (the 22 mm bushing passes the panel)")
for a, v, n in [("lugp_5", "192", "Base-plate lugs: rear-right cover (192: clear of pillar 5r)"), ("lugp_6", "222", "(222: inserts >= 10 mm from the Qi coil)"),
                ("pwr_sw_y", "-78", "PLACEHOLDER power switch opening in the rear-right wall: centre Y"),
                ("pwr_sw_z", "50", "Power switch / charge port centre Z (above the power shelf parts)"),
                ("chg_y", "-100", "PLACEHOLDER charge port centre Y"), ("port_depth", "20", "PLACEHOLDER space behind the switch / charge port (keep-out)")]:
    c = SH.getCellFromAlias(a); SH.set(c, v); SH.set("D" + c[1:], n)
doc.recompute()
# remove the 2b placeholder grille
o = doc.getObject("ExhaustGrille")
if o: o.removeObjectsFromDocument(); doc.removeObject("ExhaustGrille")
# keep-outs
def ko_box(name, grp, label2, xa, xb, ya, yb, za, zb):
    o = doc.getObject(name)
    if o: doc.removeObject(name)
    bx = doc.addObject("Part::Box", name); grp.addObject(bx)
    bx.setExpression("Length", E("(%s) - (%s)" % (xb, xa))); bx.setExpression("Width", E("(%s) - (%s)" % (yb, ya))); bx.setExpression("Height", E("(%s) - (%s)" % (zb, za)))
    bx.setExpression(".Placement.Base.x", E(xa)); bx.setExpression(".Placement.Base.y", E(ya)); bx.setExpression(".Placement.Base.z", E(za))
    bx.Label2 = label2
    bx.ViewObject.ShapeColor = (1.0, 0.4, 0.4); bx.ViewObject.Transparency = 70
    return bx
ks = doc.KO_Sensors; kp = doc.KO_Power
ZR = ("cam_cheek_top - 1", "cam_cheek_top + 0.5")
ko_box("CSIRibbon_Run", ks, "CSI ribbon from the camera bracket back over the IMU (16 mm FFC, PLACEHOLDER route)",
       "lidar_leg_x + lidar_leg_dia / 2", "cam_cheek_x0", "-csi_ribbon_w / 2", "csi_ribbon_w / 2", *ZR)
ko_box("CSIRibbon_ToNano", ks, "CSI ribbon over the lidar foot to the Nano front edge (PLACEHOLDER route)",
       "shell_step_x", "lidar_leg_x + lidar_leg_dia / 2", "-csi_ribbon_w / 2", "nano_y - nano_W / 2", *ZR)
for nm, y, w, h, lab in (("PowerSwitchSpace", "pwr_sw_y", "pwr_sw_w + 4", "pwr_sw_h + 4", "PLACEHOLDER power switch body behind its wall opening"),
                         ("ChargePortSpace", "chg_y", "chg_dia + 4", "chg_dia + 4", "PLACEHOLDER charge port body behind its wall opening")):
    xw = "-sqrt((turn_radius - wall) ^ 2 - (abs(%s) + (%s) / 2) ^ 2)" % (y, w)
    ko_box(nm, kp, lab, xw, "%s + port_depth" % xw, "%s - (%s) / 2" % (y, w), "%s + (%s) / 2" % (y, w), "pwr_sw_z - (%s) / 2" % h, "pwr_sw_z + (%s) / 2" % h)
doc.recompute()
for n in ("CSIRibbon_Run", "CSIRibbon_ToNano", "PowerSwitchSpace", "ChargePortSpace", "EStop_Body"):
    o = doc.getObject(n); print(n, o.Shape.BoundBox)
