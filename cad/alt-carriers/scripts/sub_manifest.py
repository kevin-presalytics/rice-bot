"""Write cad/alt-carriers/subassemblies.json: every solid (193) and every BOM item (P*, B*, H*) mapped to a subsystem.
Read-only on the model. Needs cad/out/alt-carriers/build/bom.json (run x_bom.py first). GUI or headless:
  python3 tools/fc.py cad/alt-carriers/scripts/sub_manifest.py
Assertions: every solid is assigned exactly once; every BOM item is covered and its split sums to its quantity.
"""
import builtins as _rb_b, os as _rb_o; RB_WT = getattr(_rb_b, "RB_WT", None) or _rb_o.environ["RB_WT"]   # worktree root, set by cad/scripts/regen.py
import os
exec(open(os.environ.get("RB_CARRIERS", RB_WT + "/cad/alt-carriers") + "/scripts/sub_lib.py").read())
import collections
doc = getdoc()
BOM = json.load(open(ROOT + "/../out/alt-carriers/build/bom.json"))
exec(open(ROOT + "/scripts/bom_items_sl.py").read())          # BOUGHT, HARDWARE (needs doc)

# ---- solids
C = comps(doc)
solids = {}; guessed = []
for key, holder, shp in C:
    base = key.split("@")[0]
    sub, g = rule(holder if holder.startswith("DriveUnit") else base)
    assert sub, "unassigned solid " + key
    assert key not in solids, "duplicate solid " + key
    solids[key] = {"subsystem": sub, "holder": holder, "guessed": bool(g)}
    if g: guessed.append(key)
assert len(solids) == len(C) == 193, len(solids)
# a top-level object (what a Link in the subsystem Part points at) must sit in one subsystem
objects = {}
for key, v in solids.items():
    prev = objects.setdefault(v["holder"], v["subsystem"])
    assert prev == v["subsystem"], "top-level object %s spans subsystems" % v["holder"]

# ---- BOM
obj_sub = lambda n: solids[n]["subsystem"]
bom = {}
for r in BOM["rows"]:
    it, nm, qty, kind = r[0], r[1], int(r[2]), r[3]
    assert it not in bom, "duplicate BOM item " + it
    split, g, why, lot = {}, False, "", 0
    if kind == "printed":
        s = obj_sub(nm); split = {s: qty}; g = solids[nm]["guessed"]
    elif it[0] == "H":
        split = dict(HW_SPLIT[it]); g = it in HW_GUESS
        why = "split by joint, from the BOM note"
    else:
        row = [b for b in BOUGHT if b[0] == it][0]
        objs = row[5]
        if objs:
            cnt = collections.Counter(obj_sub(o) for o in objs)
            for s, n in cnt.items():
                q = qty * n / len(objs)
                if abs(q - round(q)) > 1e-9:      # a lot item (BOM qty 1 for many modeled pieces): split counts the modeled pieces
                    split = dict(cnt); lot = len(objs); break
                split[s] = int(round(q))
            g = any(solids[o]["guessed"] for o in objs)
        else:
            s, g, why = BOM_UNMODELED[it]; split = {s: qty}; g = bool(g)
    assert sum(split.values()) == (lot or qty), (it, split, qty)
    assert all(s in NAME for s in split), (it, split)
    primary = max(split, key=lambda s: (split[s], -[c for c, f, n in SUBS].index(s)))
    bom[it] = {"name": nm, "qty": qty, "kind": kind, "primary": primary, "split": split, "guessed": bool(g or (len(split) > 1 and it[0] == "H" and it in HW_GUESS)), "note": why}
    if len(split) > 1: bom[it]["shared"] = True
    if lot: bom[it]["lot_pieces"] = lot; bom[it]["note"] = "lot item: split counts the %d modeled pieces" % lot
    bom[it]["mass_total_g"] = float(r[6])
    bom[it]["mass_each_g"] = float(r[5])
