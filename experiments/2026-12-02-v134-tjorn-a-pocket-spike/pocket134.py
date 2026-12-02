#!/usr/bin/env python3
"""v134 tjorn pocket numbers of one local replay (our seat given): the enemy sentinel on the pocket tile T ((7,10) for
our seat A, (14,10) for seat B) - its lives, its shots on our core; the enemy builders that stood on the door S
((8,10) / (13,10)); our Ti collected at r100; our buildings born <= LATE on the pocket side (seat A x <= 9, y <= 13;
seat B the mirror x' = 21 - x) with kind, tile, born, died; with --marks our stdout lines to LATE.
  python3 -I pocket134.py REPLAY SEAT [--late 60] [--marks]"""
import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

T = {"A": (7, 10), "B": (14, 10)}
S = {"A": (8, 10), "B": (13, 10)}


def numbers(rep, us, late=60, d=None):
    d = d or D.decode(rep, with_entities=True)
    en = "B" if us == "A" else "A"
    t, s = T[us], S[us]
    core = {(c["pos"][0] + i, c["pos"][1] + k) for c in d["header"]["cores"] if c["team"] == us
            for i in (0, 1) for k in (0, 1)}
    lives = [(l["born"], l["died"]) for l in d["lifetimes"]
             if l["team"] == en and l["kind"] == "sentinel" and (l["x"], l["y"]) == t]
    shots = collections.Counter()
    for e in d["events"]:
        if e[1] == "fire" and e[2] == en and e[3] == "sentinel" and (e[4], e[5]) == t:
            shots["core" if (e[6], e[7]) in core else "other"] += 1
    door = []
    for l in d["lifetimes"]:
        if l["team"] == en and l["kind"] == "builder_bot":
            path = [(l["born"], l["x"], l["y"])] + [tuple(p) for p in l.get("path", [])]
            for r, x, y in path:
                if (x, y) == s:
                    door.append((l["born"], r, l["died"]))
                    break
    ti100 = d["rounds"][100][us]["titanium_collected"] if len(d["rounds"]) > 100 else None
    ours = []
    for l in d["lifetimes"]:
        if l["team"] != us or l["kind"] in ("core", "builder_bot") or l["born"] > late:
            continue
        x = l["x"] if us == "A" else 21 - l["x"]
        if x <= 9 and l["y"] <= 13:
            ours.append((l["born"], l["kind"], (l["x"], l["y"]), l["died"]))
    return {"T_lives": lives, "T_shots": dict(shots), "door_builders": door, "ti100": ti100, "ours": sorted(ours)}, d


def main():
    rep, us = sys.argv[1], sys.argv[2]
    late = int(sys.argv[sys.argv.index("--late") + 1]) if "--late" in sys.argv else 60
    n, d = numbers(rep, us, late)
    for k, v in n.items():
        print(k, v)
    if "--marks" in sys.argv:
        for e in d["events"]:
            if e[1] in ("stdout", "stdout_error") and e[3] == us and e[0] <= late:
                for ln in e[5].splitlines():
                    print("r%d %s" % (e[0], ln[:220]))


if __name__ == "__main__":
    main()
