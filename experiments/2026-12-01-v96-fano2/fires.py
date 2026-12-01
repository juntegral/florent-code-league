"""Switch fires per replay (from entity lifetimes): ring spikes of ours on the corner tiles (first round), mines on the
seat-B path tiles (10,7)/(9,7), our mines total / by r100, our harvesters alive at r200 is not decoded here.
  python3 -I fires.py DECDIR REPLAY:TEAM ..."""
import json, os, subprocess, sys

ROOT = "/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65"
RING = {"A": {(5, 5), (2, 5), (5, 2), (2, 2)}, "B": {(10, 10), (13, 10), (10, 13), (13, 13)}}
PATH = {(10, 7), (9, 7)}
out = sys.argv[1]
for arg in sys.argv[2:]:
    rep, team = arg.rsplit(":", 1)
    j = os.path.join(out, os.path.basename(rep) + ".json")
    if not os.path.exists(j):
        subprocess.run(["python3", "-I", os.path.join(ROOT, "tools/replay/decode.py"), rep, "--out", j, "--entities"],
                       capture_output=True)
    d = json.load(open(j))
    seat = "A" if [e for e in d["lifetimes"] if e["kind"] == "core" and e["team"] == team][0]["x"] < 8 else "B"
    ours = [e for e in d["lifetimes"] if e["team"] == team]
    ring = sorted(e["born"] for e in ours if e["kind"] == "spike" and (e["x"], e["y"]) in RING[seat] and e["born"] <= 200)
    path = sorted(e["born"] for e in ours if e["kind"] == "mine" and (e["x"], e["y"]) in PATH and e["born"] <= 200)
    mines = [e["born"] for e in ours if e["kind"] == "mine"]
    print("%-36s us=%s ring=%s path=%s mines r100=%d all=%d win=%s r%s" % (
        os.path.basename(rep), team, ring[:4], path[:2], sum(m <= 100 for m in mines), len(mines),
        "us" if d["result"]["winner"] == team else "them", d["result"]["turns"]))
