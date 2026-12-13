#!/usr/bin/env bash
# Backup the carriers file, then run a build step (sl_lib + ca_lib loaded first). Usage: bkrun.sh <step name without .py>
set -e
W=/home/kevin/projects/rice-bot.worktrees/carriers-cad
mkdir -p $W/cad/backup
cp -p $W/cad/alt-carriers/rice-bot-carriers.FCStd $W/cad/backup/rice-bot-carriers-$(date +%Y%m%d-%H%M%S).FCStd
python3 $W/tools/fc.py -c "STEP='$1'; exec(open('$W/cad/alt-carriers/scripts/run.py').read())"
