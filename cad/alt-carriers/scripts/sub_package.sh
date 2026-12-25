#!/bin/bash
# Build the drawing package of one subsystem (or all): scripts/sub_package.sh CHS|DRV|VAC|PWR|ELE|SEN|all
# Needs: FreeCAD GUI running with the MCP RPC server and rice-bot-carriers.FCStd of THIS worktree open (tools/fc.py),
#        exports/bom.csv data (scripts/x_bom.py), subassemblies.json (scripts/sub_manifest.py), cad/out/alt-carriers/build/interfaces-geom.json (scripts/sub_geom.py).
# Steps per subsystem: 1 headless page contents (y_drawings.py, Y_SUB) + subsystem BOM csv/md; 2 GUI images (sub_shots.py, ce_explode.py);
# (SKIP_Y=1 skips step 1, SKIP_IMG=1 skips step 2)  3 GUI sheets PDF/SVG (z_pages.py, temporary document); 4 PNG of every sheet (pdftoppm); interfaces.md for all subsystems at the end.
set -e
W="$(cd "$(dirname "$0")/../../.." && pwd)"; A=$W/cad/alt-carriers; O=$W/cad/out/alt-carriers; FC="$HOME/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage"
ALL="CHS DRV VAC PWR ELE SEN"; LIST=${1:-all}; [ "$LIST" = all ] && LIST=$ALL
for S in $LIST; do
  echo "== $S"
  [ -z "$SKIP_Y" ] && Y_SUB=$S "$FC" freecadcmd $A/scripts/y_drawings.py 2>&1 | tr '\r' '\n' | grep -v "%)" | grep -E "written|pages|Error|Traceback|anchors" || true
  if [ -z "$SKIP_IMG" ]; then
    python3 $W/tools/fc.py -c "SUB='$S'" ; python3 $W/tools/fc.py $A/scripts/sub_shots.py | grep saved | tail -1
    python3 $W/tools/fc.py -c "SUB='$S'; VIEW='main'" ; python3 $W/tools/fc.py $A/scripts/ce_explode.py | grep saved | tail -1
  fi
  D=$(python3 -c "import json;print(json.load(open('$A/subassemblies.json'))['subsystems']['$S']['folder'])")
  NB=$(ls $O/packages/$D/build/bom-*.svg | wc -l)
  for P in envelope exploded $(seq -f "bom-%g" 1 $NB); do
    python3 $W/tools/fc.py -c "SUB='$S'; PAGE='$P'" > /dev/null; python3 $W/tools/fc.py $A/scripts/z_pages.py | grep exported
  done
  for f in $O/packages/$D/drawings/*.pdf; do pdftoppm -r 110 -png -singlefile "$f" "${f%.pdf}"; done
done
python3 $A/scripts/sub_interfaces.py > /dev/null
