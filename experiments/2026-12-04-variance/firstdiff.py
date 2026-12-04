"""Print what one team did differently at the first divergent round of two games (same map and seat).

  python3 -I experiments/2026-12-04-variance/firstdiff.py GAME1.r26 GAME2.r26 TEAM [ROUND]"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diverge import sigs  # noqa: E402


def main():
    a, b, team = sys.argv[1], sys.argv[2], sys.argv[3]
    k = {"A": 0, "B": 1}[team]
    ta = [t[k] for t in sigs(a, raw=True)[0]]
    tb = [t[k] for t in sigs(b, raw=True)[0]]
    r = int(sys.argv[4]) if len(sys.argv) > 4 else next(i for i in range(min(len(ta), len(tb))) if ta[i] != tb[i])
    ca, cb = Counter(map(repr, ta[r])), Counter(map(repr, tb[r]))
    print("round", r)
    print("  only in 1:", sorted((ca - cb).elements()))
    print("  only in 2:", sorted((cb - ca).elements()))


if __name__ == "__main__":
    main()
