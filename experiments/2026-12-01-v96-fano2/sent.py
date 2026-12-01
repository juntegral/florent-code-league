"""Enemy sentinels (born round, tile, dist2 to my core's nearest tile) up to r60, and our ring spikes, per replay.
  python3 -I sent.py DECDIR REPLAY:TEAM ..."""
import json, os, subprocess, sys

ROOT = "/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65"
RING = {"A": {(5, 5), (2, 5), (5, 2), (2, 2)}, "B": {(10, 10), (13, 10), (10, 13), (13, 13)}}
out = sys.argv[1]
for arg in sys.argv[2:]:
    rep, team = arg.rsplit(":", 1)
    j = os.path.join(out, os.path.basename(rep) + ".json")
    if not os.path.exists(j):
        subprocess.run(["python3", "-I", os.path.join(ROOT, "tools/replay/decode.py"), rep, "--out", j, "--entities"],
                       capture_output=True)
    d = json.load(open(j))
    core = [e for e in d["lifetimes"] if e["kind"] == "core" and e["team"] == team][0]
    seat = "A" if core["x"] < 8 else "B"
    tiles = [(core["x"] + i, core["y"] + k) for i in (0, 1) for k in (0, 1)]
    se = sorted((e["born"], e["x"], e["y"], min((e["x"] - a) ** 2 + (e["y"] - b) ** 2 for a, b in tiles))
                for e in d["lifetimes"] if e["team"] != team and e["kind"] == "sentinel" and e["born"] <= 60)
    ring = sorted(e["born"] for e in d["lifetimes"] if e["team"] == team and e["kind"] == "spike"
                  and (e["x"], e["y"]) in RING[seat] and e["born"] <= 100)
    print("%-32s ring=%s sentinels<=r60=%s win=%s r%s" % (os.path.basename(rep), ring[:4], se[:4],
                                                       "us" if d["result"]["winner"] == team else "them", d["result"]["turns"]))
