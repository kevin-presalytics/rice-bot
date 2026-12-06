#!/usr/bin/env bash
# Restart FreeCAD headlessly-safe for remote work: no "Document Recovery" dialog.
#
# After a crash FreeCAD shows a modal Document Recovery dialog on the next start,
# which blocks every MCP / tools/fc.py call until someone clicks it. This script:
#   1. stops any running FreeCAD AppImage (including one stuck on that dialog),
#   2. MOVES (never deletes) every crash-recovery folder out of FreeCAD's cache into
#      ~/.cache/FreeCAD/recovery-hold/<timestamp>/ so the dialog doesn't appear,
#   3. relaunches FreeCAD and waits for the MCP RPC server (port 9875).
# To recover a held document later: open <held folder>/fc_recovery_file.fcstd in FreeCAD,
# or move the folder back into ~/.cache/FreeCAD/v1-1/Cache/ and restart FreeCAD.
#
# Usage: tools/fc_restart.sh [file.FCStd]   (optional file is opened after start)
set -euo pipefail
APP="$HOME/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage"
CACHE="$HOME/.cache/FreeCAD/v1-1/Cache"
HOLD="$HOME/.cache/FreeCAD/recovery-hold/$(date +%Y%m%d-%H%M%S)"
LOG="${TMPDIR:-/tmp}/freecad-restart.log"
HERE="$(cd "$(dirname "$0")" && pwd)"

# 1. stop FreeCAD
if pgrep -f "FreeCAD_1.1.3-Linux" >/dev/null; then
  pkill -f "FreeCAD_1.1.3-Linux" || true
  for _ in $(seq 1 20); do pgrep -f "FreeCAD_1.1.3-Linux" >/dev/null || break; sleep 0.5; done
  pkill -9 -f "FreeCAD_1.1.3-Linux" 2>/dev/null || true
  echo "stopped FreeCAD"
fi

# 2. move recovery folders aside
moved=0
if [ -d "$CACHE" ]; then
  for d in "$CACHE"/FreeCAD_Doc_*; do
    [ -e "$d/fc_recovery_file.xml" ] || continue
    mkdir -p "$HOLD"
    mv "$d" "$HOLD/"
    moved=$((moved + 1))
  done
fi
[ "$moved" -gt 0 ] && echo "moved $moved recovery folder(s) to $HOLD"

# 3. relaunch and wait for RPC
nohup "$APP" >"$LOG" 2>&1 &
for _ in $(seq 1 60); do
  ss -ltn | grep -q ':9875 ' && break
  sleep 1
done
python3 "$HERE/fc.py" --ping
if [ $# -ge 1 ]; then
  python3 "$HERE/fc.py" -c "import FreeCAD as App; App.openDocument('$(realpath "$1")'); print('opened', App.ActiveDocument.Name)"
fi
