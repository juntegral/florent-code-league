"""Local reference games: v5b (server version 6) and v3 (version 3) against bots/_probe/spike_raider.py on the seven
dissectable pool maps, both seats, seeds 1-2 (same games for both bots). Replays go to FLORENT_SCRATCH.
Usage: FLORENT_SCRATCH=<dir> python3 -I experiments/2026-11-20-v5b-transfer/local_run.py OUT.jsonl"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from matchrun import run_games  # noqa: E402

MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
OPP = "bots/_probe/spike_raider.py"
games = []
for bot in ("bots/v5b", "bots/v3"):
    for m in MAPS:
        for seed in (1, 2):
            games.append({"a": bot, "b": OPP, "map": m, "seed": seed, "us": "A", "bot": bot})
            games.append({"a": OPP, "b": bot, "map": m, "seed": seed, "us": "B", "bot": bot})
# matchrun tags by basename; v5b and v3 dirs give distinct tags
out = run_games([{k: g[k] for k in ("a", "b", "map", "seed")} for g in games], procs=4)
with open(sys.argv[1], "w") as f:
    for g, o in zip(games, out):
        o["us"] = g["us"]
        o["bot"] = g["bot"]
        f.write(json.dumps(o) + "\n")
bad = [o for o in out if o["exit"] != 0 or o["result"] is None]
for o in bad:
    print("EXIT %s %s" % (o["exit"], o["cmd"]))
print("games %d, failed %d" % (len(out), len(bad)))
