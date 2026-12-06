# ruthex walls, second pass (insert_walls.py after a_params): bumper-guide base inserts vs the pin insert, switch-mount
# base inserts vs the block side, nozzle rear bridge bosses vs the bridge rear edge.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/ruthex-build/a_params.py").read().split("setp(\"insert_dia\"")[0])
setp("guide_scr_dy", 5.3, "Guide block base inserts: +-Y from the guide line (5 -> 5.3: ruthex M3 min wall 1.6 to the pin insert above)")
setp("swm_scr_dy", "=bump_sw_l_W / 2 - insert_dia / 2 - m3_insert_wall", "Switch mount base inserts: +-Y from the switch centre (ruthex M3 min wall to the block sides; was 6.7)")
setp("bridge_x0", "=nozzle_screw_xr - boss_dia / 2", "Bridge rear X: flush with the rear bridge bosses (ruthex M3 min wall; was -28)")
sh.recompute()
for a in ("guide_scr_dy", "guide_blk_hw", "swm_scr_dy", "bridge_x0"): print(a, sh.get(a))
