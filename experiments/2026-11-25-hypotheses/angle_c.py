"""Angle C (추상 꼴·이론): counts of the measured mechanisms that the hypotheses map to known problem forms.
Data: the dissect flow files (13 games), ops/features and ops/loss_tags.jsonl (v12 window of common.py).
Usage: python3 -I experiments/2026-11-25-hypotheses/angle_c.py"""
import collections
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import our_games, losses, dissect, pct, median, curve_at, header, TOP5  # noqa: E402

header(sys.argv)
D = dissect()


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def core_of(fl, team):
    c = [l for l in fl["lifetimes"] if l["team"] == team and l["kind"] == "core"][0]
    return (c["x"], c["y"])


# C1 reach race: are the spiked harvesters the ones relatively nearer the enemy core? (Manhattan, walls ignored: 추론)
print("== C1 reach race: (dist to #1 core) - (dist to our core) of our harvesters, spiked vs not")
sp_d, ns_d = [], []
heal_in_window, heal_any = 0, 0
spiked = []
stack = collections.Counter()
in_vis = [0, 0]
for k, (fl, row, mp) in D.items():
    ev = fl["events"]
    rm = {e[2]: e[0] for e in ev if e[1] == "remove"}
    cu, ce = core_of(fl, "B"), core_of(fl, "A")
    sp = [(e[0], (e[5], e[6])) for e in ev if e[1] == "place" and e[3] == "A" and e[4] == "spike"]
    for e in ev:
        if not (e[1] == "place" and e[3] == "B" and e[4] == "harvester"):
            continue
        r0, hid, pos = e[0], e[2], (e[5], e[6])
        end = rm.get(hid, 10 ** 6)
        near = [r for r, p in sp if r0 <= r < end and cheb(p, pos) <= 1]
        rel = man(pos, ce) - man(pos, cu)
        if near:
            sp_d.append(rel)
            stack[len(near)] += 1
            # C3 material: did we heal the harvester between the spike and its removal?
            hs = [x for x in ev if x[1] == "heal" and x[3] == "B" and near[0] <= x[0] <= end and (x[6], x[7]) == pos]
            heal_any += 1
            if hs:
                heal_in_window += 1
            spiked.append((k, r0, near[0], end if end < 10 ** 6 else None, len(hs)))
            # inside our core's vision (r2 = 36, docs:1699)? The core's 2x2 anchor is not known here: the four anchors
            # give a lower and an upper count.
            vis = [min((pos[0] - (cu[0] + a + i)) ** 2 + (pos[1] - (cu[1] + b + j)) ** 2 for i in (0, 1) for j in (0, 1)) <= 36
                   for a in (-1, 0) for b in (-1, 0)]
            in_vis[0] += all(vis)
            in_vis[1] += any(vis)
        else:
            ns_d.append(rel)
print("spiked harvesters", len(sp_d), "median rel", median(sp_d), "rel<=6 (no nearer to us than 6 steps):", sum(1 for x in sp_d if x <= 6))
print("unspiked harvesters", len(ns_d), "median rel", median(ns_d), "rel<=6:", sum(1 for x in ns_d if x <= 6))

# C3 heal versus spike (I6 H1): spike 12 every 4 rounds = 3/round, heal 4/round per builder (R-SPK-01, R-HEAL-01)
print("\n== C3 did we heal a spiked harvester before it died?")
print("spiked harvesters with at least one heal of ours on that tile in the spike->removal window:", pct(heal_in_window, heal_any))
print("removal delay after the spike, sorted:", sorted((s[3] - s[2]) for s in spiked if s[3] is not None))
print("#1-team spikes placed at Chebyshev 1 of one spiked harvester during its life (1 = one spike):", dict(stack))
print("spiked harvesters inside our core's vision (r2 36), lower-upper over the core anchors: %d-%d of %d" % (in_vis[0], in_vis[1], len(spiked)))

