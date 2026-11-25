"""Angle B (상대): counts over the #1-team dissect (13 games, already decoded flow files) and over our v12 games
against the top five (ops/features). Usage: python3 -I experiments/2026-11-25-hypotheses/angle_b.py"""
import collections
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import our_games, dissect, pct, median, curve_at, header, TOP5  # noqa: E402

header(sys.argv)
D = dissect()
print("dissect games", len(D), "(we are side B in every one, the #1 team side A)")


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def placed(ev, team, kind):
    return [(e[0], e[2], (e[5], e[6])) for e in ev if e[1] == "place" and e[3] == team and e[4] == kind]


def removed(ev):
    return {e[2]: e[0] for e in ev if e[1] == "remove"}


# B1: enemy spikes placed next to our harvesters after the harvester stood
print("\n== B1 #1-team spike beside our standing harvester")
tot = hit = killed = 0
delays, life_after, ring_fill = [], [], []
for k, (fl, row, mp) in D.items():
    ev = fl["events"]
    rm = removed(ev)
    ours_b = [(e[0], e[2], (e[5], e[6])) for e in ev if e[1] == "place" and e[3] == "B" and e[4] not in ("builder_bot",)]
    sp = placed(ev, "A", "spike")
    for r0, hid, pos in placed(ev, "B", "harvester"):
        tot += 1
        end = rm.get(hid, 10 ** 6)
        near = [(r, sid, p) for r, sid, p in sp if r >= r0 and r < end and cheb(p, pos) <= 1]
        if not near:
            continue
        hit += 1
        rs = near[0][0]
        delays.append(rs - r0)
        if hid in rm:
            killed += 1
            life_after.append(rm[hid] - rs)
        # our own buildings on the 8 tiles around the harvester when the spike went up (walls unknown: an upper bound on the gap)
        fill = sum(1 for r, bid, p in ours_b if r <= rs and rm.get(bid, 10 ** 6) > rs and cheb(p, pos) == 1)
        ring_fill.append(fill)
print("our harvesters", tot, "with a #1-team spike placed at Chebyshev 1 while it stood:", pct(hit, tot),
      "of those removed later:", killed)
print("rounds harvester -> adjacent spike: sorted", sorted(delays), "median", median(delays))
print("rounds spike -> harvester removed: sorted", sorted(life_after), "median", median(life_after))
print("our buildings already on the 8-ring when the spike went up: counts", dict(collections.Counter(ring_fill)))

# B2: the #1 team's sentinels near our core
print("\n== B2 #1-team sentinels against our core")
rows = []
for k, (fl, row, mp) in D.items():
    ev = fl["events"]
    rm = removed(ev)
    core = [l for l in fl["lifetimes"] if l["team"] == "B" and l["kind"] == "core"][0]
    cpos = (core["x"], core["y"])
    dmg = collections.Counter()
    for e in ev:
        if e[1] == "damage" and e[3] == "A" and e[4] == "sentinel":
            dmg[e[2]] += 1
    for r0, sid, p in placed(ev, "A", "sentinel"):
        rows.append((k, r0, cheb(p, cpos), sid in rm, (rm.get(sid) or fl["result"]["turns"]) - r0, dmg[sid]))
print("sentinels", len(rows), "Chebyshev distance to our core position (core is 2x2, +-1):",
      dict(collections.Counter(r[2] for r in rows)))
print("killed by us:", pct(sum(1 for r in rows if r[3]), len(rows)), "| sentinels that took any damage:",
      pct(sum(1 for r in rows if r[5]), len(rows)))
print("rounds alive median", median([r[4] for r in rows]), "| games with a sentinel:", len({r[0] for r in rows}), "of", len(D))

# B3: tempo of the #1 team against ours
print("\n== B3 tempo")
fc = [(k, row["us_firstconn"], row["emp_firstconn"]) for k, (fl, row, mp) in D.items()]
print("first connected titanium round (us, #1):", [(k, a, b) for k, a, b in fc])
c100 = []
for k, (fl, row, mp) in D.items():
    R = fl["rounds"]
    x = R[min(100, len(R) - 1)]
    c100.append((x["B"]["titanium_collected"], x["A"]["titanium_collected"]))
print("titanium collected at r100 (us, #1):", c100, "games we lead at r100:", sum(1 for a, b in c100 if a > b))
G, _ = our_games()
T = [g for g in G if g["opp"] in TOP5]
O = [g for g in G if g["opp"] not in TOP5]
for name, S in (("top5", T), ("others", O)):
    fd = [((g["us"].get("first_delivery_round") or 999) - (g["them"].get("first_delivery_round") or 999)) for g in S]
    lead = sum(1 for g in S if (curve_at(g["us"]["collected_curve"], 100) or 0) > (curve_at(g["them"]["collected_curve"], 100) or 0))
    print(name, "games", len(S), "our wins", pct(sum(g["won"] for g in S), len(S)), "| median (our - their) first delivery round", median(fd),
          "| we lead Ti collected at r100:", pct(lead, len(S)))

# B4: launcher openings
print("\n== B4 launcher openings")
lau = []
for k, (fl, row, mp) in D.items():
    ev = fl["events"]
    rm = removed(ev)
    for r0, lid, p in placed(ev, "A", "launcher"):
        if r0 <= 10:
            lau.append((k, r0, rm.get(lid, None)))
print("#1-team launchers placed by r10:", len(lau), "in", len({x[0] for x in lau}), "games; removed within 3 rounds:",
      sum(1 for x in lau if x[2] is not None and x[2] - x[1] <= 3))


def opens_launcher(f):
    return any(k == "launcher" for r, k in (f.get("first_builds") or [])[:3])


for name, S in (("top5", T), ("others", O)):
    print(name, "opponent opens with a launcher in its first 3 builds:", pct(sum(1 for g in S if opens_launcher(g["them"])), len(S)),
          "| we do:", pct(sum(1 for g in S if opens_launcher(g["us"])), len(S)))
ol = [g for g in G if opens_launcher(g["them"])]
nl = [g for g in G if not opens_launcher(g["them"])]
print("our wins when the opponent opens with a launcher", pct(sum(g["won"] for g in ol), len(ol)), "| otherwise", pct(sum(g["won"] for g in nl), len(nl)))
print("median opponent harvesters at r50: launcher opening", median([curve_at(g["them"]["harvesters_curve"], 50) for g in ol]),
      "other", median([curve_at(g["them"]["harvesters_curve"], 50) for g in nl]))

# B5: first turret kinds of the opponents
print("\n== B5 first turret kind of the opponent")
for name, S in (("top5", T), ("others", O)):
    print(name, dict(collections.Counter(g["them"].get("first_turret_kind") for g in S)))
for kind in ("spike", "sentinel", "gunner", "launcher"):
    S = [g for g in G if g["them"].get("first_turret_kind") == kind]
    print("opponent first turret", kind, "games", len(S), "our wins", pct(sum(g["won"] for g in S), len(S)),
          "median round", median([g["them"].get("first_turret_round") for g in S]))
