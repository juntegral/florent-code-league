"""Server CPU of our version 3 from the replays of its K10 challenges (exec_time_us, tled per unit turn).
Usage: python3 -I experiments/2026-11-19-v3-server/check_cpu.py REPLAY_DIR   (downloads missing replays with fcode match replay)"""
import json, os, subprocess, sys, statistics
sys.path.insert(0, "tools/replay")
import decode  # noqa: E402
OURS = "58d68446-8985-42f0-bf52-362e697f0fbb"
SEALED = set(json.load(open("harness/pool_split.json"))["split"]["score"])
R = sys.argv[1]
VER = int(sys.argv[2]) if len(sys.argv) > 2 else 3
os.makedirs(R, exist_ok=True)
mx, tle, slow, n = [], 0, 0, 0
for l in open("ops/challenges.jsonl"):
    r = json.loads(l)
    if r.get("our_version_at_send") != VER or not r.get("match_id"):
        continue
    d = json.load(open("ops/cache/match_info/%s.json" % r["match_id"]))
    m = d["match"]
    us = "A" if m["teamAId"] == OURS else "B"
    for g in d["games"]:
        # sealed maps and held-out games are never decoded (docs/decisions.md 2026-11-19 23:55; fixed 2026-11-20 04:05)
        if g["mapName"] in SEALED or r.get("set") == "top5_holdout":
            continue
        p = os.path.join(R, "%s_game_%s.replay26" % (m["id"], g["gameNumber"]))
        if not os.path.isfile(p):
            subprocess.run([".venv/bin/fcode", "match", "replay", m["id"], "--game", str(g["gameNumber"]), "--output", p], capture_output=True)
        res = decode.decode(p)["result"]
        mx.append(res["max_exec_us"][us]); tle += res["tle_turns"][us]; slow += res["slow_turns_5ms"][us]; n += 1
print("v%d server games=%d  per-game max exec_time_us: median=%d max=%d  tle turns=%d  turns>=5000us=%d" % (VER, n, statistics.median(mx), max(mx), tle, slow))
