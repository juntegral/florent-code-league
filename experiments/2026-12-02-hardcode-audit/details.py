"""Hardcode audit step 4: the checks a table row needs beyond analyze.py (same game records).
Usage: python3 -I experiments/2026-12-02-hardcode-audit/details.py GAMES_DIR OUT.json
- stock_r10: our titanium stock at r10 per map / seat (median), scripted seats against the rest (idle Ti while an
  order waits).
- snatch: enemy builders thrown by our launcher on the fano L tiles ((7,4) seat A, (11,6) seat B): an enemy builder's
  jump that starts within Chebyshev 1 of a live launcher of ours on that tile; died on landing (mine) or within 5 rounds.
- tile_fate: per listed tile of tjorn B (east edge, south edge, the (13,15) mine), lay rounds, fate, removal round,
  and our own conveyor / harvester on that tile before or after (the tile is on my own line).
- spiked_cost: mine lays that died to an adjacent enemy spike, per item (each lay >= 6 Ti before scale)."""
import collections
import glob
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import ITEMS, fate, structs, track, ours, theirs, won, opp_group  # noqa: E402

gd, out_p = sys.argv[1], sys.argv[2]
games = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(gd, "*.json")))]
res = {}

st = collections.defaultdict(list)
for g in games:
    s = dict((r, v) for r, v in g["stock"])
    st["%s.%s" % (g["map"], g["seat"])].append(s.get(10))
res["stock_r10_median"] = {k: statistics.median(v) for k, v in sorted(st.items())}

sn = collections.defaultdict(lambda: collections.Counter())
for g in games:
    if g["map"] != "fano":
        continue
    L = (7, 4) if g["seat"] == "A" else (11, 6)
    us, them = ours(g), theirs(g)
    lau = [e for e in structs(g, us, {"launcher"}) if (e["x"], e["y"]) == L]
    c = sn["fano.%s" % g["seat"]]
    c["games"] += 1
    if lau:
        c["launcher_games"] += 1
    for b in g["ents"]:
        if b["t"] != them or b["k"] != "builder_bot":
            continue
        tr = track(b)
        for (r0, x0, y0), (r1, x1, y1) in zip(tr, tr[1:]):
            if abs(x1 - x0) + abs(y1 - y0) > 1 and any(
                    max(abs(x0 - l["x"]), abs(y0 - l["y"])) <= 1 and l["b"] < r1 and (l["d"] is None or l["d"] >= r1 - 1)
                    for l in lau):
                c["thrown"] += 1
                if b["d"] is not None and b["d"] <= r1 + 5:
                    c["thrown_died5"] += 1
                c["opp:" + opp_group(g["opp"])] += 1
res["snatch"] = {k: dict(v) for k, v in sn.items()}

tf = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.Counter()))
for g in games:
    if g["map"] != "tjorn" or g["seat"] != "B":
        continue
    us = ours(g)
    for e in structs(g, us, {"mine"}):
        t = (e["x"], e["y"])
        if t not in ((21, 3), (21, 5), (21, 7), (20, 8), (19, 8), (21, 10), (21, 12), (14, 17), (12, 17), (19, 17), (13, 15)):
            continue
        key = "%d,%d" % t
        c = tf[key][opp_group(g["opp"])]
        c["lays"] += 1
        c["fate:" + fate(g, e)] += 1
        later = [o for o in structs(g, us, {"conveyor", "harvester", "splitter"}) if (o["x"], o["y"]) == t]
        if later:
            c["own_line_on_tile"] += 1
    for t in ((21, 3), (21, 5), (21, 7), (20, 8), (19, 8), (21, 10), (21, 12)):
        own = [o for o in structs(g, us, {"conveyor", "harvester", "splitter"}) if (o["x"], o["y"]) == t]
        if own:
            tf["%d,%d" % t]["ALL"]["games_own_line"] += 1
res["tjorn_B_tiles"] = {k: {o: dict(c) for o, c in v.items()} for k, v in tf.items()}

# tjorn B (21,3): first own building on the tile vs the mine's life
t21 = []
for g in games:
    if g["map"] == "tjorn" and g["seat"] == "B":
        us = ours(g)
        ms = sorted((e["b"], e["d"], fate(g, e)) for e in structs(g, us, {"mine"}) if (e["x"], e["y"]) == (21, 3))
        own = sorted((o["b"], o["k"]) for o in structs(g, us) if (o["x"], o["y"]) == (21, 3) and o["k"] != "mine")
        t21.append({"gid": g["gid"], "opp": g["opp"], "W": won(g), "mines": ms[:4], "own": own[:3]})
res["tjorn_B_21_3"] = t21

sc = {}
for it in ITEMS:
    if it["kind"] not in ("mine", "any"):
        continue
    n = 0
    for g in games:
        if g["map"] == it["map"] and g["seat"] == it["seat"] and g["version"] >= it["v0"]:
            us = ours(g)
            for e in structs(g, us, {"mine"}):
                if (e["x"], e["y"]) in set(it["tiles"]) and it["w"][0] <= e["b"] <= it["w"][1] and fate(g, e) == "spiked":
                    n += 1
    sc[it["id"]] = n
res["spiked_lays"] = sc
json.dump(res, open(out_p, "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "tjorn_B_21_3"}, indent=0)[:6000])
for x in t21:
    print(x)

# sognefjord throw.raid (hop): our builders landed on the enemy side, our spikes there, landed raiders dead <= 10 rounds
from analyze import landings  # noqa: E402
rd = collections.defaultdict(lambda: collections.Counter())
for g in games:
    if g["map"] != "sognefjord":
        continue
    us = ours(g)
    side = (lambda x: x >= 19) if g["seat"] == "A" else (lambda x: x <= 16)
    c = rd["sognefjord.%s:%s" % (g["seat"], opp_group(g["opp"]))]
    c["games"] += 1
    ls = [l for l in landings(g, us, 1000) if side(l[1])]
    c["landings"] += len(ls)
    if ls:
        c["landed_games"] += 1
    c["enemy_side_spikes"] += sum(1 for e in structs(g, us, {"spike"}) if side(e["x"]))
    for b in g["ents"]:
        if b["t"] == us and b["k"] == "builder_bot":
            tr = track(b)
            for (r0, x0, y0), (r1, x1, y1) in zip(tr, tr[1:]):
                if abs(x1 - x0) + abs(y1 - y0) > 1 and side(x1):
                    if b["d"] is not None and b["d"] <= r1 + 10:
                        c["landed_dead10"] += 1
                    break
res["sognefjord_raid"] = {k: dict(v) for k, v in sorted(rd.items())}
json.dump(res, open(out_p, "w"), indent=1)
for k, v in res["sognefjord_raid"].items():
    print(k, v)
