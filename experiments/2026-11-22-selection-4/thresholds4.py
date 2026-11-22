#!/usr/bin/env python3
"""Rule arithmetic, baselines and verdict thresholds for docs/selection-argument-4.md (written before any v13 code or
game). No replay is opened here: the inputs are the derived rows of calc4.py / calc4b.py (this folder), of
experiments/scout/2026-11-22-ring-reach/reach.py (reach_games.jsonl: opened games only, both holdout checks done there)
and of experiments/2026-11-20-replay-reading/detect.py (detect.jsonl).

  python3 -I experiments/2026-11-22-selection-4/thresholds4.py > experiments/2026-11-22-selection-4/thresholds4.txt

A  rule arithmetic [theorem-level counts on docs/florent-docs.md numbers]
   core 500 HP (doc:1699); sentinel 18 damage, reload 2, 10 ammo a shot (doc:1706) = 9 damage and 5 ammo a round;
   heal +4 a builder a round on an orthogonally adjacent tile (R-HEAL-01, R-ACT-01); a 2x2 core has 8 such tiles, so
   h <= 8; a full core cannot be healed (R-CORE-07).
   T(n, h) = 500 / (9 n - 4 h) rounds; ammo(n, h) = 10 ceil(250 n / (9 n - 4 h)); need(n) at scale s as strike.py.
   wait bound (I7 H3 read on these rules): starting with n instead of waiting W rounds for 4 shortens the finish when
   W > T(n, h) - T(4, h).
B  baselines from our games (v11 = server version 10 alone where it has six units or more, else pooled and said so)
C  binomial tails for the section-8 thresholds
D  the layer-3 lists (fixed before any branch run): A = our lost TI_STALL games, M1 = our lost HOME_CUT games whose
   first cut came from inside the corner spikes' strike range. One game per (opponent, map), the earliest by gid order
   of the source file; at most 12 each."""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
WEAK4 = ("Pantheon", "The Flotte Experience", "Lorem Ipsum", "Big O")


def rj(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def binom_tail(n, p, k, upper):
    f = lambda i: math.comb(n, i) * p ** i * (1 - p) ** (n - i)
    return sum(f(i) for i in (range(k, n + 1) if upper else range(0, k + 1)))


def T(n, h):
    return 500.0 / (9 * n - 4 * h) if 9 * n > 4 * h else None


def ammo(n, h):
    return 10 * math.ceil(250.0 * n / (9 * n - 4 * h)) if 9 * n > 4 * h else None


def need(n, s):
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(n))


def tails(name, n, p0, alts, upper):
    print("   %s: n = %d, baseline p0 = %.3f, %s" % (name, n, p0, "hit = many" if upper else "hit = few"))
    for k in range(n + 1):
        a = binom_tail(n, p0, k, upper)
        b = "  ".join("at %.2f: %.4f" % (q, binom_tail(n, q, k, not upper)) for q in alts)
        print("      k=%d  P0(%s) %.4f | P(%s) %s" % (k, "X >= k" if upper else "X <= k", a, "X <= k" if upper else "X >= k", b))


