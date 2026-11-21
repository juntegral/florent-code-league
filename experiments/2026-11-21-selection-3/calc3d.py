#!/usr/bin/env python3
"""Fourth count for docs/selection-argument-3.md: why the enemy sentinels that shot our core were not removed. Same games
and rules as calc3c.py; written before any v12 code or game.

  python3 -I experiments/2026-11-21-selection-3/calc3d.py > experiments/2026-11-21-selection-3/calc3d.txt

Per shooter (an enemy sentinel with a shot on a core tile of ours), from its first core shot f0 to its removal or the end:
  spike_rounds   rounds in which a spike of ours stood on one of its 8 neighbours ("covered" in bots/v11/defend.py:38-52:
                 such a threat is taken off the list, so no second answer is sent);
  first_cover    rounds from f0 to the first such round (None = never covered);
  heals          enemy heals on it; healers_in_reach = of those heals, the ones whose healer stood within Chebyshev 1 of a
                 live spike of ours (the spike strikes the healer, R-SPK-03);
  our_spike_lost our spikes beside it that were removed while it stood.
Classes of a shooter that was never removed: "never covered", "covered, healed" (heals >= 1 while covered), "covered, not
healed" (strikes seen but it outlived them: covered for fewer than 13 rounds = 4 strikes at a 4-round reload, doc:1119,
or the game ended), each with the count whose cover lasted 13 rounds or more.
Removed shooters: rounds from the first cover to the removal (spike kills), and the same split healed / not healed."""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc3  # noqa: E402
from calc3 import med, rr, games_v11, dissect_games  # noqa: E402


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    N = len(s["rows"])
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ctiles = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    ev_by = collections.defaultdict(list)
    for e in D["events"]:
        ev_by[e[0]].append(e)
    tile = {}
    myspk = {}       # id -> (x, y)
    sh = {}
    for r in range(N):
        for e in ev_by.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind in ("builder_bot", "core"):
                    continue
                tile[(x, y)] = (bid, kind, t)
                if t == us and kind == "spike":
                    myspk[bid] = (x, y)
            elif k == "fire" and e[2] == them and e[3] == "sentinel" and (e[6], e[7]) in ctiles:
                b = tile.get((e[4], e[5]))
                if b is not None and b[0] not in sh:
                    sh[b[0]] = {"x": e[4], "y": e[5], "f0": r, "gone": None, "cover": 0, "first_cover": None, "heals": 0,
                                "heals_cov": 0, "heal_reach": 0, "lost_spk": 0}
            elif k == "heal" and e[3] == them:
                b = tile.get((e[6], e[7]))
                if b and b[0] in sh and sh[b[0]]["gone"] is None:
                    v = sh[b[0]]
                    v["heals"] += 1
                    cov = any(max(abs(p[0] - v["x"]), abs(p[1] - v["y"])) <= 1 for p in myspk.values())
                    if cov:
                        v["heals_cov"] += 1
                    if any(max(abs(p[0] - e[4]), abs(p[1] - e[5])) <= 1 for p in myspk.values()):
                        v["heal_reach"] += 1
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if bid in myspk:
                    p = myspk.pop(bid)
                    for v in sh.values():
                        if v["gone"] is None and max(abs(p[0] - v["x"]), abs(p[1] - v["y"])) <= 1:
                            v["lost_spk"] += 1
                if bid in sh:
                    sh[bid]["gone"] = r
        for v in sh.values():
            if v["gone"] is None and any(max(abs(p[0] - v["x"]), abs(p[1] - v["y"])) <= 1 for p in myspk.values()):
                v["cover"] += 1
                if v["first_cover"] is None:
                    v["first_cover"] = r
    if not sh:
        return None
    lost = (not g["won"]) and s["win_condition"] == "core_destroyed"
    return {"tag": g["tag"], "opp": g["opponent"], "lost_core": lost, "end": N - 1, "sh": list(sh.values())}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(4) as p:
        O = [o for o in p.map(one, G) if o]
    for t in ("v11", "v11d", "v10", "v4d"):
        for lost in (True, False):
            S = [o for o in O if o["tag"] == t and o["lost_core"] == lost]
            if not S:
                continue
            SH = [(o, v) for o in S for v in o["sh"]]
            kept = [(o, v) for o, v in SH if v["gone"] is None]
            rem = [(o, v) for o, v in SH if v["gone"] is not None]
            nc = [v for o, v in kept if v["first_cover"] is None]
            ch = [v for o, v in kept if v["first_cover"] is not None and v["heals_cov"] >= 1]
            cn = [v for o, v in kept if v["first_cover"] is not None and v["heals_cov"] == 0]
            print("%-4s core %s: games %2d, shooters %3d | removed %3d (covered first %3d: cover->removal median %s rounds; healed while covered %d) | not removed %3d: never covered %3d (alive median %s rounds after its first core shot), covered+healed %3d (cover >= 13 rounds: %d), covered+not healed %3d (cover >= 13 rounds: %d) | our spikes lost beside a standing shooter %d | enemy heals on shooters %d, with the healer in reach of a spike of ours %d" % (
                t, "lost" if lost else "kept", len(S), len(SH), len(rem), sum(1 for o, v in rem if v["first_cover"] is not None),
                med([v["gone"] - v["first_cover"] for o, v in rem if v["first_cover"] is not None]),
                sum(1 for o, v in rem if v["heals_cov"] >= 1), len(kept), len(nc),
                med([o["end"] - v["f0"] for o, v in kept if v["first_cover"] is None]), len(ch),
                sum(1 for v in ch if v["cover"] >= 13), len(cn), sum(1 for v in cn if v["cover"] >= 13),
                sum(v["lost_spk"] for o, v in SH), sum(v["heals"] for o, v in SH), sum(v["heal_reach"] for o, v in SH)))
            if t == "v11":
                for o in S:
                    print("     %-9s end r%-4d %s" % (o["opp"][:9], o["end"], [(v["f0"], "gone r%s" % v["gone"] if v["gone"] is not None else "stays",
                                                                              "cover %d from +%s" % (v["cover"], None if v["first_cover"] is None else v["first_cover"] - v["f0"]),
                                                                              "heals %d/%d" % (v["heals_cov"], v["heals"]), "lost_spk %d" % v["lost_spk"]) for v in o["sh"]]))


if __name__ == "__main__":
    main()
