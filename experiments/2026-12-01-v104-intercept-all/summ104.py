"""v104 per-cell table (us terms) from run104.py results.
  python3 -I summ104.py RES.jsonl [ARM]        (ARM default H; the base is v75)
Per (map, seat, opponent): the arm's seeds as W/L, with '*' where land.intercept acted (a spike or a go mark); the base's
result where it was run; a game where the arm did not act is the base's game by construction (the branch returns before
any action) and is shown as '='. Flags: NEW-L = arm L where the base W on the same seed; L->W. Sums of spikes, healer-first
spikes, go marks, enemy builders killed beside the spikes, Tracebacks, TLE turns, puppet errors."""
import collections
import json
import sys

rows = [json.loads(x) for x in open(sys.argv[1])]
arm = sys.argv[2] if len(sys.argv) > 2 else "H"
res = {}
for d in rows:
    if d.get("fail"):
        print("FAIL", d)
        continue
    res[(d["us"], d["opp"], d["map"], d["seat"], d["seed"])] = d
cells = collections.defaultdict(list)
for (us, opp, m, s, seed), d in res.items():
    if us == arm:
        cells[(m, s, opp)].append(seed)
tot = collections.Counter()
for (m, s, opp) in sorted(cells):
    out, new_l, lw = [], 0, 0
    c = collections.Counter()
    for seed in sorted(cells[(m, s, opp)]):
        d = res[(arm, opp, m, s, seed)]
        acted = d.get("ic_spike", 0) + d.get("ic_go", 0) > 0
        b = res.get(("v75", opp, m, s, seed))
        w = "W" if d["us_w"] else "L"
        if b is None:
            bw = "=" if not acted else "?"
        else:
            bw = "W" if b["us_w"] else "L"
            if bw == "W" and w == "L":
                new_l += 1
            if bw == "L" and w == "W":
                lw += 1
        out.append("s%d %s%s/%s" % (seed, w, "*" if acted else "", bw))
        for k in ("ic_spike", "ic_heal", "ic_go", "ic_kills", "tb", "tle", "pup_err"):
            c[k] += d.get(k, 0) or 0
        c["acted"] += acted
        c["games"] += 1
        c["w"] += d["us_w"]
    tot.update(c)
    tot["new_l"] += new_l
    tot["lw"] += lw
    print("%-10s %s %-28s %d/%d  %s | spikes %d (heal %d) go %d kills %d acted %d | NEW-L %d L->W %d | tb %d tle %d pe %d" % (
        m, s, opp, c["w"], c["games"], " ".join(out), c["ic_spike"], c["ic_heal"], c["ic_go"], c["ic_kills"], c["acted"],
        new_l, lw, c["tb"], c["tle"], c["pup_err"]))
print("total", dict(tot))
