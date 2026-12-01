"""Fixed expansion order per (map, top team): python3 -I profile.py [MAP TEAM]
Canonical frame: the top team is replay side A (its core at the map's core A); a side-B game is mapped through the map
symmetry. Per tile: in how many games the team built a harvester / conveyor / splitter there (by r300), first-build round
quantiles, the stacks that left the tile in r<200 (distribute_resources moves, one move = one stack), and whether the
tile fed the core (entrance). Writes profiles.json; with MAP TEAM prints that cell."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import HERE, MAPS, TEAMS, SINCE, load, sym, q, med

games, ext = load()
geo = {}
prof = {}
for mp in MAPS:
    rows_ = [g for g in games if g["map"] == mp and g["gid"] in ext and (g["done"] or "") >= SINCE]
    if not rows_:
        continue
    d0 = ext[rows_[0]["gid"]]
    nm, f, bad = sym(d0)
    geo[mp] = {"rows": d0["rows"], "cores": d0["cores"], "sym": nm, "sym_bad": bad}
    for tm in TEAMS:
        gs = [g for g in rows_ if g["team"] == tm]
        if not gs:
            continue
        tiles = collections.defaultdict(lambda: {"harvester": [], "conveyor": [], "splitter": [], "other": [],
                                                 "flow200": [], "flow100": [], "core_in200": [], "res": None, "games": set()})
        meta = []
        for g in gs:
            s = ext[g["gid"]]["sides"][g["side"]]
            tf = (lambda x, y: (x, y)) if g["side"] == "A" else f
            first = {}
            for r, kind, x, y, dr, res, _id in s["builds"]:
                t = tf(x, y)
                k = kind if kind in ("harvester", "conveyor", "splitter") else "other"
                if (t, k) not in first:
                    first[(t, k)] = r
                    if kind == "harvester":
                        tiles[t]["res"] = res
            for (t, k), r in first.items():
                tiles[t][k].append(r)
                tiles[t]["games"].add(g["gid"])
            for key, fl in s["flow"].items():
                x, y = map(int, key.split(","))
                t = tf(x, y)
                tiles[t]["flow200"].append(fl[1]); tiles[t]["flow100"].append(fl[0])
            for key, fl in s["core_in"].items():
                x, y = map(int, key.split(","))
                tiles[tf(x, y)]["core_in200"].append(fl[1])
            meta.append({"gid": g["gid"], "side": g["side"], "opp": g["opp"], "us": g["opp_us"], "won": g["won"], "done": g["done"]})
        n = len(gs)
        out = []
        for t, v in tiles.items():
            kinds = {k: len(v[k]) for k in ("harvester", "conveyor", "splitter", "other") if v[k]}
            eco = {k: v[k] for k in ("harvester", "conveyor", "splitter") if v[k]}
            if not eco:
                continue

            fr = []
            for k in eco:
                fr += v[k]
            out.append({"x": t[0], "y": t[1], "n": n, "kinds": kinds, "res": v["res"],
                        "rep": round(len({gid for gid in v["games"]}) / n, 3),
                        "r_harv": [q(v["harvester"], .25), med(v["harvester"]), q(v["harvester"], .75)] if v["harvester"] else None,
                        "r_eco": [q(fr, .25), med(fr), q(fr, .75)],
                        "flow200_sum": sum(v["flow200"]), "flow200_med": med(v["flow200"]),
                        "flow100_sum": sum(v["flow100"]),
                        "core_in200_sum": sum(v["core_in200"]), "core_in_games": len(v["core_in200"])})
        out.sort(key=lambda o: -o["flow200_sum"])
        prof["%s|%s" % (mp, tm)] = {"map": mp, "team": tm, "n": n, "n_us": sum(m["us"] for m in meta),
                                     "won": sum(m["won"] for m in meta), "games": meta, "tiles": out}
json.dump({"geo": geo, "prof": prof}, open(os.path.join(HERE, "profiles.json"), "w"))
if len(sys.argv) > 2:
    p = prof["%s|%s" % (sys.argv[1], sys.argv[2])]
    g = geo[sys.argv[1]]
    print(sys.argv[1], sys.argv[2], "n", p["n"], "vs us", p["n_us"], "won", p["won"], "sym", g["sym"], g["sym_bad"], "cores", g["cores"])
    print("harvesters (rep>=0.3):")
    for o in sorted([o for o in p["tiles"] if o["kinds"].get("harvester") and o["rep"] >= .3], key=lambda o: o["r_harv"][1]):
        print("  (%d,%d) %s rep %.2f r %s flow200 sum %d med %s core_in %d/%d" % (o["x"], o["y"], o["res"], o["kinds"]["harvester"] / p["n"], o["r_harv"], o["flow200_sum"], o["flow200_med"], o["core_in200_sum"], o["core_in_games"]))
    print("top flow belts:")
    for o in [o for o in p["tiles"] if not o["kinds"].get("harvester")][:15]:
        print("  (%d,%d) %s rep %.2f r %s flow200 sum %d core_in %d/%d" % (o["x"], o["y"], o["kinds"], o["rep"], o["r_eco"], o["flow200_sum"], o["core_in200_sum"], o["core_in_games"]))
else:
    for k, p in sorted(prof.items()):
        print(k, p["n"], p["n_us"], geo[p["map"]]["sym"], geo[p["map"]]["sym_bad"])
