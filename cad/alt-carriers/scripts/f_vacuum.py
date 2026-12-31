# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Single-level alt, step f: vacuum path bodies. Run sl_lib.py first (same session), then this with bk.sh.
# Convention (as the master): base-mounted parts carry M3 ruthex inserts in lugs from below; screws come up through
# the base plate (m3_clear holes). Every sketch is fully constrained and driven by Params.
refresh_aliases()
G = "Printed_Vacuum"
LUG = "boss_dia"; LUG_H = "insert_len + insert_floor"

def lugs(b, name, pts):
    """M3 insert lugs standing on the base plate at pts (expression pairs), insert pocket from below."""
    feat_pad(b, name, "plate_top_z", LUG_H, circles_at(pts, LUG))
    feat_pocket(b, name + "Inserts", "plate_top_z", "insert_len", circles_at(pts, "insert_dia"), reversed=True)

# ---------------- NozzleDuct: nozzle + the low duct under the lidar cup
b = new_body("NozzleDuct", G, "Nozzle (60 x 5 slot, lip at nozzle_gap) + low duct under the lidar cup (the narrowed section)")
feat_pad(b, "NozzleBody", "nozzle_gap", "duct_a_top - nozzle_gap",
         rects(("nozzle_x - 12", "nozzle_x + 10.4", "-(nozzle_width / 2 + wall)", "nozzle_width / 2 + wall")))
feat_pad(b, "DuctA", "plate_top_z", "duct_a_top - plate_top_z",
         rects(("duct_a_x0", "nozzle_x - 12", "-duct_width / 2", "duct_width / 2")))
feat_pocket(b, "NozzleChamber", "duct_a_top - wall", "duct_a_top - 2 * wall - nozzle_gap",
            rects(("nozzle_x - 12 + wall", "nozzle_x + 10.4 - wall", "-nozzle_width / 2", "nozzle_width / 2")))
feat_pocket(b, "NozzleSlot", "nozzle_gap + wall", "wall",
            rects(("nozzle_x - nozzle_slot / 2", "nozzle_x + nozzle_slot / 2", "-nozzle_width / 2", "nozzle_width / 2")))
feat_pocket(b, "DuctABore", "duct_a_top - wall", "duct_a_top - 2 * wall - plate_top_z",
            rects(("duct_a_x0 - 1", "nozzle_x - 12 + wall", "-(duct_width / 2 - wall)", "duct_width / 2 - wall")))
lugs(b, "FrontLugs", [("34", "22"), ("34", "-22")])
finish(b)

# ---------------- RiserDuct: riser behind the cup + flat duct over the battery
b = new_body("RiserDuct", G, "Riser behind the lidar cup + flat duct over the battery into the bin")
feat_pad(b, "Riser", "plate_top_z", "top_plate_bot - plate_top_z",
         rects(("duct_b_x0", "duct_a_x0", "-duct_c_w / 2", "duct_c_w / 2")))
feat_pad(b, "DuctC", "duct_c_bot", "top_plate_bot - duct_c_bot",
         rects(("bin_x0_sl + 1", "duct_b_x0", "-duct_c_w / 2", "duct_c_w / 2")))
feat_pocket(b, "RiserBore", "top_plate_bot - wall", "top_plate_bot - 2 * wall - plate_top_z",
            rects(("duct_b_x0 + wall", "duct_a_x0 - wall", "-(duct_c_w / 2 - wall)", "duct_c_w / 2 - wall")))
feat_pocket(b, "RiserInlet", "duct_a_top - wall", "duct_a_top - 2 * wall - plate_top_z",
            rects(("duct_a_x0 - wall - 1", "duct_a_x0 + 1", "-(duct_width / 2 - wall)", "duct_width / 2 - wall")))
feat_pocket(b, "DuctCBore", "top_plate_bot - wall", "top_plate_bot - 2 * wall - duct_c_bot",
            rects(("bin_x0_sl", "duct_b_x0 + wall", "-(duct_c_w / 2 - wall)", "duct_c_w / 2 - wall")))
lugs(b, "Lugs", [("-49.3", "duct_c_w / 2 + 3"), ("-49.3", "-(duct_c_w / 2 + 3)")])
finish(b)

