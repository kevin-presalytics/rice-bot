# e2 part 2 (split from e2_check.py on 2026-12-01: the detailed Pi model made the single call exceed the ~90 s GUI-call limit).
# Run right after e2_check.py in the same session (uses its ENV / PRN / KO / common_vol / g).

# suspension sweep: rotate each arm + its drive unit about the pivot by the angle that moves the wheel centre +-susp_travel
import math
piv_x, piv_z, trav = g("pivot_x"), g("pivot_z"), g("susp_travel")
ang = math.degrees(math.asin(trav / math.hypot(piv_x, piv_z - g("axle_z"))))
sweep = []
for sd in ("L", "R"):
    moving = [e for e in ENV if e[3] == "drive_" + sd] + [p for p in PRN if p[0] == "SwingArm_" + sd]  # springs compress: not swept
    fixed = [x for x in ENV + PRN if x[3] != "drive_" + sd and x[0] not in ("SwingArm_" + sd, "Spring_" + sd)]
    for a in (-ang, ang):
        rot = App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), a), V(piv_x, 0, piv_z))
        for m in moving:
            ms = m[1].copy(); ms.Placement = rot.multiply(ms.Placement)
            # wheel-centre motion for the report
            for f in fixed:
                v = common_vol(ms, f[1])
                if v > 2.0 or v < 0: sweep.append((sd, round(a, 2), m[0], f[0], round(v, 1)))
print("arm sweep +-%.2f deg (wheel +-%.1f mm): overlaps > 2 mm3 (arm-to-stop contact at full travel is expected):" % (ang, trav), sweep)

# metal near the Qi coil: insert / screw / caster holes in printed-part sketches within coil radius + qi_clear
qc = V(g("qi_coil_x"), g("qi_coil_y"), 0); qr = g("qi_coil_L") / 2 + g("qi_clear")
near = []
for o in doc.Objects:
    if o.TypeId == "Sketcher::SketchObject" and any(k in o.Name for k in ("Insert", "ScrewHole", "Screw", "Caster")):
        gp = o.getGlobalPlacement()
        for geo in o.Geometry:
            if hasattr(geo, "Radius") and not hasattr(geo, "FirstParameter"):
                c = gp.multVec(geo.Center); d = math.hypot(c.x - qc.x, c.y - qc.y) - geo.Radius
                if d < qr: near.append((o.Name, round(c.x, 1), round(c.y, 1), round(d - g("qi_coil_L") / 2, 1)))
print("fasteners within qi_clear of the Qi coil:", near)

# --- stage 2c: bumper travel sweep (bumper halves + splice moved back by 0 and bumper_travel) ---
BMOV = ("Bumper_L", "Bumper_R", "BumperSplice")
moving = [p for p in PRN if p[0] in BMOV]
fixed = [x for x in ENV + PRN if x[0] not in BMOV + ("BumperSpring_L", "BumperSpring_R", "BumperSwitchLever_L", "BumperSwitchLever_R")]   # springs compress, levers deflect
fixed_ko = [k for k in KO if k[0] not in ("BumperZone",)]
btr = []
for dx in (0.0, g("bumper_travel")):
    for m in moving:
        ms = m[1].copy(); ms.translate(V(-dx, 0, 0))
        for f in fixed + fixed_ko:
            if f[0] == "SwingArmZone_L" or f[0] == "SwingArmZone_R":
                continue   # placeholder zone; the swept arms and drive units are checked as solids above
            v = common_vol(ms, f[1])
            if v > TOL or v < 0: btr.append((dx, m[0], f[0], round(v, 2)))
print("bumper travel 0 / %.0f mm: overlaps with solids and keep-outs (springs excluded):" % g("bumper_travel"), btr)
# --- stage 3: switch actuation sweep. The skin meets the lever after gap0, the switch trips bsw_pretravel later (target 1.5-4 mm),
# the skin lands on the mount's stop face at bumper_travel, and the lever must not be pushed onto the switch body before that.
BSW = {"ok": True}
for sd in ("L", "R"):
    sw = [e for e in ENV if e[0] == "BumperSwitch_" + sd][0][1]
    lev = [e for e in ENV if e[0] == "BumperSwitchLever_" + sd][0][1]
    mnt = [p for p in PRN if p[0] == "SwitchMount_" + sd][0][1]
    bm0 = [p for p in PRN if p[0] == "Bumper_" + sd][0][1]
    gap0 = bm0.distToShape(lev)[0]; stop0 = bm0.distToShape(mnt)[0]; body0 = bm0.distToShape(sw)[0]
    trip = gap0 + g("bsw_pretravel")
    rows = []
    t = 0.0
    while t <= g("bumper_travel") + 1e-9:
        bm = bm0.copy(); bm.translate(V(-t, 0, 0))
        push = max(0.0, t - gap0)
        rows.append("%.1f:%s%s" % (t, "trip" if push >= g("bsw_pretravel") - 1e-9 else ("push %.1f" % push if push > 0 else "free"),
                                   "+STOP" if abs(bm.distToShape(mnt)[0]) < 1e-6 else ""))
        t += 0.5
    lever_left = g("bsw_lever_free") - (stop0 - gap0)          # lever tip height above the body when the bumper is on the stop
    ok = 1.5 <= trip <= 4.0 and abs(stop0 - g("bumper_travel")) < 0.05 and body0 > stop0 and lever_left > 0
    BSW["ok"] &= ok
    print("bumper switch %s: lever contact at %.2f mm, TRIP at %.2f mm (target 1.5-4), hard stop at %.2f mm (body would be at %.2f), "
          "lever tip %.2f mm above the body at the stop, overtravel used %.2f mm -> %s" %
          (sd, gap0, trip, stop0, body0, lever_left, stop0 - trip, "PASS" if ok else "FAIL"))
    print("   sweep " + "  ".join(rows))
