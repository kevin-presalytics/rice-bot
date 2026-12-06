# CANable 2.0 moved under the upper deck (owner, 2026-12-01). GUI, run with cad/scripts/stage2a-build/run.sh.
# Region: the free strip outboard of the right wheel (free-space ray map R1). Measured limits there: WheelWell_R keep-out
# Y >= -146.7, Shell_FrontRight inner feature Y -163.2 (X -25.5..-6.8), shell / bumper inner faces Y -166.6, ToFMount_R
# screw heads on the plate top at X 27 / 37 (Y -155.5), BumperZone X >= 42. The 18 mm-wide PLACEHOLDER envelope lying
# flat does not fit with 2 mm margins (16 mm free in Y), so the board STANDS ON ITS LONG EDGE (45 along X, 9 in Y, 18 up)
# on the base plate:
#  - BasePlate_Right: CANableRails (U-channel, cradle_wall walls, fit_clear per side, can_cradle_h high) + two snap clips
#    on the outboard rail (CANableClipPosts up to the board top + clip_hook_t, CANableClipHooks 0.5 over the top edge).
#  - CAN screw terminal at the -X end, just in front of / under the deck edge: reachable once the deck is lifted
#    (KeepOuts CANableTerminalAccess, can_term_ko).
#  - USB-C at the +X end, right-angle plug (can_usb_ra PLACEHOLDER) turning up; the USB-A to USB-C cable runs back over
#    the board (CANableUSB_OverBoard), rises in front of the deck edge and through CANableCablePass (UpperDeck_Right)
#    and runs on the deck to the Pi's USB ports (CANableUSB_Riser, CANableUSB_DeckRun -> PiPortCables).
exec(open("/home/kevin/projects/rice-bot/cad/scripts/mounts-build/lib_m.py").read())
SH.set("A%d" % (max(int(re.match(r"[A-Z]+(\d+)", x).group(1)) for x in SH.getUsedCells()) + 2),
       "# CANable under the deck (2026-12-01): scripts/canable-build/")
# board position (envelope: canable_W 45 long along X, canable_H 9 thick along Y, canable_L 18 tall)
setp("canable_x", "-7.5")
setp("canable_y", "-155.1")   # mount 2.1 from the Shell_FrontRight inner feature, 2.4 from WheelWell_R
setp("canable_z", "=plate_top_z")
addp("can_cradle_h", "6", "mm", "CANable on-edge channel wall height (design value: 1/3 of the 18 mm board height)")
addp("can_clip_dx", "8", "mm", "CANable snap clips: centre distance from each board end (design value; clear of the end connectors)")
addp("can_usb_ra", "8", "mm", "PLACEHOLDER: right-angle USB-C plug length past the CANable end (plug not chosen)")
addp("can_term_ko", "12", "mm", "CANable screw-terminal access past the -X end (same 12 as the 2026-12-01 mount search)")
addp("can_cable_d", "10", "mm", "PLACEHOLDER: USB-A to USB-C cable zone width / height")
addp("can_pass_cx", "-47.5", "mm", "Deck cable pass (CANable USB cable) centre X: 3.5 from the deck front edge, 1.5 from the deck notch at X -64..-56")
addp("can_pass_cy", "-156.1", "mm", "Deck cable pass centre Y: 1.4 from the deck outline arc, clear of the deck notch at Y -150")
addp("can_pass_x", "14", "mm", "PLACEHOLDER: deck cable pass length (X): the USB-C end of the cable is threaded down through it before plugging in")
addp("can_pass_y", "12", "mm", "PLACEHOLDER: deck cable pass width (Y)")
doc.recompute()

# envelope: on edge
c = doc.CANable2
c.setExpression("Length", "Params.canable_W"); c.setExpression("Width", "Params.canable_H"); c.setExpression("Height", "Params.canable_L")
c.setExpression(".Placement.Base.x", "Params.canable_x - Params.canable_W / 2")
c.setExpression(".Placement.Base.y", "Params.canable_y - Params.canable_H / 2")
c.setExpression(".Placement.Base.z", "Params.canable_z")
c.Label2 = ("CANable 2.0 45x18x9 PLACEHOLDER (canable.io: USB-C + breakaway mounting holes, size unpublished); under the deck, "
            "standing on its long edge in a channel with 2 snap clips on BasePlate_Right; terminal at -X, USB-C at +X; mass PLACEHOLDER")
en = c.getEnumerationsOfProperty("MountType")
if "cradle" not in en:
    cur = c.MountType; c.MountType = en + ["cradle"]; c.MountType = cur
c.MountType = "cradle"
c.HolePattern = ("Breakaway mounting holes, pattern unpublished (canable.io): not used. On-edge channel (fit_clear per side, "
                 "can_cradle_h walls) + 2 snap clips hooking 0.5 over the top edge, on BasePlate_Right outboard of the right wheel")
c.MountStatus = "unverified-measure"

