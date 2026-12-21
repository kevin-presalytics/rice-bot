"""Radius search, growing R, for the single-level layout with perfboard carriers (ADR 0013).

Derived from search.py. Differences: the Nano is kept and made movable; the small node boards (sensor, drive, power,
vacuum nodes, their CAN boards) are replaced by carrier volumes; R grows by --step from --r-start until everything fits.
Carrier sizes come from hardware/wiring/carrier_sizing.py (S1) and are ASSUMED figures. Original docstring follows.

Search for the single-level layout without the Jetson Nano (ADR 0012).

Starts from the boxes of the working R 218 layout (boxes.json, from export_boxes.py) and shrinks the turning radius
R in steps. At each R it moves rigid groups of parts in X/Y (and turns them 90 deg) by simulated annealing until
nothing overlaps, everything is inside the outline, and the vacuum chain stays connected.

LIMITS (read before trusting a number): parts are axis-aligned boxes from the CAD model; the printed bin, fan box and
riser use their real outline for the outline test only. Walls, ducts and cable runs are NOT modelled, so a pass here
means "worth modelling", not "fits". Parts are not resized; the bin keeps its 241 ml shape. Heights never change.

Run:  python3 search.py [--keep-nano] [--r-start 218] [--r-min 150] [--step 2] [--seed 1]
"""
import argparse, json, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
OUTLINE_MARGIN = 5.0     # same margin as the original study
FRONT_X = 41.0           # flat front face is at x 42-50 (bumper); movable parts stay behind it
Z_TOL = 0.5              # boxes closer than this in Z do not touch

def load():
    raw = json.load(open(os.path.join(HERE, "boxes.json")))
    occ = json.load(open(os.path.join(HERE, "occ.json"))) if os.path.exists(os.path.join(HERE, "occ.json")) else {}
    return {k.split("/", 1)[1]: tuple(v) for k, v in raw.items()}, {k.split("/", 1)[0]: 0 for k in raw}, occ

NANO_ALL = {"JetsonNano", "NanoFanAir", "NanoRJ45_Plug", "NanoUSB3_PLACEHOLDER", "NanoUSBC_Plug", "D36V50F5_B"}
# printed shells, plates, walls: not modelled as obstacles
SKIP = {"BasePlate_FL", "BasePlate_FR", "BasePlate_RL", "BasePlate_RR", "TopPlate_FL", "TopPlate_FR", "TopPlate_RL",
        "TopPlate_RR", "Bumper_L", "Bumper_R", "BumperSplice", "CameraCone", "BumperZone", "ScanPlane", "BinHatch",
        "EStopPanel", "WheelBlank_L", "Seal_BinRim", "Seal_DuctBin", "Seal_FilterLobe"}
REMOVE = {"SensorNode_ESP32C6", "SensorNode_SN65HVD230", "Antenna_SensorNode", "DriveNode_ESP32C6", "DriveNode_SN65HVD230",
          "Antenna_DriveNode", "PowerNode_ESP32C6", "PowerNode_SN65HVD230", "Antenna_PowerNode", "VacuumNode_ESP32C6mini",
          "VacuumNode_SN65HVD230"}
