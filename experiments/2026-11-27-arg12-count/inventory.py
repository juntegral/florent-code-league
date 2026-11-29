#!/usr/bin/env python3
"""arg12 count, step 0: which already-downloaded replays are games of our v20+ against the five pinned opponents (EMPEROR Tung,
Pantheon, Torsko, Cookie SE, Erebus) on the seven readable maps. Reads ops/results.jsonl (ladder + challenge rows; no match_info is
printed or opened here). Held-out games (tools/replay/holdout.py, BOTH team ids) and the sealed / verdict maps are dropped BEFORE any
decode; this script decodes nothing. Writes games.json (path, map, match, game, our seat, opponent, our version, kind).
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-count/inventory.py"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402

FIVE = {"EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"}
READ = {"senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"}
FORBID = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
SCR = os.environ.get("FLORENT_SCRATCH") or sorted(glob.glob("/tmp/claude-0/-home-user/*/scratchpad/florent"))[0]
RDIR = SCR if SCR.endswith("replays") else os.path.join(SCR, "replays")
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]


def main():
    H = holdout.Holdout()
    out, skip = [], {}
    for line in open(os.path.join(ROOT, "ops", "results.jsonl")):
        m = json.loads(line)
        opp = m.get("opponent") or {}
        if opp.get("team_name") not in FIVE or (m.get("our_version") or 0) < 20:
            continue
        for g in m.get("games", []):
            mp = g["map"]
            if mp in FORBID or mp not in READ:
                skip["map"] = skip.get("map", 0) + 1
                continue
            if H.why(m["match_id"], mp, opp.get("team_id")) or H.why(m["match_id"], mp, OUR):
                skip["holdout"] = skip.get("holdout", 0) + 1
                continue
            p = os.path.join(RDIR, "%s_game_%d.replay26" % (m["match_id"], g["n"]))
            if not os.path.isfile(p):
                skip["no_replay"] = skip.get("no_replay", 0) + 1
                continue
            out.append({"path": p, "map": mp, "match_id": m["match_id"], "game": g["n"], "seat": g["our_side"],
                        "opp_name": opp["team_name"], "opp_id": opp["team_id"], "version": m["our_version"],
                        "kind": m.get("kind"), "completed_at": m.get("completed_at")})
    json.dump(out, open(os.path.join(HERE, "games.json"), "w"), indent=0)
    by = {}
    for o in out:
        k = (o["version"], o["opp_name"])
        by[k] = by.get(k, 0) + 1
    print("$ python3 -I experiments/2026-11-27-arg12-count/inventory.py")
    print("games kept %d; skipped %s" % (len(out), skip))
    for k in sorted(by):
        print("  v%s %-13s %d" % (k[0], k[1], by[k]))


if __name__ == "__main__":
    main()
