#!/usr/bin/env python3
"""Report only (no verdict): SHIP2 (c_log_s2), FIRST (c_log_s) and the base (c_log_sbase) on the same pairings of the
scene grid (opponent, map, seed, seat). Prints wins per entry, the pairings one wins and the base loses (and the other
way), the heimaey seat-B games against early_sentinel, spike_mine and spike_raider (the economy collapse of FIRST:
titanium collected, turns, win condition), and every pairing where an entry collected under half the base's titanium
over a game at least as long.
  python3 -I compare2.py ROWS.jsonl..."""
import collections
import json
import sys

R = {}
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l)
        us = "A" if r["a"].startswith("bots/v12") else "B"
        ent = (r["a"] if us == "A" else r["b"]).split("/")[-1]
        opp = "/".join((r["b"] if us == "A" else r["a"]).split("/")[-2:])
        res = r["res"]
        R[(ent, opp, r["map"], us)] = (res["winner"] == us, res[us.lower() + "_titanium_collected"], res["turns"],
                                      res["win_condition"])
for ent in ("c_log_s2.py", "c_log_s.py"):
    W = collections.Counter()
    only = []
    low = []
    for (e, o, m, s), v in sorted(R.items()):
        if e != ent:
            continue
        b = R.get(("c_log_sbase.py", o, m, s))
        if b is None:
            continue
        W["pairs"] += 1
        W["wins"] += v[0]
        W["base_wins"] += b[0]
        if v[0] and not b[0]:
            only.append(("only " + ent, o, m, s))
        if b[0] and not v[0]:
            only.append(("only base", o, m, s))
        if v[1] < 0.5 * b[1] and v[2] >= b[2]:
            low.append((o, m, s, v, b))
    print("%s vs c_log_sbase: %s" % (ent, dict(W)))
    for x in only:
        print("  %s %s %s seat %s" % x)
    print("  titanium under half the base's over a game at least as long: %d" % len(low))
    for x in low:
        print("   ", x)
print("heimaey seat B:")
for o in ("_probe/early_sentinel.py", "_probe/spike_mine.py", "_probe/spike_raider.py"):
    for e in ("c_log_sbase.py", "c_log_s.py", "c_log_s2.py"):
        print("  %-24s %-16s %s" % (o, e, R.get((e, o, "heimaey", "B"))))
