# Carriers variant, step 1b: fix the rotation of the Features (rotate about Z, not X), re-express the rotated keep-outs of the Pi and the CANable,
# and place the charge port and power switch on the rear wall (the search let this group drift: see README).
import FreeCAD as App
doc = App.getDocument("rice_bot_carriers"); P = doc.Params
Z90 = App.Rotation(App.Vector(0, 0, 1), 90)
bad = App.Rotation(0, 0, 90)
for n in ("RaspberryPi4B", "D36V50F5_A", "D36V28F5"):
    o = doc.getObject(n)
    if "RotFixed" in o.PropertiesList: continue
    cur = o.Placement.Rotation
    old = bad.inverted().multiply(cur)          # undo the wrong roll
    o.Placement = App.Placement(o.Placement.Base, Z90.multiply(old))
    o.addProperty("App::PropertyBool", "RotFixed", "Layout", "Turned 90 deg about Z by ca_layout2.py"); o.RotFixed = True
def ex(n, **kw):
    o = doc.getObject(n)
    for k, v in kw.items(): o.setExpression(k.replace("_", "."), v) if False else o.setExpression(k, v)
ex("PiCoolerZone", **{".Placement.Base.x": "Params.pi_org_x - 56", ".Placement.Base.y": "Params.pi_org_y - 85", "Length": "56 mm", "Width": "85 mm"})
ex("PiPortCables", **{".Placement.Base.x": "Params.pi_org_x - 52.5", ".Placement.Base.y": "Params.pi_org_y - 88.36 - Params.pi_cable_ko", "Length": "50 mm", "Width": "Params.pi_cable_ko"})
ex("CANable2", **{".Placement.Base.x": "Params.canable_x - Params.canable_H / 2", ".Placement.Base.y": "Params.canable_y - Params.canable_W / 2", "Length": "Params.canable_H", "Width": "Params.canable_W"})
ex("CANableTerminalAccess", **{".Placement.Base.x": "Params.canable_x - Params.canable_H / 2", ".Placement.Base.y": "Params.canable_y - Params.canable_W / 2 - Params.can_term_ko", "Length": "Params.canable_H", "Width": "Params.can_term_ko"})
ex("CANableUSB_Plug", **{".Placement.Base.x": "Params.canable_x - Params.canable_H / 2", ".Placement.Base.y": "Params.canable_y + Params.canable_W / 2", "Length": "Params.canable_H", "Width": "Params.can_usb_ra"})
# ports: rear wall, right side (free arc between the Nano and the Pi cables); y positions of the switch and the charge port
c = P.getCellFromAlias("pwr_sw_y"); P.set(c, "-130"); P.set("D" + c[1:], "'carriers R258: rear-right wall (R218: -30). The layout search let the ports group drift 1.3 m away, so they are placed by hand")
c = P.getCellFromAlias("chg_y"); P.set(c, "-165"); P.set("D" + c[1:], "'carriers R258: rear-right wall (R218: -60), placed by hand")
P.recompute(); doc.recompute()
print("done")
