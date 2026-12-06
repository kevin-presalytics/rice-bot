import FreeCAD as App, Part, math
V = App.Vector
doc = App.getDocument("rice_bot")
sh = doc.Params
g = lambda a: float(sh.get(a))

def gshape(o, extra=None):
    s = o.Shape.copy()
    pl = o.getGlobalPlacement()
    if extra is not None:
        pl = extra.multiply(pl)
    s.Placement = pl
    return s

SKIP = {"WheelBlank_L", "WheelRecess_L"}
OWN = {"Encoder": "drive", "MotorCan": "drive", "Gearbox": "drive", "Shaft": "drive", "Hub": "drive", "Wheel": "drive",
       "CameraBoard": "camera", "CameraLens": "camera", "EStop_Head": "estop", "EStop_Body": "estop",
       "WS7040_Blower": "fan", "WS7040_Outlet": "fan"}
def owner(name, side=""):
    for k, v in OWN.items():
        if name.startswith(k):
            return v + side if v == "drive" else v
    return name

def collect(group, kind):
    out = []
    def walk(o, extra=None, side=""):
        if o.TypeId == "App::DocumentObjectGroup":
            for c in o.Group: walk(c, extra, side)
        elif o.TypeId == "App::Part":
            sd = "_L" if o.Name.endswith("_L") else side
            for c in o.Group: walk(c, extra, sd)
        elif o.TypeId == "App::Link":
            for c in o.LinkedObject.Group:
                if c.Name in SKIP: continue
                out.append((c.Name.replace("_L", "_R"), gshape(c, o.Placement), kind, owner(c.Name, "_R")))
        elif hasattr(o, "Shape") and o.Name not in SKIP:
            out.append((o.Name, gshape(o, extra), kind, owner(o.Name, side)))
    walk(doc.getObject(group))
    return out

ENV = collect("Envelopes", "env")
KO = collect("KeepOuts", "ko")
VAC = [k for k in KO if k[0] in ("NozzleZone", "DuctRiser", "DuctOverBattery", "FilterZone", "BinZone")]
print("envelopes", len(ENV), "keepouts", len(KO))

# --- stage 2a: printed parts (every Body / Mirroring under Printed/) ---
PRN = collect("Printed", "prn") if doc.getObject("Printed") else []
print("printed parts", len(PRN), [p[0] for p in PRN])
