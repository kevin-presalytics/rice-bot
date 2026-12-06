#!/bin/bash
# Back up the saved model, then run a script in the live FreeCAD (GUI thread).
set -e
ROOT=/home/kevin/projects/rice-bot
TS=$(date +%Y%m%d-%H%M%S)
cp "$ROOT/cad/rice-bot.FCStd" "$ROOT/cad/backup/rice-bot-$TS.FCStd"
echo "backup: cad/backup/rice-bot-$TS.FCStd"
python3 "$ROOT/tools/fc.py" "$1"
