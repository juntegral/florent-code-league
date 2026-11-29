#!/usr/bin/env python3
"""arg12 count, part C (rows.jsonl.gz only): our builders that vanished with no damage (cause self_removed: the core's cull
self-destruct, bots/v15/core_unit.py cull and builder.py "cull" branch, or a pulse/other self-destruct), per game, by round, and their
age. These are builders the core judged surplus. Usage: python3 -I experiments/2026-11-27-arg12-count/cull.py > cull_log.txt"""
import gzip, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "rt")]
print("$ python3 -I experiments/2026-11-27-arg12-count/cull.py")
for name, f in [(o, (lambda o: lambda r: r["opp_name"] == o)(o)) for o in ("EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus")] + [("ALL", lambda r: True)]:
    rs = [r for r in rows if f(r)]
    sr = [[b for b in r["bots"] if b["cause"] == "self_removed"] for r in rs]
    s150 = [[b for b in x if b["died"] <= 150] for x in sr]
    rounds = [b["died"] for x in s150 for b in x]
    ages = [b["died"] - b["born"] for x in s150 for b in x]
    print("%-12s games %d | self_removed builders/game <=r150 %.2f (games with >=1: %d) | all %.2f | round median %s | age median %s | "
          "builders spawned/game <=r150 %.2f" % (name, len(rs), st.mean(len(x) for x in s150), sum(1 for x in s150 if x),
                                                  st.mean(len(x) for x in sr), st.median(rounds) if rounds else None,
                                                  st.median(ages) if ages else None,
                                                  st.mean(sum(1 for b in r["bots"] if b["born"] <= 150) for r in rs)))
