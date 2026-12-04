"""What our builders heal (v148 burst): heal events by the kind of our entity on the target tile.
  python3 -I heals.py REPLAY..."""
import os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode
for p in sys.argv[1:]:
    us = p[-5]
    d = decode(p, with_entities=True)
    life = [lf for lf in d["lifetimes"] if lf["team"] == us and lf["kind"] != "builder_bot"]
    c = collections.Counter()
    for e in d["events"]:
        if e[1] != "heal" or e[3] != us:
            continue
        k = [lf["kind"] for lf in life if lf["born"] <= e[0] and (lf["died"] is None or lf["died"] >= e[0])
             and (e[6], e[7]) in ((lf["x"] + a, lf["y"] + b) for a in ((0, 1) if lf["kind"] == "core" else (0,)) for b in ((0, 1) if lf["kind"] == "core" else (0,)))]
        c[k[0] if k else "builder/none"] += 1
    print("%-24s %s" % (os.path.basename(p)[:-4], dict(c.most_common())))
