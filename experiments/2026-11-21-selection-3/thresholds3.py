#!/usr/bin/env python3
"""Rule arithmetic, scene baselines and binomial thresholds for docs/selection-argument-3.md (sections F, G and the
numbers table). Written before any v12 code or game. Baselines are counted on the games of calc3.py (selection material:
v11 42 + 6 dissect, v10, v4d band baselines); verdicts on v12 use only games v12 plays.

  python3 -I experiments/2026-11-21-selection-3/thresholds3.py > experiments/2026-11-21-selection-3/thresholds3.txt

Part A (rules only; doc = docs/florent-docs.md, R-... = rules/register.jsonl):
  HP gunner 25, sentinel 40, launcher 30, spike 40, barrier 30, conveyor 20, harvester 30, builder 40, core 500 (doc:1370-1376)
  gunner 7 a round for 4 ammo = 2 voltium (doc:1080, doc:1070); sentinel 18 every 2 rounds (doc:1090); spike 12 every 4
  rounds to every enemy on its 8 neighbours (doc:1119, R-SPK-01, R-SPK-03, R-SPK-04); a heal +4 on one orthogonal tile for
  1 Ti (R-HEAL-01); a builder hit 2 (R-ATK-02, R-BAR-01); a spike built in round r strikes first in r + 1
  (rules/run_probes.py c_d1: built r20, strike r21).
Part B (baselines, definitions in the print lines) and part C (binomial tails for the thresholds of section G)."""
import collections
import math
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
import calc3d  # noqa: E402
import calc3e  # noqa: E402
from calc3 import med, rr, games_v11, dissect_games  # noqa: E402

HP = {"gunner": 25, "launcher": 30, "sentinel": 40, "spike": 40, "barrier": 30, "conveyor": 20, "harvester": 30, "builder": 40}


def binom_tail(n, p, k, upper):
    """P(X >= k) if upper else P(X <= k), X ~ Bin(n, p)."""
    ks = range(k, n + 1) if upper else range(0, k + 1)
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in ks)


def strikes_round(hp):
    n = math.ceil(hp / 12)
    return n, 1 + 4 * (n - 1)


def duel(ne, g, rounds=60):
    """Our spike (40 HP) built in round 0 beside ne unhealed enemy spikes that strike together in round 1 (the worst
    phase for us: they hit before our first heal), g healers of ours (+4 each a round when it is hurt). Our strikes in
    rounds 1, 5, 9, 13: the enemy spikes are gone after round 13. Returns (our spike alive after round 13, its HP then or
    the round it died)."""
    hp = 40
    for r in range(1, rounds):
        if r % 4 == 1 and r <= 13:
            hp -= 12 * ne
            if hp <= 0:
                return (r == 13), ("dies in round %d" % r)
        if r > 13:
            return True, hp
        for _ in range(g):
            if hp <= 40 - 4:
                hp += 4
    return True, hp


