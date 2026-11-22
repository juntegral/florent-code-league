#!/usr/bin/env python3
"""Counts for docs/selection-argument-4.md, candidate A, part 2: what the enemy did to our blow in the games where our
sentinels shot its core (the mirror of experiments/2026-11-21-selection-3/calc3c.py). Same games and same refusals as
calc4.py (band games of v11 / v10 / v4d, oresund left out; rr.open_game first).

  python3 -I experiments/2026-11-22-selection-4/calc4b.py > experiments/2026-11-22-selection-4/calc4b.txt

Definitions (fixed before the first run):
  blow game     a game with at least one fire event of a sentinel of ours whose target is a tile of the enemy core.
  window        first such shot .. the last round of the game (W rounds, both ends counted).
  shots S       our sentinel shots on the enemy core in the window (18 damage and 10 ammo each, docs/florent-docs.md:1706).
  shooters      distinct tiles our core shots came from (max sentinels that ever shot); n_first = shooters whose first
                core shot falls in the first 4 rounds of the window (two reload periods).
  heals H       enemy builder heal events on a tile of its own core in the window (+4 HP each when the core is not full,
                R-HEAL-01, R-CORE-07); h_eff = H / W (healers a round on average); h_max = the most in one round.
  killed        the game ended core_destroyed with us winning.
  A0, inflow    our ammo + 2 x voltium at the first core shot; 2 x (voltium collected at the end - at the first shot).
  enemy answer  enemy ammo at the first shot (replay truth); our sentinels removed inside the window; our shots in the
                window = 0 for 10 rounds or more while the core stood ("silence", longest run).
  model check   the rule time T = 500 / (9 n - 4 h) with n = shooters and h = h_eff, next to the observed W for kills."""
import collections
import multiprocessing as mp
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v11-server"))
import games_v11  # noqa: E402
import rr  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}


def one(g):
    if g["map"] in SEALED:
        raise SystemExit("sealed map")
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    s = rr.cached_series(g)
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][them])
    ct = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    R = s["rows"]
    N = len(R)
    shots = collections.Counter()
    heals = collections.Counter()
    src = {}
    tile = {}
    lost = []
    for e in D["events"]:
        r, k = e[0], e[1]
        if k == "place":
            _, _, bid, t, kind, x, y, h = e
            if t == us and kind == "sentinel":
                tile[(x, y)] = bid
        elif k == "fire":
            if e[2] == us and e[3] == "sentinel" and (e[6], e[7]) in ct:
                shots[r] += 1
                src.setdefault((e[4], e[5]), r)
        elif k == "heal":
            if e[3] == them and (e[6], e[7]) in ct:
                heals[r] += 1
        elif k == "remove":
            _, _, bid, t, kind, x, y = e
            if tile.get((x, y)) == bid:
                lost.append(r)
    if not shots:
        return {"gid": g["gid"], "tag": g["tag"], "blow": False, "won": g["won"]}
    f0 = min(shots)
    W = N - f0
    H = sum(v for r, v in heals.items() if r >= f0)
    S = sum(shots.values())
    sil, run = 0, 0
    for r in range(f0, N):
        run = 0 if shots.get(r) or shots.get(r - 1) else run + 1
        sil = max(sil, run)
    x0 = R[f0]
    return {"gid": g["gid"], "tag": g["tag"], "opp": g["opponent"], "map": g["map"], "blow": True, "won": g["won"],
            "killed": bool(g["won"] and s["win_condition"] == "core_destroyed"), "f0": f0, "W": W, "S": S,
            "n": len(src), "n_first": sum(1 for v in src.values() if v <= f0 + 3), "H": H,
            "h_eff": H / W, "h_max": max([v for r, v in heals.items() if r >= f0] or [0]),
            "A0": x0["us"]["ammo"] + 2 * x0["us"]["volt"], "inflow": 2 * (R[-1]["us"]["v_coll"] - x0["us"]["v_coll"]),
            "e_ammo": x0["them"]["ammo"], "e_b": x0["them"]["builders"], "lost": sum(1 for r in lost if r >= f0),
            "silence": sil, "core_end": R[-1]["them"]["core"]}


def med(v):
    v = [x for x in v if x is not None]
    return round(statistics.median(v), 2) if v else None


