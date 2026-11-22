#!/usr/bin/env python3
"""Review of docs/selection-argument-6.md: the trigger D12PRE read the way the bot would read it, on the band games.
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
  python3 -I experiments/2026-11-22-selection-6/review/botlike.py > experiments/2026-11-22-selection-6/review/botlike.txt"""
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
    print("$ python3 -I experiments/2026-11-22-selection-6/review/botlike.py")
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

        def run12(flag, r):
            return r >= 11 and all(flag[q] for q in range(r - 11, r + 1))

        t0 = row["t0"]
        zero = [c == 0 for c in conn]
        v = {"A": row["d12"] if tables6.trig(row, "D12PRE") else None}
        v["B"] = None if t0 is None else first(rows, t0 + 11, lambda r: run12(zero, r) and ph[r] == 0 and not hit[r])
        v["C"] = None if t0 is None else first(rows, t0 + 11, lambda r: run12(bdry, r) and ph[r] == 0 and not hit[r])
        v["D"] = None if fd is None else first(rows, fd + 12, lambda r: run12(bdry, r) and ph[r] == 0 and not hit[r])
        info = {}
        for k, t in v.items():
            if t is None:
                continue
            nxt = next((q for q in range(t, N) if deliv[q]), None)
            info[k] = {"r": t, "builders": rows[t]["us"]["builders"], "ti": rows[t]["us"]["ti"], "phase_ever_left": any((x or 0) >= 1 for x in ph[:t]),
                       "next_delivery": nxt, "end": N, "core": core[t],
                       "core_full_after": sum(1 for q in range(t, N) if core[q] >= core[0])}
        out.append({"gid": row["gid"], "pop": row["pop"], "tag": row["tag"], "opp": row["opp"], "map": row["map"], "won": row["won"],
                    "wc": row["wc"], "t0": t0, "fd": fd, "layout": d["layout"], "v": v, "info": info})
    print("rows %d, read %d, skipped %s" % (len(R), len(out), json.dumps(skipped, sort_keys=True)))
    print("maps read: %s" % json.dumps(sorted(set(o["map"] for o in out))))
    for pop in ("band", "top8"):
        for sel in ("all", "now"):
            rs = [o for o in out if o["pop"] == pop and (sel == "all" or o["tag"] in ("v11", "v4d"))]
            if not rs:
                continue
            print("\n== %s/%s: %d games (W %d), layout v3 %d" % (pop, sel, len(rs), sum(o["won"] for o in rs), sum(1 for o in rs if o["layout"] == "v3")))
            for k in "ABCD":
                tr = [o for o in rs if o["v"][k] is not None]
                w = [o for o in tr if o["won"]]
                byopp = {}
                for o in tr:
                    byopp[o["opp"][:10]] = byopp.get(o["opp"][:10], 0) + 1
                print("  %s: %3d games (W %d L %d) | by opp %s" % (k, len(tr), len(w), len(tr) - len(w), json.dumps(byopp, sort_keys=True)))
                if k in "CD" and tr:
                    b = sorted(o["info"][k]["builders"] for o in tr)
                    left = sum(1 for o in tr if o["info"][k]["phase_ever_left"])
                    back = [o["info"][k]["next_delivery"] - o["info"][k]["r"] for o in tr if o["info"][k]["next_delivery"] is not None]
                    print("     core HP below its start value at the trigger round (the head word's hurt bit, the argument's fallback for condition 4 without gate.clock): %d of %d" % (
                        sum(1 for o in tr if o["info"][k]["core"] < 500), len(tr)))
                    print("     builders at the trigger round: %s (> 4: %d of %d) | a squad had left before (phase >= 1 earlier): %d | a delivery comes back later in %d (rounds after: %s)" % (
                        json.dumps({x: b.count(x) for x in sorted(set(b))}), sum(1 for x in b if x > 4), len(b), left, len(back), tables6.q3(back)))
                for o in w:
                    i = o["info"][k]
                    print("     WON %-10s %-8s %-4s t0 %-4s r %-4s builders %s Ti %-5s squad left before %s next delivery %s end %s %s" % (
                        o["opp"][:10], o["map"], o["tag"], o["t0"], i["r"], i["builders"], i["ti"], i["phase_ever_left"], i["next_delivery"], i["end"], o["wc"]))
            # where A and C disagree
            onlyC = [o for o in rs if o["v"]["C"] is not None and o["v"]["A"] is None]
            onlyA = [o for o in rs if o["v"]["A"] is not None and o["v"]["C"] is None]
            print("  C but not A: %d (W %d); A but not C: %d (W %d)" % (len(onlyC), sum(o["won"] for o in onlyC), len(onlyA), sum(o["won"] for o in onlyA)))
            lag = [o["v"]["C"] - o["v"]["A"] for o in rs if o["v"]["A"] is not None and o["v"]["C"] is not None]
            print("  C round - A round where both: %s (n %d)" % (tables6.q3(lag), len(lag)))
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
