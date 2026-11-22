"""List the games of the Big O ladder_check match (only this match), through ops/challenge.py Ops.games().
Refuses if any game is on a sealed map or held out (tools/replay/holdout.py). Prints n, map, our seat, result, condition,
and writes games.json (the same rows plus the server game's map seed, read for this match only, for the local branches).
Usage: python3 -I experiments/postmortem/2026-11-22-bigo/games.py"""
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "ops"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
os.chdir(ROOT)
import challenge  # noqa: E402
import holdout  # noqa: E402
MID = "3b57d336-c513-47ed-97f9-efbf655a8048"
ALLOWED = {"fano", "tjorn", "senja", "heimaey", "dovre", "hallands", "oresund"}
ops = challenge.Ops()
ho = holdout.Holdout()
gs = sorted([g for g in ops.games() if g["match_id"] == MID], key=lambda g: g["game"])
import json  # noqa: E402
info = json.load(open(os.path.join(ROOT, "ops", "cache", "match_info", MID + ".json")))   # read, never printed
seeds = {x["gameNumber"]: x.get("mapSeed") for x in info.get("games", []) if x.get("mapName") in ALLOWED}
rows = []
for g in gs:
    assert g["map"] in ALLOWED, "map not in ladder_check list; refusing"
    why = ho.why(MID, g["map"], g["team_id"])
    assert why is None, "held out: %s" % why
    print("game %d map=%s our_seat=%s d=%.1f cond=%s team=%s version=%s" % (
        g["game"], g["map"], g["seat"], g["d"], g["cond"], g["team"], g["version"]))
    rows.append({"n": g["game"], "map": g["map"], "us": g["seat"], "d": g["d"], "cond": g["cond"], "seed": seeds[g["game"]],
                 "opp_id": g["team_id"], "match_id": MID})
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "games.json"), "w") as fh:
    json.dump(rows, fh, indent=1)
