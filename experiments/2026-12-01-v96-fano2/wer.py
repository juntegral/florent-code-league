"""we eat rocks on fano: what it builds on its core's 4 diagonal corners by r40 (kind, round), per server game.
  python3 -I wer.py FEATDIR REPLAYDIR DECDIR N"""
import glob, json, os, subprocess, sys

ROOT = "/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65"
fd, rd, out, N = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
n = 0
for f in sorted(glob.glob(fd + "/*.json")):
    try:
        m = json.load(open(f))
    except Exception:
        continue
    if m.get("map") != "fano":
        continue
    side = [s for s, t in m["teams"].items() if t.get("team_name") == "we eat rocks"]
    if not side:
        continue
    side = side[0]
    mid, g = os.path.basename(f)[:-5].rsplit("_", 1)
    rep = os.path.join(rd, "%s_game_%s.replay26" % (mid, g))
    if not os.path.exists(rep):
        continue
    j = os.path.join(out, "wer_%s_%s.json" % (mid[:8], g))
    if not os.path.exists(j):
        subprocess.run(["python3", "-I", os.path.join(ROOT, "tools/replay/decode.py"), rep, "--out", j, "--entities"],
                       capture_output=True)
    d = json.load(open(j))
    cx, cy = (3, 3) if side == "A" else (11, 11)
    corners = {(cx - 1, cy - 1): "out", (cx + 2, cy - 1): "side", (cx - 1, cy + 2): "side", (cx + 2, cy + 2): "centre"}
    got = {}
    for e in d["lifetimes"]:
        if e["team"] == side and (e["x"], e["y"]) in corners and e["born"] <= 40 and e["kind"] not in ("builder_bot", "conveyor"):
            got.setdefault(corners[(e["x"], e["y"])], (e["kind"], e["born"]))
    opp = [t["team_name"] for s, t in m["teams"].items() if s != side][0]
    print("%s g%s WER=%s vs %-12s %s  win=%s" % (mid[:8], g, side, opp, got, m.get("winner_side")))
    n += 1
    if n >= N:
        break
