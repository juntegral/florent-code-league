#!/usr/bin/env python3
"""Review O3/O4 (chain.avoid starvation, docs/selection-argument-5.md 5.1): an upper bound on what chain.avoid closes.
Games: exactly S5/scan5.py's list and filters (game_list, refuse: sealed maps by name, holdout.why and
graphfeat.refuse_holdout for both team ids) and S5/scan5.py's VERDICT_MAPS (lofoten, samso, inari) excluded before any
decode. ops/cache/match_info is not read. One process.
Model (perfect knowledge: every live enemy spike is known, which over-states what a builder knows; buildings ignored):
  reach      the 8 neighbours of every live enemy spike at round r (R-SPK-01)
  chain BFS  multi-source BFS from our 8 entrance tiles (comms.entrance_tiles) over empty tiles ('0' in the replay
             header: walls '1', ore '2'/'4', void '5' are not chain tiles); with avoid, reach tiles are removed too
  open ore   an ore tile with an empty BFS-reached neighbour (or beside the core footprint) at chain length
             <= 40 (econ.max_chain; volt min(40, 60)) or <= 12 if nearer the enemy core (econ.max_chain_far),
             bots/v12/builder.py:670-684; with avoid the ore tile itself must also be out of reach (5.1 item 2)
Per sampled round r = 10, 20, ... up to min(end, 300): Ti and Volt ores open without / with avoid, entrances (passable)
in reach. Prints counts by population x result.
  python3 -I experiments/2026-11-22-selection-5/review/avoid_cover.py > experiments/2026-11-22-selection-5/review/avoid_cover.txt"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S5 = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, S5)
import scan5  # noqa: E402  (its own sys.path set-up imports games_v11 and rr)

rr = scan5.rr


def entr(cx, cy):
    return [(cx, cy - 1), (cx + 1, cy - 1), (cx + 2, cy), (cx + 2, cy + 1),
            (cx, cy + 2), (cx + 1, cy + 2), (cx - 1, cy), (cx - 1, cy + 1)]


def open_ores(rows, W, H, core, ecore, reach, ores):
    fp = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    dist = {}
    q = []
    for e in entr(*core):
        if 0 <= e[0] < W and 0 <= e[1] < H and rows[e[1]][e[0]] == "0" and e not in reach:
            dist[e] = 1
            q.append(e)
    i = 0
    while i < len(q):
        x, y = q[i]
        i += 1
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (x + dx, y + dy)
            if 0 <= v[0] < W and 0 <= v[1] < H and v not in dist and rows[v[1]][v[0]] == "0" and v not in reach:
                dist[v] = dist[(x, y)] + 1
                q.append(v)
    out = {"2": 0, "4": 0}
    for (x, y), k in ores:
        if (x, y) in reach:
            continue
        far = ecore is not None and abs(x - core[0]) + abs(y - core[1]) > abs(x - ecore[0]) + abs(y - ecore[1])
        lim = 12 if far else 40
        best = None
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (x + dx, y + dy)
            if v in fp:
                best = 0
            elif v in dist:
                best = dist[v] if best is None else min(best, dist[v])
        if best is not None and best <= lim:
            out[k] += 1
    return out


def one(g):
    D = rr.decode.decode(rr.replay_path(g), with_entities=True)
    hd = D["header"]
    W, H, rows = hd["width"], hd["height"], hd["rows"]
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = next(tuple(c["pos"]) for c in hd["cores"] if c["team"] == us)
    ecore = next((tuple(c["pos"]) for c in hd["cores"] if c["team"] == them), None)
    ores = [((x, y), rows[y][x]) for y in range(H) for x in range(W) if rows[y][x] in ("2", "4")]
    spikes = [lf for lf in D["lifetimes"] if lf["team"] == them and lf["kind"] == "spike"]
    N = len(D["rounds"])
    ent = [e for e in entr(*core) if 0 <= e[0] < W and 0 <= e[1] < H and rows[e[1]][e[0]] not in ("1", "5")]
    base = open_ores(rows, W, H, core, ecore, set(), ores)
    samples = []
    for r in range(10, min(N, 301), 10):
        live = [(s["x"], s["y"]) for s in spikes if s["born"] <= r and (s["died"] is None or s["died"] > r)]
        reach = set((x + dx, y + dy) for x, y in live for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
        a = open_ores(rows, W, H, core, ecore, reach, ores) if reach else base
        samples.append({"r": r, "ti": a["2"], "v": a["4"], "ent_cov": sum(1 for e in ent if e in reach), "nspk": len(live)})
    return {"gid": g["gid"], "pop": g["pop"], "tag": g["tag"], "opp": g["opp"], "map": g["map"], "won": g["won"],
            "base_ti": base["2"], "base_v": base["4"], "n_ent": len(ent), "samples": samples}


def main():
    H, games = scan5.game_list()
    print("$ python3 -I experiments/2026-11-22-selection-5/review/avoid_cover.py")
    out = []
    refused = collections.Counter()
    for g in games:
        if g["map"] in scan5.VERDICT_MAPS:
            refused["verdict-only map (not decoded)"] += 1
            continue
        why = scan5.refuse(H, g)
        if why:
            refused[why.split(":")[0][:40]] += 1
            continue
        out.append(one(g))
    print("games listed %d, not decoded %d %s, decoded %d" % (len(games), sum(refused.values()), dict(refused), len(out)))
    with open(os.path.join(HERE, "avoid_cover_games.jsonl"), "w") as fh:
        for o in out:
            fh.write(json.dumps(o, sort_keys=True) + "\n")
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
