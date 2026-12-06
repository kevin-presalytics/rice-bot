# Run inside FreeCAD (python3 tools/fc.py cad/macros/make_views_json.py) with rice_bot open.
# Captures the current (curated) visibility as the baseline and writes the built-in views.
# User-saved views already in the JSON are kept.
import json
import os

import FreeCAD as App

doc = App.getDocument("rice_bot")
path = os.path.join(os.path.dirname(doc.FileName), "macros", "ricebot_views.json")
old = {}
if os.path.exists(path):
    old = json.load(open(path))
baseline = {}
for o in doc.Objects:
    if o.Name.startswith("_Exploded") or o.Name.startswith("XL_"):
        continue
    vo = getattr(o, "ViewObject", None)
    if vo is not None:
        baseline[o.Name] = bool(vo.Visibility)
# construction helpers (e.g. mirror sources) are never shown
for g in doc.getObjectsByLabel("Construction"):
    for c in g.Group:
        baseline[c.Name] = False

# Robot frame: +X forward, +Y left. FreeCAD "Front" looks along +Y, so it shows the
# robot's RIGHT side; FreeCAD "Right" looks along -X, so it shows the robot's FRONT.
INNER = ["Shell"]
views = [
    {"name": "Default", "orient": "isometric", "note": "Saved visibility, isometric"},
    {"name": "Iso", "orient": "isometric"},
    {"name": "Iso - shell hidden", "orient": "isometric", "hide_groups": INNER},
    {"name": "Top", "orient": "top"},
    {"name": "Top - shell hidden", "orient": "top", "hide_groups": INNER},
    {"name": "Bottom", "orient": "bottom"},
    {"name": "Robot front (FreeCAD Right)", "orient": "right"},
    {"name": "Robot right side (FreeCAD Front)", "orient": "front"},
    {"name": "Robot right side - shell hidden", "orient": "front", "hide_groups": INNER},
    {"name": "Section Y=0 - air path", "orient": "front", "hide_groups": INNER,
     "section": {"axis": "y", "offset": 0.0},
     "note": "Clipping plane on the centreline; use Reset to remove"},
    {"name": "Exploded", "orient": "isometric", "explode": True,
     "note": "Temporary links; don't save while exploded. Reset removes them."},
    {"name": "Printed parts only", "orient": "isometric", "hide_groups": ["Envelopes"]},
    {"name": "Bought parts only", "orient": "isometric", "hide_groups": ["Printed"]},
    {"name": "Chassis + drive", "orient": "isometric",
     "hide_groups": ["Shell", "Upper", "Compute", "CAN_Nodes", "Vacuum", "Vacuum001", "Sensors"]},
    {"name": "Vacuum path", "orient": "isometric",
     "hide_groups": ["Shell", "Upper", "Compute", "CAN_Nodes", "Sensors", "Power"]},
    {"name": "Upper deck + electronics", "orient": "top", "hide_groups": ["Shell"]},
    {"name": "Keep-out volumes", "orient": "isometric", "hide_groups": ["Shell"],
     "show_groups": ["KeepOuts"]},
    {"name": "Outline + turning circle (top)", "orient": "top", "show_groups": ["Reference"]},
]
user = [v for v in old.get("views", []) if v.get("user")]
json.dump({"baseline": baseline, "views": views + user}, open(path, "w"), indent=1)
print("wrote", path, len(views), "built-in +", len(user), "user views;", len(baseline), "objects in baseline")
