# House world (work in progress)

Source: `~/projects/house/freecad_models/Claremont341_AsBuilt.FCStd` (always work on a COPY).
Units mm; X west→east (0 = front wall), Y south→north, main living floor at Z = 2705.1.

Run headless (freecadcmd crashes on PySide; use the GUI binary offscreen, scripts end with os._exit):

    cp ~/projects/house/freecad_models/Claremont341_AsBuilt.FCStd /tmp/claude-1000/house/house.FCStd
    QT_QPA_PLATFORM=offscreen ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage section.py

`house-floor-section.png` = section 50 mm above the floor (black walls, orange doors, blue fixtures).

Next: cut interior door boxes out of the walls, close the exterior doors, trim everything to
0–1.0 m above the floor, export walls/fixtures as STL, generate worlds/house.sdf.
