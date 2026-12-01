#!/usr/bin/env python3
"""v102 batch-3 table (b3.sh results S/r_MAP_SEAT.jsonl), us-W/L, each arm paired with base on the same opp and seed.
  python3 -I tab3.py S MAP SEAT [--seeds 1-6]
Per arm: wins base -> arm, L->W / W->L (opp:seed, round), mean Ti collected r200 and end, mines laid a game, identical games
(same winner, turns and end Ti), errors (tracebacks + our TLE turns + failed runs); per opponent wins."""
import json
import os
import sys

a = [x for x in sys.argv[1:] if not x.startswith("--")]
S, m, seat = a[0], a[1], a[2]
seeds = None
if "--seeds" in sys.argv:
    lo, hi = sys.argv[sys.argv.index("--seeds") + 1].split("-")
    seeds = set(range(int(lo), int(hi) + 1))
R = {}
for l in open(os.path.join(S, "r_%s_%s.jsonl" % (m, seat))):
    r = json.loads(l)
    if seeds and r["seed"] not in seeds:
        continue
    R[(r["us"], r["opp"], r["seed"])] = r
arms = sorted({k[0] for k in R} - {"base"})
opps = sorted({k[1] for k in R})


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


for arm in arms:
    pairs = [(R[k], R[(arm,) + k[1:]]) for k in sorted(R) if k[0] == "base" and (arm,) + k[1:] in R]
    bw = sum(1 for b, v in pairs if b.get("us_w"))
    vw = sum(1 for b, v in pairs if v.get("us_w"))
    lw = ["%s:%d(r%s)" % (b["opp"], b["seed"], v.get("turns")) for b, v in pairs if not b.get("us_w") and v.get("us_w")]
    wl = ["%s:%d(r%s->r%s)" % (b["opp"], b["seed"], b.get("turns"), v.get("turns")) for b, v in pairs
          if b.get("us_w") and not v.get("us_w")]
    same = sum(1 for b, v in pairs
               if (b.get("winner"), b.get("turns"), b.get("us_ti")) == (v.get("winner"), v.get("turns"), v.get("us_ti")))
    err = sum((x.get("tb", 0) + x.get("tle_us", 0) + (1 if x.get("fail") else 0)) for b, v in pairs for x in (b, v))
    print("%s %s %s: n=%d wins %d->%d L->W %d %s W->L %d %s | Ti200 %.0f->%.0f end %.0f->%.0f | mines %.1f->%.1f | same %d"
          " | err %d" % (m, seat, arm, len(pairs), bw, vw, len(lw), " ".join(lw), len(wl), " ".join(wl),
                         mean([b.get("us_ti200") for b, v in pairs]), mean([v.get("us_ti200") for b, v in pairs]),
                         mean([b.get("us_ti") for b, v in pairs]), mean([v.get("us_ti") for b, v in pairs]),
                         mean([b.get("us_mines") for b, v in pairs]), mean([v.get("us_mines") for b, v in pairs]), same, err))
    for o in opps:
        po = [(b, v) for b, v in pairs if b["opp"] == o]
        print("   %-8s %d/%d -> %d/%d  Ti200 %.0f->%.0f  end %.0f->%.0f" % (
            o, sum(1 for b, v in po if b.get("us_w")), len(po), sum(1 for b, v in po if v.get("us_w")), len(po),
            mean([b.get("us_ti200") for b, v in po]), mean([v.get("us_ti200") for b, v in po]),
            mean([b.get("us_ti") for b, v in po]), mean([v.get("us_ti") for b, v in po])))
