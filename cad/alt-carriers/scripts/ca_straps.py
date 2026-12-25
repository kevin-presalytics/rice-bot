# NOTE (ADR 0015): this one-off builder targets the pre-ADR-0015 tree (parts created in Envelopes/Env_* and Printed/Printed_* groups); it is a record of how the parts were made, not rerunnable as is.
# Carriers variant, step 7: seam straps for the 6-tile base plate (positions bs_i_c, bs_i_p, bs_i_ax in Params, from ca_plan). Replaces the old SeamStrap_* bodies.
refresh_aliases()
for nm in [o.Name for o in doc.Objects if o.Name.startswith("SeamStrap_") and o.TypeId == "PartDesign::Body"]:
    remove_body(nm)
def strap(i):
    c, p, ax = "bs_%d_c" % i, "bs_%d_p" % i, int(ev(E("bs_%d_ax" % i)))
    b = new_body("SeamStrap_%d" % i, "Printed_Chassis", "Printed PETG seam strap %d under the base plate, across the %s seam: 2 M3 thread-forming pilots from the top, flush countersunk PT screws "
                 "from the top of the base plate (floor clearance 14.05 under it)" % (i, "x" if ax == 0 else "y"))
    if ax == 0: r = ("%s - strap_half_l" % c, "%s + strap_half_l" % c, "%s - strap_w / 2" % p, "%s + strap_w / 2" % p); pts = [("%s - strap_scr_dx" % c, p), ("%s + strap_scr_dx" % c, p)]
    else: r = ("%s - strap_w / 2" % p, "%s + strap_w / 2" % p, "%s - strap_half_l" % c, "%s + strap_half_l" % c); pts = [(p, "%s - strap_scr_dx" % c), (p, "%s + strap_scr_dx" % c)]
    feat_pad(b, "Strap", "base_z", "strap_t_sl", rects(r), reversed=True)
    feat_pocket(b, "Pilots", "base_z", "strap_t_sl", circles_at(pts, "st_m3_pilot"))        # PT screws M3 x 10 countersunk, engagement 6 (fastening rule)
    return finish(b)
for i in range(1, int(ev(E("n_straps"))) + 1): strap(i)
doc.save()
