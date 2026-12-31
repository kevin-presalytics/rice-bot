# Single-level alt, step s: print orientation of every new printed part (Print group: PrintOrientation, PrintRotation),
# same method as the master (cad/scripts/stage3-build/g_print_props.py); carried-over parts keep the master's values.
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]
exec(open(RB_WT + "/cad/alt-carriers/scripts/printlib.py").read())
R = {"up": App.Rotation(), "flip": App.Rotation(V(1, 0, 0), 180), "+X": App.Rotation(V(0, 1, 0), 90), "-X": App.Rotation(V(0, 1, 0), -90),
     "+Y": App.Rotation(V(1, 0, 0), -90), "-Y": App.Rotation(V(1, 0, 0), 90)}
TXT = {"up": "as built (Z up)", "flip": "upside down (top face on the bed)", "+X": "on its +X (front) face", "-X": "on its -X (rear) face",
       "+Y": "on its +Y (left) face", "-Y": "on its -Y (right) face"}
CHOICE = {"NozzleDuct": ("-Y", "on its side: duct profile in the bed plane"), "RiserDuct": ("-Y", "on its side: riser + flat duct profile in the bed plane"),
          "Bin": ("up", "upright, open top up"), "FanBox": ("up", "upright; the exhaust tube roof bridges"),
          "LidarCup": ("up", "floor on the bed; the ears' webs are short overhangs"), "BinHatch": ("flip", "top face on the bed, seal rim up"),
          "EStopPanel": ("+Y", "front face on the bed, feet up"), "Bumper_L": ("+X", "front face on the bed"), "Bumper_R": ("+X", "front face on the bed"),
          "BumperSplice": ("+X", "flat")}
for t_ in ("RR", "RC", "RL", "FR", "FC", "FL"):
    CHOICE["BasePlate_" + t_] = ("up", "flat, wall and pillars up"); CHOICE["TopPlate_" + t_] = ("flip", "top face on the bed, hanging mounts up")
for p in ("Bumper_LO", "Bumper_RO", "BumperSplice_L", "BumperSplice_R"): CHOICE[p] = ("+X", "front face on the bed" if "Splice" not in p else "flat")
for o in printed_parts():
    if o.Name.startswith("SeamStrap"): CHOICE[o.Name] = ("up", "flat, insert openings up")
missing = []
ONLY = globals().get("PP_ONLY")  # run in chunks within the 90 s RPC limit: PP_ONLY = ['BasePlate_FL', ...]
for o in printed_parts():
    if ONLY and o.Name not in ONLY: continue
    if o.Name not in CHOICE:
        if "PrintRotation" not in o.PropertiesList: missing.append(o.Name)
        continue
    k, why = CHOICE[o.Name]
    for p, t in (("PrintOrientation", "App::PropertyString"), ("PrintRotation", "App::PropertyRotation"), ("PrintNotes", "App::PropertyString")):
        if p not in o.PropertiesList: o.addProperty(t, p, "Print")
    s = gshape(o); s.rotate(V(0, 0, 0), R[k].Axis, math.degrees(R[k].Angle))
    a, ok, dims = fit_rotation(s, R[k])
    o.PrintRotation = App.Rotation(V(0, 0, 1), a).multiply(R[k])
    o.PrintOrientation = "%s, %s; then %d deg about Z to fit the bed (%.1f x %.1f x %.1f mm)%s" % (TXT[k], why, a, dims[0], dims[1], dims[2], "" if ok else " DOES NOT FIT")
doc.recompute()
print("missing", missing)
for o in printed_parts():
    if not ONLY or o.Name in ONLY: print("%-17s %s" % (o.Name, o.PrintOrientation))
doc.save()
