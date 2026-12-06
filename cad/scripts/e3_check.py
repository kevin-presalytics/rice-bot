KO_ALLOW["BumperZone"] = set()
R = g("turn_radius"); M = g("outline_margin"); FO = g("front_offset")
prism = doc.D_Prism.Shape
inner = Part.Face(Part.Wire(doc.D_Outline.Shape.Edges)).extrude(V(0, 0, g("lidar_top_z")))
inner.scale(1.0)  # placeholder
# margin prism: arc radius R - M, same front face
a = math.acos(FO / (R - M))
arc = Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), R - M), a, 2 * math.pi - a).toShape()
yc = math.sqrt((R - M) ** 2 - FO ** 2)
line = Part.LineSegment(V(FO, -yc, 0), V(FO, yc, 0)).toShape()
mprism = Part.Face(Part.Wire([arc, line])).extrude(V(0, 0, g("lidar_top_z")))
out = []; marg = []; front = []; scan = []; tall = []
fz = doc.FrontZone_Limit.Shape
items = ENV + VAC + PRN
maxz = g("max_part_z")
for n, s, k, o in items:
    v = s.cut(prism).Volume
    if v > TOL: out.append((n, round(v, 1)))
    vm = s.cut(mprism).Volume
    if vm > TOL: marg.append((n, round(vm, 1)))
    vf = common_vol(s, fz)
    if vf > TOL: front.append((n, round(vf, 1)))
    if n != "Lidar_C1" and s.BoundBox.ZMax > maxz + 1e-6: tall.append((n, round(s.BoundBox.ZMax, 1)))
print("OUTSIDE D outline:", out)
print("inside outline but within outline_margin (%.0f mm) of the arc:" % M, marg)
print("FRONT ZONE violations:", front)
print("Above max_part_z %.1f:" % maxz, tall)
# camera cone vs everything non-camera already in KO hits; bumper limit at the front face
cone = [k for k in KO if k[0] == "CameraCone"][0][1]
sl = cone.common(Part.makeBox(0.2, 10, 400, V(FO - 0.1, -5, -200)))
print("camera cone lowest Z at the front face (Y=0): %.1f  (bumper_notch_z %.1f, bumper_top %.1f)" % (sl.BoundBox.ZMin, g("bumper_notch_z"), g("bumper_top")))
sl2 = cone.common(Part.makeBox(0.2, 400, 400, V(FO - 0.1, -200, -200)))
print("camera cone section at front face: y[%.1f,%.1f] z[%.1f,%.1f]" % (sl2.BoundBox.YMin, sl2.BoundBox.YMax, sl2.BoundBox.ZMin, sl2.BoundBox.ZMax))
# camera ground footprint: where the cone's lower/upper rays meet the floor
tilt = g("camera_tilt"); vf2 = g("cam_vfov") / 2
for nm, ang in [("near", tilt + vf2), ("center", tilt), ("far", tilt - vf2)]:
    d = g("cam_z") / math.tan(math.radians(ang)) if ang > 0 else float("inf")
    print("camera %s ray hits floor at X = %.0f mm (%.0f mm ahead of the front face)" % (nm, g("cam_x") + d, g("cam_x") + d - FO))
# e-stop
eh = doc.EStop_Head.Shape.BoundBox
print("e-stop head top %.1f, scan plane %.1f, gap %.1f; head X range [%.1f,%.1f] vs front zone X > %.1f" %
      (eh.ZMax, g("lidar_scan_z"), g("lidar_scan_z") - eh.ZMax, eh.XMin, eh.XMax, g("front_zone_x")))
# nozzle gap: robot is level if the caster ball bottom and the wheel bottoms are at Z=0
wb = [e[1].BoundBox.ZMin for e in ENV if e[0].startswith("Wheel_")]
print("wheel bottoms", wb, "caster bottom", round(doc.Caster.Shape.BoundBox.ZMin, 3), "nozzle lip Z =", g("nozzle_gap"))

# stage 2b: nozzle lip and throat from the modeled Nozzle
if doc.getObject("Nozzle"):
    import Part as _P
    nz = doc.Nozzle.Shape
    zt = g("nozzle_throat_z")
    holes = [_P.Face(w).Area for w in nz.slice(V(0, 0, 1), zt + 0.05)]
    print("Nozzle lip (lowest point) Z = %.2f (nozzle_gap %.1f); throat area at Z %.1f = %.0f mm2 (nozzle_width x nozzle_slot = %.0f)" %
          (nz.BoundBox.ZMin, g("nozzle_gap"), zt, min(holes), g("nozzle_width") * g("nozzle_slot")))

# --- stage 2c: camera tilt, visible floor range (vertical FOV cam_vfov about the optical axis), cone vs bumper and shell ---
lens = [e for e in ENV if e[0] == "CameraLens"][0][1].BoundBox
oc = V(g("cam_x") + (g("cam_board_t") / 2 + g("cam_lens_len")) * math.cos(math.radians(tilt)), 0,
       g("cam_z") - (g("cam_board_t") / 2 + g("cam_lens_len")) * math.sin(math.radians(tilt)))
lo, hi = tilt + vf2, tilt - vf2
near = oc.x + oc.z / math.tan(math.radians(lo)) - FO
far = (oc.x + oc.z / math.tan(math.radians(hi)) - FO) if hi > 0 else float("inf")
print("camera_tilt %.1f deg, vfov %.0f: rays %.1f deg (lower edge) to %.1f deg (upper edge) below horizontal; floor visible from %.0f mm ahead of the front face to %s" %
      (tilt, g("cam_vfov"), lo, hi, near, "the horizon" if far == float("inf") else "%.0f mm" % far))
for d in (200, 600):
    a = math.degrees(math.atan2(oc.z, d + FO - oc.x))
    print("  floor %d mm ahead: ray %.1f deg below horizontal = %.1f deg from the optical axis (half vfov %.1f)" % (d, a, a - tilt, vf2))
cone_hits = []
for p in PRN:
    for dx in (0.0, g("bumper_travel")):
        if dx and not p[0].startswith("Bumper"): continue
        ps = p[1].copy(); ps.translate(V(-dx, 0, 0))
        v = common_vol(cone, ps)
        if v > TOL: cone_hits.append((p[0], dx, round(v, 2)))
print("camera cone vs printed parts (bumper also at full travel):", cone_hits)
for n in ("Bumper_L", "Shell_FrontLeft"):
    print("  clearance cone - %s: %.2f mm" % (n, cone.distToShape([p for p in PRN if p[0] == n][0][1])[0]))
