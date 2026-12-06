# Headless driver for the adapted insert_walls.py:
#   ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/alt-single-level/scripts/iw_headless.py
import FreeCAD as App
App.openDocument("/home/kevin/projects/rice-bot/cad/alt-single-level/rice-bot-single-level.FCStd").recompute()
SRC = open("/home/kevin/projects/rice-bot/cad/alt-single-level/scripts/insert_walls.py").read()
IW_RESET = True
for i in range(100):
    exec(SRC, globals()); IW_RESET = False
    if len(_IW["done"]) >= len(PRINTED): break
