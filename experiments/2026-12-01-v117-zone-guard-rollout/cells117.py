"""Per-cell verdict for v117 (keep a cell only with 0 new us-losses), from run117 lines.
  python3 -I cells117.py ARM BASE RES.jsonl [RES.jsonl ...]
Per (map, seat): games paired, W before -> after, L->W, W->L (and where), games where the guard acted, guard spikes / mines
/ go / hold / line refusals, enemy builders killed beside a guard spike / mine within 20 rounds, enemy harmful builds
beside my harvesters / lines before -> after (all paired games, and only the games where the guard acted), errors
(tracebacks, TLE turns, puppet errors), runs that died, and the verdict (keep: W->L 0, errors 0)."""
import json
import sys
from collections import defaultdict


def fired(o):
    return (o.get("zg_spike", 0) + o.get("zg_mine", 0) + o.get("zg_go", 0) + o.get("zg_hold", 0)) > 0


def main():
    arm, base = sys.argv[1], sys.argv[2]
    A, B = {}, {}
    died = defaultdict(int)
    for f in sys.argv[3:]:
        for line in open(f):
            o = json.loads(line)
            if o["us"] not in (arm, base):
                continue
            k = (o["opp"], o["map"], o["seat"], int(o["seed"]))
            if o.get("fail"):
                died[(o["map"], o["seat"])] += 1
                continue
            (A if o["us"] == arm else B)[k] = o
    cells = defaultdict(lambda: defaultdict(int))
    wl = defaultdict(list)
    lw = defaultdict(list)
    for k, a in A.items():
        b = B.get(k)
        if b is None:
            continue
        c = cells[(k[1], k[2])]
        c["n"] += 1
        c["bw"] += bool(b["us_w"])
        c["aw"] += bool(a["us_w"])
        if b["us_w"] and not a["us_w"]:
            wl[(k[1], k[2])].append("%s s%d" % (k[0].split("~")[-1], k[3]))
        if a["us_w"] and not b["us_w"]:
            lw[(k[1], k[2])].append("%s s%d" % (k[0].split("~")[-1], k[3]))
        c["fired"] += fired(a)
        for x in ("zg_spike", "zg_mine", "zg_go", "zg_hold", "zg_line", "zg_kills"):
            c[x] += a.get(x, 0) or 0
        c["harm_b"] += b.get("e_harm", 0) or 0
        c["harm_a"] += a.get("e_harm", 0) or 0
        if fired(a):
            c["fharm_b"] += b.get("e_harm", 0) or 0
            c["fharm_a"] += a.get("e_harm", 0) or 0
        for o in (a, b):
            c["err"] += bool(o.get("tb") or o.get("tle") or o.get("pup_err"))
    for (m, s), c in sorted(cells.items()):
        keep = not wl[(m, s)] and not c["err"]
        print("%-9s %s n=%d W %d->%d L>W %d %s W>L %d %s fired %d sp/mi/go/ho/line %d/%d/%d/%d/%d kills %d harm %d->%d (fired games %d->%d) err %d died %d -> %s" % (
            m, s, c["n"], c["bw"], c["aw"], len(lw[(m, s)]), lw[(m, s)], len(wl[(m, s)]), wl[(m, s)], c["fired"],
            c["zg_spike"], c["zg_mine"], c["zg_go"], c["zg_hold"], c["zg_line"], c["zg_kills"], c["harm_b"], c["harm_a"],
            c["fharm_b"], c["fharm_a"], c["err"], died[(m, s)], "KEEP" if keep else "drop"))


if __name__ == "__main__":
    main()
