# Stage 3 B: print orientation of every printed part, as properties in a new "Print" group:
#   PrintOrientation (text), PrintRotation (rotation applied to the part in the model frame; the exporters then put it on Z = 0),
#   PrintNotes (supports, inserts). Base orientations were chosen from an overhang survey of the 6 axis directions (stage 3 notes);
#   the Z rotation that fits the 220 x 220 bed with the smallest footprint is added automatically.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/printlib.py").read())
SH = doc.Params
SH.set(SH.getCellFromAlias("clip_hook_t"), "1.2"); SH.set("D" + SH.getCellFromAlias("clip_hook_t")[1:], "Snap clip hook thickness (>= 1.2 wall rule)")
doc.recompute()
R = {"up": App.Rotation(), "flip": App.Rotation(V(1, 0, 0), 180), "+X": App.Rotation(V(0, 1, 0), 90), "-X": App.Rotation(V(0, 1, 0), -90),
     "+Y": App.Rotation(V(1, 0, 0), -90), "-Y": App.Rotation(V(1, 0, 0), 90)}
TXT = {"up": "as built (Z up)", "flip": "upside down (top face on the bed)", "+X": "on its +X (front) face", "-X": "on its -X (rear) face",
       "+Y": "on its +Y (left) face", "-Y": "on its -Y (right) face"}
CHOICE = {
    "SwingArm_L": ("+Y", "outer face (gearbox side plate) on the bed"), "SwingArm_R": ("-Y", "outer face on the bed"),
    "ArmBracket_L": ("+Y", "on its side; the spring tab and stops print as walls"), "ArmBracket_R": ("-Y", "on its side"),
    "BatteryTray": ("up", "flat"), "ToFMount_L": ("up", "flat"), "ToFMount_R": ("up", "flat"),
    "BasePlate_Left": ("up", "flat, pillars up"), "BasePlate_Right": ("up", "flat, pillars up; support under the top-half lap ledge"),
    "PowerShelf": ("+X", "on its front end (the flat orientations leave the whole shelf floating over its legs or rails)"),
    "VacNodeMount": ("up", "flat"), "Duct": ("-Y", "on its side: the side profile is in the bed plane, the passage roof bridges 7 mm"),
    "Bin": ("up", "upright, open top up"), "FilterFrame": ("up", "flat"),
    "BinLid": ("-X", "on its rear edge (flat orientations leave the plate floating over the lip or the pull tab); use a brim"),
    "FanShroud": ("up", "upright on the feet"), "Nozzle": ("-Y", "on its side (least overhang in the survey; the slot plane is vertical)"),
    "LidarMount": ("flip", "upside down, lidar plate on the bed"), "CameraBracket": ("up", "on its feet; the back plate leans 10 deg"),
    "Bumper_L": ("+X", "front face on the bed"), "Bumper_R": ("+X", "front face on the bed"), "BumperSplice": ("+X", "flat"),
    "BumperGuide_L": ("up", "base down; the spring bore bridges"), "BumperGuide_R": ("up", "base down"),
    "UpperDeck_Left": ("up", "flat, top up"), "UpperDeck_Right": ("up", "flat, top up; support under the 2 mm lap ledge"),
    "SwitchMount_L": ("up", "base down"), "SwitchMount_R": ("up", "base down"),
    "Shell_FrontLeft": ("flip", "skin down"), "Shell_FrontRight": ("flip", "skin down"),
    "Shell_RearLeft": ("flip", "top down"), "Shell_RearRight": ("flip", "top down")}
missing = [o.Name for o in printed_parts() if o.Name not in CHOICE]
for o in printed_parts():
    if o.Name not in CHOICE: continue
    k, why = CHOICE[o.Name]
    for p, t in (("PrintOrientation", "App::PropertyString"), ("PrintRotation", "App::PropertyRotation"), ("PrintNotes", "App::PropertyString")):
        if p not in o.PropertiesList: o.addProperty(t, p, "Print")
    s = gshape(o); s.rotate(V(0, 0, 0), R[k].Axis, math.degrees(R[k].Angle))
    a, ok, dims = fit_rotation(s, R[k])
    rot = App.Rotation(V(0, 0, 1), a).multiply(R[k])
    o.PrintRotation = rot
    o.PrintOrientation = "%s, %s; then %d deg about Z to fit the bed (%.1f x %.1f x %.1f mm)%s" % (TXT[k], why, a, dims[0], dims[1], dims[2], "" if ok else " DOES NOT FIT")
doc.recompute()
print("set", len(CHOICE), "missing", missing)
for o in printed_parts(): print("%-17s %s" % (o.Name, o.PrintOrientation))
doc.save()
