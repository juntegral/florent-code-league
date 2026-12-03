"""Economy gap of v16 (server v111/v112) against the top teams: per game, titanium collected and our / their harvester
and builder counts at fixed rounds, from the server replays and `fcode match info --json` files.
  python3 srv_econ.py INFO_GLOB REPLAY_DIR      (replay files named <match id first 8>_<game>.r26)"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402

RS = (50, 100, 200, 300, 500, 999)


def counts(g, r, side):
    h = b = 0
    for e in g.entities(r):
        if e["team"] == side:
            h += e["kind"] == "harvester"
            b += e["kind"] == "builder_bot"
    return h, b


def main():
    tot = {}
    for f in sorted(glob.glob(sys.argv[1])):
        d = json.load(open(f))
        m = d["match"]
        us = "A" if m["teamAName"].startswith("meow") else "B"
        them = "B" if us == "A" else "A"
        opp = m["team%sName" % them]
        ver = m["team%sVersion" % us]
        for gm in d["games"]:
            p = os.path.join(sys.argv[2], "%s_%d.r26" % (m["id"][:8], gm["gameNumber"]))
            if not os.path.exists(p):
                continue
            g = Game(p)
            n = len(g.d["rounds"])
            won = gm["winnerSide"].upper() == us
            cells = []
            for r in RS:
                rr = min(r, n - 1)
                tu = g.d["rounds"][rr][us]["titanium_collected"]
                tt = g.d["rounds"][rr][them]["titanium_collected"]
                hu, bu = counts(g, rr, us)
                ht, bt = counts(g, rr, them)
                cells.append("%4d/%-4d h%2d/%-2d b%d/%d" % (tu, tt, hu, ht, bu, bt))
                if n > 999:
                    t = tot.setdefault(r, [0, 0, 0, 0, 0])
                    t[0] += tu; t[1] += tt; t[2] += hu; t[3] += ht; t[4] += 1
            print("v%s %-12s %-10s %s %4d | %s" % (ver, opp[:12], gm["mapName"], "W" if won else "L", n - 1,
                                                  " | ".join(cells)))
    print("\nfull-length games, mean per round (Ti us/them, harvesters us/them):")
    for r in RS:
        t = tot.get(r)
        if t:
            k = t[4]
            print("r%-4d Ti %6.0f / %-6.0f harv %4.1f / %-4.1f  (n=%d)" % (r, t[0] / k, t[1] / k, t[2] / k, t[3] / k, k))


if __name__ == "__main__":
    main()