# C4 one cut stops the whole flow (I6 H2/H3, min cut k): 12-round windows r(first conn)..200 with no titanium collected
print("\n== C4 stalled titanium flow, windows of 12 rounds from the first connection to r200")
for team, name in (("B", "us"), ("A", "#1")):
    st, tot = 0, 0
    for k, (fl, row, mp) in D.items():
        R = fl["rounds"]
        fc = row["us_firstconn" if team == "B" else "emp_firstconn"]
        if fc is None:
            continue
        for r in range(fc, min(200, len(R) - 13), 12):
            tot += 1
            if R[r + 12][team]["titanium_collected"] == R[r][team]["titanium_collected"]:
                st += 1
    print(name, "stalled windows", pct(st, tot))

# C5 strike departure (EOQ / I5 form): where the strike stops in losses, and when it leaves
print("\n== C5 strike phases in v12 losses")
L, _ = losses()
go = [r for r in L if (r["metrics"].get("strike") or {}).get("max_phase") == 1]
print("left (GO) but never placed/fired:", len(go), "GO round median", median([r["metrics"]["strike"]["go"] for r in go]),
      "win conditions", dict(collections.Counter(r["win_condition"] for r in go)))
pr = [r for r in L if (r["metrics"].get("strike") or {}).get("max_phase") == 0]
print("never left PREP:", len(pr), "median our Voltium collected by r200", median([r["metrics"]["sides"]["us"]["volt_collected"].get("200") for r in pr]))

# C6 sentinel exchange (I4): which of our turrets fire on the #1 team's sentinels
print("\n== C6 our fire at the #1 team's sentinel tiles, by our turret kind")
byk = collections.Counter()
for k, (fl, row, mp) in D.items():
    ev = fl["events"]
    sen = {}
    rm = {e[2]: e[0] for e in ev if e[1] == "remove"}
    for e in ev:
        if e[1] == "place" and e[3] == "A" and e[4] == "sentinel":
            sen[(e[5], e[6])] = (e[0], rm.get(e[2], 10 ** 6))
    for e in ev:
        if e[1] == "fire" and e[2] == "B":
            t = (e[6], e[7])
            if t in sen and sen[t][0] <= e[0] <= sen[t][1]:
                byk[e[3]] += 1
print("our shots that landed on a live #1-team sentinel tile:", dict(byk))

# C7 rebuilding into a live enemy spike's reach (I3 risk-weighted path, chain.avoid withdrawn)
print("\n== C7 our conveyors placed at Chebyshev 1 of a live #1-team spike")
inreach = tot = 0
for k, (fl, row, mp) in D.items():
    ev = fl["events"]
    rm = {e[2]: e[0] for e in ev if e[1] == "remove"}
    sp = [(e[0], rm.get(e[2], 10 ** 6), (e[5], e[6])) for e in ev if e[1] == "place" and e[3] == "A" and e[4] == "spike"]
    for e in ev:
        if e[1] == "place" and e[3] == "B" and e[4] == "conveyor":
            tot += 1
            if any(a < e[0] < b and cheb(p, (e[5], e[6])) <= 1 for a, b, p in sp):
                inreach += 1
print("our conveyor placements", tot, "into the reach of a #1-team spike that stood at that round:", pct(inreach, tot))

# C2 assignment (I1): harvesters standing at r50 / r100, us vs them
print("\n== C2 harvesters standing at r50 and r100 (ops/features)")
G, _ = our_games()
for name, S in (("vs top5", [g for g in G if g["opp"] in TOP5]), ("our wins", [g for g in G if g["won"]]),
                ("our losses vs others", [g for g in G if not g["won"] and g["opp"] not in TOP5])):
    print(name, len(S), "median harvesters r50 us/them", median([curve_at(g["us"]["harvesters_curve"], 50) for g in S]),
          median([curve_at(g["them"]["harvesters_curve"], 50) for g in S]), "| r100", median([curve_at(g["us"]["harvesters_curve"], 100) for g in S]),
          median([curve_at(g["them"]["harvesters_curve"], 100) for g in S]), "| builders r50 us/them",
          median([curve_at(g["us"]["builders_curve"], 50) for g in S]), median([curve_at(g["them"]["builders_curve"], 50) for g in S]))
