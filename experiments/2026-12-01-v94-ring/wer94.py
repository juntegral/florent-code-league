"""v94: what a team builds near its own core early (user notes 2026-12-01 on "we eat rocks" v Pantheon replays).
For each team: core top-left, then every building it puts within Chebyshev 4 of its core block by round R (kind, tile,
round, Chebyshev distance to the core block, died), and its conveyor directions there.
  python3 -I wer94.py REPLAY [R]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

p = sys.argv[1]
R = int(sys.argv[2]) if len(sys.argv) > 2 else 60
d = decode.decode(p, with_entities=True)
lt = d["lifetimes"]
lt = list(lt.values()) if isinstance(lt, dict) else lt
print(os.path.basename(p), d["result"])
for team in ("A", "B"):
    core = [L for L in lt if L["team"] == team and L["kind"] == "core"]
    if not core:
        continue
    cx, cy = core[0]["x"], core[0]["y"]
    print("team %s core (%d,%d)" % (team, cx, cy))
    rows = []
    for L in lt:
        if L["team"] != team or L["kind"] in ("core", "builder_bot"):
            continue
        x, y = L["x"], L["y"]
        dx = max(cx - x, 0, x - (cx + 1))
        dy = max(cy - y, 0, y - (cy + 1))
        ch = max(dx, dy)
        if ch <= 4 and L["born"] <= R:
            rows.append((L["born"], L["kind"], x, y, ch, L.get("died"), L.get("dir") or L.get("facing") or ""))
    for r in sorted(rows):
        print("   r%-4d %-10s (%2d,%2d) cheb %d died %s %s" % r)
