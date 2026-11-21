#!/usr/bin/env python3
"""Third count for docs/selection-argument-3.md: the enemy sentinels that shot our core (decisions 4 and 5). Same games
and rules as calc3.py (v11 = 42 band candidate games + six dissect games; v10 and v4d baselines); written before any v12
code or game.

  python3 -I experiments/2026-11-21-selection-3/calc3c.py > experiments/2026-11-21-selection-3/calc3c.txt

Per combat game with enemy sentinel shots on a core tile of ours ("core siege game"), definitions fixed before the run:
  shooters      enemy sentinels with a shot on a core tile; per shooter: round placed, Chebyshev distance to our core
                block, shots on the core, rounds from its first to its last core shot, heals it received from enemy
                builders, whether it was removed and what of ours hit it in the 4 rounds before (calc3.py T5 causes).
  our answer    in [first core shot, end]: our gunner shots on a shooter; our spikes placed with a shooter among the 8
                neighbours; our gunners placed at home; our heals on our own core (heal events of our builders on a core
                tile); our titanium and ammo at the first core shot; our builders then.
  fast / slow   fast = the core fell within 20 rounds of the first core shot (the 8-sentinel kill takes 7 rounds, the
                4-sentinel kill 14: experiments/2026-11-21-selection-2/thresholds.txt:22-25), slow = later or never.
  hold line     how many shooters fired on the core in the same round, at most (max over rounds, shots within a 2-round
                reload window: doc:1090), and the healers needed to offset them: ceil(9 x that / 4) (18 per 2 rounds =
                9 a round a sentinel, heal +4: R-HEAL-01)."""
