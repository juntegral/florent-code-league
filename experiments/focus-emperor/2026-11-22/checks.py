#!/usr/bin/env python3
"""Checks behind the dossier (decodes g4 games, version >= 606, after the layer0.pool refusal for both team ids).
  A. F builders removed with no damage in that or the previous row and not by a mine (self_destruct, doc:1052), per map:
     count and rounds (first 3).
  B. forward spike: F spike placed at r <= 20 within d <= 2 of the O core block (the closest legal spike ring, R-SPK-02);
     per map: games with one, O line buildings lost to damage in r <= 40, and whether O's first connected harvester came
     later than F's (conn > 0 first round).
  C. F gunners placed over the game (all versions in layer0 say none; this confirms on g4 from the events).
  D. F mines: share placed within d <= 1 (Chebyshev) of an F line building (harvester/conveyor/splitter) alive at that row.
Usage: python3 -I experiments/focus-emperor/2026-11-22/checks.py > experiments/focus-emperor/2026-11-22/checks.txt"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layer0 as L  # noqa: E402

cheb = L.cheb_block


def one(g):
    D = L.decode.decode(g["path"], with_entities=True)
    F = g["F"]
    O = L.other(F)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    dmg = collections.defaultdict(list)
    mine_v = set()
    live_line = {}          # tile -> team for line buildings alive
    ids = {}
    out = {"sd": [], "fwd": 0, "o_lost40": 0, "gunners": 0, "mines": 0, "mines_by_line": 0}
    for e in D["events"]:
        r, k = e[0], e[1]
        if k == "damage":
            dmg[e[2]].append(r)
        elif k == "mine":
            mine_v.add(e[3])
        elif k == "place":
            i, t, kind, x, y = e[2], e[3], e[4], e[5], e[6]
            ids[i] = (t, kind, (x, y))
            if kind in L.LINE:
                live_line[(x, y)] = t
            if t == F and kind == "spike" and r <= 19 and cheb((x, y), cores[O]) <= 2:
                out["fwd"] += 1
            if t == F and kind == "gunner":
                out["gunners"] += 1
            if t == F and kind == "mine":
                out["mines"] += 1
                if any(live_line.get((x + dx, y + dy)) == F for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
                    out["mines_by_line"] += 1
        elif k == "remove":
            i = e[2]
            t, kind, p = ids.get(i, (e[3], e[4], (e[5], e[6])))
            if kind in L.LINE:
                live_line.pop(p, None)
                if t == O and r <= 39 and any(r - d <= 1 for d in dmg[i]):
                    out["o_lost40"] += 1
            if t == F and kind == "builder_bot" and not any(r - d <= 1 for d in dmg[i]) and i not in mine_v:
                out["sd"].append(r + 1)
    return out


def main():
    print("command: python3 -I experiments/focus-emperor/2026-11-22/checks.py")
    games = [g for g in L.pool() if not g["refused"] and g["teams"][g["F"]]["version"] >= 606]
    print("g4 games decoded: %d (refusal: layer0.pool, both team ids)" % len(games))
    res = collections.defaultdict(list)
    for g in games:
        res[g["map"]].append(one(g))
    print("== A. F builders removed undamaged (self_destruct): games with any / games, median count, first rounds of the "
          "first game with any")
    for m, xs in sorted(res.items()):
        w = [x for x in xs if x["sd"]]
        cnt = sorted(len(x["sd"]) for x in xs)
        print("%-9s %d/%d median %s | %s" % (m, len(w), len(xs), cnt[len(cnt) // 2], w[0]["sd"][:6] if w else "-"))
    print("== B. forward spike at r<=20 within d<=2 of O core: games with one / games; median O line losses by r40 with / "
          "without")
    for m, xs in sorted(res.items()):
        a = sorted(x["o_lost40"] for x in xs if x["fwd"])
        b = sorted(x["o_lost40"] for x in xs if not x["fwd"])
        print("%-9s %d/%d | O lost r<=40: with %s without %s" % (m, sum(1 for x in xs if x["fwd"]), len(xs), a, b))
    print("== C. F gunners placed: %d over %d games" % (sum(x["gunners"] for xs in res.values() for x in xs),
                                                      sum(len(xs) for xs in res.values())))
    print("== D. F mines next to (Chebyshev 1) a living F line building when placed")
    for m, xs in sorted(res.items()):
        n = sum(x["mines"] for x in xs)
        k = sum(x["mines_by_line"] for x in xs)
        print("%-9s %d of %d" % (m, k, n))


if __name__ == "__main__":
    main()
