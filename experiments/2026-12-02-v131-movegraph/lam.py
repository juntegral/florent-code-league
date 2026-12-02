#!/usr/bin/env python3
"""v131: lam = the Ti a round is worth, by game phase, from replays (docs/build-v131-movegraph-2026-12-02.md 2.3).

Usage: python3 -I lam.py REPLAY [REPLAY ...]
Per team: income per round over a window = (titanium_collected(r1) - titanium_collected(r0)) / (r1 - r0) + passive
2.5 (10 Ti / 4 rounds, GameConstants.PASSIVE_TITANIUM_*; checked: titanium_collected stays 0 while only the passive
income comes in). Windows: early r0-50, mid r50-200, late r200-600 (cut at the game's end). Prints each team-window and
the median per window over the teams still alive at the window's end."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

WIN = (("early", 0, 50), ("mid", 50, 200), ("late", 200, 600))
PASSIVE = 2.5


def main():
    got = {w[0]: [] for w in WIN}
    for rep in sys.argv[1:]:
        d = D.decode(rep)
        rs = d["rounds"]
        last = rs[-1]["r"]
        by = {x["r"]: x for x in rs}
        line = []
        for tm in ("A", "B"):
            for nm, a, b in WIN:
                b2 = min(b, last)
                if b2 - a < 20:
                    continue
                c0 = by[a][tm]["titanium_collected"]
                c1 = by[b2][tm]["titanium_collected"]
                inc = (c1 - c0) / float(b2 - a) + PASSIVE
                got[nm].append(inc)
                line.append("%s %s %.1f" % (tm, nm, inc))
        print(os.path.basename(rep), " | ".join(line))
    for nm, _, _ in WIN:
        v = sorted(got[nm])
        if v:
            print("%-5s n=%d median %.1f  quartiles %.1f %.1f  min %.1f max %.1f" % (
                nm, len(v), v[len(v) // 2], v[len(v) // 4], v[3 * len(v) // 4], v[0], v[-1]))


if __name__ == "__main__":
    main()
