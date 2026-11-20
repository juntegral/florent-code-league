#!/usr/bin/env python3
"""Heal-spot denial (a finding of the deep read D3, counted after it): for every HIT episode of exchange.py (version 9:
episodes_v10.jsonl; version 5: experiments/2026-11-21-homecut-why/episodes.jsonl), at its first round, the orthogonal
neighbours of the hit tile that a builder can stand on (graphfeat bot_passable: empty, conveyor, splitter or mine,
doc:960-984) and that no enemy bot occupies ("free spots"; a heal reaches orthogonal tiles only, doc:1028). Then, over
the reachable, sensed k=1 episodes (calc.py's definitions), the share healed by the number of free spots.
  python3 -I experiments/2026-11-21-v10-server/stand_check.py > stand_check.txt"""
import json
import multiprocessing as mp
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WHY = os.path.join(ROOT, "experiments", "2026-11-21-homecut-why")
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
import scene_server  # noqa: E402
HIT_DMG = 2
HP = {"conveyor": 20, "harvester": 30, "barrier": 30, "spike": 40, "builder": 40}


def reach(e):            # = experiments/2026-11-21-homecut-selection/calc.py:70-73
    k = max(1, e.get("max_per_round") or 1)
    return e["walk"] is not None and e["walk"] + 1 <= HP[e["kind"] if e["kind"] in HP else "conveyor"] // (k * HIT_DMG)


def sensed(e):           # = calc.py sensed()
    return bool(e.get("core_sees") or e.get("builder_sees_first"))

G = rr.G
N4 = ((0, -1), (1, 0), (0, 1), (-1, 0))


def one(args):
    g, eps = args
    path = rr.open_game(g)
    want = defaultdict(list)
    for e in eps:
        want[e["first"]].append(e)
    them = rr.other(g["us"])
    out = []
    for st in G.iter_states(path):
        if st.r not in want:
            continue
        occ = set((b["x"], b["y"]) for b in st.bots[them])
        for e in want[st.r]:
            t = tuple(e["tile"])
            spots = [(t[0] + dx, t[1] + dy) for dx, dy in N4 if st.bot_passable(t[0] + dx, t[1] + dy)]
            free = [p for p in spots if p not in occ]
            out.append({"gid": g["gid"], "tile": list(t), "first": e["first"], "spots": len(spots), "free": len(free),
                        "heals": e["heals"], "killed": e["killed"], "rs": reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e),
                        "opponent": e["opponent"]})
    return out


def run(name, eps_path, games):
    eps = [json.loads(l) for l in open(eps_path) if l.strip()]
    byg = defaultdict(list)
    for e in eps:
        if e["type"] == "HIT":
            byg[e["gid"]].append(e)
    todo = [(g, byg[g["gid"]]) for g in games if g["gid"] in byg]
    with mp.Pool(2) as pool:
        res = [x for r in pool.map(one, todo, chunksize=2) for x in r]
    rs = [x for x in res if x["rs"]]
    print("%s: HIT episodes %d; reachable, sensed k=1 %d" % (name, len(res), len(rs)))
    for f in (0, 1, 2, 3):
        c = [x for x in rs if min(x["free"], 3) == f]
        print("   free spots %s: %3d episodes, healed %3d (%.2f), killed %3d" % (
            f if f < 3 else "3+", len(c), sum(1 for x in c if x["heals"]), sum(1 for x in c if x["heals"]) / max(1, len(c)),
            sum(1 for x in c if x["killed"])))
    occ = [x for x in rs if x["spots"] > x["free"]]
    print("   episodes where the attacker (or another enemy bot) stands on a spot: %d; of them free spots 0: %d" % (
        len(occ), sum(1 for x in occ if x["free"] == 0)))
    return res


def main():
    allg = scene_server.games()
    v10 = [g for g in allg if g["version"] == 9 and g["map"] != "oresund"]
    v4d = [g for g in allg if g["version"] == 5 and g["map"] != "oresund"]
    r9 = run("v10 (version 9)", os.path.join(HERE, "episodes_v10.jsonl"), v10)
    run("v4d (version 5, baseline)", os.path.join(WHY, "episodes.jsonl"), v4d)
    print("v10 episodes with 0 free spots (reachable, sensed k=1): %s" % [
        (x["opponent"][:9], x["gid"][:8] + x["gid"][-2:], x["tile"], x["first"], x["heals"], x["killed"]) for x in r9
        if x["rs"] and x["free"] == 0][:20])


if __name__ == "__main__":
    main()