def recall_game(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    rr.open_game(g)
    s = rr.cached_series(g)
    R = s["rows"]
    N = len(R)
    us = g["us"]
    them = "B" if us == "A" else "A"
    c, e = s["cores"][us], s["cores"][them]
    D = max(5, abs(c[0] - e[0]) + abs(c[1] - e[1]) - 7)      # bots/v11/strike.py travel(): Manhattan between the cores less rally_dist 7
    cv = [x["us"]["conn_v"] for x in R]
    starve = None
    for x in R:
        i = x["r"]
        if x["phase"] == 1 and i + 20 <= N and all(v == 0 for v in cv[i:i + 20]) and x["stock"] < 140:
            starve = i
            break
    o = {"tag": g["tag"], "map": g["map"], "D": D, "won": g["won"], "starve": starve}
    if starve is not None:
        j = starve
        while j < N and R[j]["phase"] == 1:
            j += 1
        o["go_after"] = j - starve
        o["back"] = next((q - starve for q in range(starve, N) if cv[q] >= 1), None)
        o["left"] = N - 1 - starve
    return o


def main():
    print("== A1 gunner against a target healed by h builders: net damage a round 7 - 4h; shots (= rounds) to kill; voltium")
    for kind in ("gunner", "launcher", "sentinel", "spike"):
        row = []
        for h in (0, 1, 2):
            net = 7 - 4 * h
            row.append("h=%d: never (net %d)" % (h, net) if net <= 0 else "h=%d: %d shots, %d voltium" % (h, math.ceil(HP[kind] / net), 2 * math.ceil(HP[kind] / net)))
        print("   %-9s HP %2d | %s" % (kind, HP[kind], " | ".join(row)))
    print("   gunner clock (rounds after a gunner of ours is lined up, by which an unhealed target is gone): ceil(HP / 7) -> gunner %d, launcher %d, sentinel %d, spike %d" % (
        math.ceil(25 / 7), math.ceil(30 / 7), math.ceil(40 / 7), math.ceil(40 / 7)))
    print("\n== A2 spike strikes to remove an unhealed target, and the round of the last strike after the build round (reload 4, first strike 1 round after the build)")
    for kind in ("conveyor", "gunner", "launcher", "barrier", "harvester", "sentinel", "spike", "builder"):
        n, r = strikes_round(HP[kind])
        print("   %-9s HP %2d: %d strikes, gone in round +%d" % (kind, HP[kind], n, r))
    print("   one spike on a healed target: 12 every 4 rounds = 3 a round against 4h a round of healing -> with h >= 1 the target is not removed while the healer stays")
    print("   two spikes: 6 a round against 4h -> h = 1 loses 2 a round (sentinel gone in %d rounds); every orthogonal stand of the target is then a spike tile or in a spike's reach when the two spikes sit on opposite orthogonal neighbours (the two side stands are Chebyshev 1 from both), so each healer takes 12 or 24 every 4 rounds and is gone after 4 or 2 strikes (round +13 or +5)" % math.ceil(40 / 2))
    print("\n== A3 the duel: our spike beside ne unhealed enemy spikes with g healers (worst phase): alive after our 4th strike?")
    for ne in (1, 2, 3, 4):
        row = []
        gmin = None
        for g in (0, 1, 2, 3, 4):
            ok, v = duel(ne, g)
            alive = ok and not isinstance(v, str)
            if alive and gmin is None:
                gmin = g
            row.append("g=%d: %s" % (g, ("alive, HP %s" % v) if alive else (v + (" (with its 4th strike)" if ok else ""))))
        print("   ne=%d | %s | smallest g that keeps it: %s (ceil(3 ne / 4) = %d)" % (ne, " | ".join(row), gmin, math.ceil(3 * ne / 4)))
    print("\n== A4 the core under sentinels: 9 a round each (18 every 2 rounds); healers that offset n shooters: ceil(9 n / 4); rounds the core lasts with n shooters and g healers")
    for n in (1, 2, 3, 4, 8):
        print("   n=%d: healers to offset %d | core 500 lasts %s rounds with g = 0, 2, 4 healers" % (
            n, math.ceil(9 * n / 4), ", ".join(("%.0f" % (500 / (9 * n - 4 * g))) if 9 * n > 4 * g else "for ever" for g in (0, 2, 4))))
    print("\n== A5 occupancy exchange on a ring tile (actions; a build is one action, R-ACT-01)")
    print("   our conveyor (20 HP) costs 1 action; a builder removes it in %d hits; a spike in %d strikes for nothing" % (20 // 2, math.ceil(20 / 12)))
    print("   their barrier (30 HP) costs 1 action; our builder removes it in %d hits; our spike in %d strikes (round +%d), every barrier on its 8 neighbours at once" % (30 // 2, strikes_round(30)[0], strikes_round(30)[1]))
    print("   scale: a conveyor +1%%, a spike +10%% (doc:1334) -> need_ti (1.1 x 4 x 30 = 132 a unit of scale) rises %.2f a conveyor, %.1f a spike" % (1.32, 13.2))
    print("\n== A6 recall after waiting w with no voltium inflow, outage length L unknown, D = one-way travel: cost of 'wait w then recall' = L if L <= w else w + 2D; best in hindsight min(L, 2D)")
    for w_name, w in (("w = D", 1.0), ("w = 2D", 2.0), ("w = 4D", 4.0)):
        worst = max((L if L <= w else w + 2.0) / min(L, 2.0) for L in [x / 100.0 for x in range(1, 2000)])
        print("   %-7s worst ratio to the hindsight best %.2f" % (w_name, worst))

    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        RC = p.map(recall_game, G)
        SD = [o for o in p.map(calc3d.one, G) if o]
        SE = p.map(calc3e.one, G)
    print("\n== A7 travel model D (bots/v11/strike.py travel) and the recall clock 2D by band map")
    for m in sorted(set(o["map"] for o in RC)):
        d = sorted(set(o["D"] for o in RC if o["map"] == m))
        print("   %-9s D %s -> 2D %s" % (m, d, [2 * x for x in d]))

    print("\n== B1 turret.verify: core-siege games with an eligible shooter (an enemy sentinel that stood >= 20 rounds after its first core shot: gunner clock 6 + 1 build round, then the spike's 13); 'answered' = every eligible shooter of the game was removed or had a spike of ours beside it at some time")
    tot = [0, 0]
    for t in ("v11", "v11d", "v10", "v4d"):
        S = [o for o in SD if o["tag"] == t]
        el = 0
        ans = 0
        sh_el = 0
        sh_ans = 0
        for o in S:
            E = [v for v in o["sh"] if (v["gone"] if v["gone"] is not None else o["end"]) - v["f0"] >= 20]
            if not E:
                continue
            el += 1
            ok = [v for v in E if v["gone"] is not None or v["first_cover"] is not None]
            sh_el += len(E)
            sh_ans += len(ok)
            ans += 1 if len(ok) == len(E) else 0
        tot[0] += el
        tot[1] += ans
        print("   %-4s siege games %3d | with an eligible shooter %3d | answered %3d | eligible shooters %3d, removed or spike-covered %3d" % (t, len(S), el, ans, sh_el, sh_ans))
    p_b1 = tot[1] / tot[0]
    print("   pooled answered rate %d/%d = %.3f" % (tot[1], tot[0], p_b1))
    kept = sum(1 for o in SD if not o["lost_core"])
    p_b2 = kept / len(SD)
    print("\n== B2 result: core kept in a core-siege game: pooled %d/%d = %.3f (v11 %d/%d)" % (
        kept, len(SD), p_b2, sum(1 for o in SD if o["tag"] == "v11" and not o["lost_core"]), sum(1 for o in SD if o["tag"] == "v11")))

    print("\n== B4 squad.recall: starved GO (calc3.py T2) baselines")
    S = [o for o in RC if o["starve"] is not None]
    over = [o for o in S if o["go_after"] > 2 * o["D"] + 6]
    back = [o for o in S if o["back"] is not None]
    longg = [o for o in S if o["left"] > 2 * o["D"] + 6]
    print("   starved-GO games %d (W %d) | still in GO more than 2D + 6 rounds after the starve began %d of the %d games that lasted that long | voltium connected again later in the game %d of %d (rounds after the starve: %s)" % (
        len(S), sum(o["won"] for o in S), len(over), len(longg), len(back), len(S), sorted(o["back"] for o in back)))
    p_b4 = len(back) / len(S)

    print("\n== B5 line.duel2: pairs (our spike, adjacent live enemy spike), enemy spike not healed in the 14 rounds: enemy gone within 14 rounds AND our spike still standing 14 rounds after its build")
    Z = [z for o in SE for z in o["duel"] if not z[2]]
    both = [z for z in Z if z[3] and (z[4] is None or z[4] > 14)]
    gone = [z for z in Z if z[3]]
    p_b5 = len(both) / len(Z)
    print("   pooled pairs %d | enemy gone within 14: %d (%.3f) | and our spike stands: %d (%.3f)" % (len(Z), len(gone), len(gone) / len(Z), len(both), p_b5))

    print("\n== B6 ring.hold2: games with an enemy barrier on our ring; 'closed' = the enemy held >= 6 of our 8 entrances at once")
    X = [o for o in SE if o["bar_first"] is not None]
    cl = [o for o in X if o["mx_ent"] >= 6]
    p_b6 = len(cl) / len(X)
    nospk = [o for o in X if o["opp"] in ("Lorem Ipsum", "Big O", "Leviathan")]
    cl2 = [o for o in nospk if o["mx_ent"] >= 6]
    print("   pooled ring-barrier games %d, closed %d (%.3f), wins %d of the closed and %d of the %d not closed | opponents with no home spikes (Lorem, Big O, Leviathan: calc3.txt T4) %d, closed %d (%.3f)" % (
        len(X), len(cl), p_b6, sum(o["won"] for o in cl), sum(o["won"] for o in X if o["mx_ent"] < 6), len(X) - len(cl), len(nospk), len(cl2), len(cl2) / len(nospk)))

    print("\n== C binomial tails (n games or pairs; baseline p0 from part B; alternatives named in the line)")

    def tails(name, n, p0, alts, upper):
        print("   %s: n = %d, baseline p0 = %.3f, %s tail" % (name, n, p0, "upper P(X >= k)" if upper else "lower P(X <= k)"))
        for k in range(0, n + 1):
            print("      k=%d  at p0 %.4f | %s" % (k, binom_tail(n, p0, k, upper), "  ".join("at %.2f: P(X %s k) = %.4f" % (
                a, "<=" if upper else ">=", binom_tail(n, a, k, not upper)) for a in alts)))

    tails("B1 answered siege games (hit = many)", 6, p_b1, (0.8, 0.9), True)
    tails("B2 core kept in siege games (hit = many)", 6, p_b2, (0.5, 0.6), True)
    tails("B4 voltium back after a starved GO (hit = many)", 4, p_b4, (0.5, 0.6), True)
    tails("B5 duel pairs won (hit = many)", 6, p_b5, (0.8, 0.9), True)
    tails("B6 ring closed among ring-barrier games (hit = few)", 6, p_b6, (0.2, 0.3), False)


if __name__ == "__main__":
    main()
