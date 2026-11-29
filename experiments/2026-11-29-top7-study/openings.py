"""Opening patterns per team from sides.jsonl: builder spawn rounds, first 15 placements, first Ti/V harvester, first spike.
Usage: python3 -I experiments/2026-11-29-top7-study/openings.py [--team NAME] [--n 4]
Prints, per team, the counts of the kinds among the first 15 placements (r <= 40) and up to n example games."""
import argparse
import collections
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--team")
ap.add_argument("--n", type=int, default=3)
a = ap.parse_args()
rows = [json.loads(l) for l in open(os.path.join(HERE, "sides.jsonl"))]
by = collections.defaultdict(list)
for r in rows:
    by[r["team"]].append(r)
for team, L in sorted(by.items()):
    if a.team and team != a.team:
        continue
    kinds = collections.Counter()
    early_spike = sum(1 for r in L if r["spike_first_r"] is not None and r["spike_first_r"] <= 20)
    early_lau = sum(1 for r in L if any(k == "launcher" and rr <= 20 for rr, k in r["first_builds"]))
    early_mine = sum(1 for r in L if any(k == "mine" and rr <= 40 for rr, k in r["first_builds"]))
    early_bar = sum(1 for r in L if any(k == "barrier" and rr <= 40 for rr, k in r["first_builds"]))
    for r in L:
        for rr, k in r["first_builds"]:
            if rr <= 40:
                kinds[k] += 1
    sp = [r["bot_spawn_r"] for r in L]
    print("== %s  games %d  versions %s" % (team, len(L), sorted(set(r["v"] for r in L))))
    print("   first-15 kinds (r<=40) per game: %s" % {k: round(v / len(L), 1) for k, v in kinds.most_common()})
    print("   spike<=r20 %d/%d  launcher<=r20 %d/%d  mine<=r40 %d/%d  barrier<=r40 %d/%d" % (
        early_spike, len(L), early_lau, len(L), early_mine, len(L), early_bar, len(L)))
    print("   builders spawned by r10 median %s, by r100 median %s, total median %s" % (
        statistics.median([sum(1 for x in s if x <= 10) for s in sp]), statistics.median([sum(1 for x in s if x <= 100) for s in sp]),
        statistics.median([len(s) for s in sp])))
    for r in L[: a.n]:
        print("   ex %s %s vs %s won=%s: spawn %s  builds %s" % (r["map"], r["gid"][:8], r["opp"], r["won"], r["bot_spawn_r"][:6],
                                                           " ".join("%d%s" % (rr, k[:3]) for rr, k in r["first_builds"][:12])))
