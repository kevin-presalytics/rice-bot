#!/usr/bin/env bash
# Backup the carriers file before a scripting operation, then run the script in FreeCAD.
# Usage: bk.sh <script.py>
set -e
W=/home/kevin/projects/rice-bot.worktrees/carriers-cad
F=$W/cad/alt-carriers/rice-bot-carriers.FCStd
mkdir -p $W/cad/backup
cp -p "$F" $W/cad/backup/rice-bot-carriers-$(date +%Y%m%d-%H%M%S).FCStd
python3 $W/tools/fc.py "$1"
