#!/usr/bin/env python3
"""v109: launcher hop chains and raider tempo from a replay (docs/build-v109-raider-tempo-2026-12-01.md).
Usage: python3 -I hops109.py REPLAY [UPTO]
Prints: map size / pit / cores, the side whose bot prints "DL " (us), then per team: launchers (born, died, tile, throws
from it: round -> landing), and per builder that ever stood nearer the enemy core than its own: birth, first such round,
jumps (moves of more than 1 tile = throws), what it built (spike / barrier / launcher / turret / mine), death round, tile."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def main():
    rep = sys.argv[1]
    upto = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    d = D.decode(rep, with_entities=True)
    h = d["header"]
    W, H = h["width"], h["height"]
    cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
    us = None
    for e in d["events"]:
        if e[1] == "stdout" and "DL " in e[5]:
            us = e[3]
            break
    print("map %dx%d pit=%s cores=%s us=%s winner=%s %s turns=%s" % (W, H, h["pit"], cores, us, d["result"]["winner"],
                                                                 d["result"]["win_condition"], d["result"]["turns"]))
    life = {l["id"]: l for l in d["lifetimes"]}
    fires = [e for e in d["events"] if e[1] == "fire" and e[3] == "launcher"]
    place = {}
    for e in d["events"]:
        if e[1] == "place":
            place.setdefault((e[5], e[6]), []).append((e[0], e[3], e[4], e[2]))
    for tm in ("A", "B"):
        ec = cores["B" if tm == "A" else "A"]
        mc = cores[tm]

        def half(x, y):     # nearer the enemy core than mine
            return max(abs(x - ec[0]), abs(y - ec[1])) < max(abs(x - mc[0]), abs(y - mc[1]))
        print("== team %s%s core %s" % (tm, " (us)" if tm == us else "", mc))
        for l in sorted(life.values(), key=lambda l: l["born"]):
            if l["team"] == tm and l["kind"] == "launcher" and l["born"] <= upto:
                th = ["r%d->%d,%d" % (f[0], f[6], f[7]) for f in fires if (f[4], f[5]) == (l["x"], l["y"]) and f[2] == tm
                      and f[0] >= l["born"] and (l["died"] is None or f[0] <= l["died"])]
                print("  launcher (%d,%d) born r%d died r%s throws %s" % (l["x"], l["y"], l["born"], l["died"], " ".join(th)))
        for l in sorted(life.values(), key=lambda l: l["born"]):
            if l["team"] != tm or l["kind"] != "builder_bot" or l["born"] > upto:
                continue
            path = [(l["born"], l["x"], l["y"])] + [tuple(p) for p in l.get("path", [])]
            jumps = []
            first_half = None
            for (r0, x0, y0), (r1, x1, y1) in zip(path, path[1:]):
                if abs(x1 - x0) + abs(y1 - y0) > 1:
                    jumps.append("r%d %d,%d>%d,%d" % (r1, x0, y0, x1, y1))
            for r1, x1, y1 in path:
                if half(x1, y1):
                    first_half = (r1, x1, y1)
                    break
            if first_half is None:
                continue
            blt = []
            for e in d["events"]:
                if e[1] == "build_action" and e[2] == l["id"]:
                    t = (e[6], e[7])
                    k = [p for p in place.get(t, []) if p[0] in (e[0], e[0] + 1) and p[1] == tm]
                    if k and k[0][2] in ("spike", "barrier", "launcher", "sentinel", "gunner", "mine"):
                        blt.append("%s(%d,%d)r%d" % (k[0][2][:3], t[0], t[1], e[0]))
            print("  builder %d born r%d (%d,%d) other-half r%d (%d,%d) jumps[%s] died r%s at (%d,%d)" % (
                l["id"], l["born"], l["x"], l["y"], first_half[0], first_half[1], first_half[2], "; ".join(jumps),
                l["died"], l["last_x"], l["last_y"]))
            print("     built: " + " ".join(blt[:30]))


if __name__ == "__main__":
    main()
