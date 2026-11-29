#!/usr/bin/env python3
"""v63 race-schedule search on the third tiebreak (docs/build-v62-race-opt-2026-11-29.md, v63 section). On a race map
where our order ties the best team on titanium collected (tiebreak 1) and harvesters (tiebreak 2), the titanium stored
(tiebreak 3) decides. Per seat: every single "drop one conveyor / splitter build" is played vs idle (seed 1); the ones
that keep the titanium collected at the observed order's value and raise the stock are added greedily (largest gain
first, each re-checked on top of the ones taken). Prints each step; writes the best seats to OUT.json (ops as lists).
  python3 -I optstock.py MAP BASE SCR OUT.json"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-v62-race-opt"))
from evalsched import Evaluator, load_scheds  # noqa: E402

m, base, scr, outp = sys.argv[1:5]
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sc = load_scheds(os.path.join(ROOT, "bots", "v15", "race_sched_data.py"))
ev = Evaluator(base, scr, sc)


def drop(seat, idx):
    """seat without the builds idx = {(k, i), ...}"""
    s = dict(seat)
    s["ops"] = {k: [a for i, a in enumerate(ops) if (k, i) not in idx] for k, ops in seat["ops"].items()}
    return s


best = {}
for core, seat in sc[m].items():
    ti0, st0, e0 = ev.run([(m, core, seat)])[0]
    print("seat", core, "observed", ti0, st0, e0, flush=True)
    singles = [(k, i) for k, ops in seat["ops"].items() for i, a in enumerate(ops)
               if a[0] == "b" and a[2] in ("conveyor", "splitter")]
    res = ev.run([(m, core, drop(seat, {x})) for x in singles])
    ok = sorted(((v[1] - st0, x) for x, v in zip(singles, res) if v[0] >= ti0 and v[2] == 0 and v[1] > st0),
                reverse=True)
    print("  singles", len(singles), "keep ti and raise stock:", len(ok), ok[:10], flush=True)
    taken, cur = set(), (ti0, st0)
    for g, x in ok:
        v = ev.run([(m, core, drop(seat, taken | {x}))])[0]
        if v[0] >= ti0 and v[2] == 0 and v[1] > cur[1]:
            taken.add(x)
            cur = (v[0], v[1])
            print("  take b%d#%d %s -> ti %d stock %d" % (x[0], x[1], seat["ops"][x[0]][x[1]][2:5], v[0], v[1]),
                  flush=True)
    best[str(core)] = {"ti": cur[0], "stock": cur[1], "dropped": sorted(taken),
                       "seat": {**drop(seat, taken), "ops": {str(k): v for k, v in drop(seat, taken)["ops"].items()}}}
    print("seat", core, "best", cur, "dropped", len(taken), "games", ev.n, flush=True)
json.dump(best, open(outp, "w"))
