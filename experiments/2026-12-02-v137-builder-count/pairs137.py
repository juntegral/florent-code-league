#!/usr/bin/env python3
"""v137: pair the arm's games with the base's and print the summary table; or write the base job file.
  python3 -I pairs137.py RES.jsonl [RES2.jsonl ...] --jobs OUT.txt [--sample N]   base jobs: every arm game whose switch
                                                                                  fired, plus N non-fired (default 12)
  python3 -I pairs137.py RES.jsonl [RES2.jsonl ...]                               the table (us-W/L, our seat)
A pair is "same" when result, rounds and both teams' Ti collected are equal."""
import collections
import json
import sys


def load(paths):
    G = {}
    for p in paths:
        for line in open(p):
            d = json.loads(line)
            G[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
    return G


def main():
    a = sys.argv[1:]
    jobs = a[a.index("--jobs") + 1] if "--jobs" in a else None
    n_sample = int(a[a.index("--sample") + 1]) if "--sample" in a else 12
    paths = [x for x in a if x.endswith(".jsonl")]
    G = load(paths)
    arm = {k: d for k, d in G.items() if k[0] != "v75" and k[0] != "N137"}
    if jobs:
        fired = [k for k, d in arm.items() if d.get("siege")]
        quiet = sorted(k for k, d in arm.items() if not d.get("siege") and not d.get("fail"))
        step = max(1, len(quiet) // max(1, n_sample))
        pick = fired + quiet[::step][:n_sample]
        with open(jobs, "w") as f:
            for k in sorted(set(pick)):
                f.write("v75 %s %s %s %d\n" % k[1:])
        print("base jobs", len(set(pick)), "fired", len(fired))
        return
    rows = collections.OrderedDict()
    for k, d in sorted(arm.items()):
        b = G.get(("v75",) + k[1:])
        key = (k[0], k[2], k[3], k[1])
        r = rows.setdefault(key, collections.Counter())
        r["n"] += 1
        r["fired"] += bool(d.get("siege"))
        r["spawned"] += len(d.get("siege") or [])
        r["arm_w"] += bool(d.get("us_w"))
        r["tb"] += d.get("tb") or 0
        r["tle"] += d.get("tle") or 0
        r["fail"] += bool(d.get("fail"))
        r["lose_arm"] += d.get("lose_r") or 0
        if b is None:
            r["unpaired"] += 1
            continue
        r["paired"] += 1
        r["base_w"] += bool(b.get("us_w"))
        r["lose_base"] += b.get("lose_r") or 0
        same = all(b.get(x) == d.get(x) for x in ("us_w", "turns", "us_ti", "op_ti"))
        r["same"] += same
        if b.get("us_w") and not d.get("us_w"):
            r["WL"] += 1
        if not b.get("us_w") and d.get("us_w"):
            r["LW"] += 1
        if d.get("siege"):
            r["ti_d"] += (d.get("us_ti") or 0) - (b.get("us_ti") or 0)
    print("| arm | cell | opponent | games | fired | spawned | paired | base W | arm W | L→W | W→L | same game | "
          "core-losing rounds base→arm (paired) | our Ti Δ in fired pairs | tb | tle | fail |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    tot = collections.Counter()
    for (arm_n, m, seat, opp), r in rows.items():
        tot.update(r)
        print("| %s | %s %s | %s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d → %d | %+d | %d | %d | %d |" % (
            arm_n, m, seat, opp, r["n"], r["fired"], r["spawned"], r["paired"], r["base_w"], r["arm_w"], r["LW"],
            r["WL"], r["same"], r["lose_base"], r["lose_arm"], r["ti_d"], r["tb"], r["tle"], r["fail"]))
    print("\ntotal: games %d fired %d paired %d L→W %d W→L %d same %d tb %d tle %d fail %d unpaired %d" % (
        tot["n"], tot["fired"], tot["paired"], tot["LW"], tot["WL"], tot["same"], tot["tb"], tot["tle"], tot["fail"],
        tot["unpaired"]))


if __name__ == "__main__":
    main()