# S1 (carrier_sizing.py): drive+sensor carrier with the power carrier stacked on a riser (one 44.2 mm column), a vacuum
# carrier, and a CAN hub. Sizes ASSUMED (see carrier_sizing.py). Start positions are arbitrary; the search moves them.
Z_FLOOR, Z_CEIL = 24.95, 69.1
NEW = {
    "CarrierStack": (-100.0, 12.0, -43.0, 43.0, Z_FLOOR, Z_FLOOR + 44.2),   # 112 x 86 (perfboard layout A; B 102 x 76 stacked above)
    "Antenna_Stack": (12.0, 18.4, -20.0, 20.0, 28.0, 31.0),
    "CarrierVacuum": (-170.0, -84.0, 100.0, 156.0, Z_FLOOR, Z_FLOOR + 15.1),   # 86 x 56 (perfboard layout C); 15.1 = SuperMini 5 + socket 8.5 + board 1.6
    "Antenna_CarrierVac": (-84.0, -77.6, 110.0, 140.0, 28.0, 31.0),
    "CanHub": (-60.0, -20.0, -15.0, 15.0, 30.0, 40.0),                         # 40 x 30 x 10, ASSUMED
}
HUB_MAX = 200.0   # ASSUMED: straight-line hub-to-node limit so the cable stays within the 0.3 m DroneCAN stub (routing factor 1.5)
GROUPS = {   # movable rigid groups (member box names)
    "train": ["Battery_4S_LFP", "RiserDuct"],
    "bin": ["Bin", "FilterSheet"],
    "fan": ["FanBox", "WS7040_Blower", "WS7040_Outlet"],
    "fandrv": ["WS7040_Driver"],
    "qi": ["QiCoil", "QiMetalFree"],
    "qirx": ["QiReceiverBoard"],
    "charger": ["Charger25Click"],
    "relay": ["Relay_Socket"],
    "ports": ["ChargePortSpace", "PowerSwitchSpace"],
    "estop": ["EStop_Body", "EStop_Head"],
    "fuse": ["FuseBlock"],
    "stack": ["CarrierStack", "Antenna_Stack"],
    "carvac": ["CarrierVacuum", "Antenna_CarrierVac"],
    "hub": ["CanHub"],
    "nano": ["JetsonNano", "NanoFanAir", "NanoRJ45_Plug", "NanoUSB3_PLACEHOLDER", "NanoUSBC_Plug", "D36V50F5_B"],
    "pi": ["RaspberryPi4B", "PiCoolerZone", "PiPortCables"],
    "canable": ["CANable2", "CANableTerminalAccess", "CANableUSB_Plug"],
    "dcdcA": ["D36V50F5_A"], "dcdcC": ["D36V28F5"],
    "caster": ["Caster"],
}
REAR_GROUPS = {"ports", "caster"}      # ride on the rear arc: shifted forward by (218 - R) before the search
CEILING_Z = 71.0          # top-plate underside seen in the model (boards hang to here)
LEVELLABLE = {"charger", "canable", "fuse", "qirx", "fandrv", "carvac"}
NO_FLIP = {"caster", "ports", "estop"}  # not turned
KEEP_FREE = {"QiMetalFree"}             # keep-outs that only metal / board parts must avoid
PLASTIC_OK = {"Bin", "FanBox", "RiserDuct", "FilterSheet"}

def inter(a, b):
    """XY penetration depth if z overlaps, else 0 (min of x and y overlap)."""
    if min(a[5], b[5]) - max(a[4], b[4]) <= Z_TOL: return 0.0
    ox = min(a[1], b[1]) - max(a[0], b[0]); oy = min(a[3], b[3]) - max(a[2], b[2])
    return min(ox, oy) if ox > 0 and oy > 0 else 0.0