assert all(it in bom for it in [b[0] for b in BOUGHT + HARDWARE]), [b[0] for b in BOUGHT + HARDWARE if b[0] not in bom]
assert set(bom) == set(r[0] for r in BOM["rows"])
# every solid referenced by exactly one BOM item (printed by name, bought/hardware by objs); report solids no BOM item points at
ref = collections.Counter()
for it, b in bom.items():
    if b["kind"] == "printed": ref[b["name"]] += 1
for b in BOUGHT + HARDWARE:
    for o in b[5]: ref[o] += 1
dup = [k for k, n in ref.items() if n > 1]
assert not dup, dup
unref = sorted(k for k in solids if k.split("@")[0] not in ref and not k.startswith(("Wheel_L@", "Encoder_L@", "MotorCan_L@", "Gearbox_L@", "Shaft_L@", "Hub_L@", "GearboxScrewHead")))
print("solids with no BOM item pointing at them (check):", unref)

# ---- keep-outs
ko = {}
for o in doc.KeepOuts.Group[:]:
    pass
def walk_ko(g):
    for o in g.Group:
        if o.TypeId == "App::DocumentObjectGroup": walk_ko(o)
        else: ko[o.Name] = None
walk_ko(doc.KeepOuts)
for k in ko:
    hit = [s for p, s in KO_RULES if fnmatch.fnmatch(k, p)]
    assert hit, "keep-out with no owner: " + k
    ko[k] = hit[0]

# ---- summary
summ = {}
for c, f, n in SUBS:
    ss = [k for k, v in solids.items() if v["subsystem"] == c]
    pr = [i for i, b in bom.items() if b["kind"] == "printed" and b["primary"] == c]
    bi = [i for i, b in bom.items() if i[0] == "B" and c in b["split"]]
    hi = [i for i, b in bom.items() if i[0] == "H" and c in b["split"]]
    mass = 0.0
    for r in BOM["rows"]:
        b = bom[r[0]]
        mass += b["mass_each_g"] * b["split"].get(c, 0) if "lot_pieces" in b else b["mass_total_g"] * b["split"].get(c, 0) / sum(b["split"].values())
    summ[c] = {"name": n, "solids": len(ss), "printed": len(pr), "bought_items": len(bi), "hardware_items": len(hi), "mass_g": round(mass, 1)}
assert sum(s["solids"] for s in summ.values()) == 193
assert sum(s["printed"] for s in summ.values()) == 47
tot = sum(s["mass_g"] for s in summ.values())
lot_extra = sum(b["mass_each_g"] * b["lot_pieces"] - b["mass_total_g"] for b in bom.values() if "lot_pieces" in b)
assert abs(tot - (BOM["total"] + lot_extra)) < 1.0, (tot, BOM["total"], lot_extra)   # lot items (B51, B53, B55..): BOM counts one piece, packages count every modeled piece
print("lot items: BOM total %.1f + %.1f g for every modeled piece = %.1f (physics report 3189)" % (BOM["total"], lot_extra, tot))
out = {"model": "cad/alt-carriers/rice-bot-carriers.FCStd", "date": TODAY,
       "note": "Generated by scripts/sub_manifest.py; rules in scripts/sub_lib.py. 'guessed' = the owner's list did not name the part.",
       "subsystems": {c: {"name": n, "folder": f, "drawing_prefix": "RB-" + c} for c, f, n in SUBS},
       "summary": summ, "objects": objects, "solids": solids, "bom": bom, "keepouts": ko,
       "guessed_solids": sorted(guessed),
       "guessed_bom": sorted(i for i, b in bom.items() if b["guessed"])}
json.dump(out, open(ROOT + "/subassemblies.json", "w"), indent=1)
for c, s in summ.items(): print(c, s)
print("guessed solids", len(guessed), "guessed BOM", out["guessed_bom"], "mass sum %.1f vs BOM %.1f" % (tot, BOM["total"]))
