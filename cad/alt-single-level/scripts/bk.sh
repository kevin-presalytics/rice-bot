#!/usr/bin/env bash
# Backup the single-level file before a scripting operation, then run the script in FreeCAD.
# Usage: bk.sh <script.py>
set -e
F=/home/kevin/projects/rice-bot/cad/alt-single-level/rice-bot-single-level.FCStd
cp -p "$F" /home/kevin/projects/rice-bot/cad/backup/rice-bot-single-level-$(date +%Y%m%d-%H%M%S).FCStd
python3 /home/kevin/projects/rice-bot/tools/fc.py "$1"