def main():
    gs = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games() if g["map"] != "oresund"]
    with mp.Pool(2) as pool:
        rows = pool.map(one, gs, chunksize=4)
    ref = [r for r in rows if "refused" in r]
    rows = [r for r in rows if "refused" not in r]
    print("games %d, refused %d, read %d" % (len(gs), len(ref), len(rows)))
    B = [r for r in rows if r["blow"]]
    import json
    with open(os.path.join(HERE, "calc4b_games.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    print("\nT1 blow games per version: games | blow | killed | won without a blow")
    for tag in ("v11", "v10", "v4d", "all"):
        X = [r for r in rows if tag == "all" or r["tag"] == tag]
        b = [r for r in X if r["blow"]]
        print("  %-4s %4d | %3d | %3d | %3d" % (tag, len(X), len(b), sum(r["killed"] for r in b),
                                              sum(1 for r in X if not r["blow"] and r["won"])))
    for name, X in (("killed", [r for r in B if r["killed"]]), ("not killed", [r for r in B if not r["killed"]])):
        print("\nT2 %s: %d games (won %d)" % (name, len(X), sum(r["won"] for r in X)))
        if not X:
            continue
        print("  window W median %s (min %s, max %s) | shooters median %s, in the first 4 rounds median %s | shots median %s" % (
            med([r["W"] for r in X]), min(r["W"] for r in X), max(r["W"] for r in X), med([r["n"] for r in X]),
            med([r["n_first"] for r in X]), med([r["S"] for r in X])))
        print("  enemy core heals: games with any %d | h_eff median %s, >= 1 in %d, >= 2 in %d | most in one round median %s, max %s" % (
            sum(1 for r in X if r["H"]), med([r["h_eff"] for r in X]), sum(1 for r in X if r["h_eff"] >= 1),
            sum(1 for r in X if r["h_eff"] >= 2), med([r["h_max"] for r in X]), max(r["h_max"] for r in X)))
        print("  our ammunition at the first shot median %s | inflow in the window median %s | ammo spent (10 S) median %s" % (
            med([r["A0"] for r in X]), med([r["inflow"] for r in X]), med([10 * r["S"] for r in X])))
        print("  enemy ammo at the first shot: < 4 in %d, >= 4 in %d | our sentinels removed in the window: games with any %d, median %s | longest silence median %s" % (
            sum(1 for r in X if r["e_ammo"] < 4), sum(1 for r in X if r["e_ammo"] >= 4), sum(1 for r in X if r["lost"]),
            med([r["lost"] for r in X]), med([r["silence"] for r in X])))
        print("  by opponent: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["opp"] for r in X).items())))
        print("  n_first distribution: %s | enemy core HP at the end median %s" % (
            dict(sorted(collections.Counter(r["n_first"] for r in X).items())), med([r["core_end"] for r in X])))
    K = [r for r in B if r["killed"]]
    print("\nT3 model check on kills: observed W next to 500 / (9 n - 4 h_eff), n = shooters")
    dif = []
    for r in K:
        den = 9 * r["n"] - 4 * r["h_eff"]
        if den > 0:
            dif.append(r["W"] - 500.0 / den)
    print("  kills %d | W - T(model): median %s, quartiles %s / %s" % (
        len(K), med(dif), med(sorted(dif)[:len(dif) // 2]), med(sorted(dif)[(len(dif) + 1) // 2:])))
    print("\nT4 kills with fewer than four shooters: %d of %d kills; with exactly 1: %d, 2: %d, 3: %d" % (
        sum(1 for r in K if r["n"] < 4), len(K), sum(1 for r in K if r["n"] == 1), sum(1 for r in K if r["n"] == 2),
        sum(1 for r in K if r["n"] == 3)))
    print("   blow games where the enemy healed its core at 2 a round or more: %d (killed %d)" % (
        sum(1 for r in B if r["h_eff"] >= 2), sum(1 for r in B if r["h_eff"] >= 2 and r["killed"])))
    print("\nT5 kill rate by our ammunition at the first core shot and by the first shooters")
    for name, f in (("A0 < 400", lambda r: r["A0"] < 400), ("400 <= A0 < 600", lambda r: 400 <= r["A0"] < 600), ("A0 >= 600", lambda r: r["A0"] >= 600)):
        X = [r for r in B if f(r)]
        print("  %-16s blow games %3d, killed %3d | weak4: %d / %d | enemy heals in the window <= 1: %d (killed %d)" % (
            name, len(X), sum(r["killed"] for r in X), sum(1 for r in X if r["opp"] in rr.WEAK4 and r["killed"]),
            sum(1 for r in X if r["opp"] in rr.WEAK4), sum(1 for r in X if r["H"] <= 1), sum(1 for r in X if r["H"] <= 1 and r["killed"])))
    for k in (1, 2, 3, 4):
        X = [r for r in B if (r["n_first"] == k if k < 4 else r["n_first"] >= 4)]
        print("  first shooters %s%d: blow games %3d, killed %3d | A0 median %s | sentinels lost in the window: games %d" % (
            "" if k < 4 else ">= ", k, len(X), sum(r["killed"] for r in X), med([r["A0"] for r in X]), sum(1 for r in X if r["lost"])))
    X = [r for r in B if r["H"] <= 1]
    print("  blow games with at most one enemy core heal: %d of %d (weak4 %d of %d)" % (
        len(X), len(B), sum(1 for r in X if r["opp"] in rr.WEAK4), sum(1 for r in B if r["opp"] in rr.WEAK4)))
    print("  first core shot round median: killed %s, not killed %s" % (med([r["f0"] for r in B if r["killed"]]), med([r["f0"] for r in B if not r["killed"]])))
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
