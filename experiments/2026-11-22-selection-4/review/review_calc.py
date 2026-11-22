#!/usr/bin/env python3
"""Independent review of docs/selection-argument-4.md: counts from the argument's own per-game rows only
(calc4_games.jsonl, calc4b_games.jsonl). No replay is decoded here, no server call, no sealed map, no held-out game.

  python3 -I experiments/2026-11-22-selection-4/review/review_calc.py > experiments/2026-11-22-selection-4/review/review_calc.txt

Definitions (this reviewer's, fixed before the first run):
  at-risk won game  won, r2 exists, (PLACE or end) - r2 >= 14 rounds: under strike.nstar the blow would start earlier
                    with n_aff(r2) sentinels (5.1 2 (da): waited + W > 13.9 holds after 14 rounds whatever W is).
  heal seen         the actual blow of that game had any enemy core heal (calc4b H > 0).
  small start stops A(r2) < ammo_need(n_aff(r2), 1): with the ammunition at r2 one healer is enough for stop 2 of
                    strike.verify (a lower bound on stops: the enemy's response to an earlier blow is not known).
  binomial          exact tails."""
import collections
import json
import math
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
S4 = os.path.dirname(HERE)


def load(p):
    return {r["gid"]: r for r in (json.loads(l) for l in open(os.path.join(S4, p)))}


def ammo_need(n, h):
    if 9 * n <= 4 * h:
        return None
    return 10 * math.ceil(250.0 * n / (9 * n - 4 * h))


def med(v):
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


