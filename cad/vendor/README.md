# Vendor CAD models

Downloaded 2026-11-30. Each file is the manufacturer's own model; check it against the datasheet before relying on it.

| File | Part | Source |
|---|---|---|
| `rplidar-c1.step` | Slamtec RPLIDAR C1 (appearance model V2, 2023-09-26) | [Slamtec support](https://www.slamtec.com/en/Support) |
| `pololu-ball-caster-3-4in-metal.step` | Pololu ball caster, 3/4″ metal ball (#955) | [pololu.com/product/955](https://www.pololu.com/product/955/resources) |
| `pololu-drv8874-carrier.step` | Pololu DRV8874 single motor driver carrier (#4035) | [pololu.com/product/4035](https://www.pololu.com/product/4035/resources) |
| `pololu-d36v50f5.step` | Pololu D36V50F5, 5 V 5.5 A regulator (#4091) | [pololu.com/product/4091](https://www.pololu.com/product/4091/resources) |
| `pololu-d36v28f5.step` | Pololu D36V28F5, 5 V 3.2 A regulator (#3782) | [pololu.com/product/3782](https://www.pololu.com/product/3782/resources) |
| `pololu-hub-6mm.step` | Pololu universal aluminum hub, 6 mm shaft (#1083) | [pololu.com/product/1083](https://www.pololu.com/product/1083/resources) |
| `raspberry-pi-4b.step` | Raspberry Pi 4 Model B, detailed (89 solids; PCB 85 × 56; board in its XZ plane, so it needs rotating) | [FreeCAD-library](https://github.com/FreeCAD/FreeCAD-library/tree/master/Computing/SingleBoardComputers/Raspberry/Raspberry%20Pi%204B) (community model, CC-BY; check against `datasheets/pi4-mech.pdf`) |
| `esp32-c6-wroom-1.step` | Espressif ESP32-C6-WROOM-1 module (the module only, not the DevKitC-1 board) | [espressif.com](https://www.espressif.com/en/module/esp32-c6-wroom-1-en) |

## Not available without an account (modeled as envelopes from datasheet dimensions)
- Jetson Nano 2 GB dev kit (P3541) (vendor model obtained 2026-12-01, see "Board envelopes" below): NVIDIA `Jetson_Nano_2GB_DevKit_P3541_3D_STEP_Model_nv.zip` from the [Jetson Download Center](https://developer.nvidia.com/embedded/downloads) (free developer login; downloaded by the owner 2026-12-01). Extracted to `jetson-nano-2gb/675_13541_batuu_dev_kit_top_ass_asm.stp` (Creo assembly, 454 solids, 44.7 MB).
- JGB37-520 motor, Wonsmart WS7040 blower, wheels, battery, IMX219 camera, CANable, breakouts: no vendor STEP found.

## Board envelopes (what the master model uses for the Pi and the Nano)
Since 2026-12-01 `cad/rice-bot.FCStd` holds **single-solid envelopes** of the Raspberry Pi 4B and the Jetson Nano 2 GB, not the detailed vendor models (FreeCAD was too slow with them: 36 700 faces). The detailed models stay here only as BREP caches, for measurements and as a visual reference:

| Board | Full model (reference) | Envelope (in the model) | Generator (headless) |
|---|---|---|---|
| Raspberry Pi 4B | `brep/raspberry-pi-4b.brep` (89 solids + 1978 face shells, 11 217 faces) | `brep/raspberry-pi-4b-envelope.brep` (1 solid, 141 faces) | `cad/scripts/pi-build/a_envelope.py` |
| Jetson Nano 2 GB (P3541) | `brep/jetson-nano-2gb.brep` + `.json` (691 solids, 25 490 faces; from `cad/scripts/nano-build/a_import_brep.py`) | `brep/jetson-nano-2gb-envelope.brep` (1 solid, 133 faces) | `cad/scripts/nano-build/b_envelope.py` |

Envelope = the vendor PCB outline with the 4 mounting holes at their measured positions, plus one box per significant feature (connectors, headers, jacks, heatsink, chips, microSD), each the bounding box of the vendor geometry of that feature. Features that go through the PCB get two boxes (above / below the PCB underside). Nothing is estimated. Both BREPs are in the vendor frame, so the object placements in the model don't change.

To regenerate (from the project root):
```
A=~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage
$A freecadcmd cad/scripts/pi-build/a_envelope.py        # Pi envelope
$A freecadcmd cad/scripts/nano-build/b_envelope.py      # Nano envelope (needs a_import_brep.py's .brep + .json)
$A freecadcmd cad/scripts/pi-build/b_coverage.py        # coverage: vendor material outside each envelope
bash cad/scripts/stage2a-build/run.sh cad/scripts/pi-build/c_swap_envelopes.py   # put them in the open model (GUI; backs up first)
```
Then save the model and re-run the checks (`cad/scripts/README.md`). Coverage on 2026-12-01: 0.000 mm³ of significant vendor material (smallest side >= 2 mm) outside either envelope; outside are only low parts: Pi 9.6 mm³ (the 0.1 mm PCB pads), Nano 175 mm³ (passives, inductors, labels, at most 1.68 mm above / 1.33 mm below the PCB).
