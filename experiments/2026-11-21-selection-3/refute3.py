#!/usr/bin/env python3
"""Refutation check R2 of docs/selection-argument-3.md section H (round 1): would turret.verify apply to the shooters that
were left standing? Same games and rules as calc3.py; written before any v12 code or game.

  python3 -I experiments/2026-11-21-selection-3/refute3.py > experiments/2026-11-21-selection-3/refute3.txt

For every eligible shooter (an enemy sentinel with a shot on our core that stood >= 20 rounds after its first core shot,
thresholds3.py B1), over the rounds from its first core shot f0 to its removal or the end, while no spike of ours stood on
its 8 neighbours ("open rounds"):
  gun_rounds     open rounds with a gunner of ours in line geometry with it (bots/v11/defend.py:38-52 'covered': the
                 threat is off the list in those rounds);
  phantom        of them, rounds with our ammo < 4; idle = with ammo >= 4 and no shot of ours on it that round;
  bare_rounds    open rounds with no gunner of ours in line geometry (the threat is on defend's list and nobody answered:
                 turret.verify changes nothing there);
  ti_ok          bare rounds with our titanium >= 20 x scale + 20 where scale is the series model's
                 (rr BASE_COST value is not the bot's scale: we use titanium >= 60 as a floor that covers a spike at
                 scale 2.0, a marked approximation);
  first answer   rounds from f0 to the first spike of ours beside it (None = never).
Classes: A = left standing mostly behind a gunner cover (gun_rounds > bare_rounds), B = mostly bare."""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
from calc3 import med, rr, games_v11, dissect_games  # noqa: E402
from calc3e import lined  # noqa: E402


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
    myspk = {}
    mygun = {}
    sh = {}
    for r in range(N):
        shot_at = set()
        for e in ev_by.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind in ("builder_bot", "core"):
                    continue
                tile[(x, y)] = (bid, kind, t)
                if t == us and kind == "spike":
                    myspk[bid] = (x, y)
                if t == us and kind == "gunner":
                    mygun[bid] = (x, y)
            elif k == "fire":
                if e[2] == them and e[3] == "sentinel" and (e[6], e[7]) in ctiles:
                    b = tile.get((e[4], e[5]))
                    if b is not None and b[0] not in sh:
                        sh[b[0]] = {"x": e[4], "y": e[5], "f0": r, "gone": None, "gun": 0, "phantom": 0, "idle": 0, "bare": 0,
                                    "ti_ok": 0, "first": None, "spk_rounds": 0}
                if e[2] == us and e[3] == "gunner":
                    b = tile.get((e[6], e[7]))
                    if b:
                        shot_at.add(b[0])
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                myspk.pop(bid, None)
                mygun.pop(bid, None)
                if bid in sh:
                    sh[bid]["gone"] = r
        for bid, v in sh.items():
            if v["gone"] is not None:
                continue
            p = (v["x"], v["y"])
            if any(max(abs(q[0] - p[0]), abs(q[1] - p[1])) <= 1 for q in myspk.values()):
                v["spk_rounds"] += 1
                if v["first"] is None:
                    v["first"] = r - v["f0"]
                continue
            if any(lined(q, p) for q in mygun.values()):
                v["gun"] += 1
                if R[r]["us"]["ammo"] < 4:
                    v["phantom"] += 1
                elif bid not in shot_at:
                    v["idle"] += 1
            else:
                v["bare"] += 1
                if R[r]["us"]["ti"] >= 60:
                    v["ti_ok"] += 1
    out = []
    for v in sh.values():
        life = (v["gone"] if v["gone"] is not None else N - 1) - v["f0"]
        if life >= 20:
            v["life"] = life
            out.append(v)
    lost = (not g["won"]) and s["win_condition"] == "core_destroyed"
    return {"tag": g["tag"], "opp": g["opponent"], "map": g["map"], "lost_core": lost, "sh": out}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        O = p.map(one, G)
    for t in ("v11", "v10", "v4d"):
        S = [(o, v) for o in O if o["tag"] == t for v in o["sh"]]
        if not S:
            continue
        un = [(o, v) for o, v in S if v["gone"] is None and v["first"] is None]
        late = [(o, v) for o, v in S if v["first"] is not None and v["first"] > 20]
        print("%-4s eligible shooters %3d | never removed and never spike-covered %3d | spike-covered only after more than 20 rounds %3d" % (t, len(S), len(un), len(late)))
        for name, X in (("never answered", un), ("answered late", late)):
            if not X:
                continue
            A = [(o, v) for o, v in X if v["gun"] > v["bare"]]
            B = [(o, v) for o, v in X if v["gun"] <= v["bare"]]
            print("     %-14s %3d: class A (mostly behind a gunner cover) %3d [gun rounds %d: phantom %d, idle %d] | class B (mostly bare) %3d [bare rounds %d, of them titanium >= 60: %d]" % (
                name, len(X), len(A), sum(v["gun"] for o, v in X), sum(v["phantom"] for o, v in X), sum(v["idle"] for o, v in X),
                len(B), sum(v["bare"] for o, v in X), sum(v["ti_ok"] for o, v in X)))
        if t == "v11":
            for o, v in un + late:
                print("       %-9s %-8s core_lost %s f0 r%d life %d gone %s | open: gun %d (phantom %d idle %d) bare %d (ti>=60 %d) | first spike +%s spike rounds %d" % (
                    o["opp"][:9], o["map"], o["lost_core"], v["f0"], v["life"], v["gone"], v["gun"], v["phantom"], v["idle"], v["bare"], v["ti_ok"], v["first"], v["spk_rounds"]))
        allsh = [v for o, v in S]
        print("     all eligible: open rounds behind a gunner cover %d (phantom %d, idle %d), bare %d (titanium >= 60: %d), spike-covered rounds %d" % (
            sum(v["gun"] for v in allsh), sum(v["phantom"] for v in allsh), sum(v["idle"] for v in allsh), sum(v["bare"] for v in allsh),
            sum(v["ti_ok"] for v in allsh), sum(v["spk_rounds"] for v in allsh)))


if __name__ == "__main__":
    main()
