"""For each replay: our team, and the first round an enemy builder stands within r2 of our core (top-left tile), up to R_BY.
  python3 -I near.py OUTDIR R2 R_BY REPLAY:TEAM ...   (decodes into OUTDIR, cached)"""
import json, os, subprocess, sys

ROOT = "/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65"
out, R2, RBY = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
for arg in sys.argv[4:]:
    rep, team = arg.rsplit(":", 1)
    j = os.path.join(out, os.path.basename(rep) + ".json")
    if not os.path.exists(j):
        subprocess.run(["python3", "-I", os.path.join(ROOT, "tools/replay/decode.py"), rep, "--out", j, "--entities"],
                       capture_output=True)
    d = json.load(open(j))
    core = [e for e in d["lifetimes"] if e["kind"] == "core" and e["team"] == team][0]
    cx, cy = core["x"], core["y"]
    tiles = [(cx + i, cy + k) for i in (0, 1) for k in (0, 1)]
    best = {}
    for e in d["lifetimes"]:
        if e["kind"] != "builder_bot" or e["team"] == team:
            continue
        pts = [(e["born"], e["x"], e["y"])] + [tuple(p) for p in (e.get("path") or [])]
        for (r, x, y) in pts:
            if r > RBY:
                break
            dd = min((x - a) ** 2 + (y - c) ** 2 for a, c in tiles)
            for rb in (8, 10, 12, 15, 20):
                if r <= rb and dd < best.get(rb, (999,))[0]:
                    best[rb] = (dd, r, x, y)
    print("%-34s us=%s %s win=%s r%s" % (os.path.basename(rep), team, " ".join("by%d:%s" % (k, best.get(k, ("-",))[0]) for k in (8, 10, 12, 15, 20)), d["result"]["winner"], d["result"]["turns"]))
