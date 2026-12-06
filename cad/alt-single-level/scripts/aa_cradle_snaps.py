# Single-level alt, fastening rule 2026-12-02 (design-brief 4, rule 3): the base-plate cradles of hole-less boards get
# snap clips: two clip arms (cradle_wall thick, clip_w wide) on the ends of the long axis, rising past the board, with a
# clip_t lip reaching clip_over over the board top (the envelope top, + fit_clear). Like the CANable clips.
# Boards: drive_can / power_can (SN65HVD230, no published holes), charger (Charger 25 Click, no holes),
# drive_node / power_node (ESP32-C6-DevKitC-1, no holes; the double NodeCradle). Relay and fuse block keep their
# locating cradles (products not chosen; they normally have screw holes).
# Load sl_lib.py first. Run once: python3 tools/fc.py cad/alt-single-level/scripts/aa_cradle_snaps.py
refresh_aliases()
SNAP = {"BasePlate_FR": [("drive_can", "x"), ("power_can", "x"), ("drive_node", "x"), ("power_node", "x")],
        "BasePlate_RR": [("charger", "y")]}

def nm(k):
    return "".join(w.capitalize() for w in k.split("_"))

def ends(k, ax):
    """(a, b) ranges of the two arm footprints along the long axis + the lip footprints; cross range at the centre."""
    c, L = ("%s_x" % k, "%s_L" % k) if ax == "x" else ("%s_y" % k, "%s_W" % k)
    o = "%s_y" % k if ax == "x" else "%s_x" % k
    arms = [("%s - %s / 2 - fit_clear - cradle_wall" % (c, L), "%s - %s / 2 - fit_clear" % (c, L)),
            ("%s + %s / 2 + fit_clear" % (c, L), "%s + %s / 2 + fit_clear + cradle_wall" % (c, L))]
    lips = [("%s - %s / 2 - fit_clear" % (c, L), "%s - %s / 2 + clip_over" % (c, L)),
            ("%s + %s / 2 - clip_over" % (c, L), "%s + %s / 2 + fit_clear" % (c, L))]
    cross = ("%s - clip_w / 2" % o, "%s + clip_w / 2" % o)
    r = (lambda a: (a[0], a[1]) + cross) if ax == "x" else (lambda a: cross + (a[0], a[1]))
    return [r(a) for a in arms], [r(a) for a in lips]

for body, items in SNAP.items():
    b = doc.getObject(body)
    for k, ax in items:
        if doc.getObject(nm(k) + "SnapArms"): continue
        arms, lips = ends(k, ax)
        top = "%s_z + %s_H + fit_clear" % (k, k)
        feat_pad(b, nm(k) + "SnapArms", "plate_top_z", "%s + clip_t - plate_top_z" % top, rects(*arms))
        feat_pad(b, nm(k) + "SnapLips", top, "clip_t", rects(*lips))
    finish(b)
doc.save()
