#!/usr/bin/env python3
"""Opponents of the selection-8 server pairs, chosen by a rule fixed here before the per-team counts were printed
(docs/selection-argument-8.md 4.2). Standard library only. Nothing is decoded; ops/cache/match_info is not read.

Population: our server version 12 games completed from 2026-11-23, after the filters of
experiments/2026-11-25-hypotheses/common.py (sealed scoring maps, verdict maps, held-out games asked with both team ids).
That is the window of docs/hypotheses-2026-11-25.md (230 feature games).

Scene proxy (the scene of all three switches is an enemy spike near our early economy):
  spike_early(g) = the opponent's first turret is a spike built by round 60 (the split of hypotheses a:15; r61+ spike
  openings win like non-spike games, e:21-23, so the scene that loses is <= r60).

Rule, per opponent submission (team id, version seen in the feature file):
  1. g = games of that submission in the window, s = spike_early games among them.
  2. eligible when g >= 3 (a fraction from one or two games says nothing about the other maps) and 2*s >= g (spike-early
     is that submission's usual opening, so most of the 7 maps of a ticket should show the scene).
  3. the team must have at least one allowed map that is not a held-out (team, map) pair (tools/replay/holdout.py);
     a team of band_b has none and is dropped.
  4. per team keep its eligible submission with the most s (ties: more g, then the later game).
  5. rank by s, then g, then the later game; the pin is the match id of the latest game of that submission.
  6. slots: the #1 team EMPEROR Tung pinned to dissect match 9b439a18 (the submission whose harvester-side spikes were
     counted, hypotheses b:5-8) takes slot 1, whatever the ladder counts say; slots 2..5 are the top four of step 5
     (EMPEROR excluded there). Five because one rate window is five challenges (ops/challenge.py WINDOW_N).
Prints the full table (every team with s >= 1) and the chosen five with their allowed maps.
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-25-hypotheses"))
import common  # noqa: E402

ALLOWED = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
EMPEROR_PIN = "9b439a18-02e8-438c-9299-839da5ee45cb"
SLOTS = 5


def spike_early(g):
    return g["them"].get("first_turret_kind") == "spike" and (g["them"].get("first_turret_round") or 999) <= 60


def main():
    games, drop = common.our_games()
    import json
    print("games", len(games), "dropped", dict(drop))
    # version of the opponent per game: read again from the feature file (common.our_games keeps the team id only)
    by = collections.defaultdict(list)
    for g in games:
        mid, gi = g["key"].rsplit("_", 1)
        d = json.load(open(os.path.join(ROOT, "ops", "features", g["key"] + ".json")))
        t = d["teams"]
        o = [s for s in t if t[s]["team_id"] != common.US][0]
        v = t[o].get("version")
        by[(g["opp"], v)].append((d.get("completed_at"), mid, g["map"], spike_early(g), g["won"], g["opp_name"],
                                  g["them"].get("first_turret_round")))
    rows = []
    for (team, v), gs in by.items():
        gs.sort()
        s = sum(1 for x in gs if x[3])
        if s == 0:
            continue
        maps_ok = [m for m in ALLOWED if not common.HO.why(None, m, team)]
        rows.append({"team": gs[-1][5], "team_id": team, "version": v, "g": len(gs), "s": s,
                     "our_wins": sum(1 for x in gs if x[4]), "last": gs[-1][0], "pin": gs[-1][1],
                     "maps_ok": maps_ok, "eligible": len(gs) >= 3 and 2 * s >= len(gs) and bool(maps_ok),
                     "spike_rounds": sorted(x[6] for x in gs if x[3])})
    rows.sort(key=lambda r: (-r["s"], -r["g"], r["last"]), reverse=False)
    print("\n== every opponent submission with >= 1 spike-early game (team | version | s/g | our wins | eligible | maps ok)")
    for r in rows:
        print("%-32s v%-4s s %d/%d  ours %d  eligible %-5s maps %d  spike rounds %s  last %s pin %s" % (
            r["team"][:32], r["version"], r["s"], r["g"], r["our_wins"], r["eligible"], len(r["maps_ok"]),
            r["spike_rounds"], r["last"][:16], r["pin"][:8]))
    best = {}
    for r in rows:
        if not r["eligible"] or r["team_id"] == common.EMPEROR:
            continue
        k = r["team_id"]
        if k not in best or (r["s"], r["g"], r["last"]) > (best[k]["s"], best[k]["g"], best[k]["last"]):
            best[k] = r
    ranked = sorted(best.values(), key=lambda r: (-r["s"], -r["g"], tuple(-ord(c) for c in r["last"])))
    emp = [r for r in rows if r["team_id"] == common.EMPEROR]
    print("\nEMPEROR Tung in the window:", [(r["version"], "%d/%d" % (r["s"], r["g"])) for r in emp] or "no spike-early game")
    print("\n== chosen (slot | team | team id | pin match | allowed maps)")
    print("1 | EMPEROR Tung | %s | %s | %s" % (common.EMPEROR, EMPEROR_PIN,
                                              ",".join(m for m in ALLOWED if not common.HO.why(None, m, common.EMPEROR))))
    for i, r in enumerate(ranked[:SLOTS - 1], 2):
        print("%d | %s | %s | %s (v%s, s %d/%d, ours %d) | %s" % (i, r["team"], r["team_id"], r["pin"], r["version"], r["s"],
                                                             r["g"], r["our_wins"], ",".join(r["maps_ok"])))
    print("\nnext in line (not chosen):")
    for r in ranked[SLOTS - 1:SLOTS + 2]:
        print("  %s v%s s %d/%d" % (r["team"], r["version"], r["s"], r["g"]))


if __name__ == "__main__":
    main()
