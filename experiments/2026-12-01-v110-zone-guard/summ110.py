"""Before / after per cell for v110 (us W/L), from run110.py lines.
  python3 -I summ110.py RES.jsonl ARM BASE [--md]
A game of ARM whose guard never acted (no DL guard.zone mark) is its own base game (zguard returns False before any action);
otherwise the BASE game of the same (opp, map, seat, seed) is read. Per (map, seat, opponent): W/L before -> after per seed,
flips L->W / W->L, guard spikes / mines / go / hold, enemy builders killed within 20 rounds beside a guard spike / mine,
enemy builders died (all causes), our harvesters lost before / after, errors (tracebacks, TLE, puppet errors, fails)."""
import json
import sys
from collections import defaultdict


def fired(o):
    return (o.get("zg_spike", 0) + o.get("zg_mine", 0) + o.get("zg_go", 0) + o.get("zg_hold", 0)) > 0


def main():
    res, arm, base = sys.argv[1], sys.argv[2], sys.argv[3]
    md = "--md" in sys.argv
    A, B = {}, {}
    err = 0
    for line in open(res):
        o = json.loads(line)
        k = (o["opp"], o["map"], o["seat"], int(o["seed"]))
        if o.get("fail") or o.get("tb") or o.get("tle") or o.get("pup_err"):
            err += 1
            print("ERR", o["us"], k, {x: o.get(x) for x in ("fail", "tb", "tle", "pup_err", "out")})
        if o["us"] == arm:
            A[k] = o
        elif o["us"] == base:
            B[k] = o
    cells = defaultdict(list)
    for k, a in sorted(A.items()):
        b = a if not fired(a) else B.get(k)
        cells[(a["map"], a["seat"], a["opp"])].append((k[3], a, b))
    tot = defaultdict(int)
    rows = []
    for (m, s, opp), lst in sorted(cells.items()):
        bw = aw = n = lw = wl = pend = 0
        g = defaultdict(int)
        seeds = []
        for sd, a, b in lst:
            if b is None:
                pend += 1
                seeds.append("%d:?%s" % (sd, "W" if a["us_w"] else "L"))
                continue
            n += 1
            bw += b["us_w"]
            aw += a["us_w"]
            lw += (not b["us_w"]) and a["us_w"]
            wl += b["us_w"] and not a["us_w"]
            seeds.append("%d:%s%s%s" % (sd, "W" if b["us_w"] else "L", "W" if a["us_w"] else "L", "*" if fired(a) else "="))
            for x in ("zg_spike", "zg_mine", "zg_go", "zg_hold", "zg_kills", "e_builders_died", "harv_lost"):
                g[x] += a.get(x, 0) or 0
            g["harv_lost_b"] += b.get("harv_lost", 0) or 0
            g["e_died_b"] += b.get("e_builders_died", 0) or 0
            g["fired"] += fired(a)
        for x in g:
            tot[x] += g[x]
        tot["n"] += n
        tot["lw"] += lw
        tot["wl"] += wl
        rows.append((m, s, opp, n, bw, aw, lw, wl, pend, g, " ".join(seeds)))
    if md:
        print("| 지도 | 자리 | 상대 | 판 | 전 W | 후 W | L→W | W→L | 켜진 판 | 가시/지뢰/go/hold | 가시·지뢰 곁 죽인 적 빌더 | 죽은 적 빌더 전→후 | 잃은 하베스터 전→후 | 씨앗(전후) |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for (m, s, opp, n, bw, aw, lw, wl, pend, g, seeds) in rows:
        if md:
            print("| %s | %s | %s | %d | %d | %d | %d | %d | %d | %d/%d/%d/%d | %d | %d→%d | %d→%d | %s |" % (
                m, s, opp, n, bw, aw, lw, wl, g["fired"], g["zg_spike"], g["zg_mine"], g["zg_go"], g["zg_hold"],
                g["zg_kills"], g["e_died_b"], g["e_builders_died"], g["harv_lost_b"], g["harv_lost"], seeds))
        else:
            print("%-10s %s %-22s n=%d W %d->%d  L>W %d W>L %d pend %d fired %d sp %d mi %d go %d ho %d kill %d edied %d->%d harv %d->%d  %s" % (
                m, s, opp, n, bw, aw, lw, wl, pend, g["fired"], g["zg_spike"], g["zg_mine"], g["zg_go"], g["zg_hold"],
                g["zg_kills"], g["e_died_b"], g["e_builders_died"], g["harv_lost_b"], g["harv_lost"], seeds))
    print("TOTAL games %d  L->W %d  W->L %d  fired %d  spikes %d mines %d go %d hold %d kills %d  harv lost %d->%d  errors %d" % (
        tot["n"], tot["lw"], tot["wl"], tot["fired"], tot["zg_spike"], tot["zg_mine"], tot["zg_go"], tot["zg_hold"],
        tot["zg_kills"], tot["harv_lost_b"], tot["harv_lost"], err))


if __name__ == "__main__":
    main()
