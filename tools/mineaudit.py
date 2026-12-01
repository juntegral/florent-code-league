#!/usr/bin/env python3
"""tools/mineaudit.py (v97, docs/build-v97-mine-doctrine-2026-12-01.md): per-tile evidence of OUR mines in our server games.
For each (map, our seat, tile): games where we laid a mine there, mines laid, enemy builders killed on it (mine events
whose victim is an enemy builder; thrown = it arrived by a >= 2-tile move), and the kill rate per mine. Uses the decode
cache of tools/minelist.py (same games: server version >= --minv with a replay).
  python3 -I tools/mineaudit.py MAP [MAP ...] [--minv 55] [--top 15] [--json OUT]"""
import argparse
import collections
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import minelist  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("maps", nargs="+")
    ap.add_argument("--minv", type=int, default=55)
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--json")
    ap.add_argument("--par", type=int, default=3)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(os.path.join(minelist.ROOT, "ops", "scoreboard_rows.jsonl"))]
    todo, seen = [], set()
    for r in rows:
        if r.get("map") in a.maps and (r.get("ver") or 0) >= a.minv and r["gid"] not in seen:
            p = os.path.join(minelist.REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
            if os.path.exists(p):
                seen.add(r["gid"])
                todo.append((r, p))
    os.makedirs(minelist.CACHE, exist_ok=True)
    with Pool(a.par) as P:
        ds = P.map(minelist.load, [(p, minelist.CACHE) for _, p in todo])
    out = {}
    for m in a.maps:
        for seat in "AB":
            laid = collections.Counter()
            games = collections.defaultdict(set)
            kills = collections.Counter()
            killteams = collections.defaultdict(collections.Counter)
            ng = 0
            for (r, _), d in zip(todo, ds):
                if r["map"] != m or r["seat"] != seat or "err" in d:
                    continue
                ng += 1
                ids = {}
                for e in d["events"]:
                    if e[1] == "place" and e[3] == seat and e[4] == "mine":
                        ids[e[2]] = (e[5], e[6])
                        laid[(e[5], e[6])] += 1
                        games[(e[5], e[6])].add(r["gid"])
                team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
                for e in d["events"]:
                    if e[1] == "mine" and e[2] in ids and team.get(e[3]) not in (None, seat):
                        kills[ids[e[2]]] += 1
                        killteams[ids[e[2]]][r["opp"][:8]] += 1
            if not ng:
                continue
            tl, tk = sum(laid.values()), sum(kills.values())
            print("== %s %s: %d games, %d mines laid, %d enemy builders killed (%.1f%% per mine)" % (
                m, seat, ng, tl, tk, 100.0 * tk / max(1, tl)))
            rowsx = sorted(laid, key=lambda t: (-kills[t], -laid[t]))
            for t in rowsx[:a.top]:
                print("   %-9s games %3d laid %4d kills %3d  %s" % (t, len(games[t]), laid[t], kills[t], dict(killteams[t])))
            waste = [t for t in laid if kills[t] == 0 and laid[t] >= 5]
            print("   zero-kill tiles laid >= 5 times: %d tiles, %d mines: %s" % (
                len(waste), sum(laid[t] for t in waste), sorted(waste, key=lambda t: -laid[t])[:12]))
            out["%s_%s" % (m, seat)] = {"games": ng, "laid": tl, "kills": tk,
                                        "tiles": {"%d,%d" % t: [len(games[t]), laid[t], kills[t]] for t in laid}}
    if a.json:
        json.dump(out, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
