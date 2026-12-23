# Headless driver for the adapted validate_parts.py (no 90 s RPC limit):
#   ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage freecadcmd cad/alt-carriers/scripts/vp_headless.py
import FreeCAD as App
App.openDocument("/home/kevin/projects/rice-bot.worktrees/subassemblies/cad/alt-carriers/rice-bot-carriers.FCStd").recompute()
SRC = open("/home/kevin/projects/rice-bot.worktrees/subassemblies/cad/alt-carriers/scripts/validate_parts.py").read()
for i in range(200):
    exec(SRC, globals())
    if len(VP) >= len(printed_parts()):
        break
