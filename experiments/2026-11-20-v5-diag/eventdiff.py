#!/usr/bin/env python3
"""Where do two games of the same map and seed first differ for one team? (A3 number check)
  python3 -I eventdiff.py REPLAY_X REPLAY_Y TEAM
Prints the first differing builder actions (place, attack, heal, build_action, move) of TEAM, the rounds where TEAM's
titanium collected first differs and where the gap passes 500 / 2000, harvesters built by r100/r200/r400, and
conveyors built by then. Read only (tools/replay/decode.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

X, Y, T = sys.argv[1], sys.argv[2], sys.argv[3]
dx = decode.decode(X, True)
dy = decode.decode(Y, True)


def acts(d):
    out = []
    for e in d["events"]:
        if e[1] == "place" and e[3] == T and e[4] != "builder_bot":
            out.append((e[0], "place", e[4], e[5], e[6]))
    for lf in d["lifetimes"]:
        if lf["team"] == T and lf["kind"] == "builder_bot":
            for r, x, y in lf.get("path", []):
                out.append((r, "move", lf["id"] % 1000, x, y))
    return sorted(out)


ax, ay = acts(dx), acts(dy)
first = None
for k, (a, b) in enumerate(zip(ax, ay)):
    if a[:2] + a[3:] != b[:2] + b[3:]:
        first = k
        break
print("first differing action of team %s: index %s" % (T, first))
if first is not None:
    for a, b in list(zip(ax, ay))[max(0, first - 2):first + 6]:
        print("  X %-40s | Y %s" % (a, b))
cx = [r[T]["titanium_collected"] for r in dx["rounds"]]
cy = [r[T]["titanium_collected"] for r in dy["rounds"]]
fd = next((r for r in range(min(len(cx), len(cy))) if cx[r] != cy[r]), None)
print("titanium collected first differs at r%s" % fd)
for th in (500, 2000, 5000):
    r = next((r for r in range(min(len(cx), len(cy))) if abs(cx[r] - cy[r]) >= th), None)
    print("  |X - Y| >= %d first at r%s (X %s, Y %s)" % (th, r, cx[r] if r is not None else "-", cy[r] if r is not None else "-"))
for rr in (50, 100, 200, 400, 999):
    kx = dx["rounds"][min(rr, len(cx) - 1)][T]["kinds"]
    ky = dy["rounds"][min(rr, len(cy) - 1)][T]["kinds"]
    print("  r%d: X harvesters %d conveyors %d builders %d, Ti collected %d | Y harvesters %d conveyors %d builders %d, Ti collected %d" % (
        rr, kx.get("harvester", 0), kx.get("conveyor", 0), kx.get("builder_bot", 0), cx[min(rr, len(cx) - 1)],
        ky.get("harvester", 0), ky.get("conveyor", 0), ky.get("builder_bot", 0), cy[min(rr, len(cy) - 1)]))
print("  harvester placements X: %s" % [(e[0], e[5], e[6]) for e in dx["events"] if e[1] == "place" and e[3] == T and e[4] == "harvester"][:14])
print("  harvester placements Y: %s" % [(e[0], e[5], e[6]) for e in dy["events"] if e[1] == "place" and e[3] == T and e[4] == "harvester"][:14])
