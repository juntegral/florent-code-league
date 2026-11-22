#!/usr/bin/env python3
"""Tables for docs/selection-argument-5.md from scan5_games.jsonl (counts only, no replay is opened here).
Populations: band (ops/gauntlets.json set band, without oresund) and top8 (ladder ranks 1-8); a top8 row that is also a
band row (Pantheon's band games) is shown in both and marked. Groups inside a population: tag (v11, v10, v4d, old) and
opponent. Definitions are in scan5.py's docstring.

  python3 -I experiments/2026-11-22-selection-5/tables5.py > experiments/2026-11-22-selection-5/tables5.txt"""
import collections
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def frac(a, b):
    return "%d/%d" % (a, b)


def groups(R):
    out = []
    for pop in ("band", "top8"):
        P = [r for r in R if r["pop"] == pop]
        out.append((pop + " all", P))
        for tag in ("v11", "v10", "v4d", "old"):
            T = [r for r in P if r["tag"] == tag]
            if T:
                out.append(("%s %s" % (pop, tag), T))
        cur = [r for r in P if r["tag"] in ("v11", "v4d")]
        out.append((pop + " v11+v4d", cur))
        for opp in sorted(set(r["opp"] for r in P)):
            out.append(("%s | %s" % (pop, opp), [r for r in P if r["opp"] == opp]))
    return out


