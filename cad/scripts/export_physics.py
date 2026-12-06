# Physics handoff to the simulation: cad/exports/physics/components.json and components.csv.
# Run: python3 tools/fc.py cad/scripts/export_physics.py   (rice-bot.FCStd open). Read-only on the model; regenerate after changes.
# Units: kg, m, kg m^2. Frame: ROS base_footprint (origin on the floor under the axle midpoint, +X forward, +Y left, +Z up).
# Per component: mass, CoM, inertia about its own CoM (axes parallel to base_footprint), from the modeled solids scaled to the
# stated Mass (the same method as physics_report.py). The right drive unit is an App::Link to the left one: its children are
# expanded here with the link's placement, so every solid appears once.
# Links (suggested URDF tree): base_link (= base_footprint, fixed), left/right_arm (revolute about the swing-arm pivot, Y axis),
# left/right_wheel (continuous about the axle, on the arm), caster, lidar, camera (fixed), bumper (prismatic along -X).
# Per link: mass, CoM, inertia about the link CoM (parallel-axis theorem), in base_footprint axes, plus the CoM relative to
# the joint origin (the link frame; the camera frame is also rotated by camera_tilt about Y).
import FreeCAD as App, Part, json, csv, math, os
V = App.Vector
doc = App.getDocument("rice_bot"); g = lambda a: float(doc.Params.get(a))
OUT = "/home/kevin/projects/rice-bot/cad/exports/physics"
os.makedirs(OUT, exist_ok=True)

def inertia(shape, mass_g):
    sol = shape.Solids; vt = sum(x.Volume for x in sol); rho = mass_g / vt
    com = V(0, 0, 0)
    for x in sol: com = com + x.CenterOfMass * (x.Volume / vt)
    I = [[0.0] * 3 for _ in range(3)]
    for x in sol:
        M = x.MatrixOfInertia; m = x.Volume * rho
        A = [[M.A11, M.A12, M.A13], [M.A21, M.A22, M.A23], [M.A31, M.A32, M.A33]]
        d = x.CenterOfMass - com; dv = [d.x, d.y, d.z]; d2 = d.x ** 2 + d.y ** 2 + d.z ** 2
        for i in range(3):
            for j in range(3):
                I[i][j] += A[i][j] * rho + m * ((d2 if i == j else 0.0) - dv[i] * dv[j])
    return com, I, vt

LINKS = {"left_wheel": ["Wheel_L", "Hub_L", "Shaft_L"], "right_wheel": ["Wheel_R", "Hub_R", "Shaft_R"],
         "left_arm": ["SwingArm_L", "Encoder_L", "MotorCan_L", "Gearbox_L"] + ["GearboxScrewHead%d_L" % i for i in range(1, 5)],
         "right_arm": ["SwingArm_R", "Encoder_R", "MotorCan_R", "Gearbox_R"] + ["GearboxScrewHead%d_R" % i for i in range(1, 5)],
         "caster": ["Caster"], "lidar": ["Lidar_C1"], "camera": ["CameraBoard", "CameraLens"], "bumper": ["Bumper_L", "Bumper_R", "BumperSplice"]}
LINK_OF = {n: l for l, ns in LINKS.items() for n in ns}

comps = []
def add(name, o, shape):
    m = o.Mass.getValueAs("g").Value
    com, I, vt = inertia(shape, m)
    comps.append({"name": name, "object": o.Name, "link": LINK_OF.get(name, "base_link"), "mass_kg": m / 1000.0,
                  "com_m": [com.x / 1000, com.y / 1000, com.z / 1000],
                  "inertia_kgm2": {"ixx": I[0][0] * 1e-9, "ixy": I[0][1] * 1e-9, "ixz": I[0][2] * 1e-9,
                                   "iyy": I[1][1] * 1e-9, "iyz": I[1][2] * 1e-9, "izz": I[2][2] * 1e-9},
                  "volume_cm3": vt / 1000.0, "density_g_cm3_effective": o.Density, "material": o.Material, "mass_source": o.MassSource,
                  "datasheet": o.Datasheet, "sim_collision": o.SimCollision})

