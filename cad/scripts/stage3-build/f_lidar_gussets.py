# Stage 3 A5: lidar mount leg gussets. lidar_stiffness.py gave 0.30 mm at the lidar centre (2 g), mostly from torsion of the thin
# foot arms (7.7 x 4) between the web and the legs. Each gusset fills the space under the arm from the deck boss to the foot,
# outboard of the duct slot (|Y| >= lidar_gusset_y0), so the arm + leg become one 7 x 10 block. The leg screws pass through.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
b = doc.LidarMount
for o in [o for o in b.Group if o.Label.startswith("LegGusset") or o.Label.startswith("GussetScrew")]:
    b.removeObject(o); doc.removeObject(o.Name)
pB = datum_by_prefix(b, "LegBottom")
s = relabel(sketch(b, "LegGussetSketch", pB), "LegGussetSketch")
rect_r(s, "lidar_leg_x - lidar_leg_dia / 2", "lidar_leg_x + lidar_leg_dia / 2", "lidar_gusset_y0", "lidar_leg_y + lidar_leg_dia / 2")
rect_r(s, "lidar_leg_x - lidar_leg_dia / 2", "lidar_leg_x + lidar_leg_dia / 2", "-(lidar_leg_y + lidar_leg_dia / 2)", "-lidar_gusset_y0")
relabel(pad(b, "LegGussets", s, E("lidar_foot_z0 - upper_deck_top - deck_boss_h")), "LegGussets")
s = relabel(sketch(b, "GussetScrewHoleSketch", pB), "GussetScrewHoleSketch")
circles(s, [("lidar_leg_x", "lidar_leg_y"), ("lidar_leg_x", "-lidar_leg_y")], "m3_clear")
relabel(pocket(b, "GussetScrewHoles", s, through=True, symmetric=True), "GussetScrewHoles")
doc.recompute()
print(fix_check(b))
doc.save()
