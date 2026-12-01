#!/usr/bin/env python3
"""v102 (docs/build-v102-mine-cuts-2026-12-01.md): per (map, our seat, tile) evidence of OUR mines in our server games,
with the list each tile comes from in the CURRENT bots/v15/mapcfg.py.

Columns (counted from the decode cache of tools/minelist.py, server version >= --minv, replay present):
  src      the MAPCFG list the tile is in now: L land.mines, C choke.mines, R land.ring "m", A antilau.mode land.mines,
           - none (a dynamic mine: chain.ring "mine", cover / K1 / M1 ring mines, mines.react)
  g        games where we laid a mine there;  laid  mines laid there;  re  re-lays (laid - g)
  k        enemy builders killed by those mines (mine events, victim of the other team);  kg  games with a kill there
  ti       laid x 6 (base cost; the scaled cost is higher, so a lower bound)
  r1       median round of the first lay in a game
  step     % of games on that map+seat where NO mine was laid on the tile but one of OUR builders stood on it (our route)
  ore      1 when an orthogonal neighbour is an ore tile (harvester / its output side)
  python3 -I audit102.py MAP [MAP ...] [--minv 55] [--all] [--json OUT]"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import minelist  # noqa: E402
import arch_data  # noqa: E402  (bots/arch via minelist)
import mapcfg  # noqa: E402


def lists(m):
    """{(core x, core y): {(x, y): src}} for the map's current lists."""
    out = collections.defaultdict(dict)
    cfg = mapcfg.MAPCFG.get(m, {})

    def add(v, src):
        if not v:
            return
        for e in v[1:]:
            for t in e[1]:
                if len(t) > 2 and t[2] not in ("m",) and src != "R":
                    continue          # a barrier / spike entry of land.mines, or a choke gate tile
                if src == "R" and (len(t) < 3 or t[2] != "m"):
                    continue
                out[tuple(e[0])].setdefault((t[0], t[1]), src)
    add(cfg.get("land.mines"), "L")
    add(cfg.get("choke.mines"), "C")
    add(cfg.get("land.ring"), "R")
    for k, v in cfg.get("antilau.mode") or ():
        if k == "land.mines":
            add(v, "A")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("maps", nargs="+")
    ap.add_argument("--minv", type=int, default=55)
    ap.add_argument("--all", action="store_true", help="also tiles in no list (dynamic mines), laid >= 10")
    ap.add_argument("--json")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    seen, todo = set(), []
    for r in rows:
        if r.get("map") in a.maps and (r.get("ver") or 0) >= a.minv and r["gid"] not in seen:
            p = os.path.join(minelist.REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
            if os.path.exists(p):
                seen.add(r["gid"])
                todo.append((r, p))
    J = {}
    for m in a.maps:
        md = arch_data.MAPS[m]
        rws = md["rows"]
        H, W = len(rws), len(rws[0])
        L = lists(m)
        for si, seat in enumerate("AB"):
            core = tuple(md["cores"][si])
            lst = L.get(core, {})
            laid, games, kills, kgames, r1 = (collections.Counter(), collections.defaultdict(set), collections.Counter(),
                                              collections.defaultdict(set), collections.defaultdict(list))
            stepg = collections.Counter()
            ng = 0
            gl = []
            for r, p in todo:
                if r["map"] != m or r["seat"] != seat:
                    continue
                d = minelist.load((p, minelist.CACHE))
                if "err" in d:
                    continue
                ng += 1
                ids, first = {}, {}
                for e in d["events"]:
                    if e[1] == "place" and e[3] == seat and e[4] == "mine":
                        t = (e[5], e[6])
                        ids[e[2]] = t
                        laid[t] += 1
                        games[t].add(r["gid"])
                        first.setdefault(t, e[0])
                for t, rr in first.items():
                    r1[t].append(rr)
                team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
                for e in d["events"]:
                    if e[1] == "mine" and e[2] in ids and team.get(e[3]) not in (None, seat):
                        kills[ids[e[2]]] += 1
                        kgames[ids[e[2]]].add(r["gid"])
                stood = set()
                for lf in d["lifetimes"]:
                    if lf["team"] == seat:
                        stood.add((lf["x"], lf["y"]))
                        for q in lf.get("path") or ():
                            stood.add((q[1], q[2]))
                for t in stood:
                    if t not in first:
                        stepg[t] += 1
                gl.append(first)
            if not ng:
                continue
            tiles = set(lst)
            if a.all:
                tiles |= {t for t in laid if laid[t] >= 10}
            tl, tk = sum(laid.values()), sum(kills.values())
            print("== %s %s core %s: %d games, %d mines laid (%.1f/game), %d kills (%.1f%%); listed tiles %d" % (
                m, seat, core, ng, tl, tl / ng, tk, 100.0 * tk / max(1, tl), len(lst)))
            print("   %-9s %3s %4s %5s %4s %3s %3s %6s %5s %5s %3s" % ("tile", "src", "g", "laid", "re", "k", "kg", "ti", "r1",
                                                                       "step%", "ore"))
            out = {}
            for t in sorted(tiles, key=lambda t: (lst.get(t, "~"), -laid[t])):
                nolay = ng - len(games[t])
                st = 100.0 * stepg[t] / nolay if nolay else 0.0
                ore = int(any(0 <= t[0] + dx < W and 0 <= t[1] + dy < H and str(rws[t[1] + dy][t[0] + dx]) in ("2", "3", "4")
                              for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
                med = sorted(r1[t])[len(r1[t]) // 2] if r1[t] else -1
                print("   %-9s %3s %4d %5d %4d %3d %3d %6d %5d %5.0f %3d" % (
                    "%d,%d" % t, lst.get(t, "-"), len(games[t]), laid[t], laid[t] - len(games[t]), kills[t],
                    len(kgames[t]), 6 * laid[t], med, st, ore))
                out["%d,%d" % t] = {"src": lst.get(t, "-"), "g": len(games[t]), "laid": laid[t], "k": kills[t],
                                    "kg": len(kgames[t]), "r1": med, "step": round(st, 1), "ore": ore}
            J["%s_%s" % (m, seat)] = {"games": ng, "laid": tl, "kills": tk, "tiles": out}
    if a.json:
        json.dump(J, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