link_r = doc.DriveUnit_R
for o in doc.Objects:
    if "MassSource" not in o.PropertiesList or o.Name == "DriveUnit_R": continue
    s = o.Shape.copy(); s.Placement = o.getGlobalPlacement()
    add(o.Name, o, s)
    if o.Name.endswith("_L") and o in doc.DriveUnit_L.Group:          # expand the linked right drive unit
        sr = o.Shape.copy(); sr.Placement = link_r.Placement.multiply(o.getGlobalPlacement())
        add(o.Name[:-2] + "_R", o, sr)

def combine(rows):
    mt = sum(r["mass_kg"] for r in rows)
    c = [sum(r["mass_kg"] * r["com_m"][k] for r in rows) / mt for k in range(3)]
    I = [[0.0] * 3 for _ in range(3)]
    keys = [["ixx", "ixy", "ixz"], ["ixy", "iyy", "iyz"], ["ixz", "iyz", "izz"]]
    for r in rows:
        d = [r["com_m"][k] - c[k] for k in range(3)]; d2 = sum(x * x for x in d)
        for i in range(3):
            for j in range(3):
                I[i][j] += r["inertia_kgm2"][keys[i][j]] + r["mass_kg"] * ((d2 if i == j else 0.0) - d[i] * d[j])
    return mt, c, I

mm = 1e-3
wy = g("wheel_inner_y") + g("wheel_width") / 2
pv = doc.SwingArm_L.Shape.BoundBox
arm_ang = math.degrees(math.asin(g("susp_travel") / math.hypot(g("pivot_x"), g("pivot_z") - g("axle_z"))))
JOINTS = {
    "base_link": {"type": "fixed", "parent": "base_footprint", "origin_xyz": [0, 0, 0], "origin_rpy": [0, 0, 0],
                  "note": "base_link frame = base_footprint here; move it up if the URDF wants base_link at the axle"},
    "left_arm": {"type": "revolute", "parent": "base_link", "origin_xyz": [g("pivot_x") * mm, (pv.YMin + pv.YMax) / 2 * mm, g("pivot_z") * mm],
                 "origin_rpy": [0, 0, 0], "axis": [0, 1, 0], "limit_rad": [-math.radians(arm_ang), math.radians(arm_ang)],
                 "note": "swing-arm pivot (shoulder bolt); +-susp_travel at the wheel; spring between arm and bracket (Spring_L, in base_link)"},
    "right_arm": {"type": "revolute", "parent": "base_link", "origin_xyz": [g("pivot_x") * mm, -(pv.YMin + pv.YMax) / 2 * mm, g("pivot_z") * mm],
                  "origin_rpy": [0, 0, 0], "axis": [0, 1, 0], "limit_rad": [-math.radians(arm_ang), math.radians(arm_ang)], "note": "mirror of left_arm"},
    "left_wheel": {"type": "continuous", "parent": "left_arm", "origin_xyz": [0, wy * mm, g("axle_z") * mm], "origin_rpy": [0, 0, 0], "axis": [0, 1, 0],
                   "note": "wheel axle; origin given in base_footprint at the arm's neutral position (subtract the left_arm origin for the URDF joint)"},
    "right_wheel": {"type": "continuous", "parent": "right_arm", "origin_xyz": [0, -wy * mm, g("axle_z") * mm], "origin_rpy": [0, 0, 0], "axis": [0, 1, 0],
                    "note": "as left_wheel"},
    "caster": {"type": "fixed", "parent": "base_link", "origin_xyz": [g("caster_x") * mm, 0, (doc.Caster.Shape.BoundBox.ZMin + 0) * mm], "origin_rpy": [0, 0, 0],
               "note": "ball caster; model the ball as a frictionless sphere contact (collision sphere at the ball centre)"},
    "lidar": {"type": "fixed", "parent": "base_link", "origin_xyz": [g("lidar_x") * mm, 0, g("lidar_scan_z") * mm], "origin_rpy": [0, 0, 0],
              "note": "laser frame on the scan plane (lidar_scan_z approx, verify); 0 deg faces +X"},
    "camera": {"type": "fixed", "parent": "base_link", "origin_xyz": [g("cam_x") * mm, g("cam_y") * mm, g("cam_z") * mm],
               "origin_rpy": [0, math.radians(g("camera_tilt")), 0], "note": "camera board centre, pitched down by camera_tilt (ROS body frame, X along the optical axis)"},
    "bumper": {"type": "prismatic", "parent": "base_link", "origin_xyz": [0, 0, 0], "origin_rpy": [0, 0, 0], "axis": [-1, 0, 0],
               "limit_m": [0, g("bumper_travel") * mm], "trip_m": g("bsw_trip") * mm,
               "note": "bumper slide (2 guide pins); return springs BumperSpring_L/R; the switches trip at trip_m, hard stop at the upper limit"},
}
links = {}
for ln in ["base_link"] + list(LINKS):
    rows = [c for c in comps if c["link"] == ln]
    mt, c, I = combine(rows)
    o = JOINTS[ln]["origin_xyz"]
    rel = [c[k] - o[k] for k in range(3)]
    if ln == "camera":
        a = -JOINTS[ln]["origin_rpy"][1]   # into the pitched frame
        rel = [rel[0] * math.cos(a) - rel[2] * math.sin(a), rel[1], rel[0] * math.sin(a) + rel[2] * math.cos(a)]
    links[ln] = {"mass_kg": mt, "com_m": c, "com_in_link_frame_m": rel,
                 "inertia_about_com_kgm2": {"ixx": I[0][0], "ixy": I[0][1], "ixz": I[0][2], "iyy": I[1][1], "iyz": I[1][2], "izz": I[2][2]},
                 "inertia_axes": "base_footprint axes" + (" (rotate into the camera frame for the URDF)" if ln == "camera" else ""),
                 "components": [r["name"] for r in rows], "joint": JOINTS[ln]}
