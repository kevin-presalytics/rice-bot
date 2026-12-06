# Stage 3 A3: cable-tie slots through the upper deck beside each cradle (hole-less boards: DevKitC-1, SN65, DRV8874, lidar adapter).
# A tie runs down one slot, under the deck and up the other, over the board. For each board, the tie crosses its short side
# unless that pair of slots would land outside the deck, on a feature or on the other deck piece (then it crosses the long side).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage3-build/lib3.py").read())
BOARDS = {"UpperDeck_Left": ["sensor_node", "sensor_can", "drv_l", "lidar_adapter"],
          "UpperDeck_Right": ["drive_node", "drive_can", "drv_r"]}
# boxed in by the relay, the Pi and the deck edge: these two get snap clips instead (below)
CLIPS = [("power_node", "y"), ("power_can", "x")]     # clips on the board's two ends across this axis
SIZE = {"drv_l": ("drv_L", "drv_W"), "drv_r": ("drv_L", "drv_W")}
OFF = "fit_clear + cradle_wall + tie_gap + tie_slot_t / 2"
def candidates(k):
    L, W = SIZE.get(k, (k + "_L", k + "_W"))
    xs = "%s_x + tie_drv_dx" % k if k.startswith("drv") else "%s_x" % k     # stage 3 fix: DRV slots 1.2 mm clear of the SN65 slots
    across_y = [(xs, "%s_y %s ((%s) / 2 + %s)" % (k, sg, W, OFF), "tie_slot_w", "tie_slot_t") for sg in "-+"]
    across_x = [("%s_x %s ((%s) / 2 + %s)" % (k, sg, L, OFF), "%s_y" % k, "tie_slot_t", "tie_slot_w") for sg in "-+"]
    return (across_y, across_x) if ev(E(W)) <= ev(E(L)) else (across_x, across_y)
def slot_ok(deck, other, x, y, lx, ly):
    X, Y, LX, LY = ev(E(x)), ev(E(y)), ev(E(lx)), ev(E(ly))
    zb, zt = ev(E("deck_bottom")), ev(E("upper_deck_top"))
    thru = Part.makeBox(LX, LY, zt - zb, V(X - LX / 2, Y - LY / 2, zb))
    above = Part.makeBox(LX, LY, 6, V(X - LX / 2, Y - LY / 2, zt))
    below = Part.makeBox(LX + 2, LY + 2, 4, V(X - LX / 2 - 1, Y - LY / 2 - 1, zb - 4))
    full = deck.Shape.common(thru).Volume / thru.Volume
    clutter = deck.Shape.common(above).Volume + other.Shape.common(thru.fuse(below)).Volume
    blk = sum(o.Shape.common(below).Volume for o in doc.Objects if o.TypeId in ("PartDesign::Body",) and o.Name not in (deck.Name,)
              and o.Shape.BoundBox.intersect(below.BoundBox))
    over = Part.makeBox(LX, LY, 30, V(X - LX / 2, Y - LY / 2, zt))     # the tie must not pass over / under another board
    env = sum(o.Shape.common(over).Volume for o in doc.Env_CAN_Nodes.Group + doc.Env_Compute.Group + doc.Env_Sensors.Group + doc.Env_Power.Group
              if hasattr(o, "Shape") and o.Shape.Solids and o.Shape.BoundBox.intersect(over.BoundBox))
    return full > 0.999 and clutter < 0.01 and blk < 0.05 and env < 0.01, (round(X, 1), round(Y, 1), round(full, 3), round(clutter, 2), round(blk, 2), round(env, 2))
# evaluate on the decks without their (old) tie slots
for dn in BOARDS:
    bd = doc.getObject(dn)
    for o in [o for o in bd.Group if o.Label.startswith("TieSlot")]:
        bd.removeObject(o); doc.removeObject(o.Name)
doc.recompute()
CHOSEN = {}
for dn, ks in BOARDS.items():
    deck = doc.getObject(dn); other = doc.getObject("UpperDeck_Right" if dn.endswith("Left") else "UpperDeck_Left")
    for k in ks:
        pick = None
        for cand in candidates(k):
            res = [slot_ok(deck, other, *c) for c in cand]
            if all(r[0] for r in res):
                pick = cand; break
            print("  %s rejected %s" % (k, [r[1] for r in res]))
        CHOSEN.setdefault(dn, []).append((k, pick))
        print(dn, k, "->", None if pick is None else [(round(ev(E(c[0])), 1), round(ev(E(c[1])), 1)) for c in pick])