# ---------------- Bin: stepped box, open top (hatch in the top plate), lobe with the filter window
b = new_body("Bin", G, "Debris bin, lifts out upward through the BinHatch in the top plate; filter sheet in its lobe front wall")
feat_pad(b, "BinMain", "bin_floor_sl", "bin_top_sl - bin_floor_sl", rects(("bin_x1_sl", "bin_x0_sl", "bin_y0_sl", "bin_y1_sl")))
feat_pad(b, "BinLobe", "bin_floor_sl", "bin_top_sl - bin_floor_sl", rects(("bin_lobe_x1", "bin_lobe_x0", "bin_y1_sl - bin_wall", "bin_lobe_y1")))
feat_pocket(b, "CavityMain", "bin_top_sl", "bin_top_sl - bin_floor_sl - bin_wall",
            rects(("bin_x1_sl + bin_wall", "bin_x0_sl - bin_wall", "bin_y0_sl + bin_wall", "bin_y1_sl - bin_wall")))
feat_pocket(b, "CavityLobe", "bin_top_sl", "bin_top_sl - bin_floor_sl - bin_wall",
            rects(("bin_lobe_x1 + bin_wall", "bin_lobe_x0 - bin_wall", "bin_y1_sl - bin_wall - 1", "bin_lobe_y1 - bin_wall")))
feat_pocket(b, "Inlet", "top_plate_bot - wall", "top_plate_bot - 2 * wall - duct_c_bot",
            rects(("bin_x0_sl - bin_wall - 1", "bin_x0_sl + 1", "-(duct_c_w / 2 - wall)", "duct_c_w / 2 - wall")))
feat_pocket(b, "FilterWindow", "filter_win_z1", "filter_win_z1 - filter_win_z0",
            rects(("bin_lobe_x0 - bin_wall - 1", "bin_lobe_x0 + 1", "bin_y1_sl + bin_wall", "bin_lobe_y1 - 2 * bin_wall")))
finish(b)

# ---------------- FanBox: shroud around the WS7040 + rear lobe to the filter window + exhaust tube to the left wall
b = new_body("FanBox", G, "Fan shroud: the top plate is its roof (foam gasket); rear lobe meets the bin filter window; exhaust tube to the left wall")
feat_pad(b, "Shroud", "plate_top_z", "top_plate_bot - plate_top_z", circles_at([("fan_x", "fan_y")], "fan_L + 1.2 + 2 * wall"))
feat_pad(b, "RearLobe", "plate_top_z", "top_plate_bot - plate_top_z", rects(("fanbox_lobe_x0", "fan_x", "fanbox_lobe_y0", "fanbox_lobe_y1")))
feat_pad(b, "ExhaustTube", "fan_outlet_z - exh_wall", "fan_outlet_H + 2 * exh_wall",
         rects(("-sqrt(shell_in_r ^ 2 - (fan_outlet_y - fan_outlet_W / 2 - exh_wall) ^ 2)", "fan_x",
                "fan_outlet_y - fan_outlet_W / 2 - exh_wall", "fan_outlet_y + fan_outlet_W / 2 + exh_wall")))
feat_pocket(b, "ShroudBore", "top_plate_bot", "top_plate_bot - plate_top_z", circles_at([("fan_x", "fan_y")], "fan_L + 1.2"))
feat_pocket(b, "LobeBore", "top_plate_bot", "top_plate_bot - plate_top_z",
            rects(("fanbox_lobe_x0 + wall", "fan_x", "fanbox_lobe_y0 + wall", "fanbox_lobe_y1 - wall")))
feat_pocket(b, "LobeWindow", "filter_win_z1", "filter_win_z1 - filter_win_z0",
            rects(("fanbox_lobe_x0 - 1", "fanbox_lobe_x0 + wall + 1", "bin_y1_sl + bin_wall", "bin_lobe_y1 - 2 * bin_wall")))
feat_pocket(b, "ExhaustBore", "fan_outlet_z + fan_outlet_H + 0.3", "fan_outlet_H + 0.6",
            rects(("-turn_radius", "fan_x", "fan_outlet_y - fan_outlet_W / 2 - 0.3", "fan_outlet_y + fan_outlet_W / 2 + 0.3")))
# trim the tube end to the wall arc
pl = xy_datum(b, "ExhaustTrim_Plane", "fan_outlet_z - exh_wall - 1")
sk = sketch(b, "ExhaustTrim_Sketch", pl)
ring_sector(sk, "shell_in_r", "turn_radius + 30", ("y", "fan_outlet_y - fan_outlet_W / 2 - exh_wall - 2"),
            ("y", "fan_outlet_y + fan_outlet_W / 2 + exh_wall + 2"), 1)
pocket(b, "ExhaustTrim", sk, E("fan_outlet_H + 2 * exh_wall + 2"), reversed=True)
lugs(b, "Lugs", [("fan_x + 41", "fan_y + 6"), ("fan_x - 34.6", "fan_y + 20"), ("fan_x + 33", "fan_y - 22")])
finish(b)
doc.save()
