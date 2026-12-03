"""Harvester pulsing study (user 2026-12-03). Pulse = own harvester removed with hp>0 (self-destroyed), then an own
harvester placed on the same tile within 3 rounds. Reads the same inputs as cut_recovery.py.
  python3 pulse_study.py --study DIR --ours 'GLOB' DIR   > out/pulse_study.txt
Prints: Q1 per-team/game table, Q2 pulsed-tile geometry and stock/scale, Q3 pulses vs spikes, Q4 net effect."""
import os
import statistics as st
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from cut_recovery import games  # noqa: E402
from render import Game  # noqa: E402

W = {"harvester": .05, "conveyor": .01, "splitter": .01, "barrier": .01, "mine": .01, "spike": .1, "launcher": .1,
     "builder_bot": .2, "gunner": .2, "sentinel": .2}


def scale(kinds):
    return 1 + sum(W.get(k, 0) * n for k, n in kinds.items())


def med(x):
    return round(st.median(x), 1) if x else None


def analyse(g, side):
    ev = g.d["events"]
    nr = len(g.d["rounds"])
    core = [c["pos"] for c in g.d["header"]["cores"] if c["team"] == side][0]
    ctiles = {(core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)}
    rem = defaultdict(list)
    plc = defaultdict(list)
    for e in ev:
        if e[3] != side or e[4] != "harvester":
            continue
        if e[1] == "remove" and g.removed_hp.get((e[0], e[2]), 1) > 0:
            rem[(e[5], e[6])].append(e[0])
        elif e[1] == "place":
            plc[(e[5], e[6])].append(e[0])
    pulses = []
    for t, rs in rem.items():
        for r in rs:
            if any(r <= p <= r + 3 for p in plc[t]):
                pulses.append((r, t))
    pulses.sort()
    placed = sum(len(v) for v in plc.values())
    return dict(pulses=pulses, ctiles=ctiles, core=core, nr=nr, placed=placed)


def geom(g, side, pulses, ctiles):
    out = []
    for r, t in pulses:
        d = min(max(abs(t[0] - c[0]), abs(t[1] - c[1])) for c in ctiles)
        adj_core = any(max(abs(t[0] - c[0]), abs(t[1] - c[1])) == 1 for c in ctiles)
        snap = g._snap[min(r, len(g._snap) - 1)]
        nb = 0
        for i, (hp, dr, x, y) in snap.items():
            lf = g.life.get(i)
            if lf and lf["team"] == side and lf["kind"] in ("conveyor", "splitter") and max(abs(x - t[0]), abs(y - t[1])) == 1:
                nb += 1
        out.append((d, adj_core, nb))
    return out


