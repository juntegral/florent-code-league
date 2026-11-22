#!/usr/bin/env python3
"""Event window of one of the four S1' games, both teams, for reading a scene in order. Read-only (decode.py).

  python3 -I experiments/scout/2026-11-22-S1p/window.py G1 --from 55 --to 66 [--kinds place,remove,attack,fire,mine,heal]
           [--box x0,y0,x1,y1] [--no-moves]

Per round, in replay order: place (team, kind, tile), remove (with "killed" when the entity took damage in that or the
previous round, else "removed"), builder attack (attacker tile -> target tile and what stands there), turret fire
(shooter kind, from -> to, and the entities it damaged that round within reach), heal, mine_triggered (victim), and
builder moves when --no-moves is not given. Every tile is followed by "dA/dB" = Chebyshev distance to core A / core B
block. --box keeps only events with a tile inside the box (inclusive). Then F and O connected harvesters per round
(graphfeat flow graph, as read_s1p.py)."""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
from read_s1p import GAMES, REPLAYS, cheb_block, refuse  # noqa: E402
import json  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gid")
    ap.add_argument("--from", dest="a", type=int, required=True)
    ap.add_argument("--to", dest="b", type=int, required=True)
    ap.add_argument("--kinds", default="place,remove,attack,fire,mine,heal,move")
    ap.add_argument("--box", default=None)
    ap.add_argument("--no-moves", action="store_true")
    a = ap.parse_args()
    nid, fname, mid, n = next(g for g in GAMES if g[0] == a.gid)
    feat = json.load(open(os.path.join(ROOT, "ops", "features", "%s_%s.json" % (mid, n))))
    why = refuse(mid, n, feat["map"], feat["teams"])
    if why:
        sys.exit("refused: " + why)
    path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (mid, n))
    D = decode.decode(path, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    kinds = set(a.kinds.split(","))
    if a.no_moves:
        kinds.discard("move")
    box = tuple(int(v) for v in a.box.split(",")) if a.box else None

    def inbox(x, y):
        return box is None or (box[0] <= x <= box[2] and box[1] <= y <= box[3])

    def t(x, y):
        return "(%d,%d)d%d/%d" % (x, y, cheb_block((x, y), cores["A"]), cheb_block((x, y), cores["B"]))
    F = "A" if feat["teams"]["A"]["team_name"] == fname else "B"
    print("%s %s map %s F=%s (%s) cores A %s B %s; rounds %d..%d" % (nid, mid[:8], feat["map"], F, fname, cores["A"], cores["B"], a.a, a.b))
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    # positions at any time: rebuild a tile map of live entities by replaying place/remove
    live = {}
    # builder moves come from lifetimes paths
    moves = {}
    for lf in D["lifetimes"]:
        for r, x, y in lf.get("path", []):
            moves.setdefault(r, []).append((lf["id"], lf["team"], x, y))
    conn = {"A": [], "B": []}
    for st in G.iter_states(path):
        for tm in "AB":
            gg = G.flow_graph(st, tm)
            reach = G._reach_core(gg)
            conn[tm].append(sum(1 for p, k in gg["nodes"].items() if k == "harvester" and p in reach))
    prev_dmg = set()
    for r in range(0, a.b + 1):
        evs = ev.get(r, [])
        dmg = {}
        for e in evs:
            if e[1] == "damage":
                dmg.setdefault(e[2], []).append(e)
        lines = []
        for e in evs:
            k = e[1]
            if k == "place":
                live[e[2]] = (e[3], e[4], e[5], e[6])
                if r >= a.a and "place" in kinds and inbox(e[5], e[6]):
                    lines.append("  %s builds %s at %s" % (e[3], e[4], t(e[5], e[6])))
            elif k == "remove":
                info = live.pop(e[2], None)
                if r >= a.a and "remove" in kinds and inbox(e[5], e[6]):
                    how = "killed" if (e[2] in dmg or e[2] in prev_dmg) else "removed"
                    lines.append("  %s %s %s at %s" % (e[3], e[4], how, t(e[5], e[6])))
            elif r < a.a:
                continue
            elif k == "attack" and "attack" in kinds and inbox(e[6], e[7]):
                tgt = [v for v in live.values() if (v[2], v[3]) == (e[6], e[7])]
                lines.append("  %s builder at %s attacks %s %s" % (e[3], t(e[4], e[5]), t(e[6], e[7]),
                                                                  ",".join("%s %s" % (v[0], v[1]) for v in tgt) or "nothing"))
            elif k == "fire" and "fire" in kinds and (inbox(e[4], e[5]) or inbox(e[6], e[7])):
                if e[3] == "spike":
                    hit = [d for ds in dmg.values() for d in ds if d[3] != e[2] and max(abs(d[5] - e[4]), abs(d[6] - e[5])) <= 1]
                else:
                    hit = [d for ds in dmg.values() for d in ds if (d[5], d[6]) == (e[6], e[7])]
                lines.append("  %s %s at %s fires -> %s hits [%s]" % (e[2], e[3], t(e[4], e[5]), t(e[6], e[7]),
                                                                  "; ".join("%s %s %s hp%d" % (d[3], d[4], t(d[5], d[6]), d[8]) for d in hit)))
            elif k == "heal" and "heal" in kinds and inbox(e[6], e[7]):
                lines.append("  %s builder at %s heals %s" % (e[3], t(e[4], e[5]), t(e[6], e[7])))
            elif k == "mine" and "mine" in kinds:
                vic = life.get(e[3])
                lines.append("  MINE at %s kills %s builder" % (t(e[4], e[5]), vic["team"] if vic else "?"))
        if r >= a.a and "move" in kinds:
            for bid, tm, x, y in moves.get(r, []):
                if inbox(x, y):
                    lines.append("  %s bot%d -> %s" % (tm, bid % 1000, t(x, y)))
        prev_dmg = set(dmg)
        if r >= a.a:
            print("r%d  conn A %d B %d" % (r, conn["A"][r], conn["B"][r]))
            for ln in lines:
                print(ln)


if __name__ == "__main__":
    main()
