#!/usr/bin/env python3
"""Report only (no verdict): the won-games protection count of v14's entries against the base (c_log_base = v13 SHIP3) on
the same pairings of the scene grid (opponent, map, seed, seat). v14 copy of experiments/2026-11-22-v13-local/compare13.py
(only the bot folder changed); its docstring follows.
Report only (no verdict): the won-games protection count of v13's entries against the base (c_log_base = v12 SHIP2) on
the same pairings of the scene grid (opponent, map, seed, seat). Prints wins per entry, the pairings an entry wins and
the base loses and the other way ("base-only": the games a switch may have cost), and every pairing where an entry
collected under half the base's titanium over a game at least as long. Copy of experiments/2026-11-21-v12-local/
compare2.py with the v13 entries.
  python3 -I compare13.py ROWS.jsonl..."""
import collections
import json
import sys

R = {}
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l)
        us = "A" if r["a"].startswith("bots/v14") else "B"
        ent = (r["a"] if us == "A" else r["b"]).split("/")[-1]
        opp = "/".join((r["b"] if us == "A" else r["a"]).split("/")[-2:])
        res = r["res"]
        R[(ent, opp, r["map"], us)] = (res["winner"] == us, res[us.lower() + "_titanium_collected"], res["turns"],
                                      res["win_condition"])
ents = sorted(set(k[0] for k in R) - {"c_log_base.py"})
for ent in ents:
    W = collections.Counter()
    only = []
    low = []
    by_opp = collections.defaultdict(lambda: [0, 0, 0])
    for (e, o, m, s), v in sorted(R.items()):
        if e != ent:
            continue
        b = R.get(("c_log_base.py", o, m, s))
        if b is None:
            continue
        W["pairs"] += 1
        W["wins"] += v[0]
        W["base_wins"] += b[0]
        by_opp[o][0] += 1
        by_opp[o][1] += v[0]
        by_opp[o][2] += b[0]
        if v[0] and not b[0]:
            only.append(("only " + ent, o, m, s))
        if b[0] and not v[0]:
            only.append(("only base", o, m, s))
        if v[1] < 0.5 * b[1] and v[2] >= b[2]:
            low.append((o, m, s, v, b))
    print("%s vs c_log_base: %s" % (ent, dict(W)))
    print("  by opponent (pairs, wins, base wins): %s" % ", ".join("%s %s" % (o, tuple(x)) for o, x in sorted(by_opp.items())))
    for x in only:
        print("  %s %s %s seat %s" % x)
    print("  titanium under half the base's over a game at least as long: %d" % len(low))
    for x in low:
        print("   ", x)
