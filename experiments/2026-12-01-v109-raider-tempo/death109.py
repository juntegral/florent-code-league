#!/usr/bin/env python3
"""v109: how a builder died. Usage: python3 -I death109.py REPLAY BUILDER_ID
Prints its path (round, tile), the damage it took (round, delta, hp) with the enemy spikes / turrets that fired at its tile
that round, the enemy buildings within Chebyshev 2 of each tile it stood on (first time seen), and its team's Ti per 5 rounds."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def main():
    rep, bid = sys.argv[1], int(sys.argv[2])
    d = D.decode(rep, with_entities=True)
    life = {l["id"]: l for l in d["lifetimes"]}
    me = life[bid]
    tm = me["team"]
    path = [(me["born"], me["x"], me["y"])] + [tuple(p) for p in me.get("path", [])]
    print("builder %d team %s born r%d died r%s" % (bid, tm, me["born"], me["died"]))
    print("path: " + " ".join("r%d(%d,%d)" % p for p in path))
    for e in d["events"]:
        if e[1] == "damage" and e[2] == bid:
            fr = [f for f in d["events"] if f[1] == "fire" and f[0] == e[0] and (f[6], f[7]) == (e[5], e[6])]
            print("dmg r%d at (%d,%d) %d hp=%d by %s" % (e[0], e[5], e[6], e[7], e[8],
                                                      ["%s(%d,%d)" % (f[3], f[4], f[5]) for f in fr]))
    seen = set()
    alive = {}
    for e in d["events"]:
        if e[0] > (me["died"] or 10 ** 6):
            break
        if e[1] == "place" and e[3] != tm and e[4] not in ("builder_bot",):
            alive[e[2]] = (e[4], e[5], e[6], e[0])
        elif e[1] == "remove":
            alive.pop(e[2], None)
        if e[1] in ("place", "remove"):
            continue
    # enemy buildings standing at its death round within Chebyshev 3 of its last tile
    lx, ly = me["last_x"], me["last_y"]
    near = [v for v in alive.values() if max(abs(v[1] - lx), abs(v[2] - ly)) <= 3]
    print("enemy buildings within Cheb 3 of (%d,%d) at death: %s" % (lx, ly, sorted(near, key=lambda v: v[3])))
    print("Ti: " + " ".join("r%d:%d" % (r["r"], r[tm]["titanium"]) for r in d["rounds"][me["born"]:(me["died"] or 200) + 1:5]))


if __name__ == "__main__":
    main()
