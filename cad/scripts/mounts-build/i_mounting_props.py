# Mounting validation, step i: 'Mounting' property group on every board/device (MountType, HolePattern, SpecSource,
# MountStatus). Unverified parts also get "hole pattern unverified - measure" in their notes (Label2).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
DS = "cad/vendor/datasheets/"
TYPES = ["screws", "standoffs", "cradle", "clip", "plug-in", "panel nut"]
STATUS = ["verified", "fixed", "unverified-measure"]
U = "hole pattern unverified - measure"
B = [
 ("RaspberryPi4B", "standoffs", "4 x Ø2.7 (M2.5) on 58 x 49, 3.5 from the non-USB end and both long edges, Ø6 keep-out pads; M2.5 heat-set inserts in Ø6.0 x 3 standoffs on UpperDeck_Right", DS + "pi4-mech.pdf", "fixed", None),
 ("Lidar_C1", "screws", "4 x M2.5 threaded in the base on 43 x 43, thread depth <= 4: M2.5 x 8 from below through the 5 mm LidarMount plate (3 mm engagement), clearance Ø2.9", DS + "c1-ds.pdf (p.18)", "fixed", None),
 ("Caster", "screws", "2 x Ø2.4 (#2/M2) 15.5 apart: M2 from below into M2 heat-set inserts in BasePlate_Left", DS + "caster-dim.pdf", "verified", None),
 ("D36V50F5_A", "standoffs", "3 x Ø2.18 (M2) on 21.1 x 21.1, 2.2 from the edges (holes at --, -+, ++ seen from the top): M2 inserts in Ø5.6 x 3 standoffs on UpperDeck_Right", DS + "d36v50-dim.pdf", "fixed", None),
 ("D36V50F5_B", "standoffs", "3 x Ø2.18 (M2) on 21.1 x 21.1, 2.2 from the edges: M2 inserts in Ø5.6 x 3 standoffs on UpperDeck_Left (moved from the power shelf)", DS + "d36v50-dim.pdf", "fixed", None),
 ("D36V28F5", "standoffs", "2 x Ø2.18 (M2) on a diagonal, 13.5 x 16.0, 2.2 from the edges (lower-left and upper-right seen from the top): M2 inserts in Ø5.6 x 3 standoffs on PowerShelf", DS + "d36v28-dim.pdf", "fixed", None),
 ("DRV8874_L", "cradle", "no holes (pin headers only): cradle 15.24 x 17.78 + 0.3 per side, lip, tie slots (UpperDeck_Left)", DS + "drv887x-dim.pdf", "verified", None),
 ("DRV8874_R", "cradle", "no holes (pin headers only): cradle 15.24 x 17.78 + 0.3 per side, lip, tie slots (UpperDeck_Right)", DS + "drv887x-dim.pdf", "verified", None),
 ("SensorNode_ESP32C6", "cradle", "no holes: cradle 51.80 x 25.40 + 0.3 per side, 1.2 lip (clears the 6.35 antenna overhang at +X), tie slots (UpperDeck_Left)", DS + "esp32c6-devkitc-dim.pdf", "fixed", None),
 ("DriveNode_ESP32C6", "cradle", "no holes: cradle 51.80 x 25.40 + 0.3 per side, 1.2 lip (clears the 6.35 antenna overhang at +X), tie slots (UpperDeck_Right)", DS + "esp32c6-devkitc-dim.pdf", "fixed", None),
 ("PowerNode_ESP32C6", "clip", "no holes: cradle 25.40 x 51.80 + 0.3 per side; snap clip at the USB end (+Y), clip over the antenna tip beyond the 6.35 overhang (-Y); power_can clips on its X ends", DS + "esp32c6-devkitc-dim.pdf", "fixed", None),
 ("VacuumNode_ESP32C6mini", "cradle", "SuperMini ~22.5 x 18, no holes (unpublished drawing): carrier rail + tie channel under VacNodeMount", "https://www.espboards.dev/esp32/esp32-c6-super-mini/", "unverified-measure", U),
 ("SensorNode_SN65HVD230", "cradle", "product not fixed, size/holes unpublished: cradle sized to the 20 x 15 placeholder + tie slots", "-", "unverified-measure", U),
 ("DriveNode_SN65HVD230", "cradle", "product not fixed, size/holes unpublished: cradle sized to the 20 x 15 placeholder + tie slots", "-", "unverified-measure", U),
 ("PowerNode_SN65HVD230", "clip", "product not fixed, size/holes unpublished: cradle sized to the 15 x 20 placeholder + snap clips on the X ends", "-", "unverified-measure", U),
 ("VacuumNode_SN65HVD230", "cradle", "product not fixed, size/holes unpublished: carrier rail + tie channel under VacNodeMount", "-", "unverified-measure", U),
 ("IMU_ICM42688", "standoffs", "breakout not chosen, holes unpublished: 20 x 15 plinth (standoff height) with 2 pilot holes at the 15 mm PLACEHOLDER pattern; drill M2 insert holes to suit, or foam tape", "-", "unverified-measure", U),
 ("INA226", "cradle", "breakout not chosen, holes unpublished: lip frame 25 x 20 + 0.3 per side on PowerShelf, 2 tie slots", "-", "unverified-measure", U),
 ("Charger25Click", "cradle", "click board, no holes; spec size S 28.6 x 25.4 approx, model 57 x 25.4 (size L): rails over the Qi board + tie through the rail holes", "https://www.mikroe.com/charger-25-click", "unverified-measure", "outline unverified (size S or L) - measure"),
 ("QiReceiverBoard", "cradle", "product not chosen, holes unpublished: between the charger rails on PowerShelf, 1 tie at the -X end", "-", "unverified-measure", U),
 ("CANable2", "plug-in", "no holes: plugs into the Pi USB 2.0 port (port centre 9 from the Pi edge, Pi drawing)", "https://canable.io/", "fixed", None),
 ("JetsonNano", "standoffs", "4 holes, pattern unpublished for the 2 GB carrier (86 x 58 PLACEHOLDER; the original Nano has 2 x Ø2.75 + 2 x Ø1.8): Ø10.6 drill-to-suit pads (+-2) with pilot holes on UpperDeck_Left", "https://forums.developer.nvidia.com/t/jetson-nano-mounting-holes/73019", "unverified-measure", U + " (owner has the board)"),
 ("CameraBoard", "standoffs", "IMX219-120 25 x 24, 4 holes, spacing unpublished (21 x 12.5 PLACEHOLDER): Ø6 pads (+-0.75, limited by the deck notch) with M2 self-tap pilots on CameraBracket", "https://www.waveshare.com/imx219-120-camera.htm", "unverified-measure", U),
 ("Relay_Socket", "standoffs", "socket not chosen: 2 pads (+-0.8, duct slot) with pilot holes on a diagonal PLACEHOLDER on UpperDeck_Right", "-", "unverified-measure", U),
 ("FuseBlock", "screws", "block not chosen: 2 bosses (+-1.0, battery tray) with pilot holes on its Y axis PLACEHOLDER on BasePlate_Left", "-", "unverified-measure", U),
 ("WS7040_Driver", "standoffs", "driver not chosen: 4 Ø8 bosses with pilot holes (inset 3.5 PLACEHOLDER; no room to grow, fan shroud) on BasePlate_Left", "-", "unverified-measure", U),
 ("EStop_Body", "panel nut", "22 mm pushbutton: Ø22.3 panel hole + anti-rotation key notch PLACEHOLDER in Shell_RearLeft", "-", "unverified-measure", "product not chosen: check the panel thickness range and key notch"),
 ("LidarUSBAdapter", "cradle", "C1 USB adapter, size undocumented (40 x 25 PLACEHOLDER): cradle + tie slots on UpperDeck_Left", "-", "unverified-measure", U),
]
for n, mt, hp, src, st, note in B:
    o = doc.getObject(n)
    for prop, typ in (("MountType", "App::PropertyEnumeration"), ("HolePattern", "App::PropertyString"),
                      ("SpecSource", "App::PropertyString"), ("MountStatus", "App::PropertyEnumeration")):
        if prop not in o.PropertiesList: o.addProperty(typ, prop, "Mounting")
    o.MountType = TYPES; o.MountType = mt
    o.MountStatus = STATUS; o.MountStatus = st
    o.HolePattern = hp; o.SpecSource = src
    if note and note not in o.Label2: o.Label2 = (o.Label2 + "; " if o.Label2 else "") + note
doc.recompute()
print(len(B), "boards tagged;", {s: sum(1 for b in B if b[4] == s) for s in STATUS})
doc.save()
