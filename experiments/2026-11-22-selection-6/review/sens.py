#!/usr/bin/env python3
"""Sensitivity of botlike.py variants C and D to the dry window (k rounds instead of 12). Same filters and data as botlike.py
(its docstring follows).
Review of docs/selection-argument-6.md: the trigger D12PRE read the way the bot would read it, on the band games.
Read-only, counts only. No replay is decoded here: the per-round series cached by experiments/2026-11-20-replay-reading/rr.py
(cached_series, compute=False) are read, and only for rows of experiments/2026-11-22-selection-6/scan6_games.jsonl that pass,
in this order, BEFORE the cache file is opened: (1) sealed map by name, (2) verdict-only map by name (lofoten, samso, inari),
(3) scan5.refuse (tools/replay/holdout.py Holdout.why and graphfeat.refuse_holdout for both team ids). ops/cache/match_info
is not read. One process.

What the bot measures (bots/v12/homestate.py:286-292): rate_now / volt_now = stacks on the core's entrance conveyors (and
harvesters on entrance tiles) averaged over FLOW_WINDOW = 4 rounds. The replay proxy used here: our resources_collected
(titanium + voltium delivered by harvesters; passive income is not in it: rounds 4, 8, 12 of every series add 0) rises in
round r = a delivery in r. "bot dry" in round r = no delivery in rounds r-3..r (the 4-round window is empty).
Phase (current, per round) = our store's phase field (rr.phases, layout v3; 0 = PREP). The tables of the argument use
"go is None or d12 < go" (first departure only, tables6.py:52); the bot reads the phase now (bots/v12/strike.py:113, :241:
a lost squad or a recall resets the phase to PREP).
Core hit (condition 4) = our core HP at r below its HP at r-20 (net decrease over alarm_hold = 20, bots/v12/config.py:36).

Variants (first round at which each holds; a game counts once):
  A    the argument's D12PRE (tables6.trig)
  B    TOUCH (replay truth t0) + replay conn 0 for 12 rounds + phase now PREP + core not hit (any round, not only the first d12)
  C    TOUCH + bot dry for 12 rounds + phase now PREP + core not hit
  D    no TOUCH needed (what a chain.avoid closure could stand for: an upper bound), after our first delivery + bot dry 12 +
       phase now PREP + core not hit
  python3 -I experiments/2026-11-22-selection-6/review/sens.py > experiments/2026-11-22-selection-6/review/sens.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S6 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(S6, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-22-selection-5"))
import scan5  # noqa: E402
sys.path.insert(0, S6)
import tables6  # noqa: E402  (reads scan6_games.jsonl only)

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT = {"lofoten", "samso", "inari"}
CACHE = scan5.rr.CACHE


def first(rows, t_from, ok):
    """first round r >= t_from + 11 with ok(r) and the 12-round condition handled by the caller."""
    for r in range(t_from, len(rows)):
        if ok(r):
            return r
    return None


def main():
    print("$ python3 -I experiments/2026-11-22-selection-6/review/sens.py")
    H, games = scan5.game_list()
    byg = {g["gid"]: g for g in games}
    R = [json.loads(l) for l in open(os.path.join(S6, "scan6_games.jsonl"))]
    out = []
    skipped = {}
    for row in R:
        g = byg.get(row["gid"])
        if g is None or g["pop"] != row["pop"]:
            g = next((x for x in games if x["gid"] == row["gid"] and x["pop"] == row["pop"]), None)
        if row["map"] in SEALED or row["map"] in VERDICT:
            skipped["map"] = skipped.get("map", 0) + 1
            continue
        why = scan5.refuse(H, g)
        if why:
            skipped[why[:30]] = skipped.get(why[:30], 0) + 1
            continue
        p = os.path.join(CACHE, row["gid"] + ".json")
        if not os.path.isfile(p):
            skipped["no cached series"] = skipped.get("no cached series", 0) + 1
            continue
        d = json.load(open(p))
        rows = d["rows"]
        N = len(rows)
        res = [o["us"]["res"] for o in rows]
        deliv = [0] + [1 if res[r] > res[r - 1] else 0 for r in range(1, N)]
        bdry = [all(deliv[q] == 0 for q in range(max(0, r - 3), r + 1)) for r in range(N)]
        conn = [o["us"]["conn"] for o in rows]
        ph = [o["phase"] for o in rows]
        core = [o["us"]["core"] for o in rows]
        hit = [r >= 20 and core[r] < core[r - 20] for r in range(N)]
        fd = next((r for r in range(N) if deliv[r]), None)

        def runk(flag, r, k):
            return r >= k - 1 and all(flag[q] for q in range(r - k + 1, r + 1))

        t0 = row["t0"]
        v = {}
        for k in (1, 4, 8, 12, 16, 24):
            v["C%d" % k] = None if t0 is None else first(rows, t0 + k - 1, lambda r: runk(bdry, r, k) and ph[r] == 0 and not hit[r])
            v["D%d" % k] = None if fd is None else first(rows, fd + k, lambda r: runk(bdry, r, k) and ph[r] == 0 and not hit[r])
            v["P%d" % k] = None if t0 is None else first(rows, t0 + k - 1, lambda r: runk(bdry, r, k) and not hit[r])
        info = {}
        for k, t in ():
            if t is None:
                continue
            nxt = next((q for q in range(t, N) if deliv[q]), None)
            info[k] = {"r": t, "builders": rows[t]["us"]["builders"], "ti": rows[t]["us"]["ti"], "phase_ever_left": any((x or 0) >= 1 for x in ph[:t]),
                       "next_delivery": nxt, "end": N}
        out.append({"gid": row["gid"], "pop": row["pop"], "tag": row["tag"], "opp": row["opp"], "map": row["map"], "won": row["won"],
                    "wc": row["wc"], "t0": t0, "fd": fd, "layout": d["layout"], "v": v, "info": info})
    print("rows %d, read %d, skipped %s" % (len(R), len(out), json.dumps(skipped, sort_keys=True)))
    print("maps read: %s" % json.dumps(sorted(set(o["map"] for o in out))))
    print("C = TOUCH + bot dry k rounds + phase now PREP + core not hit; D = the same without TOUCH (after our first delivery);")
    print("P = TOUCH + bot dry k rounds + core not hit, phase NOT required (what PREP protects)")
    for pop, sel in (("band", "all"), ("band", "now")):
        rs = [o for o in out if o["pop"] == pop and (sel == "all" or o["tag"] in ("v11", "v4d"))]
        print("\n== %s/%s: %d games (W %d)" % (pop, sel, len(rs), sum(o["won"] for o in rs)))
        for k in (1, 4, 8, 12, 16, 24):
            cells = []
            for X in "CDP":
                tr = [o for o in rs if o["v"]["%s%d" % (X, k)] is not None]
                cells.append("%s: %3d (W %d)" % (X, len(tr), sum(o["won"] for o in tr)))
            print("  k %2d | %s" % (k, " | ".join(cells)))
            if sel == "all" and k in (8, 12):
                for o in rs:
                    if o["won"] and o["v"]["D%d" % k] is not None:
                        print("       D%d WON %-10s %-8s %-4s t0 %-4s first delivery %-4s trigger r %s rounds %s %s" % (
                            k, o["opp"][:10], o["map"], o["tag"], o["t0"], o["fd"], o["v"]["D%d" % k], o["wc"], o["gid"][:8]))
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
