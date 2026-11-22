#!/usr/bin/env python3
"""Counts for docs/selection-argument-4.md, candidate A (size the decisive blow by the smallest winning count), written
before any v13 code or game. Games: experiments/2026-11-21-v11-server/games_v11.games() (v11 = server version 10: 42 band
candidate games; v10 = 9 and v4d = 5: band baselines), every map but oresund (the salvo is off there). All of them were
read for earlier verdicts: here they are selection material and baselines, never an evaluation of v13. Every replay goes
through rr.open_game (tools/replay/holdout.py + graphfeat.refuse_holdout); sealed maps are refused again here.

  python3 -I experiments/2026-11-22-selection-4/calc4.py > experiments/2026-11-22-selection-4/calc4.txt

Definitions (fixed here before the first run; rounds are replay rounds; "us" = our seat):
  stock            ammo // 2 + voltium (bots/v12/strike.py:111).
  scale [model]    1 + the cost-scale contributions of our living entities in that round (docs/florent-docs.md:1688:
                   conveyor/splitter/barrier/mine +1%, harvester +5%, launcher/spike +10%, builder/gunner/sentinel +20%).
                   Not probed: an entity removed by damage is assumed to stop counting (kill_s2.py's assumption).
  need(n)          1.1 x sum_{k<n} int(30 x (scale + 0.2 k)): bots/v12/strike.py:11-21 with n in place of min(guns, 4).
  gate4            min(420, need(4)): the PLACE gate (bots/v12/strike.py:208, config fire_ti 420).
  ready-unfunded   a round with our phase PREP or GO (store head, rr.phases), stock >= 140 (fire_volt) and titanium <
                   gate4: the ammunition for the blow is there, the titanium for four sentinels is not.
  n_aff            the largest n in 0..4 with titanium >= need(n) in that round.
  per game         U = ready-unfunded rounds, U_go = those in GO; r0 = the first; r2 / r3 = the first ready-unfunded round
                   with n_aff >= 2 / >= 3; wait2 = (PLACE round, or the last round when PLACE never comes) - r2.
  at r2            our ammunition A = ammo + 2 x voltium; the enemy's ammo, builders, gunners + sentinels (replay
                   truth; our bot cannot see the enemy's ammo); ammo needed by n sentinels against h healers =
                   10 x ceil(250 n / (9 n - 4 h)) for 9 n > 4 h (500 HP, 18 a shot, 9 n - 4 h net a round: section 3 of
                   the argument); feasible(h) = needed <= A, no inflow counted.
Groups: weak4 = Pantheon, The Flotte Experience, Lorem Ipsum, Big O (rr.WEAK4); other = 5m, Leviathan."""
import collections
import math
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
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}


def need(n, s):
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(n))


def ammo_needed(n, h):
    if 9 * n <= 4 * h:
        return None
    return 10 * math.ceil(250.0 * n / (9 * n - 4 * h))


def one(g):
    if g["map"] in SEALED:
        raise SystemExit("sealed map")
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    D = rr.decode.decode(path)
    us = g["us"]
    R = s["rows"]
    o = {"gid": g["gid"], "tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "place": ms["place"],
         "fire": ms["fire"], "end": ms["end"], "U": 0, "U_go": 0, "U2": 0, "U3": 0, "r0": None, "r2": None, "r3": None}
    for x in R:
        r = x["r"]
        if x["phase"] not in (0, 1) or x["stock"] < 140:
            continue
        kinds = D["rounds"][r][us]["kinds"]
        sc = 1.0 + sum(INC.get(k, 0) * v for k, v in kinds.items()) / 100.0
        ti = x["us"]["ti"]
        if ti >= min(420, need(4, sc)):
            continue
        n = max(k for k in range(5) if ti >= need(k, sc))
        o["U"] += 1
        o["U_go"] += 1 if x["phase"] == 1 else 0
        o["U2"] += 1 if n >= 2 else 0
        o["U3"] += 1 if n >= 3 else 0
        snap = {"r": r, "n": n, "ti": ti, "scale": round(sc, 2), "A": x["us"]["ammo"] + 2 * x["us"]["volt"],
                "e_ammo": x["them"]["ammo"], "e_b": x["them"]["builders"],
                "e_gs": x["them"]["tur"].get("gunner", 0) + x["them"]["tur"].get("sentinel", 0), "phase": x["phase"]}
        for h in (1, 2, 4):
            nd = ammo_needed(n, h) if n >= 2 else None
            if nd is not None and nd <= snap["A"] and o.get("rh%d" % h) is None:
                o["rh%d" % h] = snap
        o["maxA"] = max(o.get("maxA", 0), snap["A"])
        if o["r0"] is None:
            o["r0"] = snap
        if n >= 2 and o["r2"] is None:
            o["r2"] = snap
        if n >= 3 and o["r3"] is None:
            o["r3"] = snap
    return o


