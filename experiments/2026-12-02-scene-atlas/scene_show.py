#!/usr/bin/env python3
"""Per-game timeline of one cell for the scene atlas (scene_ext.py output).

  python3 -I scene_show.py IN.jsonl MAP OUR_SEAT [--min-ver N] [--until R] [--near D]

Per game: result, Ti us/them at r100/r200/end, core hp, enemy landings / stands on our half (<= --near of our core block,
default 10), enemy harmful builds on our half (kind, round, tile, distance, kills), our harvester deaths (round, tile,
killer and its tile), first core damage."""
import json
import sys


def cb(x, y, c):
    dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
    dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
    return max(dx, dy)


def main():
    a = sys.argv[1:]
    mp, seat = a[1], a[2]
    minv = int(a[a.index("--min-ver") + 1]) if "--min-ver" in a else 0
    until = int(a[a.index("--until") + 1]) if "--until" in a else 1000
    near = int(a[a.index("--near") + 1]) if "--near" in a else 10
    gs = [json.loads(l) for l in open(a[0])]
    gs = [g for g in gs if g["map"] == mp and g["us"] == seat and g["ver"] >= minv]
    gs.sort(key=lambda g: -g["ver"])
    for g in gs:
        C = tuple(g["C"])
        print("== %s g%d v%d %s %s n%d | Ti r100 %s r200 %s end %s | core hp end %s, first dmg %s" % (
            g["mid"][:8], g["g"], g["ver"], "W" if g["res"] == 1.0 else "L", (g["cond"] or "")[:8], g["n"],
            g["ti"].get("100"), g["ti"].get("200"), g["ti"]["end"], g["hp"]["end"], g["core_first"]))
        ev = []
        for b in g["bb"]:
            for l in b["lands"]:
                if cb(l[1], l[2], C) <= near and l[0] <= until:
                    ev.append((l[0], "LAND b%d (%d,%d) d%d" % (b["b"], l[1], l[2], cb(l[1], l[2], C))))
            for s in b["stands"]:
                if cb(s[2], s[3], C) <= near and s[0] <= until and s[1] - s[0] >= 8:
                    ev.append((s[0], "STAND b%d (%d,%d) r%d-%d d%d" % (b["b"], s[2], s[3], s[0], s[1], cb(s[2], s[3], C))))
            if b.get("in6") and b["in6"][0] <= until:
                ev.append((b["in6"][0], "IN6 b%d (%d,%d)" % (b["b"], b["in6"][1], b["in6"][2])))
        for t in g["tb"]:
            if t["k"] in ("spike", "sentinel", "gunner", "barrier", "launcher", "mine") and t["dC"] <= near and t["b"] <= until:
                kill = ",".join("%s%d" % (k[:2], v) for k, v in t["kill"].items())
                ev.append((t["b"], "%s (%d,%d) d%d x%s %s%s" % (t["k"].upper()[:4], t["x"], t["y"], t["dC"], t["d"], kill,
                                                             " core%d" % t["dmg"]["core"] if "core" in t["dmg"] else "")))
        for l in g["lost"]:
            if l[0] == "harvester" and l[5] != "self" and l[4] <= until:
                ev.append((l[4], "our HARV (%d,%d) died <- %s %s" % (l[2], l[3], l[5], l[6])))
        ev.sort()
        for r, s in ev[:60]:
            print("  r%-4d %s" % (r, s))


if __name__ == "__main__":
    main()
