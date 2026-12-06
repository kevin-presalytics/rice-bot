# Pi 4B + Jetson Nano: detailed vendor models -> single-solid envelopes (2026-12-01, owner: "single part solid model
# for the pi and the nano"; FreeCAD was too slow with 36 700 vendor faces). GUI, run with cad/scripts/stage2a-build/run.sh.
#
# The objects are NOT recreated: only their Shape is replaced, so the Name/Label, group, Params placement expressions,
# Physics / Mounting / BOM properties and the XA_* exploded-view links stay as they are. Density follows by its
# expression (<board>_m / Shape.Volume). The envelope BREPs are in the vendor frame, like the full models, so the same
# Placement applies:
#   cad/vendor/brep/raspberry-pi-4b-envelope.brep  (pi-build/a_envelope.py, headless)
#   cad/vendor/brep/jetson-nano-2gb-envelope.brep  (nano-build/b_envelope.py, headless)
# The full models stay only as vendor BREP caches (cad/vendor/brep/raspberry-pi-4b.brep, jetson-nano-2gb.brep).
import FreeCAD as App, Part
ROOT = "/home/kevin/projects/rice-bot"
doc = App.getDocument("rice_bot")
PCB = (0.10, 0.45, 0.15, 1.0)        # green
PART = (0.30, 0.30, 0.32, 1.0)       # connectors / chips, dark grey
HS = (0.78, 0.78, 0.80, 1.0)         # Nano heatsink, aluminium

SPEC = {
    "RaspberryPi4B": dict(
        brep="raspberry-pi-4b-envelope.brep",
        label2=("ENVELOPE (1 solid, 141 faces) of the vendor STEP cad/vendor/raspberry-pi-4b.step (FreeCAD-library, "
                "89 solids + 1978 face shells; BREP cache cad/vendor/brep/raspberry-pi-4b.brep): PCB outline with the 4 "
                "measured M2.5 holes + one box per feature from the vendor geometry (cad/scripts/pi-build/a_envelope.py); "
                "USB/Ethernet end faces -Y, components up. Cooler not modeled (KeepOuts PiCoolerZone)"),
        # PCB slab: native-frame Y from -1.7 (pads) to 0 (top) -> faces whose global Z span lies inside the PCB
        pcb_z=("pi_z", 1.7)),
    "JetsonNano": dict(
        brep="jetson-nano-2gb-envelope.brep",
        label2=("ENVELOPE (1 solid, 133 faces) of the NVIDIA vendor STEP cad/vendor/jetson-nano-2gb/"
                "675_13541_batuu_dev_kit_top_ass_asm.stp (P3541 dev kit v1.1, 691 solids; BREP cache "
                "cad/vendor/brep/jetson-nano-2gb.brep): carrier PCB outline with the 4 measured holes + one box per feature "
                "(cad/scripts/nano-build/b_envelope.py); turned 180 deg about Z: ports face +Y, CSI J5 on the front edge; "
                "USB 3.0 Type-A missing in the model (KeepOuts NanoUSB3_PLACEHOLDER); mass estimate"),
        pcb_z=("nano_z", 1.57)),
}
sh = doc.Params
for name, sp in SPEC.items():
    o = doc.getObject(name)
    env = Part.read(ROOT + "/cad/vendor/brep/" + sp["brep"])
    if env.ShapeType == "Compound": env = env.Solids[0]
    env.Placement = o.Placement            # keep the placement: assigning a Shape copies its placement to the object
    o.Shape = env
    o.Label2 = sp["label2"]
    vo = o.ViewObject
    # face colours: PCB slab green, the rest grey (Nano heatsink box aluminium)
    z0 = float(sh.get(sp["pcb_z"][0])); z1 = z0 + sp["pcb_z"][1]
    cols = []
    for f in o.Shape.Faces:
        b = f.BoundBox
        if b.ZMin >= z0 - 1e-3 and b.ZMax <= z1 + 1e-3: cols.append(PCB)
        elif name == "JetsonNano" and b.ZMin >= z0 + 1.57 + 10.0: cols.append(HS)   # heatsink box (base ~12 above the PCB)
        else: cols.append(PART)
    vo.Transparency = 0
    vo.DiffuseColor = cols
doc.recompute()
for name in SPEC:
    o = doc.getObject(name)
    print(name, "valid", o.isValid(), "solids", len(o.Shape.Solids), "faces", len(o.Shape.Faces),
          "vol %.0f" % o.Shape.Volume, "Mass", o.Mass, "Density %.4f" % o.Density, "Placement", o.Placement,
          "groups", [g.Name for g in o.InList])
    print("  bbox", o.Shape.BoundBox)
