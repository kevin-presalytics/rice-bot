#!/usr/bin/env bash
# Backup, then run a step with a PIECE variable: bkrun2.sh <step> <PIECE>
set -e
W=/home/kevin/projects/rice-bot.worktrees/carriers-cad
cp -p $W/cad/alt-carriers/rice-bot-carriers.FCStd $W/cad/backup/rice-bot-carriers-$(date +%Y%m%d-%H%M%S).FCStd
python3 $W/tools/fc.py -c "STEP='$1'; PIECE='$2'; exec(open('$W/cad/alt-carriers/scripts/run.py').read())"
