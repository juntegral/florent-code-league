#!/usr/bin/env python3
"""pkg2-count item 5 (our own timeline, v20 family only): what is derivable about builder states in r0-150 from the
build-stateslot material (runs/<gid>.json: `DL task_drop` lines of 35 v20 server-game reruns). Reads JSON only, decodes no replay.
A task_drop line says: builder uid ended a task at round r while its last finished turn's state slot was `st`, since round `since`.
So [since, r] is a lower-bound interval in which that builder was in state st (only when a task ends; a builder in a state with
no task end is not covered). No per-round state record exists. Usage: python3 -I experiments/2026-11-26-pkg2-count/state_share.py"""
import glob
import json
import os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
files = sorted(glob.glob(os.path.join(ROOT, "experiments", "2026-11-26-build-stateslot", "runs", "*.json")))
why, st_cnt = Counter(), Counter()
cov = defaultdict(set)   # (game, uid, st) -> set of rounds covered
n_games = 0
n_lines = 0
hconn = Counter()
for f in files:
    d = json.load(open(f))
    n_games += 1
    for t in d["task_drop"]:
        r, since = int(t["r"]), int(t["since"])
        if r > 150:
            continue
        n_lines += 1
        why[t["why"]] += 1
        st_cnt[t["st"]] += 1
        k = (d["gid"], t["uid"], t["st"])
        cov[k].update(range(since, r + 1))
        hconn[(t["h"], t["conn"])] += 1
print("games:", n_games, " task_drop lines with r<=150:", n_lines)
print("\nby why (r<=150):")
for k, v in why.most_common():
    print("  %-34s %4d" % (k, v))
print("\nby state slot at drop (r<=150):", dict(st_cnt.most_common()))
byst = Counter()
for (g, u, s), rs in cov.items():
    byst[s] += len(rs)
tot = sum(byst.values())
print("\ncovered builder-rounds in r0-150 (union of [since, r] per builder and state; LOWER BOUND, not a share of all builder time):")
for k, v in byst.most_common():
    print("  %-10s %6d  (%.1f%% of the covered)" % (k, v, 100 * v / tot))
print("  total covered %d" % tot)
print("\n(h, conn) at drop, r<=150:", dict(hconn))
