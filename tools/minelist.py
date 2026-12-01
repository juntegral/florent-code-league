#!/usr/bin/env python3
"""tools/minelist.py (v97, docs/build-v97-mine-doctrine-2026-12-01.md): per-(map, our seat) ordered mine lists from the
paths of the enemy builders that hurt us in our server games.

Why: a mine costs 6 Ti (x cost scale) and kills a builder outright on arrival (MINE_DAMAGE 40 = builder HP, _types.py;
doc: Mine — walking on, thrown onto or spawned onto). An intruder builds 57-173 Ti of structures on our half
(experiments/2026-12-01-v91-claim/intruders_summary.txt). A mine pays only where intruders step before they build, and
only if it is down before they arrive (a mine re-laid where nobody walks is waste).

What (all counted from decoded replays, nothing guessed):
  games     our server games (ops/scoreboard_rows.jsonl, server version >= --minv) on MAP with a replay; replays are
            decoded once and cached (--cache).
  our half  tiles closer (squared distance) to our core's centre than to the enemy core's centre.
  intruder  an enemy builder that made a build action on our half by r --rmax (any building: spike, sentinel, barrier,
            launcher, conveyor, harvester ...), in a game we lost. Its approach = the tiles it stood on on our half
            (its landing tile when thrown, its spawn tile is never ours) up to its first such build.
  excluded  walls, ore tiles (harvester tiles), and tiles where a building of ours (not a mine) stood by r400 in at least
            --own of our games on that map and seat (our own lines and build tiles: a conveyor would be built over the
            mine, R-MIN-09, or the mine would block nothing).
  choice    greedy cover: repeatedly the tile on the most not-yet-covered lost GAMES' intruder approaches (ties: the
            earlier median first-visit round), until --k tiles or no tile covers >= --min games. Each tile's deadline =
            the 20th percentile of the first-visit rounds it covers, minus 1. The list is ordered by deadline.
  reach     walking steps from our core's spawn ring to the nearest orthogonal neighbour of the tile (static map, no
            buildings): a builder born at r0 can lay it at round reach + 1; "late" marks a deadline it cannot meet.
Output: one block per (map, seat): tiles with games covered / deadline / reach / teams, and a land.mines seat entry.
  python3 -I tools/minelist.py MAP [MAP ...] [--seat A|B] [--minv 55] [--rmax 300] [--k 6] [--min 2] [--own 0.15]
                               [--json OUT] [--cache DIR]"""
import argparse
import collections
import json
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "bots", "arch"))
import decode  # noqa: E402
import arch_data  # noqa: E402

REP = os.environ.get("FLORENT_REPLAYS", "/tmp/claude-0/-home-user-florent-code-league/"
                     "f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays")
CACHE = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/minelist"


def load(args):
    path, cache = args
    cp = os.path.join(cache, os.path.basename(path) + ".ml.json")
    if os.path.exists(cp):
        return json.load(open(cp))
    try:
        d = decode.decode(path, with_entities=True)
    except Exception as e:  # a broken replay is skipped, not guessed
        return {"err": repr(e)[:200]}
    keep = {"events": [e for e in d["events"] if e[1] in ("place", "build_action", "mine")],
            "lifetimes": [{k: lf.get(k) for k in ("id", "team", "kind", "born", "died", "x", "y", "path")}
                          for lf in d["lifetimes"] if lf["kind"] == "builder_bot"],
            "winner": d["result"].get("winner"), "turns": d["result"].get("turns")}
    json.dump(keep, open(cp, "w"))
    return keep


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * (len(v) - 1) + 0.5))]


