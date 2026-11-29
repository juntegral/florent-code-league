#!/usr/bin/env python3
"""One line per game of rungames.py output: map seed A B winner TiA TiB errors over10 tracebacks tled max_us drops.
  python3 -I table.py RES.jsonl ..."""
import json
import sys

for f in sys.argv[1:]:
    for l in open(f):
        d = json.loads(l)
        drops = [m for t in "AB" for m in d["marks"][t] if "drop" in m]
        ends = sum(1 for t in "AB" for m in d["marks"][t] if "race-end" in m)
        print("%-9s s%s %-12s %-12s win=%s %6s %6s err=%s o10=%s tb=%d tle=%s mx=%s harv=%s ends=%d drops=%d %s" % (
            d["map"], d["seed"], d["A"], d["B"], d["winner"], d["tiA"], d["tiB"], d["errors"], d["over10"], d["tracebacks"],
            d["tled"], d["max_us"], d.get("harv"), ends, len(drops), drops[:3]))
