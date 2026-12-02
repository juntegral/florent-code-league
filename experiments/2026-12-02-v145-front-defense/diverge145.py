#!/usr/bin/env python3
"""First round two local replays differ (one seat's builds / deaths), and the events of that round on each side.
  python3 -I diverge145.py REPLAY_A REPLAY_B SEAT"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402


def lives(rep, seat):
    d = D.decode(rep, with_entities=True)
    out = {}
    for lf in d["lifetimes"]:
        if lf["team"] != seat:
            continue
        out.setdefault(lf["born"], []).append(("born", lf["kind"], lf["x"], lf["y"]))
        if lf.get("died") is not None:
            out.setdefault(lf["died"], []).append(("died", lf["kind"], lf["x"], lf["y"]))
    return out, len(d["rounds"])


def main():
    a, b, seat = sys.argv[1], sys.argv[2], sys.argv[3]
    la, ta = lives(a, seat)
    lb, tb = lives(b, seat)
    for r in range(min(ta, tb)):
        ea, eb = sorted(la.get(r, [])), sorted(lb.get(r, []))
        if ea != eb:
            print("first difference r%d" % r)
            print("  A:", ea)
            print("  B:", eb)
            for k in range(r + 1, min(ta, tb, r + 40)):
                if la.get(k) or lb.get(k):
                    print("  r%d A %s | B %s" % (k, sorted(la.get(k, [])), sorted(lb.get(k, []))))
            return
    print("no difference")


if __name__ == "__main__":
    main()
