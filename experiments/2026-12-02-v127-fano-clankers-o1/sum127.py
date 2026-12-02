#!/usr/bin/env python3
"""v127 paired summary (us W/L): rows of RES.jsonl (run126.py output) grouped by (opponent, map, seat); per arm the wins,
the flips against BASE on the same seed, the games identical to BASE (winner, rounds, both Ti), and from the kept
replays (SCRATCH/rep): Ti collected us/them r100 / r200 / r300, our harvesters standing r150, enemy builders born by r4
dead by r60 (the early raiders), enemy spikes on my half by r60, my launchers built by r40.
  python3 -I sum127.py SCRATCH RES.jsonl BASE [ARM ...] [--md]"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

S, res, base = sys.argv[1], sys.argv[2], sys.argv[3]
arms = [a for a in sys.argv[4:] if not a.startswith("--")]
_cache = {}


def rep_path(row):
    return os.path.join(S, "rep", "%s_%s_%s_%s_%s.replay26" % (row["us"], row["opp"].replace(":", "_"), row["map"],
                                                               row["seat"], row["seed"]))


def feats(row):
    p = rep_path(row)
    if p in _cache:
        return _cache[p]
    if not os.path.exists(p):
        _cache[p] = None
        return None
    d = D.decode(p, with_entities=True)
    us = row["seat"]
    th = "B" if us == "A" else "A"
    rs = d["rounds"]
    n = len(rs)
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    C, E = cores[us], cores[th]

    def ti(r, t):
        return rs[min(r, n - 1)][t]["titanium_collected"]

    def mine_half(x, y):
        return abs(x - C[0]) + abs(y - C[1]) < abs(x - E[0]) + abs(y - E[1])

    lt = d["lifetimes"]
    hv150 = sum(1 for l in lt if l["team"] == us and l["kind"] == "harvester" and l["born"] <= 150 and
                (l["died"] is None or l["died"] > 150))
    early = sorted(l["died"] for l in lt if l["team"] == th and l["kind"] == "builder_bot" and l["born"] <= 4 and
                   l["died"] is not None and l["died"] <= 60)
    sp60 = sum(1 for l in lt if l["team"] == th and l["kind"] == "spike" and l["born"] <= 60 and mine_half(l["x"], l["y"]))
    lau = sorted((l["born"], l["x"], l["y"]) for l in lt if l["team"] == us and l["kind"] == "launcher" and l["born"] <= 40)
    f = {"t100": (ti(100, us), ti(100, th)), "t200": (ti(200, us), ti(200, th)), "t300": (ti(300, us), ti(300, th)),
         "hv150": hv150, "early": early, "sp60": sp60, "lau": lau}
    _cache[p] = f
    return f


rows = [json.loads(l) for l in open(res)]
by = defaultdict(dict)
for r in rows:
    by[(r["opp"], r["map"], r["seat"])].setdefault(r["us"], {})[r["seed"]] = r
md = "--md" in sys.argv
if md:
    print("| opp | map seat | arm | seeds | W | L->W | W->L | same | Ti r100 us/them | r200 · r300 us/them | harv r150 | early raiders dead<=r60 | foe spikes my half <=r60 | my launchers <=r40 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for key in sorted(by):
    g = by[key]
    if base not in g:
        continue
    for arm in [base] + arms:
        if arm not in g:
            continue
        seeds = sorted(s for s in g[arm] if s in g[base])
        if not seeds:
            continue
        w = sum(1 for s in seeds if g[arm][s]["us_w"])
        lw = [s for s in seeds if g[arm][s]["us_w"] and not g[base][s]["us_w"]]
        wl = [s for s in seeds if not g[arm][s]["us_w"] and g[base][s]["us_w"]]
        same = sum(1 for s in seeds if all(g[arm][s][k] == g[base][s][k] for k in ("us_w", "turns", "us_ti", "op_ti")))
        fs = [feats(g[arm][s]) for s in seeds]
        fs = [f for f in fs if f]
        k = len(fs) or 1

        def av(name, i):
            return sum(f[name][i] for f in fs) / k

        t100 = "%d/%d" % (av("t100", 0), av("t100", 1))
        t300 = "%d/%d" % (av("t200", 0), av("t200", 1)) + " " + "%d/%d" % (av("t300", 0), av("t300", 1))
        hv = "%.1f" % (sum(f["hv150"] for f in fs) / k)
        er = "%d/%d" % (sum(1 for f in fs if f["early"]), len(fs))
        sp = "%.1f" % (sum(f["sp60"] for f in fs) / k)
        la = ";".join(sorted(set("r%d(%d,%d)" % x for f in fs for x in f["lau"])))[:60]
        if md:
            print("| %s | %s %s | %s | %s | %d/%d | %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (
                key[0], key[1], key[2], arm, "%d-%d" % (seeds[0], seeds[-1]), w, len(seeds), lw or "-", wl or "-",
                same, t100, t300, hv, er, sp, la))
        else:
            print("%-22s %s %s %-6s seeds %s W %d/%d L->W %s W->L %s same %d | Ti100 %s Ti200/300 %s hv150 %s early %s sp60 %s lau %s" % (
                key[0], key[1], key[2], arm, seeds, w, len(seeds), lw, wl, same, t100, t300, hv, er, sp, la))