def binom_ge(n, k, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def binom_le(n, k, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


WEAK4 = ("Pantheon", "The Flotte Experience", "Lorem Ipsum", "Big O")
a = load("calc4_games.jsonl")
b = load("calc4b_games.jsonl")
print("rows: calc4 %d, calc4b %d, joined %d" % (len(a), len(b), len(set(a) & set(b))))

print("\nR1 (00) condition (na) at the first placement: A >= ammo_need(n, 0) = 280 for every n, and stock >= 140 means A >= 280")
viol = [g for g, r in a.items() for k in ("r0", "r2", "r3") if r.get(k) and r[k]["A"] < 280]
print("   snapshots (r0, r2, r3) with A < 280 although stock >= 140: %d" % len(viol))

print("\nR2 won games with r2: how long the blow would have been pulled forward, what the actual blow met")
won = [r for r in a.values() if r["won"] and r["r2"]]
w2 = [((r["place"] if r["place"] is not None else r["end"]) - r["r2"]["r"]) for r in won]
print("   won with r2 %d | wait2 >= 14: %d, >= 6: %d, < 6: %d | phase at r2 GO %d PREP %d" % (
    len(won), sum(1 for x in w2 if x >= 14), sum(1 for x in w2 if x >= 6), sum(1 for x in w2 if x < 6),
    sum(1 for r in won if r["r2"]["phase"] == 1), sum(1 for r in won if r["r2"]["phase"] == 0)))
risk = [r for r, x in zip(won, w2) if x >= 14]
hb = [b[r["gid"]] for r in risk if r["gid"] in b and b[r["gid"]].get("blow")]
print("   at-risk %d, of them with a blow row %d, killed %d" % (len(risk), len(hb), sum(1 for x in hb if x["killed"])))
heal = [x for x in hb if x["H"] > 0]
print("   actual blow saw enemy core heals: %d of %d | h_eff >= 0.5: %d, >= 1: %d, >= 2: %d | h_max >= 2: %d, >= 4: %d" % (
    len(heal), len(hb), sum(1 for x in hb if x["h_eff"] >= 0.5), sum(1 for x in hb if x["h_eff"] >= 1),
    sum(1 for x in hb if x["h_eff"] >= 2), sum(1 for x in hb if x["h_max"] >= 2), sum(1 for x in hb if x["h_max"] >= 4)))
stop = [r for r in risk if r["r2"]["A"] < ammo_need(r["r2"]["n"], 1)]
stop_h = [r for r in stop if r["gid"] in b and b[r["gid"]].get("H", 0) > 0]
print("   A(r2) < ammo_need(n_aff, 1) (one healer stops it): %d of %d at-risk; and the actual blow saw heals: %d" % (
    len(stop), len(risk), len(stop_h)))
print("   A at r2 in at-risk games: median %s; A0 at the actual first core shot: median %s; n_first median %s" % (
    med([r["r2"]["A"] for r in risk]), med([x["A0"] for x in hb]), med([x["n_first"] for x in hb])))
print("   enemy ammo at r2 >= 10 (can fire a sentinel at once) in at-risk won games: %d of %d" % (
    sum(1 for r in risk if r["r2"]["e_ammo"] >= 10), len(risk)))
print("   by opponent: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["opp"] for r in risk).items())))
print("   by version: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["tag"] for r in risk).items())))
g5 = [r for r in risk if r["opp"] in ("5m", "Leviathan")]
print("   5m + Leviathan at-risk won games %d; of all 5m + Leviathan wins %d" % (
    len(g5), sum(1 for r in a.values() if r["won"] and r["opp"] in ("5m", "Leviathan"))))

print("\nR3 lost games, no PLACE, with r2 (P9's 27): phase at r2, rounds r2 -> end, enemy ammo, our A")
L = [r for r in a.values() if (not r["won"]) and r["place"] is None and r["r2"]]
print("   %d | phase GO %d PREP %d | r2 -> end median %s (min %s) | enemy ammo >= 10 at r2: %d | A at r2 median %s | n_aff at r2 %s" % (
    len(L), sum(1 for r in L if r["r2"]["phase"] == 1), sum(1 for r in L if r["r2"]["phase"] == 0),
    med([r["end"] - r["r2"]["r"] for r in L]), min(r["end"] - r["r2"]["r"] for r in L),
    sum(1 for r in L if r["r2"]["e_ammo"] >= 10), med([r["r2"]["A"] for r in L]),
    dict(collections.Counter(r["r2"]["n"] for r in L))))
print("   r2 -> end < 28 rounds (T(2,0) = 27.8 does not fit before the end): %d" % sum(1 for r in L if r["end"] - r["r2"]["r"] < 28))
print("   by opponent: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["opp"] for r in L).items())))
print("   by map: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["map"] for r in L).items())))
print("   by version: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["tag"] for r in L).items())))

print("\nR4 the regime nstar creates (small n and small ammo) in the historical blows")
B = [x for x in b.values() if x.get("blow")]
for lab, f in (("n_first <= 2 and A0 < 400", lambda x: x["n_first"] <= 2 and x["A0"] < 400),
               ("n_first <= 2 and A0 < 400 and H > 0", lambda x: x["n_first"] <= 2 and x["A0"] < 400 and x["H"] > 0),
               ("max shooters n <= 2", lambda x: x["n"] <= 2),
               ("max shooters n <= 2 and A0 < 400", lambda x: x["n"] <= 2 and x["A0"] < 400),
               ("A0 < 400 and H > 0", lambda x: x["A0"] < 400 and x["H"] > 0)):
    s = [x for x in B if f(x)]
    print("   %-38s blow games %3d killed %3d | weak4 %d killed %d" % (lab, len(s), sum(1 for x in s if x["killed"]),
          sum(1 for x in s if x["opp"] in WEAK4), sum(1 for x in s if x["opp"] in WEAK4 and x["killed"])))

print("\nR5 map dependence of the section-8 baselines (weak4 games with r2; blow kill rate per map)")
for m in sorted(set(r["map"] for r in a.values())):
    w = [r for r in a.values() if r["map"] == m and r["opp"] in WEAK4]
    wr = [r for r in w if r["r2"]]
    bb = [x for x in B if x["map"] == m]
    print("   %-9s weak4 games %3d, with r2 %2d (%.2f), r2 games won %2d | blow games %3d killed %3d | all games won %d/%d" % (
        m, len(w), len(wr), len(wr) / len(w) if w else 0, sum(1 for r in wr if r["won"]), len(bb),
        sum(1 for x in bb if x["killed"]), sum(1 for r in a.values() if r["map"] == m and r["won"]),
        sum(1 for r in a.values() if r["map"] == m)))
print("   weak4 r2 games by opponent: " + ", ".join("%s %d/%d won" % (o, sum(1 for r in a.values() if r["opp"] == o and r["r2"]),
      sum(1 for r in a.values() if r["opp"] == o and r["r2"] and r["won"])) for o in WEAK4))
print("   weak4 r2 games by version: " + ", ".join("%s %d/%d won" % (t, sum(1 for r in a.values() if r["tag"] == t and r["opp"] in WEAK4 and r["r2"]),
      sum(1 for r in a.values() if r["tag"] == t and r["opp"] in WEAK4 and r["r2"] and r["won"])) for t in ("v4d", "v10", "v11")))

print("\nR6 power of the section-8 rows (exact binomial, n = 6)")
for p in (0.393, 0.5, 0.6, 0.7, 0.8):
    print("   result 2 (hit >= 5, miss <= 1) at true p %.3f: P(hit) %.3f P(miss) %.3f P(undecided) %.3f" % (
        p, binom_ge(6, 5, p), binom_le(6, 1, p), 1 - binom_ge(6, 5, p) - binom_le(6, 1, p)))
for p in (0.928, 0.85, 0.75, 0.6):
    print("   guard (flag <= 3, weak flag 4) at true p %.3f: P(flag) %.3f P(weak flag) %.3f P(pass 5-6) %.3f" % (
        p, binom_le(6, 3, p), binom_le(6, 4, p) - binom_le(6, 3, p), binom_ge(6, 5, p)))
print("   guard as currently defined has P(flag) = 0.05 only when p <= %.2f" % max(
    q / 100 for q in range(1, 100) if binom_le(6, 3, q / 100) >= 0.05))
for p in (0.075, 0.3, 0.5, 0.7):
    print("   ring.corners (hit >= 3, miss <= 1, spikes as independent) at p %.3f: P(hit) %.3f P(miss) %.3f" % (
        p, binom_ge(6, 3, p), binom_le(6, 1, p)))
print("   weak4 games needed to collect 6 with r2 at the pooled rate 56/168: about %.0f" % (6 / (56 / 168)))
print("\nEXIT lines: none")


def part2():
    """Added after the first run (same rows): the enemy's armament at r2 in the target games against the rest."""
    print("\nR7 enemy armament at r2 (replay truth): the 27 target games (lost, no PLACE, r2) against the won r2 games")
    T = [r for r in a.values() if (not r["won"]) and r["place"] is None and r["r2"]]
    W = [r for r in a.values() if r["won"] and r["r2"]]
    for lab, X in (("target 27", T), ("won with r2", W)):
        print("   %-12s %3d | enemy ammo >= 10: %2d | enemy gunners+sentinels standing >= 1: %2d | enemy builders median %s" % (
            lab, len(X), sum(1 for r in X if r["r2"]["e_ammo"] >= 10), sum(1 for r in X if r["r2"]["e_gs"] >= 1),
            med([r["r2"]["e_b"] for r in X])))
    print("   target games against Flotte or Pantheon: %d of %d" % (
        sum(1 for r in T if r["opp"] in ("The Flotte Experience", "Pantheon")), len(T)))


part2()
print("\nEXIT lines: none (part 2)")


def part3():
    """Added after part 2 (same rows): heal response by opponent in the historical blows; the section-8 result-2 row
    under the opponent mix of the first six."""
    print("\nR8 enemy core heals in our blows, by opponent (calc4b rows): blow games, any heal, h_eff >= 1, h_max >= 4, killed")
    for o in sorted(set(x["opp"] for x in B)):
        X = [x for x in B if x["opp"] == o]
        print("   %-22s %3d | heal %3d | h_eff>=1 %3d | h_max>=4 %3d | killed %3d" % (
            o, len(X), sum(1 for x in X if x["H"] > 0), sum(1 for x in X if x["h_eff"] >= 1),
            sum(1 for x in X if x["h_max"] >= 4), sum(1 for x in X if x["killed"])))
    print("\nR9 result 2 (core destroyed in >= 5 of the first six weak4 r2 games) with NO switch effect, by who the six are")
    per = {o: (sum(1 for r in a.values() if r["opp"] == o and r["r2"] and r["won"]),
               sum(1 for r in a.values() if r["opp"] == o and r["r2"])) for o in WEAK4}
    for lab, opps in (("Lorem + Big O only", ("Lorem Ipsum", "Big O")), ("Pantheon + Flotte only", ("Pantheon", "The Flotte Experience")),
                      ("pooled", WEAK4)):
        w = sum(per[o][0] for o in opps)
        n = sum(per[o][1] for o in opps)
        p = w / n
        print("   %-24s baseline %d/%d = %.3f | P(hit >= 5) %.3f | P(miss <= 1) %.3f" % (lab, w, n, p, binom_ge(6, 5, p), binom_le(6, 1, p)))
    print("   (won = core destroyed by us here; calc4 'won' with r2 equals B5's count: 22 of 56 pooled)")


part3()
print("\nEXIT lines: none (part 3)")


def part4():
    """Added after review_b.py (its per-game b_true): the at-risk won games where n_floor(b_true) = 2 or n_aff(r2) >=
    n_floor(b_true), i.e. the bot would start small even if its squad saw every builder near the heal tiles."""
    p = os.path.join(HERE, "review_b_games.jsonl")
    if not os.path.isfile(p):
        return
    bt = {json.loads(l)["gid"]: json.loads(l) for l in open(p)}

    def nf(b):
        m = min(8, b + 4)
        return next(n for n in range(1, 9) if 9 * n > 4 * m)
    print("\nR10 at-risk won games where the small start passes n_floor(b_true) at r2 (n_aff(r2) >= n_floor)")
    R = [r for r in a.values() if r["gid"] in bt and bt[r["gid"]]["cls"] == "at-risk won" and r["r2"]["n"] >= nf(bt[r["gid"]]["b"])]
    hb = [b[r["gid"]] for r in R if b.get(r["gid"], {}).get("blow")]
    print("   %d of %d | actual blow saw heals %d | A(r2) < ammo_need(n_aff, 1): %d | opponents %s" % (
        len(R), sum(1 for x in bt.values() if x["cls"] == "at-risk won"), sum(1 for x in hb if x["H"] > 0),
        sum(1 for r in R if r["r2"]["A"] < ammo_need(r["r2"]["n"], 1)),
        dict(sorted(collections.Counter(r["opp"] for r in R).items()))))
    T = [r for r in a.values() if r["gid"] in bt and bt[r["gid"]]["cls"] == "target" and r["r2"]["n"] >= nf(bt[r["gid"]]["b"])]
    print("   target games where it passes: %d of 27 | opponents %s" % (len(T), dict(sorted(collections.Counter(r["opp"] for r in T).items()))))


part4()
print("\nEXIT lines: none (part 4)")


def part5():
    """Added last (same rows): the six games of the layer-3 list A without r2 (S4/layer3_lists.json, thresholds4.txt:85-95)."""
    L = json.load(open(os.path.join(S4, "layer3_lists.json")))["A"]
    print("\nR11 layer-3 list A, games without r2: U (ready-unfunded rounds), r0 (round, n_aff, phase), PLACE, end")
    for x in L:
        g = x["gid"] if isinstance(x, dict) else x
        r = a[g]
        if r["r2"]:
            continue
        r0 = r["r0"] and (r["r0"]["r"], r["r0"]["n"], r["r0"]["phase"])
        print("   %s %-12s %-8s U %3d | r0 %s | PLACE %s | end %s" % (g[:13], r["opp"][:12], r["map"], r["U"], r0, r["place"], r["end"]))
    print("   (U = 0: in PREP/GO no round had stock >= 140 with titanium below gate4; U > 0 without r2: n_aff < 2 in every such round)")


part5()
print("\nEXIT lines: none (part 5)")
