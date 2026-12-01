"""Before/after per cell (us terms) of run118.py results (copy of v116 summ116.py): python3 -I summ118.py RES.jsonl ARM [BASE] [--md]
Per opponent: base W/n, arm W/n, flips (L->W, W->L with seeds), pairs equal game for game (winner, turns, both Ti),
mean Ti collected us / them, rounds with stock >= 500, stock at the end, games where a switch fired (DL defense.far or DL defense.stale),
Tracebacks, TLE turns, puppet errors."""
import collections, json, sys

rows = [json.loads(l) for f in sys.argv[1].split(",") for l in open(f)]
arm = sys.argv[2]
base = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else "base"
md = "--md" in sys.argv
G = collections.defaultdict(dict)
for r in rows:
    if r.get("fail"):
        print("FAIL", r)
        continue
    G[(r["opp"], r["map"], r["seat"])][(r["us"], r["seed"])] = r


def key(r):
    return (r["us_w"], r["turns"], r["us_ti"], r["op_ti"])


def mean(xs):
    return sum(xs) / len(xs) if xs else 0


tot = collections.Counter()
if md:
    print("| 상대 | 지도 자리 | 바탕 W | %s W | 뒤집힘 | 판 같음 | 모은 Ti 우리/그들 (바탕 → %s) | 재고≥500 라운드 | 끝 재고 | 켜진 판 |" % (arm, arm))
    print("|---|---|---|---|---|---|---|---|---|---|")
for (opp, m, seat), d in sorted(G.items()):
    seeds = sorted(set(s for u, s in d if u == arm) & set(s for u, s in d if u == base))
    if not seeds:
        continue
    b = [d[(base, s)] for s in seeds]
    a = [d[(arm, s)] for s in seeds]
    lw = [s for s in seeds if not d[(base, s)]["us_w"] and d[(arm, s)]["us_w"]]
    wl = [s for s in seeds if d[(base, s)]["us_w"] and not d[(arm, s)]["us_w"]]
    same = sum(1 for s in seeds if key(d[(base, s)]) == key(d[(arm, s)]))
    fired = sum(1 for x in a if x.get("far", 0) + x.get("stale", 0) > 0)
    bad = sum(x.get("tb", 0) + x.get("tle", 0) + x.get("pup_err", 0) for x in a + b)
    tot.update({"n": len(seeds), "lw": len(lw), "wl": len(wl), "same": same, "bad": bad, "fired": fired})
    f = (opp, m, seat, sum(x["us_w"] for x in b), sum(x["us_w"] for x in a), len(seeds),
         "L->W %s" % lw if lw else "", "W->L %s" % wl if wl else "", same,
         mean([x["us_ti"] for x in b]), mean([x["op_ti"] for x in b]), mean([x["us_ti"] for x in a]),
         mean([x["op_ti"] for x in a]), mean([x.get("n500", 0) for x in b]), mean([x.get("n500", 0) for x in a]),
         mean([x.get("stock_end", 0) for x in b]), mean([x.get("stock_end", 0) for x in a]), fired, bad)
    if md:
        print("| %s | %s %s | %d/%d | %d/%d | %s | %d | %.0f/%.0f → %.0f/%.0f | %.0f → %.0f | %.0f → %.0f | %d |" % (
            f[0], f[1], f[2], f[3], f[5], f[4], f[5], (f[6] + " " + f[7]).strip() or "-", f[8], f[9], f[10], f[11],
            f[12], f[13], f[14], f[15], f[16], f[17]))
    else:
        print("%-22s %-6s %s base %d/%d arm %d/%d %s %s same=%d Ti %.0f/%.0f -> %.0f/%.0f n500 %.0f -> %.0f stock_end %.0f -> %.0f fired=%d bad=%d" % (
            f[0], f[1], f[2], f[3], f[5], f[4], f[5], f[6], f[7], f[8], f[9], f[10], f[11], f[12], f[13], f[14], f[15],
            f[16], f[17], f[18]))
print("TOTAL", dict(tot))