def main():
    print("== A1 T(n, h) rounds to end a 500 HP core (rows n = 1..6, columns h = 0..8; '-' = never)")
    for n in range(1, 7):
        print("   n=%d  " % n + " ".join("%6s" % ("%.1f" % T(n, h) if T(n, h) else "-") for h in range(9)))
    print("== A2 ammo(n, h) to end it (10 a shot); the stock gate fire_volt 140 = 280 ammo = ammo(n, 0) for every n")
    for n in range(1, 7):
        print("   n=%d  " % n + " ".join("%6s" % (ammo(n, h) or "-") for h in range(9)))
    print("== A3 smallest n that ends the core at all against h healers (9 n > 4 h): " + ", ".join(
        "h=%d: %d" % (h, next(n for n in range(1, 9) if 9 * n > 4 * h)) for h in range(9)))
    print("== A4 wait bound T(n, h) - T(4, h): start with n when the forecast wait for the fourth sentinel's titanium is longer")
    for n in (2, 3):
        print("   n=%d  " % n + " ".join("h=%d: %s" % (h, "%.1f" % (T(n, h) - T(4, h)) if T(n, h) else "never (wait)") for h in range(0, 5)))
    print("== A5 need(n) titanium at scale s (strike.py need_ti with n): " + "; ".join(
        "s=%.1f: " % s + ", ".join("n=%d %.0f" % (n, need(n, s)) for n in (1, 2, 3, 4)) for s in (1.0, 2.0, 2.6, 3.0)))
    print("   one more harvester (+5%% scale) adds to need(2) %.1f, need(4) %.1f; a builder or sentinel (+20%%) %.1f / %.1f; a spike (+10%%) %.1f / %.1f" % (
        need(2, 2.05) - need(2, 2.0), need(4, 2.05) - need(4, 2.0), need(2, 2.2) - need(2, 2.0), need(4, 2.2) - need(4, 2.0),
        need(2, 2.1) - need(2, 2.0), need(4, 2.1) - need(4, 2.0)))
    print("== A6 stop-loss: a measuring window of two reload periods (4 rounds) costs 20 n ammo: n=2 %d, n=3 %d, n=4 %d; unhealed it takes 36 n HP: %d / %d / %d" % (
        40, 60, 80, 72, 108, 144))
    print("== A7 corner spikes (M1): 4 spikes; base 20 Ti, +10% scale each (doc:1708): at scale s the four cost "
          + ", ".join("s=%.1f: %d" % (s, sum(int(20 * (s + 0.1 * k)) for k in range(4))) for s in (1.0, 1.2, 1.5))
          + "; they add 40%% to the scale: need(2) +%.1f, need(4) +%.1f at s = 2.0" % (need(2, 2.4) - need(2, 2.0), need(4, 2.4) - need(4, 2.0)))
    print("   an enemy spike (40 HP) in reach of one corner spike (12 every 4 rounds, R-SPK-01) falls at the 4th strike: at most 4 + 12 = 16 rounds after it is built, unhealed;")
    print("   healed by one builder (+16 per 4 rounds > 12) it does not fall, but that builder stands orthogonally beside it: of the 4 such tiles of a d2 tile, the count inside our spikes' reach is printed by geometry below")
    core = (10, 10)
    blk = set((x, y) for x in range(9, 13) for y in range(9, 13))
    corners = [(9, 9), (12, 9), (9, 12), (12, 12)]
    reach = set((cx + dx, cy + dy) for cx, cy in corners for dx in (-1, 0, 1) for dy in (-1, 0, 1)) - set(corners)
    d2 = set((x, y) for x in range(8, 14) for y in range(8, 14)) - blk
    cnt = collections.Counter()
    for t in d2:
        st = [(t[0] + a, t[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        st = [p for p in st if p not in blk or p in (blk - set((x, y) for x in (10, 11) for y in (10, 11)))]
        cnt[sum(1 for p in st if p in reach)] += 1
    print("   d2 tiles %d, all in reach: %s; of each d2 tile's 4 orthogonal stand tiles, how many lie in our corner spikes' reach -> tiles: %s" % (
        len(d2), d2 <= reach, dict(sorted(cnt.items()))))

    print("\n== B baselines")
    c4 = {r["gid"]: r for r in rj(os.path.join(HERE, "calc4_games.jsonl"))}
    c4b = {r["gid"]: r for r in rj(os.path.join(HERE, "calc4b_games.jsonl"))}
    for tag in ("v11", "all"):
        X = [r for r in c4.values() if r["r2"] and (tag == "all" or r["tag"] == tag)]
        Xw = [r for r in X if r["opp"] in WEAK4]
        bl = lambda L: sum(1 for r in L if c4b[r["gid"]]["blow"])
        print("   B1 %-3s games with r2 (two sentinels affordable, stock >= 140, no PLACE yet): %d, our sentinels shot the enemy core in %d (%.3f) | weak4: %d, %d (%.3f) | PLACE within 20 rounds of r2: %d" % (
            tag, len(X), bl(X), bl(X) / max(1, len(X)), len(Xw), bl(Xw), bl(Xw) / max(1, len(Xw)),
            sum(1 for r in X if r["place"] is not None and r["place"] - r["r2"]["r"] <= 20)))
    B = [r for r in c4b.values() if r["blow"]]
    for tag in ("v11", "all"):
        X = [r for r in B if tag == "all" or r["tag"] == tag]
        print("   B2 %-3s blow games %d, killed %d (%.3f) | weak4 %d, killed %d" % (
            tag, len(X), sum(r["killed"] for r in X), sum(r["killed"] for r in X) / max(1, len(X)),
            sum(1 for r in X if r["opp"] in WEAK4), sum(1 for r in X if r["opp"] in WEAK4 and r["killed"])))
    X = [r for r in B if r["opp"] not in WEAK4]
    print("   B3 guard: 5m + Leviathan blow games %d, killed %d (%.3f); first core shot round median %s" % (
        len(X), sum(r["killed"] for r in X), sum(r["killed"] for r in X) / len(X), sorted(r["f0"] for r in X)[len(X) // 2]))
    for tag in ("v11", "all"):
        Xw = [r for r in c4.values() if r["r2"] and r["opp"] in WEAK4 and (tag == "all" or r["tag"] == tag)]
        k = sum(1 for r in Xw if c4b[r["gid"]]["blow"] and c4b[r["gid"]]["killed"])
        print("   B5 %-3s weak-four games with r2: %d, enemy core destroyed by us in %d (%.3f)" % (tag, len(Xw), k, k / max(1, len(Xw))))
    reach = rj(os.path.join(ROOT, "experiments", "scout", "2026-11-22-ring-reach", "reach_games.jsonl"))
    for ver, name in ((10, "v11"), (5, "v4d"), (None, "all")):
        X = [r for r in reach if ver is None or r["version"] == ver]
        sp = [e for r in X for e in r["enemy_d2"]]
        dead16 = sum(1 for e in sp if e["died"] is not None and e["life"] <= 16)
        gm = [r for r in X if r["enemy_d2"]]
        g16 = sum(1 for r in gm if all(e["died"] is not None and e["life"] <= 16 for e in r["enemy_d2"]))
        hc = [r for r in X if r["cuts"]]
        inr = [r for r in hc if r["cuts"][0]["spike_d"] == 2 or (r["cuts"][0]["builder_d"] is not None and r["cuts"][0]["builder_d"] <= 2)]
        print("   B4 %-3s games %d | enemy spikes at our d2: %d in %d games; gone within 16 rounds of their build: %d (%.3f); games where every one was: %d (%.3f) | HOME_CUT games %d, first cutter inside corner reach %d, of those lost %d" % (
            name, len(X), len(sp), len(gm), dead16, dead16 / max(1, len(sp)), g16, g16 / max(1, len(gm)), len(hc), len(inr),
            sum(1 for r in inr if not r["won"])))

    print("\n== C binomial tails")
    v11r2 = [r for r in c4.values() if r["r2"] and r["tag"] == "v11"]
    p_b1 = sum(1 for r in v11r2 if c4b[r["gid"]]["blow"]) / len(v11r2)
    w = [r for r in c4.values() if r["r2"] and r["opp"] in WEAK4]
    p_b1w = sum(1 for r in w if c4b[r["gid"]]["blow"]) / len(w)
    tails("C1 strike.nstar result 1, weak-four games with r2 in which our sentinels shoot the enemy core (pooled baseline, v11 alone has %d)" % sum(1 for r in w if r["tag"] == "v11"), 6, p_b1w, (0.80, 0.90), True)
    p_b5 = sum(1 for r in w if c4b[r["gid"]]["blow"] and c4b[r["gid"]]["killed"]) / len(w)
    tails("C1b strike.nstar result 2, weak-four games with r2 that end with the enemy core destroyed (pooled baseline)", 6, p_b5, (0.70, 0.80), True)
    g = [r for r in B if r["opp"] not in WEAK4]
    tails("C2 strike.nstar guard, 5m + Leviathan blow games killed (pooled)", 6, sum(r["killed"] for r in g) / len(g), (0.60, 0.70), False)
    v11sp = [e for r in reach if r["version"] == 10 for e in r["enemy_d2"]]
    p_m1 = sum(1 for e in v11sp if e["died"] is not None and e["life"] <= 16) / len(v11sp)
    tails("C3 ring.corners result, enemy spikes at our d2 gone within 16 rounds (v11 baseline, unit = spike)", 6, p_m1, (0.70, 0.80), True)
    tails("C3b the same per game with 8 spikes", 8, p_m1, (0.70, 0.80), True)

    print("\n== D layer-3 lists")
    import rr
    ok = {g["gid"]: g for g in rr.band_games(version=5) if not g["held_out"] and g["map"] not in SEALED}
    det = [d for d in rj(os.path.join(ROOT, "experiments", "2026-11-20-replay-reading", "detect.jsonl"))
           if d.get("stall_ti", 0) >= 50 and not d["won"] and d["gid"] in ok]
    seen, la = set(), []
    for d in det:
        k = (d["opponent"], d["map"])
        if k in seen or len(la) >= 12:
            continue
        seen.add(k)
        la.append(d)
    print("   A: lost TI_STALL games of v4d band (stall_ti >= 50): %d allowed; chosen %d" % (len(det), len(la)))
    for d in la:
        c = c4.get(d["gid"])
        print("      %s %-22s %-8s plan_end %-14s stall_ti %3d | r2 %s rh2 %s" % (
            d["gid"], d["opponent"], d["map"], d["plan_end"], d["stall_ti"],
            (c["r2"]["r"] if c and c["r2"] else None), (c["rh2"]["r"] if c and c.get("rh2") else None)))
    ok10 = set(r["gid"] for r in c4.values())
    cand = [r for r in reach if r["version"] in (5, 10) and r["gid"] in (set(ok) | ok10) and r["map"] not in SEALED and r["cuts"]
            and not r["won"] and (r["cuts"][0]["spike_d"] == 2 or (r["cuts"][0]["builder_d"] is not None and r["cuts"][0]["builder_d"] <= 2))]
    seen, lm = set(), []
    for r in cand:
        k = (r["opp"], r["map"])
        if k in seen or len(lm) >= 12:
            continue
        seen.add(k)
        lm.append(r)
    print("   M1: lost band games of v4d / v11 whose first cut came from inside corner reach: %d; chosen %d" % (len(cand), len(lm)))
    for r in lm:
        c = r["cuts"][0]
        print("      %s v%-2d %-22s %-8s cut r%-3d tile d%d by %s" % (
            r["gid"], r["version"], r["opp"], r["map"], c["r"], c["d_tile"],
            "spike d2" if c["spike_d"] == 2 else "builder d%d" % c["builder_d"]))
    json.dump({"A": [d["gid"] for d in la], "M1": [r["gid"] for r in lm]}, open(os.path.join(HERE, "layer3_lists.json"), "w"), indent=1)
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
