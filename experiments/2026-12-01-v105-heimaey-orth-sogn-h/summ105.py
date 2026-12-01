"""v105 per-cell table (us W/L) from run105.py results.
  python3 -I summ105.py RES.jsonl ARM [--miss]     (the base is v75)
Per (map, seat, opponent) and seed: the arm's W/L, '*' where the switch acted (HO: a land.ring spike / mine mark; SH: a
land.intercept spike or go mark), and the base's W/L and Ti collected (ours) where run. An SH game where land.intercept did
not act is the base's game by construction (icpt.py returns before any action; v104 7: checked 4 times) -> '='.
Flags: NEW-L = arm L where the base W on the same seed; L->W. Ti: the arm's minus the base's collected Ti on paired seeds.
--miss prints the job lines (base games) still needed to pair acted / lost arm games."""
import collections
import json
import sys

rows = [json.loads(x) for x in open(sys.argv[1])]
arm = sys.argv[2]
res = {}
for d in rows:
    if d.get("fail"):
        print("FAIL", d["us"], d["opp"], d["map"], d["seat"], d["seed"], d.get("out", "")[-120:])
        continue
    res[(d["us"], d["opp"], d["map"], d["seat"], d["seed"])] = d


def acted(d):
    if arm == "SH":
        return d.get("ic_spike", 0) + d.get("ic_go", 0) + d.get("icx_spike", 0) + d.get("icx_go", 0) > 0
    return d.get("rg_spike", 0) + d.get("rg_mine", 0) > 0


cells = collections.defaultdict(list)
for (us, opp, m, s, seed) in res:
    if us == arm:
        cells[(m, s, opp)].append(seed)
miss = []
tot = collections.Counter()
for (m, s, opp) in sorted(cells):
    out = []
    c = collections.Counter()
    dti = []
    for seed in sorted(cells[(m, s, opp)]):
        d = res[(arm, opp, m, s, seed)]
        b = res.get(("v75", opp, m, s, seed))
        a = acted(d)
        w = "W" if d["us_w"] else "L"
        c["n"] += 1
        c["w"] += d["us_w"]
        c["acted"] += a
        c["tb"] += d.get("tb", 0)
        c["tle"] += d.get("tle", 0)
        c["pe"] += d.get("pup_err", 0)
        c["ic"] += d.get("ic_spike", 0)
        c["ich"] += d.get("icx_h", d.get("ic_heal", 0))
        c["kills"] += d.get("ic_kills", 0)
        if b is not None:
            bw = "W" if b["us_w"] else "L"
            c["bn"] += 1
            c["bw"] += b["us_w"]
            dti.append((d.get("us_ti") or 0) - (b.get("us_ti") or 0))
            fl = ""
            if b["us_w"] and not d["us_w"]:
                fl = " NEW-L"
                c["newl"] += 1
            elif d["us_w"] and not b["us_w"]:
                fl = " L->W"
                c["lw"] += 1
            out.append("s%d %s%s/%s %d/%d%s" % (seed, w, "*" if a else "", bw, d.get("us_ti") or 0, b.get("us_ti") or 0, fl))
        else:
            if arm == "SH" and not a and d["us_w"]:
                out.append("s%d %s=" % (seed, w))
            else:
                out.append("s%d %s%s/? %d" % (seed, w, "*" if a else "", d.get("us_ti") or 0))
                if (arm == "HO" and not d["us_w"]) or (arm == "SH" and (a or not d["us_w"])):
                    miss.append("v75 %s %s %s %d" % (opp, m, s, seed))
    tot.update(c)
    print("%s %s %-26s arm %d/%d base %d/%d new-L %d L->W %d acted %d dTi_sum %+d | %s" % (
        m, s, opp, c["w"], c["n"], c["bw"], c["bn"], c["newl"], c["lw"], c["acted"], sum(dti), "  ".join(out)))
    if c["ic"] or c["kills"]:
        print("    intercept spikes %d (healer-first %d), enemy builders killed beside them %d" % (c["ic"], c["ich"], c["kills"]))
print("TOTAL arm %d/%d, paired base %d/%d, new-L %d, L->W %d, tb %d, tle %d, pup_err %d" % (
    tot["w"], tot["n"], tot["bw"], tot["bn"], tot["newl"], tot["lw"], tot["tb"], tot["tle"], tot["pe"]))
if "--miss" in sys.argv:
    print("\n".join(miss))