mt, c, I = combine(comps)
data = {"frame": "base_footprint (ROS): origin on the floor under the axle midpoint, +X forward, +Y left, +Z up",
        "units": {"mass": "kg", "length": "m", "inertia": "kg m^2"},
        "source": "cad/rice-bot.FCStd, Physics property groups; generated by cad/scripts/export_physics.py",
        "method": "solids scaled to the stated Mass (uniform effective density); inertia about each CoM, axes parallel to base_footprint",
        "total": {"mass_kg": mt, "com_m": c, "inertia_about_com_kgm2": {"ixx": I[0][0], "iyy": I[1][1], "izz": I[2][2], "ixy": I[0][1], "ixz": I[0][2], "iyz": I[1][2]},
                  "wheel_share": 1 - c[0] / (g("caster_x") * mm)},
        "links": links, "components": comps}
with open(OUT + "/components.json", "w") as f: json.dump(data, f, indent=1)
with open(OUT + "/components.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name", "link", "mass_kg", "com_x_m", "com_y_m", "com_z_m", "ixx", "ixy", "ixz", "iyy", "iyz", "izz", "material", "mass_source", "datasheet", "sim_collision"])
    for r in comps:
        i = r["inertia_kgm2"]
        w.writerow([r["name"], r["link"], "%.5f" % r["mass_kg"]] + ["%.5f" % x for x in r["com_m"]] +
                   ["%.4e" % i[k] for k in ("ixx", "ixy", "ixz", "iyy", "iyz", "izz")] + [r["material"], r["mass_source"], r["datasheet"], r["sim_collision"]])
    w.writerow([])
    w.writerow(["LINK", "", "mass_kg", "com_x_m", "com_y_m", "com_z_m", "ixx", "ixy", "ixz", "iyy", "iyz", "izz", "joint", "parent", "axis", ""])
    for ln, L in links.items():
        i = L["inertia_about_com_kgm2"]; j = L["joint"]
        w.writerow([ln, "", "%.5f" % L["mass_kg"]] + ["%.5f" % x for x in L["com_m"]] + ["%.4e" % i[k] for k in ("ixx", "ixy", "ixz", "iyy", "iyz", "izz")] +
                   [j["type"], j["parent"], " ".join(str(a) for a in j.get("axis", [])), ""])
print("%d components, total %.3f kg, CoM (%.4f, %.4f, %.4f) m, wheel share %.1f %%" % (len(comps), mt, c[0], c[1], c[2], 100 * data["total"]["wheel_share"]))
for ln, L in links.items():
    print("  %-11s %.4f kg  CoM (%.4f, %.4f, %.4f)  %d parts" % (ln, L["mass_kg"], L["com_m"][0], L["com_m"][1], L["com_m"][2], len(L["components"])))
