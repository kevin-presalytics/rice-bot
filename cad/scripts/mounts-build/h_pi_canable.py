# Mounting validation, step h: Pi 4B standoffs within the drawing's Ø6 keep-out pad (were 6.6); the CANable plugs into a
# real USB port (Pi drawing: USB 2.0 port centre 9 mm from the board edge opposite the GPIO header; that edge is +X here).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
addp("m25_standoff_dia", "=m25_insert_dia + 2.4", "mm", "M2.5 standoffs (Pi): insert + 1.2 walls = 6.0, inside the Pi drawing's Ø6 keep-out pad")
addp("pi_usb_port_c", "9", "mm", "Pi 4B drawing: USB 2.0 port centre 9 from the board edge opposite the GPIO header (+X edge here); USB 3.0 at 27, Ethernet 45.75")
doc.recompute()
set_part("canable", "x", "=pi_x + pi_L / 2 - pi_usb_port_c",
         "CANable 2.0 45x18x9 approx (USB stick, spec: plugs into a Pi USB port); x from the Pi drawing's USB 2.0 port (was -45, not in front of a port); mass PLACEHOLDER")
so = feat(doc.UpperDeck_Right, "BoardStandoffs003").Profile[0]
cc = circle_constraints(so)
for g in (0, 1, 2, 3): so.setExpression("Constraints[%d]" % cc[g]["d"][0], E("m25_standoff_dia"))
doc.recompute()
print(fix_check(doc.UpperDeck_Right), doc.CANable2.Shape.BoundBox)
doc.save()
