#!/usr/bin/env python3
"""v141 tables: python3 -I sum141.py ARM [BASE] [--seeds 1-6] RES.jsonl [RES...]  (BASE default v75)
Per cell (opponent, map, our seat), paired seeds only, our-seat W/L: wins base -> arm, L->W, W->L, games identical
(turns, Ti us / them), the side marks (builds, takes, ends), the side outcome (per build: S dead within 20 rounds, the
healer B dead within 20 / left its tile within 20, T's life), our enemy-side spikes (built, alive r300 / r500), enemy
Ti collected r300 / r500, enemy counter-spikes (count, median life, heals on them), back-and-forth (osc), TLE turns,
tracebacks."""
import json
import statistics
import sys

args = [a for a in sys.argv[1:]]
seeds = None
if "--seeds" in args:
    i = args.index("--seeds")
    a, b = args[i + 1].split("-")
    seeds = set(range(int(a), int(b) + 1))
    del args[i:i + 2]
arm = args[0]
base = "v75"
files = args[1:]
if files and not files[0].endswith(".jsonl"):
    base = files[0]
    files = files[1:]
rows = {}
for f in files:
    for line in open(f):
        d = json.loads(line)
        if d.get("fail") or (seeds and d["seed"] not in seeds):
            continue
        rows[(d["us"], d["opp"], d["map"], d["seat"], d["seed"])] = d


def mean(xs):
    xs = [x for x in xs if x is not None]
    return "%.1f" % (sum(xs) / len(xs)) if xs else "-"


def med(xs):
    return "%d" % statistics.median(xs) if xs else "-"


cells = sorted({k[1:4] for k in rows if k[0] == arm})
print("| opp | map seat | seeds | W %s->%s | L->W | W->L | same | side build / take | S dead <=20 | B dead <=20 / left <=20 | "
      "T life (alive) | raid spikes | alive r300 / r500 | en Ti r300 / r500 | counter n / med life / heals | osc | TLE b/a | tb |"
      % (base, arm))
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
tot = dict(n=0, lw=0, wl=0, same=0, tle_b=0, tle_a=0, tb=0, build=0)
flips = []
for c in cells:
    ss = sorted(k[4] for k in rows if k[0] == arm and k[1:4] == c and (base,) + c + (k[4],) in rows)
    if not ss:
        continue
    A = [rows[(arm,) + c + (s,)] for s in ss]
    B = [rows[(base,) + c + (s,)] for s in ss]
    lw = [s for s, a, b in zip(ss, A, B) if a.get("us_w") and not b.get("us_w")]
    wl = [s for s, a, b in zip(ss, A, B) if b.get("us_w") and not a.get("us_w")]
    same = sum(1 for a, b in zip(A, B) if (a.get("turns"), a.get("us_ti"), a.get("op_ti")) ==
               (b.get("turns"), b.get("us_ti"), b.get("op_ti")))
    flips += [("L->W", c, s) for s in lw] + [("W->L", c, s) for s in wl]
    outs = [o for a in A for o in a.get("side_out", [])]
    nb = len(outs)
    s20 = sum(1 for o in outs if o.get("s_died") is not None and o["s_died"] <= 20)
    b20 = sum(1 for o in outs if o.get("b_died") is not None and o["b_died"] <= 20)
    bl20 = sum(1 for o in outs if o.get("b_left") is not None and o["b_left"] <= 20)
    tl = [o.get("t_life") for o in outs if "t_life" in o]
    tla = sum(1 for x in tl if x is None)
    takes = sum(a.get("mk", {}).get("take", 0) for a in A)

    def al(G, R):
        return mean([g.get("sp_alive", {}).get(str(R)) for g in G])

    def et(G, R):
        return mean([g.get("en_ti", {}).get(str(R)) for g in G])

    def cs(G):
        lives = [x for g in G for x in g.get("cs_life", [])]
        return "%s / %s / %s" % (mean([g.get("cs_n") for g in G]), med(lives), mean([g.get("cs_heals") for g in G]))
    tb_, ta_ = sum(b.get("tle", 0) for b in B), sum(a.get("tle", 0) for a in A)
    tbk = sum(a.get("tb", 0) + b.get("tb", 0) for a, b in zip(A, B))
    tot["n"] += len(ss)
    tot["lw"] += len(lw)
    tot["wl"] += len(wl)
    tot["same"] += same
    tot["tle_b"] += tb_
    tot["tle_a"] += ta_
    tot["tb"] += tbk
    tot["build"] += nb
    print("| %s | %s %s | %s | %d->%d | %s | %s | %d | %d / %d | %d | %d / %d | %s (%d) | %s->%s | %s->%s / %s->%s | "
          "%s->%s / %s->%s | %s -> %s | %s->%s | %d/%d | %d |" % (
              c[0], c[1], c[2], "%d-%d" % (ss[0], ss[-1]) if len(ss) > 1 else ss[0],
              sum(1 for b in B if b.get("us_w")), sum(1 for a in A if a.get("us_w")),
              ",".join(map(str, lw)) or 0, ",".join(map(str, wl)) or 0, same, nb, takes, s20, b20, bl20,
              mean([x for x in tl if x is not None]), tla, mean([b.get("sp_n") for b in B]), mean([a.get("sp_n") for a in A]),
              al(B, 300), al(A, 300), al(B, 500), al(A, 500), et(B, 300), et(A, 300), et(B, 500), et(A, 500), cs(B), cs(A),
              mean([b.get("osc") for b in B]), mean([a.get("osc") for a in A]), tb_, ta_, tbk))
print()
print("pairs %d, L->W %d, W->L %d, identical %d, side builds %d, TLE turns %s %d / %s %d, tracebacks %d" % (
    tot["n"], tot["lw"], tot["wl"], tot["same"], tot["build"], base, tot["tle_b"], arm, tot["tle_a"], tot["tb"]))
for f in flips:
    print(f)
