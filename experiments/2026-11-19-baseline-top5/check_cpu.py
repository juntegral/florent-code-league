"""CPU time per unit turn on the server, from the 35 baseline replays (decoder: bot_output.exec_time_us and tled).
Usage: python3 -I experiments/2026-11-19-baseline-top5/check_cpu.py REPLAY_DIR
"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

OURS = "58d68446-8985-42f0-bf52-362e697f0fbb"
R = sys.argv[1]
acc = {"ours": {"max": [], "tle": 0, "slow": 0}, "theirs": {"max": [], "tle": 0, "slow": 0}}
for f in sorted(glob.glob(os.path.join(HERE, "match_info", "*.json"))):
    d = json.load(open(f))
    m = d["match"]
    us = "A" if m["teamAId"] == OURS else "B"
    them = "B" if us == "A" else "A"
    for g in d["games"]:
        r = decode.decode(os.path.join(R, "%s_game_%s.replay26" % (m["id"], g["gameNumber"])))["result"]
        for who, side in (("ours", us), ("theirs", them)):
            acc[who]["max"].append(r["max_exec_us"][side])
            acc[who]["tle"] += r["tle_turns"][side]
            acc[who]["slow"] += r["slow_turns_5ms"][side]
for who in ("ours", "theirs"):
    a = acc[who]
    print("%-6s games=%d  per-game max exec_time_us: median=%d max=%d  tle turns=%d  turns>=5000us=%d" % (
        who, len(a["max"]), statistics.median(a["max"]), max(a["max"]), a["tle"], a["slow"]))
