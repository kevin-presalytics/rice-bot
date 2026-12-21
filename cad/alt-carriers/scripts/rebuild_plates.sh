#!/usr/bin/env bash
# Re-plan and rebuild the tiled plates and straps after any layout change: planner a (FreeCAD) -> b (python) -> c (Params) -> 6 base tiles -> 6 top tiles -> straps.
set -e
cd /home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers
./scripts/bkrun.sh ca_plan_a 2>&1 | grep -i "exported\|error"
(cd scripts && python3 ca_plan_b.py | grep -v "^base \|^top ")
./scripts/bkrun.sh ca_plan_c 2>&1 | grep -i "written\|error" || true
for p in RR RC RL FR FC FL; do ./scripts/bkrun2.sh ca_base $p 2>&1 | grep -a "BasePlate\|ERROR"; done
for p in RR RC RL FR FC FL; do ./scripts/bkrun2.sh ca_top $p 2>&1 | grep -a "TopPlate\|ERROR"; done
./scripts/bkrun.sh ca_straps 2>&1 | grep -a "SeamStrap\|ERROR" | awk '{print $1, $2, $3}' | tr '\n' ';'
echo
