#!/usr/bin/env python3
"""Review O4: do lines in spike reach yield anything before they die? (docs/selection-argument-5.md 6, "지금은 그 광석들이
어차피 0을 낸다(P10)"). For the games of avoid_cover_games.jsonl that have a sampled round where chain.avoid (perfect
knowledge) leaves no voltium ore open ('v0'), sum our voltium_collected gain over each 10-round sample interval whose both
ends are v0. A gain there came from ores the model calls closed: in-reach lines delivering before they die, or the
model's misses (ores beyond its BFS, buildings ignored). Same filters as S5/scan5.py (game_list, refuse, VERDICT_MAPS)
before any decode; one process.
  python3 -I experiments/2026-11-22-selection-5/review/reach_yield.py > experiments/2026-11-22-selection-5/review/reach_yield.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S5 = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, S5)
import scan5  # noqa: E402
rr = scan5.rr


def main():
    cov = {}
    for l in open(os.path.join(HERE, "avoid_cover_games.jsonl")):
        g = json.loads(l)
        if g["base_v"] > 0 and any(s["v"] == 0 for s in g["samples"]):
            cov[g["gid"]] = g
    H, games = scan5.game_list()
    print("$ python3 -I experiments/2026-11-22-selection-5/review/reach_yield.py")
    tot = {}
    seen = set()
    for g in games:
        c = cov.get(g["gid"])
        if c is None or g["gid"] in seen or g["map"] in scan5.VERDICT_MAPS or scan5.refuse(H, g):
            continue
        seen.add(g["gid"])
        D = rr.decode.decode(rr.replay_path(g), with_entities=False)
        vc = [row[g["us"]]["voltium_collected"] for row in D["rounds"]]
        S = {s["r"]: s for s in c["samples"]}
        gain = 0
        iv = 0
        for r in sorted(S):
            r2 = r + 10
            if r2 in S and S[r]["v"] == 0 and S[r2]["v"] == 0 and r2 < len(vc):
                iv += 1
                gain += vc[r2] - vc[r]
        k = (c["pop"], c["won"])
        t = tot.setdefault(k, [0, 0, 0, 0])
        t[0] += 1
        t[1] += iv
        t[2] += gain
        t[3] += 1 if gain > 0 else 0
        if gain > 0:
            print("  %-4s %-4s %-22s %-9s won=%-5s v0 intervals %2d volt gained in them %4d" % (c["pop"], c["tag"], c["opp"][:22],
                  c["map"], c["won"], iv, gain))
    for k in sorted(tot):
        print("%s won=%s: games %d, v0 intervals %d, voltium gained in them %d, games with a gain %d" % (k[0], k[1], *tot[k]))
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
