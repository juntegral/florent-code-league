#!/usr/bin/env python3
"""Opening of one server game, both teams, up to round N: each builder's path (round, x, y) and every build_action
(round, builder pos -> target, what got placed there).  python3 -I opening.py REPLAY OUR_SEAT [N] [--them]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402


def main():
    p, us = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 60
    only_them = "--them" in sys.argv
    th = "B" if us == "A" else "A"
    d = D.decode(p, with_entities=True)
    print("cores", {c["team"]: c["pos"] for c in d["header"]["cores"]}, "us", us)
    placed = {}
    for e in d["events"]:
        if e[1] == "place":
            placed[(e[0], e[5], e[6])] = e[4]
    for tm in ((th,) if only_them else (th, us)):
        print("--- team", tm, "(them)" if tm == th else "(us)")
        for l in d["lifetimes"]:
            if l["team"] != tm or l["kind"] != "builder_bot" or l["born"] > n:
                continue
            path = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", []) if q[0] <= n]
            print(" builder born r%d died %s: %s" % (l["born"], l["died"], " ".join("r%d(%d,%d)" % q for q in path)))
            acts = [e for e in d["events"] if e[1] == "build_action" and e[2] == l["id"] and e[0] <= n]
            print("   builds: %s" % " ".join("r%d@(%d,%d)->(%d,%d)%s" % (e[0], e[4], e[5], e[6], e[7],
                                                                        placed.get((e[0], e[6], e[7]), "")) for e in acts))
        tur = sorted((l["born"], l["kind"], l["x"], l["y"], l["died"]) for l in d["lifetimes"]
                     if l["team"] == tm and l["kind"] not in ("builder_bot", "conveyor", "core") and l["born"] <= n)
        print(" non-conveyor builds:", " ".join("r%d %s(%d,%d)x%s" % t for t in tur))
    ms = [e for e in d["events"] if e[1] == "mine" and e[0] <= n]
    if ms:
        print("mine events:", ms)


if __name__ == "__main__":
    main()
