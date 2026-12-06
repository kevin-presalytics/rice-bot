"""Coverage of the board envelopes vs the full vendor models. HEADLESS (~1-2 min):

  ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/scripts/pi-build/b_coverage.py

For every member of the full model (solid or loose face shell), in the vendor frame (same frame as the envelope):
  - solids: volume of member.cut(envelope) (what sticks out of the envelope);
  - shells (no volume): max distance of their vertices / face sample points outside the envelope.
Members are split into "significant" (SMALLEST bbox side >= 2 mm: connectors, headers, heatsink, jacks) and "small"
(anything thinner than 2 mm in some direction: passives, chips, pads, silk, single pins). The PCB solid is included.
Also prints how far the uncovered material reaches above the PCB top / below the PCB underside (board normal).
"""
import FreeCAD as App, Part
ROOT = "/home/kevin/projects/rice-bot/cad/vendor/brep/"
# (full, envelope, board-normal axis in the vendor frame, PCB underside / top along it)
for full_f, env_f, ax, pcb_lo, pcb_hi in (("raspberry-pi-4b.brep", "raspberry-pi-4b-envelope.brep", 1, -1.6, 0.0),
                                          ("jetson-nano-2gb.brep", "jetson-nano-2gb-envelope.brep", 2, 0.0, 1.57)):
    full = Part.read(ROOT + full_f); env = Part.read(ROOT + env_f)
    if env.ShapeType != "Solid": env = env.Solids[0]
    eb = env.BoundBox
    kids = full.childShapes()
    tot = {"sig": 0.0, "small": 0.0}; worst = []; shell_out = []; nshell = 0; reach = [0.0, 0.0]
    for i, c in enumerate(kids):
        b = c.BoundBox
        sig = min(b.XLength, b.YLength, b.ZLength) >= 2.0
        if c.ShapeType == "Solid":
            out = c.cut(env).Volume if c.Volume > 1e-9 else 0.0
            tot["sig" if sig else "small"] += out
            if out > 1e-3:
                r = c.cut(env).BoundBox
                lo, hi = (r.YMin, r.YMax) if ax == 1 else (r.ZMin, r.ZMax)
                reach[0] = max(reach[0], hi - pcb_hi); reach[1] = max(reach[1], pcb_lo - lo)
            if out > 1e-3: worst.append((round(out, 4), i, sig, [round(v, 2) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)]))
        else:
            nshell += 1
            pts = [v.Point for v in c.Vertexes]
            for f in c.Faces:
                u0, u1, v0, v1 = f.ParameterRange
                pts.append(f.valueAt((u0 + u1) / 2, (v0 + v1) / 2))
            d = max(env.distToShape(Part.Vertex(p))[0] if not env.isInside(p, 1e-4, True) else 0.0 for p in pts) if pts else 0
            if d > 1e-3: shell_out.append((round(d, 3), i, sig))
    worst.sort(reverse=True)
    print("=== %s vs %s: %d members (%d shells); envelope faces %d, volume %.0f" % (full_f, env_f, len(kids), nshell, len(env.Faces), env.Volume))
    print("full solids volume %.0f mm3; outside the envelope: significant (>= 2 mm) %.3f mm3, small %.3f mm3" % (
        sum(s.Volume for s in full.Solids), tot["sig"], tot["small"]))
    print("uncovered material reaches %.2f mm above the PCB top and %.2f mm below the PCB underside" % tuple(reach))
    print("solids partly outside: %d; worst (mm3, idx, significant, bbox):" % len(worst), worst[:8])
    print("shells with points outside (max dist mm, idx, sig):", sorted(shell_out, reverse=True)[:12], "count", len(shell_out))
