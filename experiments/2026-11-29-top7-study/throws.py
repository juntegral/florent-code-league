"""Launcher use: builder jumps (one move longer than 1 tile = a throw) in each game, own builders thrown by the own team
(ferry) vs enemy builders thrown, split by round (<= 30, later), and the first round of a launcher and when it is removed.
Usage: python3 -I experiments/2026-11-29-top7-study/throws.py [dir with games_index.jsonl]
A throw is attributed to the team owning a launcher alive within Chebyshev 1 of the builder's tile before the jump."""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import TOP7, US, blocked  # noqa: E402
import extract as X  # noqa: E402

GI = sys.argv[1] if len(sys.argv) > 1 else HERE
agg = collections.defaultdict(collections.Counter)
dist = collections.defaultdict(list)
games = collections.Counter()
for g in (json.loads(l) for l in open(os.path.join(GI, "games_index.jsonl"))):
    if not g.get("replay") or blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
        continue
    D = X.decode.decode(g["replay"], True)
    life = D["lifetimes"]
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    lau = [l for l in life if l["kind"] == "launcher"]
    names = {t: TOP7.get(g[t]["id"], "us" if g[t]["id"] == US else None) for t in "AB"}
    for t in "AB":
        if names[t]:
            games[names[t]] += 1
    for b in life:
        if b["kind"] != "builder_bot":
            continue
        prev = (b["x"], b["y"])
        for r, x, y in b.get("path", []):
            if abs(x - prev[0]) + abs(y - prev[1]) > 1:
                owners = {l["team"] for l in lau if l["born"] <= r and (l["died"] is None or l["died"] >= r) and X.cheb((l["x"], l["y"]), prev) <= 1}
                for ow in owners:
                    if not names[ow]:
                        continue
                    kind = "ferry" if ow == b["team"] else "enemy"
                    agg[names[ow]][kind + ("<=30" if r <= 30 else ">30")] += 1
                    if kind == "ferry":
                        # progress of the throw toward the enemy core (Manhattan, positive = closer)
                        ec = cores["B" if b["team"] == "A" else "A"]
                        dist[names[ow]].append((abs(prev[0] - ec[0]) + abs(prev[1] - ec[1])) - (abs(x - ec[0]) + abs(y - ec[1])))
            prev = (x, y)
for n in sorted(games):
    print("%-14s games %3d  throws per game %s  ferry gain toward enemy core (median tiles) %s" % (
        n, games[n], {k: round(v / games[n], 2) for k, v in sorted(agg[n].items())},
        statistics.median(dist[n]) if dist[n] else None))
