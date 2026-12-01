#!/usr/bin/env python3
"""v122: a local puppet game against its server game, round by round (Ti stock, Ti collected, units, buildings per team)
and the puppet team's placements that differ (tile, kind) with their server / local rounds.
  python3 -I cmp122.py SERVER_REPLAY LOCAL_REPLAY PUP_TEAM [UPTO]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def places(d, tm, upto):
    out = {}
    for e in d["events"]:
        if e[0] <= upto and e[1] == "place" and e[3] == tm and e[4] != "builder_bot":
            out.setdefault((e[4], e[5], e[6]), e[0])
    return out


def main():
    S, L = D.decode(sys.argv[1]), D.decode(sys.argv[2])
    tm = sys.argv[3]
    upto = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    first = None
    for r in range(0, min(upto, len(S["rounds"]) - 1, len(L["rounds"]) - 1) + 1):
        a = {t: (S["rounds"][r][t]["titanium"], S["rounds"][r][t]["titanium_collected"]) for t in "AB"}
        b = {t: (L["rounds"][r][t]["titanium"], L["rounds"][r][t]["titanium_collected"]) for t in "AB"}
        if a != b and first is None:
            first = r
        if r % 5 == 0 or (first is not None and r - first < 4):
            print("r%d server %s local %s" % (r, a, b))
    print("first diff r%s" % first)
    ps, pl = places(S, tm, upto), places(L, tm, upto)
    for k in sorted(set(ps) | set(pl), key=lambda k: min(ps.get(k, 9999), pl.get(k, 9999))):
        if ps.get(k) != pl.get(k):
            print("%s %d,%d server r%s local r%s" % (k[0], k[1], k[2], ps.get(k), pl.get(k)))


if __name__ == "__main__":
    main()
