# Headless driver for the adapted validate_parts.py (no 90 s RPC limit):
#   ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/alt-single-level/scripts/vp_headless.py
import FreeCAD as App
App.openDocument("/home/kevin/projects/rice-bot/cad/alt-single-level/rice-bot-single-level.FCStd").recompute()
SRC = open("/home/kevin/projects/rice-bot/cad/alt-single-level/scripts/validate_parts.py").read()
for i in range(200):
    exec(SRC, globals())
    if len(VP) >= len(printed_parts()):
        break