import collections
import math
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
from calc3 import cheb_block, med, rr, games_v11, dissect_games  # noqa: E402


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    R = s["rows"]
    N = len(R)
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ctiles = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    ev_by = collections.defaultdict(list)
    for e in D["events"]:
        ev_by[e[0]].append(e)
    tile = {}
    sh = {}                  # sentinel id -> dict
    at = {}                  # (x, y) -> sentinel id of a shooter-to-be (every enemy sentinel)
    born = {}
    our = {"gshots": 0, "spk": 0, "gun": 0, "coreheal": 0}
    per_round = collections.Counter()
    first = None
    for r in range(N):
        for e in ev_by.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind in ("builder_bot", "core"):
                    continue
                tile[(x, y)] = (bid, kind, t)
                if t == them and kind == "sentinel":
                    born[bid] = (r, x, y)
                if t == us and first is not None:
                    if kind == "spike" and any(max(abs(v["x"] - x), abs(v["y"] - y)) <= 1 and v["gone"] is None for v in sh.values()):
                        our["spk"] += 1
                    if kind == "gunner" and cheb_block((x, y), core) <= 8:
                        our["gun"] += 1
            elif k == "fire":
                if e[2] == them and e[3] == "sentinel" and (e[6], e[7]) in ctiles:
                    b = tile.get((e[4], e[5]))
                    if b is None:
                        continue
                    v = sh.setdefault(b[0], {"x": e[4], "y": e[5], "born": born.get(b[0], (None,))[0], "d": cheb_block((e[4], e[5]), core),
                                             "shots": 0, "f0": r, "f1": r, "heals": 0, "gone": None, "cause": None})
                    v["shots"] += 1
                    v["f1"] = r
                    per_round[r] += 1
                    first = r if first is None else first
                if e[2] == us and e[3] == "gunner":
                    b = tile.get((e[6], e[7]))
                    if b and b[0] in sh:
                        our["gshots"] += 1
            elif k == "heal":
                b = tile.get((e[6], e[7]))
                if e[3] == them and b and b[0] in sh:
                    sh[b[0]]["heals"] += 1
                if e[3] == us and (e[6], e[7]) in ctiles and first is not None:
                    our["coreheal"] += 1
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if bid in sh:
                    cause = set()
                    for q in range(r - 4, r + 1):
                        for e2 in ev_by.get(q, []):
                            if e2[1] == "attack" and e2[3] == us and (e2[6], e2[7]) == (x, y):
                                cause.add("builder")
                            if e2[1] == "fire" and e2[2] == us:
                                if e2[3] == "spike" and max(abs(e2[4] - x), abs(e2[5] - y)) <= 1:
                                    cause.add("spike")
                                elif (e2[6], e2[7]) == (x, y):
                                    cause.add(e2[3])
                    sh[bid]["gone"] = r
                    sh[bid]["cause"] = "+".join(sorted(cause)) or "none seen"
    if first is None:
        return None
    lost = (not g["won"]) and s["win_condition"] == "core_destroyed"
    mx = max((per_round[r] + per_round.get(r + 1, 0)) for r in per_round)
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "lost_core": lost, "first": first,
            "end": N - 1, "span": N - 1 - first, "fast": lost and N - 1 - first <= 20, "sh": list(sh.values()), "our": our,
            "ti": R[first]["us"]["ti"], "ammo": R[first]["us"]["ammo"], "builders": R[first]["us"]["builders"],
            "phase": R[first]["phase"], "stock": R[first]["stock"], "mx": mx, "need": math.ceil(9 * mx / 4)}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        O = [o for o in p.map(one, G) if o]
    print("combat games %d, core siege games (an enemy sentinel shot our core) %d %s" % (
        len(G), len(O), dict(collections.Counter(o["tag"] for o in O))))
    tags = ("v11", "v11d", "v10", "v4d")
    for t in tags:
        S = [o for o in O if o["tag"] == t]
        if not S:
            continue
        L = [o for o in S if o["lost_core"]]
        fast = [o for o in L if o["fast"]]
        slow = [o for o in L if not o["fast"]]
        surv = [o for o in S if not o["lost_core"]]
        print("\n== %s: core siege games %d (W %d) | core lost %d: fast (<= 20 rounds) %d, slow %d | core kept %d (W %d)" % (
            t, len(S), sum(o["won"] for o in S), len(L), len(fast), len(slow), len(surv), sum(o["won"] for o in surv)))
        for name, X in (("fast", fast), ("slow", slow), ("kept", surv)):
            if not X:
                continue
            SH = [v for o in X for v in o["sh"]]
            cz = collections.Counter(v["cause"] for v in SH if v["gone"] is not None)
            print("  %-4s games %2d by opponent %s" % (name, len(X), sorted(collections.Counter(o["opp"][:9] for o in X).items())))
            print("       first core shot r median %s, rounds to the end median %s | shooters/game median %s, firing together at most median %s -> healers to offset median %s | shooter distance median %s, heals received total %d (shooters ever healed %d of %d)" % (
                med([o["first"] for o in X]), med([o["span"] for o in X]), med([len(o["sh"]) for o in X]), med([o["mx"] for o in X]),
                med([o["need"] for o in X]), med([v["d"] for v in SH]), sum(v["heals"] for v in SH), sum(1 for v in SH if v["heals"]), len(SH)))
            print("       shooters removed %d of %d by %s | our answer after the first core shot: gunner shots on shooters %d, spikes beside a shooter %d, gunners placed at home %d, heals on our core %d (median %s a game)" % (
                sum(1 for v in SH if v["gone"] is not None), len(SH), dict(cz), sum(o["our"]["gshots"] for o in X),
                sum(o["our"]["spk"] for o in X), sum(o["our"]["gun"] for o in X), sum(o["our"]["coreheal"] for o in X),
                med([o["our"]["coreheal"] for o in X])))
            print("       at the first core shot: our Ti median %s, ammo median %s, builders median %s, phase %s" % (
                med([o["ti"] for o in X]), med([o["ammo"] for o in X]), med([o["builders"] for o in X]),
                dict(collections.Counter(o["phase"] for o in X))))
        if t in ("v11", "v11d"):
            for o in S:
                print("   %-9s %-8s %s core_lost %s first r%-4d span %-4d shooters %2d together %d need %d | removed %s | our gshots %3d spikes %d gunners %d coreheals %4d | Ti %4d ammo %3d builders %d phase %s | shooter d %s heals %s" % (
                    o["opp"][:9], o["map"], "W" if o["won"] else "L", o["lost_core"], o["first"], o["span"], len(o["sh"]), o["mx"], o["need"],
                    dict(collections.Counter(v["cause"] for v in o["sh"] if v["gone"] is not None)), o["our"]["gshots"], o["our"]["spk"],
                    o["our"]["gun"], o["our"]["coreheal"], o["ti"], o["ammo"], o["builders"], o["phase"],
                    sorted(v["d"] for v in o["sh"]), sorted(v["heals"] for v in o["sh"])))


if __name__ == "__main__":
    main()