def cell(m, seat, games, a):
    md = arch_data.MAPS[m]
    rows = md["rows"]
    H, W = len(rows), len(rows[0])
    cores = md["cores"]
    me, en = cores[0 if seat == "A" else 1], cores[1 if seat == "A" else 0]
    cm, ce = (me[0] + 0.5, me[1] + 0.5), (en[0] + 0.5, en[1] + 0.5)

    def ours(x, y):
        return (x - cm[0]) ** 2 + (y - cm[1]) ** 2 < (x - ce[0]) ** 2 + (y - ce[1]) ** 2

    def env(x, y):
        return str(rows[y][x])
    e = "B" if seat == "A" else "A"
    own = collections.Counter()
    ng = 0
    intr = []          # (game index, builder id, [(round, x, y) approach], team)
    lost = set()
    for gi, (r, d) in enumerate(games):
        ng += 1
        tiles = set()
        for ev in d["events"]:
            if ev[1] == "place" and ev[3] == seat and ev[0] <= 400 and ev[4] not in ("builder_bot", "mine", "core"):
                tiles.add((ev[5], ev[6]))
        own.update(tiles)
        if r["result"] != 0.0:
            continue
        lost.add(gi)
        first_build = {}
        for ev in d["events"]:
            if ev[1] == "build_action" and ev[3] == e and ev[0] <= a.rmax and len(ev) >= 8 and ours(ev[6], ev[7]):
                first_build.setdefault(ev[2], ev[0])
        for lf in d["lifetimes"]:
            if lf["team"] != e or lf["id"] not in first_build:
                continue
            fb = first_build[lf["id"]]
            ap = []
            for (R, x, y) in [[lf["born"], lf["x"], lf["y"]]] + (lf.get("path") or []):
                if R > fb:
                    break
                if ours(x, y):
                    ap.append((R, x, y))
            if ap:
                intr.append((gi, lf["id"], ap, r["opp"]))
    limit = a.own * ng
    cand = collections.defaultdict(list)   # tile -> [(intruder index, first round)]
    for ii, (gi, bid, ap, opp) in enumerate(intr):
        seen = {}
        for (R, x, y) in ap:
            if (x, y) not in seen:
                seen[(x, y)] = R
        for t, R in seen.items():
            if env(*t) in ("1", "2", "3") or own[t] > limit:
                continue
            cand[t].append((ii, R))
    # spawn ring of my core (2x2 at me) and walking distance from it
    ring = [(me[0] + dx, me[1] + dy) for dx in range(-1, 3) for dy in range(-1, 3) if not (0 <= dx <= 1 and 0 <= dy <= 1)]
    ok = lambda x, y: 0 <= x < W and 0 <= y < H and env(x, y) not in ("1", "5") and not (me[0] <= x <= me[0] + 1 and me[1] <= y <= me[1] + 1)
    dist = {}
    fr = [t for t in ring if ok(*t)]
    for t in fr:
        dist[t] = 0
    while fr:
        nf = []
        for (x, y) in fr:
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if ok(*n) and n not in dist:
                    dist[n] = dist[(x, y)] + 1
                    nf.append(n)
        fr = nf
    covered_g = set()
    covered_i = set()
    picks = []
    while len(picks) < a.k:
        best = None
        for t, v in cand.items():
            if t in [p["tile"] for p in picks]:
                continue
            new = [(ii, R) for ii, R in v if ii not in covered_i]
            gs = {intr[ii][0] for ii, _ in new} - covered_g
            if len(gs) < a.min:
                continue
            rs = [R for _, R in new]
            key = (len(gs), -pct(rs, 0.5))
            if best is None or key > best[0]:
                best = (key, t, new, gs)
        if best is None:
            break
        _, t, new, gs = best
        rs = [R for _, R in new]
        nb = [dist.get(n) for n in ((t[0] + 1, t[1]), (t[0] - 1, t[1]), (t[0], t[1] + 1), (t[0], t[1] - 1)) if dist.get(n) is not None]
        reach = (min(nb) + 1) if nb else None
        dl = pct(rs, 0.2) - 1
        picks.append({"tile": t, "games": len(gs), "intruders": len(new), "first": min(rs), "deadline": dl,
                      "median": pct(rs, 0.5), "reach": reach, "late": reach is None or reach > dl, "own": own[t],
                      "teams": dict(collections.Counter(intr[ii][3][:8] for ii, _ in new))})
        covered_g |= gs
        covered_i |= {ii for ii, _ in new}
    picks.sort(key=lambda p: p["deadline"])
    return {"map": m, "seat": seat, "core": list(me), "games": ng, "lost": len(lost), "intruders": len(intr),
            "lost_with_intruder": len({i[0] for i in intr}), "covered_games": len(covered_g), "picks": picks}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("maps", nargs="+")
    ap.add_argument("--seat", choices=("A", "B"))
    ap.add_argument("--minv", type=int, default=55)
    ap.add_argument("--rmax", type=int, default=300)
    ap.add_argument("--k", type=int, default=6)
    ap.add_argument("--min", type=int, default=2)
    ap.add_argument("--own", type=float, default=0.15)
    ap.add_argument("--json")
    ap.add_argument("--cache", default=CACHE)
    ap.add_argument("--par", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    todo, seen = [], set()
    for r in rows:
        if r.get("map") in a.maps and (r.get("ver") or 0) >= a.minv and r["gid"] not in seen and (not a.seat or r["seat"] == a.seat):
            p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
            if os.path.exists(p):
                seen.add(r["gid"])
                todo.append((r, p))
    with Pool(a.par) as P:
        ds = P.map(load, [(p, a.cache) for _, p in todo])
    out = []
    for m in a.maps:
        for seat in ("A", "B"):
            if a.seat and seat != a.seat:
                continue
            g = [(r, d) for (r, _), d in zip(todo, ds) if r["map"] == m and r["seat"] == seat and "err" not in d]
            if not g:
                continue
            c = cell(m, seat, g, a)
            out.append(c)
            print("== %s %s core %s: %d games, %d lost, %d lost with an intruder (%d intruders); list covers %d lost games" % (
                m, seat, tuple(c["core"]), c["games"], c["lost"], c["lost_with_intruder"], c["intruders"], c["covered_games"]))
            for p in c["picks"]:
                print("   %-9s games %2d intr %3d first r%-4d deadline r%-4d med r%-4d reach %-4s%s own %d  %s" % (
                    tuple(p["tile"]), p["games"], p["intruders"], p["first"], p["deadline"], p["median"], p["reach"],
                    " LATE" if p["late"] else "     ", p["own"], p["teams"]))
            print("   land.mines seat entry: (%s, %s)" % (tuple(c["core"]), tuple(tuple(p["tile"]) for p in c["picks"])))
    if a.json:
        json.dump(out, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
