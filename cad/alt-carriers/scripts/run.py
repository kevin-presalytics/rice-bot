# usage: python3 tools/fc.py -c "STEP='cp_bumper'; exec(open('<this file>').read())"  (loads sl_lib and ca_lib, then runs the step in the same session)
D = "/home/kevin/projects/rice-bot.worktrees/carriers-cad/cad/alt-carriers/scripts/"
exec(open(D + "sl_lib.py").read()); exec(open(D + "ca_lib.py").read())
exec(open(D + STEP + ".py").read())