def xf(box, cx, cy, rot, dx, dy, dz=0.0):
    x0, x1, y0, y1, z0, z1 = box
    if rot:
        a = (cx - (y1 - cy), cx - (y0 - cy)); b = (cy + (x0 - cx), cy + (x1 - cx))
        x0, x1, y0, y1 = a[0], a[1], b[0], b[1]
    return (x0 + dx, x1 + dx, y0 + dy, y1 + dy, z0 + dz, z1 + dz)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep-nano", action="store_true"); ap.add_argument("--r-start", type=float, default=218)
    ap.add_argument("--r-max", type=float, default=300); ap.add_argument("--step", type=float, default=10)
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--iters", type=int, default=30000)
    ap.add_argument("--bat-len", type=float, default=130.0, help="battery length along Y (default 130, the modelled pack; x 70 and z 35 unchanged)")
    ap.add_argument("--bin-scale", type=float, default=1.0, help="bin footprint scale along Y (0.64 = the master's 154 ml against 241 ml)")
    ap.add_argument("--level-z", action="store_true", help="flat boards may hang from the top plate or sit on the floor (CEILING_Z / their own z)")
    ap.add_argument("--tries", type=int, default=6); ap.add_argument("--out", default=os.path.join(HERE, "result_carriers.json"))
    a = ap.parse_args()
    random.seed(a.seed)
    boxes, _, occ = load()
    if not a.keep_nano:
        for n in NANO_ALL: boxes.pop(n, None)
    for n in SKIP: boxes.pop(n, None)
    for n in REMOVE: boxes.pop(n, None)
    boxes.update(NEW)
    b = boxes["Battery_4S_LFP"]; c = (b[2] + b[3]) / 2
    boxes["Battery_4S_LFP"] = (b[0], b[1], c - a.bat_len / 2, c + a.bat_len / 2, b[4], b[5])
    bn = boxes["Bin"]; y0n = bn[3] - (bn[3] - bn[2]) * a.bin_scale          # shrink from the -Y end, lobe end stays
    boxes["Bin"] = (bn[0], bn[1], y0n, bn[3], bn[4], bn[5])
    if "Bin" in occ: occ["Bin"] = [p for p in occ["Bin"] if p[1] >= y0n]
    bat_overlap = min(45.0, 0.6 * a.bat_len)
    # the Nano-only keep-out groups disappear with their parts; keep-nano adds them as one fixed block
    member = {n: g for g, ns in GROUPS.items() for n in ns}
    fixed = {n: b for n, b in boxes.items() if n not in member}
    if a.keep_nano:
        for n in NANO_ALL:
            if n in fixed: pass
    grp = {g: [(n, boxes[n]) for n in ns if n in boxes] for g, ns in GROUPS.items()}
    center = {g: (sum(b[0] + b[1] for _, b in m) / (2 * len(m)), sum(b[2] + b[3] for _, b in m) / (2 * len(m)))
              for g, m in grp.items() if m}
    names = list(center)
    # intrinsic contacts of the working layout (pairs that already overlap are intentional: blower in fan box, etc.)
    allb = {k: v for k, v in boxes.items() if k not in NEW}   # new carrier boxes must not inherit start overlaps as exemptions
    exempt = set()
    ns_ = list(allb)
    for i in range(len(ns_)):
        for j in range(i + 1, len(ns_)):
            if inter(allb[ns_[i]], allb[ns_[j]]) > 0.2: exempt.add(frozenset((ns_[i], ns_[j])))
    # outline points per box: real outline for the printed shells, corners otherwise
    KEEPOUT = {"QiMetalFree", "NanoFanAir", "PiCoolerZone", "PiPortCables", "CANableTerminalAccess", "CANableUSB_Plug",
               "Antenna_Stack", "Antenna_CarrierVac", "ChargePortSpace", "PowerSwitchSpace"}
    def outline_pts(n, b):
        if n in KEEPOUT: return []
        if n in occ and occ[n]: return occ[n]
        return [(b[0], b[2]), (b[0], b[3]), (b[1], b[2]), (b[1], b[3])]

    KEEPOUT_NAMES = {"QiMetalFree", "NanoFanAir", "PiCoolerZone", "PiPortCables", "CANableTerminalAccess", "CANableUSB_Plug", "Antenna_Stack", "Antenna_CarrierVac", "ChargePortSpace", "PowerSwitchSpace"}
    def n_is_part(n): return n not in KEEPOUT_NAMES
    def group_boxes(g, st, R):
        dx, dy, rot = st[:3]
        zm = st[3] if len(st) > 3 else 0
        cx, cy = center[g]
        dz = (CEILING_Z - max(b[5] for _, b in grp[g] if n_is_part(_))) if zm else 0.0
        out = []
        for n, b in grp[g]:
            out.append((n, xf(b, cx, cy, rot, dx, dy, dz)))
        return out

    def pts_of(g, st):
        dx, dy, rot = st[:3]; cx, cy = center[g]; out = []
        for n, b in grp[g]:
            for (x, y) in outline_pts(n, b):
                if rot: x, y = cx - (y - cy), cy + (x - cx)
                out.append((x + dx, y + dy))
        return out

    def energy_group(g, state, R, boxes_cache):
        e = 0.0
        mine = boxes_cache[g]
        lim = R - OUTLINE_MARGIN
        if g != "ports":
            for (x, y) in pts_of(g, state[g]):
                r = math.hypot(x, y)
                if r > (R if g == "estop" else lim): e += (r - (R if g == "estop" else lim)) ** 2
        for n, b in mine:
            if b[1] > FRONT_X and g not in ("estop",) and "Antenna" not in n and "Keep" not in n: e += (b[1] - FRONT_X) ** 2
            for m, o in fixed.items():
                if frozenset((n, m)) in exempt: continue
                d = inter(b, o)
                if d > 0: e += d * d
        return e

    def pairs_group(g, boxes_cache):
        e = 0.0
        for n, b in boxes_cache[g]:
            for h, other in boxes_cache.items():
                if h == g: continue
                for m, o in other:
                    if frozenset((n, m)) in exempt: continue
                    d = inter(b, o)
                    if d > 0: e += d * d
        return e

    def constraints(state, boxes_cache, R):
        e = 0.0
        def bb(g, n):
            for m, b in boxes_cache[g]:
                if m == n: return b
        bat, bn, fan = bb("train", "Battery_4S_LFP"), bb("bin", "Bin"), bb("fan", "FanBox")
        # bin sits directly behind the battery and shares its Y range (duct C); fan box overlaps the bin lobe
        e += (abs(bn[1] - (bat[0] - 3)) > 4) * (abs(bn[1] - (bat[0] - 3)) - 4) ** 2
        ov = min(bn[3], bat[3]) - max(bn[2], bat[2]); e += max(0, bat_overlap - ov) ** 2
        ox = min(fan[1], bn[1]) - max(fan[0], bn[0]); oy = min(fan[3], bn[3]) - max(fan[2], bn[2])
        e += max(0, 20 - ox) ** 2 + max(0, min(25.0, 0.8 * (bn[3] - bn[2])) - oy) ** 2
        # e-stop: left side wall only, axis along Y, head on the outline (both head corners within R and within 8 mm of it)
        h = bb("estop", "EStop_Head"); body = bb("estop", "EStop_Body")
        e += max(0, 40 - body[2]) ** 2                       # body must be on the left (y > 40)
        for (x, y) in ((h[0], h[3]), (h[1], h[3])):
            rr = math.hypot(x, y)
            if rr > R: e += (rr - R) ** 2
        e += max(0, (R - 8) - max(math.hypot(h[0], h[3]), math.hypot(h[1], h[3]))) ** 2 * 0.2
        e += max(0, body[3] - h[2]) ** 2                      # head is further out than the body
        # caster on the centre line, rear edge near the arc
        c = bb("caster", "Caster"); e += (c[2] + c[3]) ** 2 * 0 + (abs(c[0] + (R - 22)) > 3) * (abs(c[0] + (R - 22)) - 3) ** 2
        # Qi coil under the bin (the dock pad is under the rear): coil inside the bin footprint in X, within 30 mm in Y
        q = bb("qi", "QiCoil"); e += max(0, abs((q[0] + q[1]) / 2 - (bn[0] + bn[1]) / 2) - 25) ** 2 * 0.5
        # CAN hub: within HUB_MAX of both carriers and the CANable (stub length, ADR 0013)
        hb = bb("hub", "CanHub"); hc = ((hb[0] + hb[1]) / 2, (hb[2] + hb[3]) / 2)
        for g, n in (("stack", "CarrierStack"), ("carvac", "CarrierVacuum"), ("canable", "CANable2")):
            o = bb(g, n); d = math.hypot((o[0] + o[1]) / 2 - hc[0], (o[2] + o[3]) / 2 - hc[1])
            e += max(0, d - HUB_MAX) ** 2
        return e

    def solve(R, start, tries):
        best = None
        for t in range(tries):
            st = {g: list(v) for g, v in start.items()}
            cache = {g: group_boxes(g, st[g], R) for g in names}
            def total():
                return sum(energy_group(g, st, R, cache) for g in names) + 0.5 * sum(pairs_group(g, cache) for g in names) + constraints(st, cache, R)
            e = total()
            T0, T1 = 6.0, 0.05
            for it in range(a.iters):
                T = T0 * (T1 / T0) ** (it / a.iters); s = 14 * (0.05 + 0.95 * (1 - it / a.iters))
                g = random.choice(names)
                old, oldc = list(st[g]), cache[g]
                if a.level_z and g in LEVELLABLE and random.random() < 0.04:
                    st[g][3] ^= 1
                elif random.random() < 0.03 and g not in ("caster", "ports", "estop"):
                    # jump: put the group centre anywhere in the rear/side area (the way out of a local minimum)
                    cx, cy = center[g]; ang = random.uniform(0, 2 * math.pi); rad = random.uniform(0, R - 20)
                    tx, ty = rad * math.cos(ang), rad * math.sin(ang)
                    if tx > FRONT_X - 10: tx = random.uniform(-R + 30, 0)
                    st[g][0], st[g][1] = tx - cx, ty - cy
                    if g not in NO_FLIP and random.random() < 0.5: st[g][2] ^= 1
                elif random.random() < 0.05 and g not in NO_FLIP: st[g][2] ^= 1; st[g][0] += random.gauss(0, s); st[g][1] += random.gauss(0, s)
                else:
                    st[g][0] += random.gauss(0, s); st[g][1] += random.gauss(0, s)
                    if g in ("caster",): st[g][1] = 0
                cache[g] = group_boxes(g, st[g], R)
                before = energy_group(g, {g: old}, R, {**cache, g: oldc}) + pairs_group(g, {**cache, g: oldc})
                after = energy_group(g, st, R, cache) + pairs_group(g, cache)
                # chain constraints can change with any member; recompute them in full (cheap)
                en = e - before + after
                cons_new = constraints(st, cache, R)
                cons_old = constraints({**st, g: old}, {**cache, g: oldc}, R)
                en += cons_new - cons_old
                if en < e or random.random() < math.exp((e - en) / T):
                    e = en
                else:
                    st[g] = old; cache[g] = oldc
                if e < 0.02: break
            e = total()
            for rel in range(4):          # stuck: move the worst group to the best spot on a grid, then settle again
                if e < 0.02: break
                worst = max(names, key=lambda h: energy_group(h, st, R, cache) + pairs_group(h, cache))
                bestpos = None
                cx, cy = center[worst]
                for rot in ((0, 1) if worst not in NO_FLIP else (0,)):
                    for tx in range(int(-R), 40, 5):
                        for ty in range(int(-R), int(R), 5):
                            if worst == "caster" and ty != 0: continue
                            if math.hypot(tx - cx - st[worst][0], ty - cy - st[worst][1]) < 40 and rot == st[worst][2]: continue
                            trial = [tx - cx, ty - cy, rot, st[worst][3]]
                            old, oldc = st[worst], cache[worst]
                            st[worst], cache[worst] = trial, group_boxes(worst, trial, R)
                            en = energy_group(worst, st, R, cache) + pairs_group(worst, cache) + constraints(st, cache, R)
                            st[worst], cache[worst] = old, oldc
                            if bestpos is None or en < bestpos[0]: bestpos = (en, trial)
                if bestpos is None: break
                st[worst] = list(bestpos[1]); cache[worst] = group_boxes(worst, st[worst], R)
                e = total()
                for it in range(a.iters // 3):
                    T = 1.0 * (0.05 / 1.0) ** (it / (a.iters // 3)); s = 6
                    g = random.choice(names); old, oldc = list(st[g]), cache[g]
                    st[g][0] += random.gauss(0, s); st[g][1] += random.gauss(0, s)
                    if g == "caster": st[g][1] = 0
                    cache[g] = group_boxes(g, st[g], R)
                    before = energy_group(g, {g: old}, R, {**cache, g: oldc}) + pairs_group(g, {**cache, g: oldc}) + constraints({**st, g: old}, {**cache, g: oldc}, R)
                    after = energy_group(g, st, R, cache) + pairs_group(g, cache) + constraints(st, cache, R)
                    en = e - before + after
                    if en < e or random.random() < math.exp((e - en) / T): e = en
                    else: st[g] = old; cache[g] = oldc
                    if e < 0.02: break
                e = total()
            if best is None or e < best[0]: best = (e, {g: list(v) for g, v in st.items()})
            if best[0] < 0.02: break
        return best

    start = {g: [0.0, 0.0, 0, 0] for g in names}
    for g in REAR_GROUPS: start[g][0] = 0.0
    last_ok = None
    R = a.r_start
    while R <= a.r_max:
        s0 = {g: list(v) for g, v in start.items()}
        for g in REAR_GROUPS & set(names): s0[g][0] = -(R - 218)
        e, st = solve(R, s0, a.tries)
        print("R %.0f  (%.0f mm wide)  energy %.3f  %s" % (R, 2 * R, e, "FITS" if e < 0.05 else "no fit"), flush=True)
        if e >= 0.05 and R + a.step <= a.r_max:
            cache = {g: group_boxes(g, st[g], R) for g in names}
            print("   binding: " + ", ".join("%s %.0f" % (g, energy_group(g, st, R, cache) + pairs_group(g, cache)) for g in names if energy_group(g, st, R, cache) + pairs_group(g, cache) > 1) + "; chain %.0f" % constraints(st, cache, R), flush=True)
            start = st; R += a.step; continue
        if e >= 0.05:
            cache = {g: group_boxes(g, st[g], R) for g in names}
            print("  binding terms at the failed radius:")
            for g in names:
                own, pr = energy_group(g, st, R, cache), pairs_group(g, cache)
                if own + pr > 0.01: print("   %-11s own %.2f  pairs %.2f" % (g, own, pr))
            print("   chain constraints %.2f" % constraints(st, cache, R))
            for g in names:
                if energy_group(g, st, R, cache) > 0.01:
                    print("   %s state %s" % (g, [round(v, 1) for v in st[g]]))
                    for n, b in cache[g]:
                        offs = [(m, round(inter(b, o), 2)) for m, o in fixed.items() if frozenset((n, m)) not in exempt and inter(b, o) > 0]
                        print("     %s box %s overlaps %s front %.1f" % (n, [round(v) for v in b], offs, b[1]))
                    print("     outline max r %.1f lim %.1f" % (max(math.hypot(x, y) for x, y in pts_of(g, st[g])), R - OUTLINE_MARGIN))
            break
        last_ok = (R, st); break
    if last_ok:
        json.dump({"R": last_ok[0], "state": last_ok[1], "centers": center, "nano_removed": not a.keep_nano}, open(a.out, "w"), indent=1)
        print("first R that fit:", last_ok[0], "->", a.out)

if __name__ == "__main__":
    main()
