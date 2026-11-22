#!/usr/bin/env python3
"""O1 count of docs/selection-argument-5.md 13.2 (before line.duel3 is built): on the layer-3 REACH list
(experiments/2026-11-22-selection-5/layer3_lists.json), how often one of our builders saw the out-of-core-vision enemy
spike within the window before the line building it touched died.

Read-only. Games are taken from the selection-5 game list (scan5.game_list) and opened only after every filter:
  - sealed maps by name (sognefjord, aland, andoya, gotland, varanger),
  - the verdict maps by name (lofoten, samso, inari: docs/selection-argument-5.md 8 item 3),
  - held-out games: scan5.refuse (tools/replay/holdout.py Holdout.why and graphfeat.refuse_holdout for both team ids).
ops/cache/match_info is not read. One process.

Definitions (us = our side; line = our conveyor, harvester, splitter; rules: spike reach = the 8 neighbours, R-SPK-01;
builder vision r2 20, doc:958 / doc:1700; core vision r2 36 from the 2x2 footprint, R-CORE-12):
  out spike    an enemy spike outside our core's vision (scan5.in_vis False)
  touch pair   (out spike s, our line building o) with o on the 8 neighbours of s and both alive at some round
  window       from max(s.born, o.born) to the first of o.died, s.died, game end (exclusive)
  saw          some builder of ours alive in that round stands within d2 <= 20 of s (positions: the builder's birth tile
               and its move path from the replay, tools/replay/decode.py lifetimes "path")
  opportunity  a touch pair with at least one round where a builder saw s. "from until" = only spikes born at or after
               the list's branch round (until), the part a layer-3 branch would play
The rule (13.2 O1): if games with an opportunity are fewer than half of the list's games, line.duel3 is not built.
  python3 -I experiments/2026-11-22-v13-local/o1_count.py > experiments/2026-11-22-v13-local/o1_count.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
S5 = os.path.join(ROOT, "experiments", "2026-11-22-selection-5")
sys.path.insert(0, S5)
import scan5  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT = {"lofoten", "samso", "inari"}
LINE = ("conveyor", "harvester", "splitter")
BUILDER_VIS_R2 = 20


def builder_pos(lf, r):
    """Tile of builder lf at the end of round r (its birth tile, then the last move at or before r)."""
    x, y = lf["x"], lf["y"]
    for pr, px, py in lf.get("path", []):
        if pr > r:
            break
        x, y = px, py
    return x, y


def one(g, until):
    path = scan5.rr.replay_path(g)
    D = scan5.rr.decode.decode(path, with_entities=True)
    us = g["us"]
    them = "B" if us == "A" else "A"
    N = len(D["rounds"])
    core = next(tuple(c["pos"]) for c in D["header"]["cores"] if c["team"] == us)
    life = D["lifetimes"]
    ours = [lf for lf in life if lf["team"] == us and lf["kind"] in LINE]
    builders = [lf for lf in life if lf["team"] == us and lf["kind"] == "builder_bot"]
    spikes = [lf for lf in life if lf["team"] == them and lf["kind"] == "spike" and not scan5.in_vis(lf["x"], lf["y"], core)]
    pairs = []
    for s in spikes:
        s_end = s["died"] if s["died"] is not None else N
        for o in ours:
            if max(abs(o["x"] - s["x"]), abs(o["y"] - s["y"])) > 1:
                continue
            lo = max(s["born"], o["born"])
            hi = min(s_end, o["died"] if o["died"] is not None else N)
            if lo >= hi:
                continue
            seen = None
            for r in range(lo, hi):
                for b in builders:
                    if b["born"] <= r and (b["died"] is None or b["died"] > r):
                        bx, by = builder_pos(b, r)
                        if (bx - s["x"]) ** 2 + (by - s["y"]) ** 2 <= BUILDER_VIS_R2:
                            seen = r
                            break
                if seen is not None:
                    break
            pairs.append({"s": [s["x"], s["y"], s["born"]], "o": [o["kind"], o["x"], o["y"]], "win": [lo, hi],
                          "o_died_under": o["died"] is not None and o["died"] <= s_end, "seen": seen,
                          "from_until": s["born"] >= until})
    return {"spikes_out": len(spikes), "pairs": pairs}


def main():
    lst = json.load(open(os.path.join(S5, "layer3_lists.json")))["REACH"]
    H, games = scan5.game_list()
    by = {g["gid"]: g for g in games}
    print("$ python3 -I experiments/2026-11-22-v13-local/o1_count.py")
    print("REACH list: %d games (experiments/2026-11-22-selection-5/layer3_lists.json)" % len(lst))
    rows = []
    refused = {}
    for e in lst:
        g = by.get(e["gid"])
        if g is None:
            refused["not in the selection-5 game list"] = refused.get("not in the selection-5 game list", 0) + 1
            continue
        if g["map"] in SEALED or e["map"] in SEALED:
            refused["sealed map"] = refused.get("sealed map", 0) + 1
            continue
        if g["map"] in VERDICT or e["map"] in VERDICT:
            refused["verdict map"] = refused.get("verdict map", 0) + 1
            continue
        why = scan5.refuse(H, g)
        if why:
            refused[why[:40]] = refused.get(why[:40], 0) + 1
            continue
        o = one(g, e["until"])
        o.update({"gid": e["gid"], "map": e["map"], "opp": e["opp"], "until": e["until"]})
        rows.append(o)
    print("decoded %d, not decoded %d %s" % (len(rows), sum(refused.values()), json.dumps(refused, sort_keys=True)))
    print()
    print("%-42s %-9s %-24s %5s %6s %6s %8s %8s %9s" % ("game", "map", "opp", "until", "out_s", "pairs", "seen", "seen_u",
                                                      "first_seen"))
    g_any = g_u = 0
    P = S = PU = SU = 0
    died = seen_before_death = 0
    for o in rows:
        ps = o["pairs"]
        sn = [p for p in ps if p["seen"] is not None]
        pu = [p for p in ps if p["from_until"]]
        su = [p for p in pu if p["seen"] is not None]
        P += len(ps)
        S += len(sn)
        PU += len(pu)
        SU += len(su)
        for p in ps:
            if p["o_died_under"]:
                died += 1
                if p["seen"] is not None:
                    seen_before_death += 1
        g_any += 1 if sn else 0
        g_u += 1 if su else 0
        print("%-42s %-9s %-24s %5d %6d %6d %8d %8d %9s" % (o["gid"], o["map"], o["opp"][:24], o["until"], o["spikes_out"],
                                                          len(ps), len(sn), len(su),
                                                          min([p["seen"] for p in sn], default="-")))
    n = len(rows)
    print()
    print("touch pairs (out spike x our line building): %d, with a builder seeing the spike in the window %d" % (P, S))
    print("  of them the building died under the spike: %d, seen before it died %d" % (died, seen_before_death))
    print("  spikes born at or after the branch round: pairs %d, seen %d" % (PU, SU))
    print("games with an opportunity (whole game): %d / %d" % (g_any, n))
    print("games with an opportunity (spikes from the branch round): %d / %d" % (g_u, n))
    half = n / 2.0
    build = g_u >= half
    print("rule 13.2 O1: build line.duel3 iff games with an opportunity >= half of the list's games (%.1f): %s"
          % (half, "BUILD" if build else "DO NOT BUILD"))
    with open(os.path.join(HERE, "o1_count.json"), "w") as fh:
        json.dump({"rows": rows, "games": n, "games_opp_whole": g_any, "games_opp_from_until": g_u, "build": build,
                   "refused": refused}, fh, sort_keys=True)
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
