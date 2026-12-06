# Jetson Nano vendor model, step g: Mounting properties (GUI, run with stage2a-build/run.sh).
import FreeCAD as App
doc = App.getDocument("rice_bot"); o = doc.JetsonNano
en = o.getEnumerationsOfProperty("MountStatus")
if "verified-from-vendor-model" not in en:
    cur = o.MountStatus; o.MountStatus = en + ["verified-from-vendor-model"]; o.MountStatus = cur
o.MountStatus = "verified-from-vendor-model"
o.MountType = "standoffs"
o.HolePattern = ("4 x Ø2.75 (M2.5) on 86 x 58, measured on the NVIDIA P3541 STEP: 4 from the CSI (front) edge, 10 from the rear "
                 "edge, 17 from the port (+Y) edge, 4 from the -Y edge; Ø6.8 x 4 printed posts on UpperDeck_Left with M2.5 ruthex "
                 "inserts (NanoStandoffs / NanoStandoffInserts); spot-check with calipers")
o.SpecSource = ("NVIDIA Jetson Nano 2GB Developer Kit 3D STEP model (Jetson Download Center, "
                "Jetson_Nano_2GB_DevKit_P3541_3D_STEP_Model_nv.zip): cad/vendor/jetson-nano-2gb/675_13541_batuu_dev_kit_top_ass_asm.stp")
doc.recompute(); doc.save()
print(o.MountStatus, "|", o.HolePattern)