if "--build" in globals().get("ARGS", []):
    for dn, lst in CHOSEN.items():
        bd = doc.getObject(dn)
        for o in [o for o in bd.Group if o.Label.startswith("TieSlot")]:
            bd.removeObject(o); doc.removeObject(o.Name)
        s = relabel(sketch(bd, "TieSlotSketch", datum_by_prefix(bd, "DeckTop")), "TieSlotSketch")
        for k, pick in lst:
            if pick is None: continue
            for x, y, lx, ly in pick: rect_c(s, x, y, lx, ly)
        relabel(pocket(bd, "TieSlots", s, through=True), "TieSlots")
    # snap clips: a freestanding post (cradle wall section cut free by a relief) with a hook over the board edge
    bd = doc.UpperDeck_Right
    for o in [o for o in bd.Group if o.Label.startswith("SnapClip") or o.Label.startswith("ClipRelief") or o.Label in ("LipTop", "HookBottom")]:
        bd.removeObject(o); doc.removeObject(o.Name)
    lip = relabel(datum(bd, "LipTop", "XY_Plane", E("board_z + cradle_lip")), "LipTop")
    hk = relabel(datum(bd, "HookBottom", "XY_Plane", E("board_z + pcb_t + fit_clear")), "HookBottom")
    def side_rects(k, ax, a_in, a_out, half_w):
        """Rectangles on both ends of board k across axis ax ('x' or 'y'): from offset a_in to a_out beyond the centre, width 2*half_w."""
        out = []
        for sg in ("", "-"):
            if ax == "y":
                ya, yb = ("%s_y %s (%s)" % (k, "+" if sg == "" else "-", a_in), "%s_y %s (%s)" % (k, "+" if sg == "" else "-", a_out))
                if sg: ya, yb = yb, ya
                out.append(("%s_x - (%s)" % (k, half_w), "%s_x + (%s)" % (k, half_w), ya, yb))
            else:
                xa, xb = ("%s_x %s (%s)" % (k, "+" if sg == "" else "-", a_in), "%s_x %s (%s)" % (k, "+" if sg == "" else "-", a_out))
                if sg: xa, xb = xb, xa
                out.append((xa, xb, "%s_y - (%s)" % (k, half_w), "%s_y + (%s)" % (k, half_w)))
        return out
    def half(k, ax): return "%s_%s / 2" % (k, "W" if ax == "y" else "L")
    s = relabel(sketch(bd, "ClipReliefSketch", lip), "ClipReliefSketch")
    for k, ax in CLIPS:
        for r in side_rects(k, ax, "%s - cradle_ledge" % half(k, ax), "%s + fit_clear + cradle_wall + 0.5" % half(k, ax), "clip_w / 2 + clip_relief"): rect_r(s, *r)
    relabel(pocket(bd, "ClipRelief", s, E("cradle_lip + board_standoff")), "ClipRelief")
    s = relabel(sketch(bd, "SnapClipPostSketch", datum_by_prefix(bd, "DeckTop")), "SnapClipPostSketch")
    for k, ax in CLIPS:
        for r in side_rects(k, ax, "%s + fit_clear" % half(k, ax), "%s + fit_clear + cradle_wall" % half(k, ax), "clip_w / 2"): rect_r(s, *r)
    relabel(pad(bd, "SnapClipPosts", s, E("board_standoff + pcb_t + fit_clear + clip_hook_t")), "SnapClipPosts")
    s = relabel(sketch(bd, "SnapClipHookSketch", hk), "SnapClipHookSketch")
    for k, ax in CLIPS:
        for r in side_rects(k, ax, "%s + fit_clear - clip_hook" % half(k, ax), "%s + fit_clear" % half(k, ax), "clip_w / 2"): rect_r(s, *r)
    relabel(pad(bd, "SnapClipHooks", s, E("clip_hook_t")), "SnapClipHooks")
    doc.recompute()
    for dn in CHOSEN: print(fix_check(doc.getObject(dn)))
    doc.save()
