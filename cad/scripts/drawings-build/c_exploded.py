# Step 4a: persistent exploded arrangement: top-level group "Exploded_Assembly" of App::Links, one per visible component,
# offset per subsystem by Params (explode_*). Each link copies its target's placement by expression and adds the offset,
# so it follows the model. Hidden in 3D by default (the drawing page uses it).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
import json
sh = doc.Params
PAR = [("explode_shell_dz", 290, "shell covers (and the e-stop in their panel) raised"),
       ("explode_upper_dz", 150, "upper deck, lidar, camera and everything standing on the deck raised"),
       ("explode_mid_dz", 70, "vacuum path, power shelf, battery and the other lower-level parts raised"),
       ("explode_drive_dy", 80, "drive units, swing arms, arm springs and wheel-drop switches pulled outward along +-Y"),
       ("explode_bumper_dx", 80, "bumper halves, splice and return springs pulled forward along +X")]
r0 = 552
for i, (a, v, note) in enumerate(PAR):
    r = r0 + i
    sh.set("A%d" % r, a); sh.set("B%d" % r, str(v)); sh.set("C%d" % r, "mm")
    sh.set("D%d" % r, "Exploded_Assembly (drawing only): " + note)
    sh.setAlias("B%d" % r, a)
sh.recompute()
base = json.load(open(os.path.join(ROOT, "cad/macros/ricebot_views.json")))["baseline"]
SHELL = {"EStop_Head", "EStop_Body"}
BUMPER = {"Bumper_L", "Bumper_R", "BumperSplice", "BumperSpring_L", "BumperSpring_R"}
DRIVE = {"DriveUnit_L": 1, "SwingArm_L": 1, "Spring_L": 1, "WheelDropSwitch_L": 1,
         "DriveUnit_R": -1, "SwingArm_R": -1, "Spring_R": -1, "WheelDropSwitch_R": -1}
BASE = {"BasePlate_Left", "BasePlate_Right", "ArmBracket_L", "ArmBracket_R", "ToFMount_L", "ToFMount_R", "ToF_Cliff_L", "ToF_Cliff_R",
        "SwitchMount_L", "SwitchMount_R", "BumperSwitch_L", "BumperSwitch_R", "BumperSwitchLever_L", "BumperSwitchLever_R",
        "BumperGuide_L", "BumperGuide_R", "Caster"}
UPPER = {"UpperDeck_Left", "UpperDeck_Right", "LidarMount", "CameraBracket", "Camera_IMX219", "Lidar_C1"}
DECK_Z = 65.0   # envelopes whose bottom is at or above the deck belong to the upper level
def group_of(o, shellgrp):
    n = o.Name
    if shellgrp or n in SHELL: return ("Shell", "0", "0", "Params.explode_shell_dz")
    if n in BUMPER: return ("Bumper", "Params.explode_bumper_dx", "0", "0")
    if n in DRIVE: return ("Drive", "0", ("Params.explode_drive_dy" if DRIVE[n] > 0 else "-Params.explode_drive_dy"), "0")
    if n in BASE: return ("Base", "0", "0", "0")
    zmin = (Part.getShape(o) if o.TypeId == "App::Link" else o.Shape).BoundBox.ZMin if n not in UPPER else 99
    if n in UPPER or zmin >= DECK_Z - 0.5: return ("Upper", "0", "0", "Params.explode_upper_dz")
    return ("Middle", "0", "0", "Params.explode_mid_dz")
import Part
items = []
def walk(g, shellgrp=False):
    for c in g.Group:
        if c.TypeId == "App::DocumentObjectGroup":
            walk(c, shellgrp or c.Label == "Shell")
        elif not base.get(c.Name, False):
            continue
        elif c.TypeId in ("App::Part", "App::Link") or (hasattr(c, "Shape") and c.Shape.Solids):
            items.append((c, group_of(c, shellgrp)))
walk(doc.Printed); walk(doc.Envelopes)
old = doc.getObjectsByLabel("Exploded_Assembly")
assert not old, "Exploded_Assembly exists already: delete it first"
top = doc.addObject("App::DocumentObjectGroup", "Exploded_Assembly")
top.Label = "Exploded_Assembly"
subs = {}
for k in ("Shell", "Upper", "Middle", "Base", "Drive", "Bumper"):
    s = doc.addObject("App::DocumentObjectGroup", "XA_" + k); s.Label = "XA_" + k; top.addObject(s); subs[k] = s
for o, (k, dx, dy, dz) in items:
    tgt = o.LinkedObject if o.TypeId == "App::Link" else o
    lk = doc.addObject("App::Link", "XA_" + o.Name)
    lk.Label = "XA_" + o.Label
    lk.LinkedObject = tgt
    lk.LinkTransform = False
    lk.setExpression(".Placement.Rotation", "%s.Placement.Rotation" % o.Name)
    for ax, d in (("x", dx), ("y", dy), ("z", dz)):
        lk.setExpression(".Placement.Base." + ax, "%s.Placement.Base.%s + (%s) * 1 mm" % (o.Name, ax, d))   # Params values are plain numbers
    lk.Label2 = "Exploded copy of %s (%s level)" % (o.Name, k)
    subs[k].addObject(lk)
doc.recompute()
for o in [top] + list(subs.values()) + [l for s in subs.values() for l in s.Group]:
    o.ViewObject.Visibility = False
print({k: len(s.Group) for k, s in subs.items()}, "links", sum(len(s.Group) for s in subs.values()))
print("invalid:", [o.Name for o in doc.Objects if not o.isValid()])