def main():
    gl = games(sys.argv)
    rows = []
    print("Q1  per team/game (shown when >=5 pulses or US): team | map | opp | rounds | pulses | first | per100 | harvesters placed | stock@last | collected@last | spikes(both)")
    for p, ta, tb, mp in gl:
        g = Game(p)
        nsp = sum(1 for e in g.d["events"] if e[1] == "place" and e[4] == "spike")
        for side, team, opp in (("A", ta, tb), ("B", tb, ta)):
            a = analyse(g, side)
            pu = a["pulses"]
            last = g.d["rounds"][-1][side]
            first = pu[0][0] if pu else None
            per100 = round(100 * len(pu) / max(1, a["nr"] - (first or 0)), 2) if pu else 0
            rows.append(dict(team=team, map=mp, opp=opp, g=g, side=side, a=a, nsp=nsp, first=first, last=last))
            if len(pu) >= 5 or team.startswith("US"):
                print("  %-22s %-14s vs %-18s r=%4d pulses=%4d first=%s per100=%s placedH=%d stock=%d coll=%d spikes=%d"
                      % (team, mp, opp, a["nr"], len(pu), first, per100, a["placed"], last["titanium"], last["titanium_collected"], nsp))
    print("\nQ1b per team summary")
    by = defaultdict(list)
    for r in rows:
        by[r["team"]].append(r)
    for t, rs in sorted(by.items(), key=lambda kv: -sum(len(r["a"]["pulses"]) for r in kv[1])):
        pg = [r for r in rs if len(r["a"]["pulses"]) >= 5]
        np_ = [r for r in rs if len(r["a"]["pulses"]) < 5]
        if not pg and not t.startswith("US"):
            continue
        print("  %-22s games=%3d pulsing=%3d pulses=%5d firstMed=%s stockMed all=%s pulsing=%s non=%s"
              % (t, len(rs), len(pg), sum(len(r["a"]["pulses"]) for r in rs), med([r["first"] for r in pg]),
                 med([r["last"]["titanium"] for r in rs]), med([r["last"]["titanium"] for r in pg]), med([r["last"]["titanium"] for r in np_])))
    print("\nQ2  pulsed tiles (games with >=5 pulses)")
    for grp, sel in (("TOP", lambda r: not r["team"].startswith("US")), ("US", lambda r: r["team"].startswith("US"))):
        D, ADJ, NB, STK0, STKP, SC0, HARV, ntiles = [], [], [], [], [], [], [], []
        for r in rows:
            if not sel(r) or len(r["a"]["pulses"]) < 5:
                continue
            g, side, a = r["g"], r["side"], r["a"]
            for d, adj, nb in geom(g, side, a["pulses"], a["ctiles"]):
                D.append(d)
                ADJ.append(adj)
                NB.append(nb)
            ntiles.append(len({t for _, t in a["pulses"]}))
            first = a["pulses"][0][0]
            R = g.d["rounds"]
            STK0.append(R[first][side]["titanium"])
            STKP.append(med([R[x][side]["titanium"] for x, _ in a["pulses"]]))
            SC0.append(round(scale(R[first][side]["kinds"]), 2))
            HARV.append(R[first][side]["kinds"].get("harvester", 0))
        if not D:
            print("  %s: no pulsing games" % grp)
            continue
        D2 = sorted(D)
        print("  %s: games=%d pulses=%d | cheb dist to core median=%s p10=%s p90=%s | touches core=%.0f%% | adj conveyors/splitters median=%s | distinct tiles/game median=%s"
              % (grp, len(ntiles), len(D), med(D), D2[len(D) // 10], D2[9 * len(D) // 10], 100 * sum(ADJ) / len(ADJ), med(NB), med(ntiles)))
        print("      stock at first pulse median=%s ; stock during pulsing (median of per-game medians)=%s ; scale at first pulse median=%s ; alive harvesters at first pulse median=%s"
              % (med(STK0), med(STKP), med(SC0), med(HARV)))
    print("\nQ3  pulsing vs spikes built (both sides); non-US team-games")
    b = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        if r["team"].startswith("US"):
            continue
        k = "0 spikes" if r["nsp"] == 0 else ("1-20 spikes" if r["nsp"] <= 20 else ">20 spikes")
        b[k][0] += 1
        b[k][1] += len(r["a"]["pulses"]) >= 5
        b[k][2] += len(r["a"]["pulses"])
    for k, v in sorted(b.items()):
        print("  %-12s team-games=%4d  pulsing(>=5)=%4d (%.0f%%)  pulses=%d" % (k, v[0], v[1], 100 * v[1] / v[0], v[2]))
    bm = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        if r["team"].startswith("US"):
            continue
        m = bm[r["map"]]
        m[0] += 1
        m[1] += len(r["a"]["pulses"]) >= 5
        m[2] += len(r["a"]["pulses"])
        m[3] += r["nsp"]
    print("  by map: map | team-games | pulsing | pulses | spikes(sum)")
    for m, v in sorted(bm.items(), key=lambda kv: -kv[1][2]):
        print("   %-16s %4d %4d %6d %6d" % (m, *v))
    print("\nQ3b  when in the game: share of pulses at r>=900 (non-US), games with >=5 pulses, by spikes built")
    for k, sel in (("0 spikes", lambda r: r["nsp"] == 0), (">0 spikes", lambda r: r["nsp"] > 0)):
        tot = late = 0
        fl = []
        for r in rows:
            if r["team"].startswith("US") or len(r["a"]["pulses"]) < 5 or not sel(r):
                continue
            pr = [x for x, _ in r["a"]["pulses"]]
            tot += len(pr)
            late += sum(x >= 900 for x in pr)
            fl.append(r["first"])
        print("  %-10s games=%d pulses=%d at r>=900: %d (%.0f%%) first-pulse round median=%s" % (k, len(fl), tot, late, 100 * late / max(1, tot), med(fl)))
    print("\nQ4  net effect (games with >=20 pulses): +10 Ti collected per pulse; cost = 20 x scale (proxy from kinds)")
    for grp, sel in (("TOP", lambda r: not r["team"].startswith("US")), ("US", lambda r: r["team"].startswith("US"))):
        costs, rate_b, rate_a, share, extra, n = [], [], [], [], [], 0
        for r in rows:
            if not sel(r) or len(r["a"]["pulses"]) < 20:
                continue
            g, side, a = r["g"], r["side"], r["a"]
            R = g.d["rounds"]
            pu = a["pulses"]
            costs.append(med([20 * scale(R[x][side]["kinds"]) for x, _ in pu]))
            f, nn = pu[0][0], a["nr"]
            col = [R[i][side]["titanium_collected"] for i in range(nn)]
            if f > 60 and nn - f > 100:
                rate_b.append((col[f] - col[50]) / (f - 50))
                rate_a.append((col[nn - 1] - col[f]) / (nn - 1 - f))
                share.append(10 * len(pu) / max(1, col[nn - 1] - col[f]))
            extra.append(r["last"]["titanium_collected"])
            n += 1
        if costs:
            print("  %s: games=%d cost per pulse median=%s Ti (gain 10)" % (grp, n, med(costs)))
            print("      collected/round before first pulse (r50..first) median=%s ; after median=%s ; 10*pulses / post-first collected median=%s ; collected@last median=%s"
                  % (med(rate_b), med(rate_a), med(share), med(extra)))
        else:
            print("  %s: none" % grp)
    print("\nQ4b  TOP games >=20 pulses: collected/round in 4-round windows with a pulse vs without (after first pulse), median of per-game means")
    wi, wo = [], []
    for r in rows:
        if r["team"].startswith("US") or len(r["a"]["pulses"]) < 20:
            continue
        g, side, a = r["g"], r["side"], r["a"]
        R = g.d["rounds"]
        pr = {x for x, _ in a["pulses"]}
        f = a["pulses"][0][0]
        di, do = [], []
        for x in range(f, a["nr"] - 4):
            d = R[x + 4][side]["titanium_collected"] - R[x][side]["titanium_collected"]
            (di if any(y in pr for y in range(x, x + 4)) else do).append(d / 4)
        if len(di) > 20 and len(do) > 20:
            wi.append(st.mean(di))
            wo.append(st.mean(do))
    print("  games=%d  rate with pulse in window=%s  without=%s" % (len(wi), med(wi), med(wo)))


main()