def med(v):
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


def main():
    gs = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games() if g["map"] != "oresund"]
    with mp.Pool(2) as pool:
        rows = pool.map(one, gs, chunksize=4)
    ref = [r for r in rows if "refused" in r]
    rows = [r for r in rows if "refused" not in r]
    print("games %d, refused %d, read %d" % (len(gs), len(ref), len(rows)))
    import json
    with open(os.path.join(HERE, "calc4_games.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")

    def grp(r):
        return "weak4" if r["opp"] in rr.WEAK4 else "other"

    print("\nT1 ready-unfunded rounds (stock >= 140, PREP or GO, titanium < gate4), per version x group")
    print("  %-5s %-6s %5s %5s | U>=1 (W) | U>=50 (W) | med U | placed later | r2 exists | r3 exists | med wait2 | med U2/U" % (
        "ver", "group", "games", "wins"))
    for tag in ("v11", "v10", "v4d", "all"):
        for gname in ("weak4", "other", "all"):
            sel = [r for r in rows if (tag == "all" or r["tag"] == tag) and (gname == "all" or grp(r) == gname)]
            sc = [r for r in sel if r["U"] >= 1]
            st = [r for r in sel if r["U"] >= 50]
            w2 = [((r["place"] if r["place"] is not None else r["end"]) - r["r2"]["r"]) for r in sc if r["r2"]]
            print("  %-5s %-6s %5d %5d | %3d (%2d) | %3d (%2d)  | %5s | %3d          | %3d       | %3d       | %9s | %s" % (
                tag, gname, len(sel), sum(r["won"] for r in sel), len(sc), sum(r["won"] for r in sc), len(st),
                sum(r["won"] for r in st), med([r["U"] for r in sc]), sum(1 for r in sc if r["place"] is not None),
                sum(1 for r in sc if r["r2"]), sum(1 for r in sc if r["r3"]), med(w2),
                med([round(r["U2"] / r["U"], 2) for r in sc])))

    print("\nT2 the scene games by outcome (all versions): U>=1 games, lost ones, lost and never placed; of the lost: r2 exists")
    sc = [r for r in rows if r["U"] >= 1]
    lost = [r for r in sc if not r["won"]]
    print("  U>=1 %d | lost %d | lost, no PLACE %d | lost with r2 %d | lost, no PLACE, with r2 %d | lost with r3 %d" % (
        len(sc), len(lost), sum(1 for r in lost if r["place"] is None), sum(1 for r in lost if r["r2"]),
        sum(1 for r in lost if r["place"] is None and r["r2"]), sum(1 for r in lost if r["r3"])))
    print("  by opponent (lost / lost with r2 / lost no PLACE with r2): " + ", ".join(
        "%s %d/%d/%d" % (k, sum(1 for r in lost if r["opp"] == k), sum(1 for r in lost if r["opp"] == k and r["r2"]),
                         sum(1 for r in lost if r["opp"] == k and r["r2"] and r["place"] is None))
        for k in sorted(set(r["opp"] for r in lost))))
    won = [r for r in sc if r["won"]]
    print("  won %d: with r2 %d, med wait2 %s (rounds the blow could have started earlier in won games)" % (
        len(won), sum(1 for r in won if r["r2"]),
        med([(r["place"] if r["place"] is not None else r["end"]) - r["r2"]["r"] for r in won if r["r2"]])))

    print("\nT3 at r2 (first ready-unfunded round with two sentinels affordable), all versions, games with r2")
    a = [r for r in sc if r["r2"]]
    print("  games %d (lost %d) | phase at r2: GO %d, PREP %d | n_aff at r2: %s" % (
        len(a), sum(1 for r in a if not r["won"]), sum(1 for r in a if r["r2"]["phase"] == 1),
        sum(1 for r in a if r["r2"]["phase"] == 0), dict(sorted(collections.Counter(r["r2"]["n"] for r in a).items()))))
    print("  med titanium %s, med scale %s, med our ammunition A %s" % (
        med([r["r2"]["ti"] for r in a]), med([r["r2"]["scale"] for r in a]), med([r["r2"]["A"] for r in a])))
    print("  enemy ammo at r2 (replay truth): < 4 (no gunner shot) %d, < 10 (no sentinel shot) %d, >= 10 %d" % (
        sum(1 for r in a if r["r2"]["e_ammo"] < 4), sum(1 for r in a if r["r2"]["e_ammo"] < 10),
        sum(1 for r in a if r["r2"]["e_ammo"] >= 10)))
    print("  enemy gunners + sentinels standing at r2: 0 in %d games, >= 1 in %d" % (
        sum(1 for r in a if r["r2"]["e_gs"] == 0), sum(1 for r in a if r["r2"]["e_gs"] >= 1)))
    print("  enemy builders at r2: " + ", ".join("%d: %d" % kv for kv in sorted(
        collections.Counter(min(r["r2"]["e_b"], 9) for r in a).items())) + "   (9 = nine or more)")
    for label, hf in (("h = 0", lambda r: 0), ("h = 2", lambda r: 2), ("h = min(8, enemy builders)", lambda r: min(8, r["r2"]["e_b"]))):
        ok2 = okn = ok4 = 0
        for r in a:
            A, h = r["r2"]["A"], hf(r)
            for n, name in ((2, "2"), (r["r2"]["n"], "n"), (4, "4")):
                nd = ammo_needed(n, h)
                good = nd is not None and nd <= A
                if name == "2":
                    ok2 += good
                elif name == "n":
                    okn += good
                else:
                    ok4 += good
        print("  ammunition feasible, no inflow, %-28s n = 2: %d, n = n_aff: %d, n = 4 (if it were affordable): %d of %d" % (
            label + ":", ok2, okn, ok4, len(a)))
    print("  by opponent (games with r2 / lost): " + ", ".join("%s %d/%d" % (k, sum(1 for r in a if r["opp"] == k),
          sum(1 for r in a if r["opp"] == k and not r["won"])) for k in sorted(set(r["opp"] for r in a))))
    print("  by map: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["map"] for r in a).items())))

    print("\nT4 baselines for section 8 (v11 only, then all): of the games with r2, PLACE reached; PLACE within 20 rounds of r2")
    for tag in ("v11", "all"):
        b = [r for r in a if tag == "all" or r["tag"] == tag]
        print("  %-4s games with r2 %d | PLACE ever %d | PLACE within 20 rounds of r2 %d | won %d" % (
            tag, len(b), sum(1 for r in b if r["place"] is not None),
            sum(1 for r in b if r["place"] is not None and r["place"] - r["r2"]["r"] <= 20), sum(r["won"] for r in b)))
    print("\nT5 a blow that survives healing: first ready-unfunded round with n_aff >= 2 AND our ammunition >= the ammo n_aff sentinels need against h healers (no inflow)")
    for name, X in (("all scene games", sc), ("lost", lost), ("lost, no PLACE", [r for r in lost if r["place"] is None]), ("won", won)):
        print("  %-16s %3d | n_aff >= 2 ever %3d | and feasible vs h = 1: %3d, h = 2: %3d, h = 4: %3d | peak ammunition in the scene median %s" % (
            name, len(X), sum(1 for r in X if r["r2"]), sum(1 for r in X if r.get("rh1")), sum(1 for r in X if r.get("rh2")),
            sum(1 for r in X if r.get("rh4")), med([r.get("maxA") for r in X])))
    X = [r for r in lost if r["place"] is None and r.get("rh2")]
    print("  lost, no PLACE, feasible vs h = 2, by opponent: " + ", ".join("%s %d" % kv for kv in sorted(collections.Counter(r["opp"] for r in X).items())))
    print("  ammo n sentinels need against h healers (10 x ceil(250 n / (9 n - 4 h))): " + "; ".join(
        "n=%d: " % n + ", ".join("h=%d %s" % (h, ammo_needed(n, h)) for h in range(0, 9)) for n in (2, 3, 4, 6)))
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
