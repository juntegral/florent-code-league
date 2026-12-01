"""Before / after per cell for v117 (us W/L), from run117.py lines. Unlike summ110.py every ARM game is paired with the
BASE game of the same (opp, map, seat, seed) (track.share writes the core's store even when the guard does nothing).
  python3 -I summ117.py ARM BASE RES.jsonl [RES.jsonl ...] [--md] [--seeds 1-6]
Per (map, seat, opponent): W before -> after, L->W / W->L, games where the guard acted (a spike / mine / go / hold mark),
spikes / mines / go / hold / line refusals, enemy builders killed within 20 rounds beside a guard spike / mine,
enemy harmful builds beside my harvesters / lines (run117 e_harm) before -> after, our harvesters lost before -> after,
the seeds (before, after, * = the guard acted), and the errors (tracebacks, TLE turns, puppet errors, fails)."""
import json
import sys
from collections import defaultdict


def fired(o):
    return (o.get("zg_spike", 0) + o.get("zg_mine", 0) + o.get("zg_go", 0) + o.get("zg_hold", 0)) > 0


def main():
    arm, base = sys.argv[1], sys.argv[2]
    files = [a for a in sys.argv[3:] if a.endswith(".jsonl")]
    md = "--md" in sys.argv
    lo, hi = 1, 99
    if "--seeds" in sys.argv:
        lo, hi = (int(v) for v in sys.argv[sys.argv.index("--seeds") + 1].split("-"))
    A, B = {}, {}
    err = []
    for f in files:
        for line in open(f):
            o = json.loads(line)
            k = (o["opp"], o["map"], o["seat"], int(o["seed"]))
            if not lo <= k[3] <= hi:
                continue
            if o["us"] not in (arm, base):
                continue
            if o.get("fail") or o.get("tb") or o.get("tle") or o.get("pup_err"):
                err.append((o["us"], k, {x: o.get(x) for x in ("fail", "tb", "tle", "pup_err")}))
            if o.get("fail"):
                continue                # no result (the run died): rerun it, it is not paired
            (A if o["us"] == arm else B)[k] = o
    cells = defaultdict(list)
    for k, a in sorted(A.items()):
        cells[(a["map"], a["seat"], a["opp"].split("~")[-1])].append((k[3], a, B.get(k)))
    tot = defaultdict(int)
    if md:
        print("| 지도 자리 | 상대 | 판 | 전 W → 후 W | L→W / W→L | 켜진 판 | 가시/지뢰/go/hold/줄 거절 | 곁에서 죽은 적 빌더 | 적 해로운 짓기 전→후 | 잃은 하베스터 전→후 | 씨앗 |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
    for (m, s, opp), lst in sorted(cells.items()):
        g = defaultdict(int)
        seeds = []
        for sd, a, b in lst:
            if b is None:
                seeds.append("%d:?%s" % (sd, "W" if a["us_w"] else "L"))
                g["pend"] += 1
                continue
            g["n"] += 1
            g["bw"] += bool(b["us_w"])
            g["aw"] += bool(a["us_w"])
            g["lw"] += (not b["us_w"]) and bool(a["us_w"])
            g["wl"] += bool(b["us_w"]) and not a["us_w"]
            g["fired"] += fired(a)
            for x in ("zg_spike", "zg_mine", "zg_go", "zg_hold", "zg_line", "zg_kills", "harv_lost", "e_harm"):
                g[x] += a.get(x, 0) or 0
            g["harv_lost_b"] += b.get("harv_lost", 0) or 0
            g["e_harm_b"] += b.get("e_harm", 0) or 0
            seeds.append("%d:%s%s%s" % (sd, "W" if b["us_w"] else "L", "W" if a["us_w"] else "L", "*" if fired(a) else ""))
        for x, v in g.items():
            tot[x] += v
        if md:
            print("| %s %s | %s | %d | %d → %d | %d / %d | %d | %d/%d/%d/%d/%d | %d | %d→%d | %d→%d | %s |" % (
                m, s, opp, g["n"], g["bw"], g["aw"], g["lw"], g["wl"], g["fired"], g["zg_spike"], g["zg_mine"],
                g["zg_go"], g["zg_hold"], g["zg_line"], g["zg_kills"], g["e_harm_b"], g["e_harm"], g["harv_lost_b"],
                g["harv_lost"], " ".join(seeds)))
        else:
            print("%-9s %s %-18s n=%d W %d->%d L>W %d W>L %d fired %d sp/mi/go/ho/line %d/%d/%d/%d/%d kill %d harm %d->%d harv %d->%d %s" % (
                m, s, opp, g["n"], g["bw"], g["aw"], g["lw"], g["wl"], g["fired"], g["zg_spike"], g["zg_mine"],
                g["zg_go"], g["zg_hold"], g["zg_line"], g["zg_kills"], g["e_harm_b"], g["e_harm"], g["harv_lost_b"],
                g["harv_lost"], " ".join(seeds)))
    print("TOTAL games %d L->W %d W->L %d fired %d spikes %d mines %d go %d hold %d line %d kills %d harm %d->%d harv %d->%d pending %d errors %d" % (
        tot["n"], tot["lw"], tot["wl"], tot["fired"], tot["zg_spike"], tot["zg_mine"], tot["zg_go"], tot["zg_hold"],
        tot["zg_line"], tot["zg_kills"], tot["e_harm_b"], tot["e_harm"], tot["harv_lost_b"], tot["harv_lost"], tot["pend"],
        len(err)))
    for e in err:
        print("ERR", e)


if __name__ == "__main__":
    main()