def main():
    R = [json.loads(l) for l in open(os.path.join(HERE, "scan5_games.jsonl"))]
    print("$ python3 -I experiments/2026-11-22-selection-5/tables5.py")
    print("rows %d: %s" % (len(R), dict(collections.Counter((r["pop"], r["tag"]) for r in R))))
    print("top8 rows that are also band rows: %d" % sum(1 for r in R if r["pop"] == "top8" and r["also_band"]))
    GR = groups(R)

    print("\n== T1 games, wins, enemy spikes touching our line (touch), by core vision [model]")
    print("%-34s %5s %5s | %9s %9s | %7s %7s %7s | %8s %8s" % ("group", "games", "won", "touch g", "touch g W", "spikes", "vis", "out", "g out", "g out W"))
    for name, X in GR:
        W = [r for r in X if r["won"]]
        tg = [r for r in X if r["touch"]]
        sp = sum(len(r["touch"]) for r in X)
        vis = sum(sum(1 for t in r["touch"] if t[3]) for r in X)
        go = [r for r in X if any(not t[3] for t in r["touch"])]
        print("%-34s %5d %5d | %9d %9d | %7d %7d %7d | %8d %8d" % (name, len(X), len(W), len(tg), sum(1 for r in tg if r["won"]),
              sp, vis, sp - vis, len(go), sum(1 for r in go if r["won"])))

    print("\n== T2 touch spikes by Chebyshev distance d to our core block (d2, d3-4, d5-6, d7+), and how many ever died")
    print("%-34s %6s %6s %6s %6s | %10s %10s" % ("group", "d2", "d3-4", "d5-6", "d7+", "died vis", "died out"))
    for name, X in GR:
        c = collections.Counter()
        dv = [0, 0]
        do = [0, 0]
        for r in X:
            for b, d, dist, vis, t0 in r["touch"]:
                c["d2" if dist <= 2 else "d3-4" if dist <= 4 else "d5-6" if dist <= 6 else "d7+"] += 1
                k = dv if vis else do
                k[1] += 1
                k[0] += 1 if d is not None else 0
        print("%-34s %6d %6d %6d %6d | %10s %10s" % (name, c["d2"], c["d3-4"], c["d5-6"], c["d7+"], frac(*dv), frac(*do)))

    print("\n== T3 (D3) line buildings of ours placed in reach of a live enemy spike: placed, died under, base Ti; games; won games")
    print("%-34s %6s %6s %6s %6s | %7s %7s %7s | %6s %6s %9s %9s" % ("group", "placed", "died", "surv", "baseTi", "pl vis", "pl out", "died out", "games", "g won", "pl in won", "surv won"))
    for name, X in GR:
        pl = sum(r["placed"]["vis"][0] + r["placed"]["out"][0] for r in X)
        di = sum(r["placed"]["vis"][1] + r["placed"]["out"][1] for r in X)
        ti = sum(r["placed"]["vis"][2] + r["placed"]["out"][2] for r in X)
        pv = sum(r["placed"]["vis"][0] for r in X)
        po = sum(r["placed"]["out"][0] for r in X)
        do = sum(r["placed"]["out"][1] for r in X)
        g = [r for r in X if r["placed"]["vis"][0] + r["placed"]["out"][0] > 0]
        gw = [r for r in g if r["won"]]
        plw = sum(r["placed"]["vis"][0] + r["placed"]["out"][0] for r in gw)
        sw = plw - sum(r["placed"]["vis"][1] + r["placed"]["out"][1] for r in gw)
        print("%-34s %6d %6d %6d %6d | %7d %7d %7d | %6d %6d %9d %9d" % (name, pl, di, pl - di, ti, pv, po, do, len(g), len(gw), plw, sw))
    print("   per game with placements: median placed, by result")
    for pop in ("band", "top8"):
        for won in (True, False):
            xs = [r["placed"]["vis"][0] + r["placed"]["out"][0] for r in R if r["pop"] == pop and r["won"] == won and r["placed"]["vis"][0] + r["placed"]["out"][0] > 0]
            print("   %-5s won=%-5s n=%3d median %s max %s" % (pop, won, len(xs), med(xs), max(xs) if xs else None))

    print("\n== T4 (D4) touch spike standing while our ammo < 24: games, rounds before our FIRE; ammo at first touch; never reached 24")
    print("%-34s %6s %7s %7s | %9s %9s | %8s %8s | %9s" % ("group", "games", "g na", "g na W", "med rnds", "ammo@t", "never24", "n24 won", "volt1 med"))
    for name, X in GR:
        g = [r for r in X if r["na_pre"] > 0]
        print("%-34s %6d %7d %7d | %9s %9s | %8d %8d | %9s" % (name, len(X), len(g), sum(1 for r in g if r["won"]), med([r["na_pre"] for r in g]),
              med([r["ammo_at_touch"] for r in X if r["first_touch"] is not None]), sum(1 for r in X if r["ammo24"] is None),
              sum(1 for r in X if r["ammo24"] is None and r["won"]), med([r["volt1"] for r in X])))
    print("   first touch round vs first round with ammo >= 24 (games with a touch spike)")
    for pop in ("band", "top8"):
        P = [r for r in R if r["pop"] == pop and r["first_touch"] is not None]
        before = [r for r in P if r["ammo24"] is None or r["ammo24"] > r["first_touch"]]
        print("   %-5s touch games %3d | first touch before ammo 24: %3d (won %d) | after: %3d (won %d) | median first touch r%s" % (
            pop, len(P), len(before), sum(1 for r in before if r["won"]), len(P) - len(before),
            sum(1 for r in P if r not in before and r["won"]), med([r["first_touch"] for r in P])))

    print("\n== T5 (D5) departures (PREP -> GO) with the core under fire in the 20 rounds before; core hit while the squad is away (layout v3 rows)")
    print("%-34s %6s %6s %6s | %8s %8s %8s | %8s %8s | %9s %9s" % ("group", "games", "g go", "gos", "uf gos", "g uf", "g uf W", "g hurt", "g hurt W", "g away", "g away W"))
    for name, X in GR:
        V = [r for r in X if r["layout"] == "v3"]
        gg = [r for r in V if r["gos"]]
        uf = [r for r in V if any(q["under_fire"] for q in r["gos"])]
        hu = [r for r in V if any(q["hurt"] for q in r["gos"])]
        aw = [r for r in V if r["away_hit"] > 0]
        print("%-34s %6d %6d %6d | %8d %8d %8d | %8d %8d | %9d %9d" % (name, len(V), len(gg), sum(len(r["gos"]) for r in V),
              sum(sum(1 for q in r["gos"] if q["under_fire"]) for r in V), len(uf), sum(1 for r in uf if r["won"]),
              len(hu), sum(1 for r in hu if r["won"]), len(aw), sum(1 for r in aw if r["won"])))
    print("   under-fire departures: core HP at the go round (all rows), by result")
    for pop in ("band", "top8"):
        for won in (True, False):
            xs = [q["hp"] for r in R if r["pop"] == pop and r["won"] == won for q in r["gos"] if q["under_fire"]]
            print("   %-5s won=%-5s n=%3d median hp %s min %s" % (pop, won, len(xs), med(xs), min(xs) if xs else None))

    print("\n== T6 (D2) enemy spikes at d2 of our core: games, first round; first core hit; first touch")
    print("%-34s %6s %6s %7s | %9s %9s %9s | %10s" % ("group", "games", "g d2", "g d2 W", "d2 first", "touch 1st", "core hit", "g no enemy"))
    for name, X in GR:
        g = [r for r in X if r["d2_spikes"] > 0]
        none = [r for r in X if not r["touch"] and r["d2_spikes"] == 0]
        print("%-34s %6d %6d %7d | %9s %9s %9s | %10s" % (name, len(X), len(g), sum(1 for r in g if r["won"]), med([r["d2_first"] for r in g]),
              med([r["first_touch"] for r in X]), med([r["first_core_hit"] for r in X]), frac(sum(1 for r in none if r["won"]), len(none))))
    print("   d2 first round quartiles")
    for pop in ("band", "top8"):
        xs = sorted(r["d2_first"] for r in R if r["pop"] == pop and r["d2_first"] is not None)
        if xs:
            q = statistics.quantiles(xs, n=4) if len(xs) >= 4 else xs
            print("   %-5s n=%3d min %d q1/med/q3 %s" % (pop, len(xs), xs[0], [round(v, 1) for v in q]))

    print("\n== T7 by map (band and top8, tags v11+v4d): games, won, touch games, in-reach games, under-fire departures")
    for pop in ("band", "top8"):
        for mp in sorted(set(r["map"] for r in R)):
            X = [r for r in R if r["pop"] == pop and r["map"] == mp and r["tag"] in ("v11", "v4d")]
            if not X:
                continue
            print("   %-5s %-9s games %3d won %3d | touch %3d | in reach %3d | uf go %3d | d2 %3d" % (pop, mp, len(X), sum(1 for r in X if r["won"]),
                  sum(1 for r in X if r["touch"]), sum(1 for r in X if r["placed"]["vis"][0] + r["placed"]["out"][0] > 0),
                  sum(1 for r in X if any(q["under_fire"] for q in r["gos"])), sum(1 for r in X if r["d2_spikes"] > 0)))
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
