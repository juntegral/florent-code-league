"""Own buildings removed without damage (self-destroyed: destroy is free and gives the cost-scale share back, doc:1040, doc:1395),
per team and kind, from the replays in games_index.jsonl; plus the median life of such spikes.
Usage: python3 -I experiments/2026-11-29-top7-study/selfremove.py"""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import TOP7, US, blocked  # noqa: E402
import extract as X  # noqa: E402

cnt = collections.defaultdict(collections.Counter)
tot = collections.defaultdict(collections.Counter)
life = collections.defaultdict(list)
games = collections.Counter()
for g in (json.loads(l) for l in open(os.path.join(HERE, "games_index.jsonl"))):
    if not g.get("replay") or blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
        continue
    D = X.decode.decode(g["replay"], True)
    N = len(D["rounds"])
    dmg = collections.defaultdict(list)
    for e in D["events"]:
        if e[1] == "damage":
            dmg[e[2]].append(e[0])
    for t in "AB":
        if g[t]["id"] not in TOP7 and g[t]["id"] != US:
            continue
        name = TOP7.get(g[t]["id"], "us")
        games[name] += 1
        for l in D["lifetimes"]:
            if l["team"] != t or l["kind"] in ("core",):
                continue
            tot[name][l["kind"]] += 1
            if l["died"] is not None and l["died"] < N - 1 and not any(r in (l["died"], l["died"] - 1) for r in dmg[l["id"]]):
                cnt[name][l["kind"]] += 1
                if l["kind"] == "spike":
                    life[name].append(l["died"] - l["born"])
for name in sorted(tot):
    print("%-14s games %3d  self-removed per game: %s  | spike self-removed %d/%d, life med %s" % (
        name, games[name], {k: round(v / games[name], 1) for k, v in cnt[name].most_common(6)},
        cnt[name]["spike"], tot[name]["spike"], statistics.median(life[name]) if life[name] else None))