# --- BasePlate_Right: channel + clips ---
bp = doc.BasePlate_Right
if feat(bp, "CANableRails") is None:
    base = datum(bp, "CANableCradleBase", "XY_Plane", "Params.plate_top_z")
    X0, X1 = "canable_x - canable_W / 2", "canable_x + canable_W / 2"
    YI0, YI1 = "canable_y + canable_H / 2 + fit_clear", "canable_y + canable_H / 2 + fit_clear + cradle_wall"     # inboard (+Y)
    YO0, YO1 = "canable_y - canable_H / 2 - fit_clear - cradle_wall", "canable_y - canable_H / 2 - fit_clear"     # outboard (-Y)
    s = sketch(bp, "CANableRailSketch", base)
    rect_r(s, X0, X1, YI0, YI1); rect_r(s, X0, X1, YO0, YO1)
    pad(bp, "CANableRails", s, E("can_cradle_h"))
    CX = ["canable_x - canable_W / 2 + can_clip_dx", "canable_x + canable_W / 2 - can_clip_dx"]
    s = sketch(bp, "CANableClipSketch", base)
    for cx in CX: rect_r(s, "%s - clip_w / 2" % cx, "%s + clip_w / 2" % cx, YO0, YO1)
    pad(bp, "CANableClipPosts", s, E("canable_L + clip_hook_t"))
    top = datum(bp, "CANableClipTop", "XY_Plane", E("plate_top_z + canable_L"))
    s = sketch(bp, "CANableClipHookSketch", top)
    for cx in CX: rect_r(s, "%s - clip_w / 2" % cx, "%s + clip_w / 2" % cx, YO0, "canable_y - canable_H / 2 + clip_hook")
    pad(bp, "CANableClipHooks", s, E("clip_hook_t"))
doc.recompute()

# --- UpperDeck_Right: cable pass ---
ud = doc.UpperDeck_Right
if feat(ud, "CANableCablePass") is None:
    dtop = datum_by_prefix(ud, "DeckTop")
    s = sketch(ud, "CANableCablePassSketch", dtop)
    rect_c(s, "can_pass_cx", "can_pass_cy", "can_pass_x", "can_pass_y")
    pocket(ud, "CANableCablePass", s, through=True)
else:   # first build used canable_y as the pass centre Y (0.1 mm sliver to the deck notch): re-bind
    s = feat(ud, "CANableCablePassSketch")
    for path, ex in list(s.ExpressionEngine):
        if "Params.canable_y" in ex: s.setExpression(path, ex.replace("Params.canable_y", "Params.can_pass_cy"))
doc.recompute()

# --- keep-outs ---
ko = doc.getObject("KO_Compute")
def kbox(name, label2, x0, x1, y0, y1, z0, z1):
    o = doc.getObject(name) or doc.addObject("Part::Box", name)
    if o not in ko.Group: ko.addObject(o)
    o.Label2 = label2
    o.setExpression(".Placement.Base.x", E(x0)); o.setExpression(".Placement.Base.y", E(y0)); o.setExpression(".Placement.Base.z", E(z0))
    o.setExpression("Length", E("(%s) - (%s)" % (x1, x0))); o.setExpression("Width", E("(%s) - (%s)" % (y1, y0)))
    o.setExpression("Height", E("(%s) - (%s)" % (z1, z0)))
    o.ViewObject.ShapeColor = (1.0, 0.6, 0.0); o.ViewObject.Transparency = 70
BY0, BY1 = "canable_y - canable_H / 2", "canable_y + canable_H / 2"
CY0, CY1 = "canable_y - can_cable_d / 2", "canable_y + can_cable_d / 2"
BOT, TOP = "canable_z", "canable_z + canable_L"
RX0, RX1 = "can_pass_cx - can_cable_d / 2", "can_pass_cx + can_cable_d / 2"
kbox("CANableUSB_Plug", "CANable right-angle USB-C plug at the +X end (can_usb_ra PLACEHOLDER)",
     "canable_x + canable_W / 2", "canable_x + canable_W / 2 + can_usb_ra", BY0, BY1, BOT, TOP)
kbox("CANableUSB_OverBoard", "CANable USB cable from the plug back over the board to the riser (PLACEHOLDER section)",
     RX0, "canable_x + canable_W / 2 + can_usb_ra", CY0, CY1, "%s + clip_hook_t" % TOP, "%s + clip_hook_t + can_cable_d" % TOP)
kbox("CANableUSB_Riser", "CANable USB cable rising through CANableCablePass to the deck top",
     RX0, RX1, CY0, CY1, "%s + clip_hook_t" % TOP, "upper_deck_top + can_cable_d")
kbox("CANableUSB_DeckRun", "CANable USB cable on the deck from the pass to the Pi USB ports (PiPortCables)",
     RX0, RX1, CY0, "pi_y - pi_W / 2 - pi_cable_ko", "upper_deck_top", "upper_deck_top + can_cable_d")
kbox("CANableTerminalAccess", "Screwdriver / wire access to the CANable CAN screw terminal at the -X end (deck lifted)",
     "canable_x - canable_W / 2 - can_term_ko", "canable_x - canable_W / 2", BY0, BY1, BOT, "upper_deck_top - deck")
doc.recompute()
for n in ("CANable2", "BasePlate_Right", "UpperDeck_Right", "CANableUSB_Plug", "CANableUSB_OverBoard", "CANableUSB_Riser", "CANableUSB_DeckRun", "CANableTerminalAccess"):
    o = doc.getObject(n); b = o.Shape.BoundBox
    print(n, o.isValid(), "solids", len(o.Shape.Solids), [round(v, 1) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)])
for n in ("CANableRailSketch", "CANableClipSketch", "CANableClipHookSketch", "CANableCablePassSketch"):
    s = [o for o in doc.Objects if o.Label == n][0]; print(n, "fully constrained", s.FullyConstrained)
