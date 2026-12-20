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
# or move the folder back into ~/.cache/FreeCAD/v<version>/Cache/ and restart FreeCAD.
#
# The newest ~/Apps/FreeCAD_<version>*.AppImage is used; set FREECAD_APPIMAGE to pick another.
#
# Usage: tools/fc_restart.sh [file.FCStd]   (optional file is opened after start)
#        tools/fc_restart.sh --which        (print the AppImage that would run, then exit)
set -euo pipefail
APP="${FREECAD_APPIMAGE:-$(find "$HOME/Apps" -maxdepth 1 -name 'FreeCAD_[0-9]*.AppImage' 2>/dev/null | sort -V | tail -n 1)}"
HOLD="$HOME/.cache/FreeCAD/recovery-hold/$(date +%Y%m%d-%H%M%S)"
LOG="${TMPDIR:-/tmp}/freecad-restart.log"
HERE="$(cd "$(dirname "$0")" && pwd)"
# any version's AppImage, so an older one that is still running gets stopped too
RUNNING='FreeCAD_[0-9][^/ ]*\.AppImage'

[ -f "$APP" ] || { echo "no FreeCAD AppImage found (looked in ~/Apps; or set FREECAD_APPIMAGE)" >&2; exit 1; }
if [ "${1:-}" = "--which" ]; then echo "$APP"; exit 0; fi
[ -x "$APP" ] || { echo "not executable, run: chmod +x '$APP'" >&2; exit 1; }

# 1. stop FreeCAD
if pgrep -f "$RUNNING" >/dev/null; then
  pkill -f "$RUNNING" || true
  for _ in $(seq 1 20); do pgrep -f "$RUNNING" >/dev/null || break; sleep 0.5; done
  pkill -9 -f "$RUNNING" 2>/dev/null || true
  echo "stopped FreeCAD"
fi

# 2. move recovery folders aside
moved=0
for d in "$HOME"/.cache/FreeCAD/v*/Cache/FreeCAD_Doc_*; do
  [ -e "$d/fc_recovery_file.xml" ] || continue
  mkdir -p "$HOLD"
  mv "$d" "$HOLD/"
  moved=$((moved + 1))
done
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
