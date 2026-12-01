#!/usr/bin/env python3
"""v105 check of the audit's power: an old-extractor output (git show 6dfd5ca:experiments/2026-11-29-v61-race/
extract_sched.py, then make_data.py's old destroy < build < step sort) against the fixed extractor on the same replay,
through audit.compare. The audit must see the known loss (inari b2425190 g3: 6 destroys; varanger g4: the r986-988 step
order).
  python3 -I oldnew.py MAP OLD.json REPLAY TEAM"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit  # noqa: E402

m, old, rep, team = sys.argv[1:5]
o = json.load(open(old))
for k in o["sched"]:
    o["sched"][k].sort(key=lambda a: (a[0], {"d": 0, "b": 1, "m": 2}[a[1]]))   # the old extractor's own sort
ours = audit.make_data.seat_of(o)
ours["ops"] = {k: sorted(v, key=lambda a: (a[1], {"d": 0, "p": 1, "b": 1, "m": 2}[a[0]])) for k, v in ours["ops"].items()}
rex = audit.make_data.seat_of(audit.extract_sched.extract(rep, team))
c = audit.compare(m, ours, rex)
print(m, "missing", c["missing"], "extra", c["extra"], "order", c["order"],
      {k: (v["missing"], v["order"]) for k, v in c["builders"].items() if v["missing"] or v["order"]})
