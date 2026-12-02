#!/usr/bin/env python3
"""Per-cell table of run132 results, every arm against the base arm (our seat's W/L).
  python3 -I sum132.py BASE RES.jsonl [RES.jsonl ...] [--seeds 1-6]
Per (opponent, map, seat) and arm: games, our wins, L->W / W->L against BASE on the same seed, games identical to BASE
(same winner, turns, both Ti collected), heal marks (tend / act / drops), our enemy-side spikes built, alive at r300 /
r500 (mean over games that reached it), our heals on them (Ti spent), enemy Ti collected at r300 / r500 (mean),
v122's oscillation count (mean), exceptions / TLE turns / puppet errors."""
import json
import sys
from collections import defaultdict

base = sys.argv[1]
files = [a for a in sys.argv[2:] if a.endswith(".jsonl")]
seeds = None
if "--seeds" in sys.argv:
    a, b = sys.argv[sys.argv.index("--seeds") + 1].split("-")
    seeds = set(range(int(a), int(b) + 1))
R = {}
for f in files:
    for line in open(f):
        o = json.loads(line)
        if seeds and o["seed"] not in seeds:
            continue
        R[(o["us"], o["opp"], o["map"], o["seat"], o["seed"])] = o
cells = defaultdict(lambda: defaultdict(list))
for (us, opp, m, st, sd), o in R.items():
    cells[(opp, m, st)][us].append(o)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return "%.1f" % (sum(xs) / len(xs)) if xs else "-"


def meanf(xs):
    xs = [x for x in xs if x is not None]
    return "%d" % (sum(xs) / len(xs)) if xs else "-"


print("| opp map seat | arm | n | W | L->W | W->L | same | tend / act / drop (spikes2 / nostand / nopath / lost) / leave "
      "| spikes built | alive r300 / r500 | our heals | enemy Ti r300 / r500 | osc | tb / tle / pup |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
tot = defaultdict(lambda: [0, 0, 0, 0, 0])
for k in sorted(cells):
    arms = cells[k]
    b = {o["seed"]: o for o in arms.get(base, [])}
    for us in sorted(arms, key=lambda u: (u != base, u)):
        G = arms[us]
        w = sum(1 for o in G if o.get("us_w"))
        lw = wl = same = 0
        for o in G:
            p = b.get(o["seed"])
            if p is None or us == base:
                continue
            if o.get("us_w") and not p.get("us_w"):
                lw += 1
            if p.get("us_w") and not o.get("us_w"):
                wl += 1
            if (o.get("us_w"), o.get("turns"), o.get("us_ti"), o.get("op_ti")) == \
                    (p.get("us_w"), p.get("turns"), p.get("us_ti"), p.get("op_ti")):
                same += 1
        mk = defaultdict(int)
        for o in G:
            for kk, v in (o.get("mk") or {}).items():
                if not kk.endswith("_r"):
                    mk[kk] += v
        drops = "%d (%d / %d / %d / %d)" % (sum(v for kk, v in mk.items() if kk.startswith("drop")),
                                            mk["drop_why=spikes2"] + mk["drop_why=spikes3"], mk["drop_why=nostand"],
                                            mk["drop_why=nopath"], mk["drop_why=lost"] + mk["drop_why=unseen"])
        t = tot[us]
        t[0] += len(G)
        t[1] += w
        t[2] += lw
        t[3] += wl
        t[4] += same
        print("| %s %s %s | %s | %d | %d | %s | %s | %s | %d / %d / %s / %d | %s | %s / %s | %s | %s / %s | %s | %d / %d / %d |" % (
            k[0], k[1], k[2], us, len(G), w, "-" if us == base else lw, "-" if us == base else wl,
            "-" if us == base else same, mk["tend"], mk["act"], drops, mk["leave"], mean([o.get("sp_n") for o in G]),
            mean([o.get("sp_alive", {}).get("300") for o in G]), mean([o.get("sp_alive", {}).get("500") for o in G]),
            mean([o.get("sp_heals") for o in G]), meanf([o.get("en_ti", {}).get("300") for o in G]),
            meanf([o.get("en_ti", {}).get("500") for o in G]), mean([o.get("osc") for o in G]), sum(o.get("tb", 0) for o in G),
            sum(o.get("tle", 0) or 0 for o in G), sum(o.get("pup_err", 0) or 0 for o in G)))
print()
for us, t in sorted(tot.items()):
    print("%s: games %d, W %d, L->W %d, W->L %d, same %d" % (us, *t))
