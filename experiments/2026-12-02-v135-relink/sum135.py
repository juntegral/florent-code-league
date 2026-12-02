"""Paired summary of run135.py results. python3 -I sum135.py RES.jsonl [RES...] [--a base] [--b RC] [--cells]
Per cell (opponent, map, seat): seeds played by both arms, us-W of each, flips by seed (L->W, W->L), and the means of
abandoned Ti harvester-rounds, ore down rounds before r500 near (<=4) / far, Ti collected at r200 / r500 / end, and the
reconnect marks of arm b. Totals at the end. Errors: tracebacks / TLE / failed games."""
import json, statistics as st, sys
from collections import defaultdict

args = [a for a in sys.argv[1:] if not a.startswith("--")]
A = sys.argv[sys.argv.index("--a") + 1] if "--a" in sys.argv else "base"
B = sys.argv[sys.argv.index("--b") + 1] if "--b" in sys.argv else "RC"
args = [a for a in args if a not in (A, B)]
rows = []
for f in args:
    rows += [json.loads(l) for l in open(f)]
by = {}
for d in rows:
    by[(d["us"], d["opp"], d["map"], d["seat"], d["seed"])] = d
cells = defaultdict(list)
for (us, opp, m, seat, seed), d in by.items():
    if us == A and (B, opp, m, seat, seed) in by:
        cells[(opp, m, seat)].append((seed, d, by[(B, opp, m, seat, seed)]))


def mean(v):
    v = [x for x in v if x is not None]
    return round(st.mean(v)) if v else None


tot = defaultdict(int)
sums = defaultdict(list)
print("| cell | n | %s W | %s W | L->W | W->L | ab %s -> %s | down<=4 | down5+ | tc200 | tc500 | end Ti | marks %s |" % (A, B, A, B, B))
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(cells):
    ps = sorted(cells[k], key=lambda t: t[0])
    wa = sum(1 for _, a, b in ps if a.get("us_w"))
    wb = sum(1 for _, a, b in ps if b.get("us_w"))
    lw = [s for s, a, b in ps if not a.get("us_w") and b.get("us_w")]
    wl = [s for s, a, b in ps if a.get("us_w") and not b.get("us_w")]
    same = sum(1 for _, a, b in ps if a.get("us_ti") == b.get("us_ti") and a.get("op_ti") == b.get("op_ti") and a.get("turns") == b.get("turns"))
    mk = defaultdict(int)
    for _, a, b in ps:
        for kk, v in b.get("mk", {}).items():
            if not kk.endswith("_r"):
                mk[kk.replace("line.reconnect ", "rc.")] += v
    for nm, key in (("ab", "aband_ti"), ("dn", "down500_near"), ("df", "down500_far"), ("t2", "tc200"), ("t5", "tc500"), ("te", "us_ti")):
        sums[nm + "a"] += [a.get(key) for _, a, b in ps]
        sums[nm + "b"] += [b.get(key) for _, a, b in ps]
    tot["n"] += len(ps)
    tot["wa"] += wa
    tot["wb"] += wb
    tot["lw"] += len(lw)
    tot["wl"] += len(wl)
    tot["same"] += same
    for _, a, b in ps:
        for d in (a, b):
            tot["tb"] += d.get("tb") or 0
            tot["tle"] += d.get("tle") or 0
            tot["fail"] += 1 if d.get("fail") else 0
    print("| %s %s %s | %d | %d | %d | %s | %s | %s -> %s | %s -> %s | %s -> %s | %s -> %s | %s -> %s | %s -> %s | %s |" % (
        k[0].replace("pup:", ""), k[1], k[2], len(ps), wa, wb, lw or "-", wl or "-",
        mean([a.get("aband_ti") for _, a, b in ps]), mean([b.get("aband_ti") for _, a, b in ps]),
        mean([a.get("down500_near") for _, a, b in ps]), mean([b.get("down500_near") for _, a, b in ps]),
        mean([a.get("down500_far") for _, a, b in ps]), mean([b.get("down500_far") for _, a, b in ps]),
        mean([a.get("tc200") for _, a, b in ps]), mean([b.get("tc200") for _, a, b in ps]),
        mean([a.get("tc500") for _, a, b in ps]), mean([b.get("tc500") for _, a, b in ps]),
        mean([a.get("us_ti") for _, a, b in ps]), mean([b.get("us_ti") for _, a, b in ps]),
        dict(mk) or "-"))
print()
print("total pairs %d: %s W %d, %s W %d, L->W %d, W->L %d, identical games %d; tracebacks %d, TLE %d, failed %d" % (
    tot["n"], A, tot["wa"], B, tot["wb"], tot["lw"], tot["wl"], tot["same"], tot["tb"], tot["tle"], tot["fail"]))
print("means %s -> %s: abandoned Ti harvester-rounds %s -> %s; down<=4 %s -> %s; down5+ %s -> %s; tc200 %s -> %s; tc500 %s -> %s; end Ti %s -> %s" % (
    A, B, mean(sums["aba"]), mean(sums["abb"]), mean(sums["dna"]), mean(sums["dnb"]), mean(sums["dfa"]), mean(sums["dfb"]),
    mean(sums["t2a"]), mean(sums["t2b"]), mean(sums["t5a"]), mean(sums["t5b"]), mean(sums["tea"]), mean(sums["teb"])))
