# Step 5a: TechDraw page "Envelope_Drawing" (A3 landscape, third-angle): front (robot front, from +X), top, side (robot
# right, from -Y) and a small iso, shell on. To keep the hidden-line computation short, the views show only the parts
# that are visible from outside with the shell on (list EXTERIOR); the internal parts are hidden behind the shell anyway.
# Then run g_envelope_dims.py (after the views have finished computing).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/drawings-build/lib_d.py").read())
exec(open(os.path.join(HERE, "d_exploded_page.py")).read().split("if __name__")[0])   # make_page, COMMON
EXTERIOR = ["Shell_FrontLeft", "Shell_FrontRight", "Shell_RearLeft", "Shell_RearRight", "Bumper_L", "Bumper_R", "BumperSplice",
            "BasePlate_Left", "BasePlate_Right", "DriveUnit_L", "DriveUnit_R", "Caster", "Nozzle", "Lidar_C1", "LidarMount",
            "EStop_Head", "Camera_IMX219", "CameraBracket", "SwingArm_L", "SwingArm_R"]
pg = make_page("Envelope_Drawing", "A3_RiceBot_ThirdAngle.svg",
               dict(COMMON, title="Rice-Bot — Envelope", document_type="Envelope drawing, third-angle",
                    drawing_number="RB-DRW-002", sheet_number="1 / 1", part_material="-"))
src = [doc.getObject(n) for n in EXTERIOR]
SC = 0.4
grp = doc.getObject("EnvelopeViews")
if grp is None:
    grp = doc.addObject("TechDraw::DrawProjGroup", "EnvelopeViews")
    pg.addView(grp)
    grp.Source = src
    grp.ProjectionType = "Third angle"
    grp.ScaleType = "Custom"; grp.Scale = SC
    grp.addProjection("Front")
    a = grp.Anchor
    a.Direction = App.Vector(1, 0, 0); a.XDirection = App.Vector(0, 1, 0)
    grp.addProjection("Top"); grp.addProjection("Left")
grp.AutoDistribute = False
for v in grp.Views:
    v.HardHidden = False; v.SmoothVisible = False; v.SeamVisible = False; v.CoarseView = False   # precise; only the exterior parts, ~1-3 min per view
# page positions (mm): front view centre (305, 112); group items are placed relative to the group
grp.X, grp.Y = 305, 112
for v in grp.Views:
    t = v.Type
    if t == "Top": v.X, v.Y = 0, 112
    if t == "Left": v.X, v.Y = -170, 0
iso = doc.getObject("EnvelopeIso")
if iso is None:
    iso = doc.addObject("TechDraw::DrawViewPart", "EnvelopeIso"); pg.addView(iso)
iso.Source = src
iso.Direction = App.Vector(1, -1, 1); iso.XDirection = App.Vector(1, 1, 0)
iso.ScaleType = "Custom"; iso.Scale = 0.2
iso.HardHidden = False; iso.SmoothVisible = False; iso.CoarseView = False
iso.X, iso.Y = 75, 245
pg.Template.EditableTexts = dict(pg.Template.EditableTexts, scale="1 : %g (iso 1 : 5)" % (1 / SC))
pg.KeepUpdated = True
doc.recompute()
print("views:", [(v.Name, v.Type, tuple(v.Direction)) for v in grp.Views])
