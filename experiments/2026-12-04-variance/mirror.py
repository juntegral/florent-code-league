"""Seat symmetry of a same-bot game (local `fcode run bots/v16 bots/v16 MAP`): first round where B's actions are not
the map-symmetric image of A's. Symmetry = the one of rotation / x-mirror / y-mirror that maps core A onto core B.

  python3 -I experiments/2026-12-04-variance/mirror.py REPLAY"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diverge import sigs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import read_replay  # noqa: E402


def main():
    p = sys.argv[1]
    mp = read_replay(p)["map"]
    W, H = mp["width"], mp["height"]
    cores = {c.get("team", 0): (c["position"].get("x", 0), c["position"].get("y", 0)) for c in mp["cores"]}
    a, b = cores[0], cores[1]
    syms = {"rot": lambda x, y: (W - 1 - x, H - 1 - y), "flipx": lambda x, y: (W - 1 - x, y),
            "flipy": lambda x, y: (x, H - 1 - y)}
    # cores are 2x2 from the top-left tile: the image of the A footprint must be the B footprint
    fa = {(a[0] + i, a[1] + j) for i in (0, 1) for j in (0, 1)}
    fb = {(b[0] + i, b[1] + j) for i in (0, 1) for j in (0, 1)}
    name = next(n for n, f in syms.items() if {f(*t) for t in fa} == fb)
    f = syms[name]

    def img(s):
        out = []
        for t in s:
            t = list(t)
            for i, v in enumerate(t):
                if isinstance(v, tuple) and len(v) == 2 and all(isinstance(z, int) for z in v):
                    t[i] = f(*v)
            if t[0] in ("P", "R", "H") and len(t) > 3:
                t[2], t[3] = f(t[2], t[3])
            elif t[0] in ("M", "b", "a", "h") and len(t) > 2:
                t[1], t[2] = f(t[1], t[2])
            if t[0] == "P":
                t[4] = None  # facing is not mirrored here
            out.append(repr(tuple(t)))
        return sorted(out)
    S = sigs(p, raw=True)[0]
    for r, (sa, sb, _) in enumerate(S):
        A = img(sa)
        B = sorted(repr(tuple(list(t[:4]) + [None] + list(t[5:])) if t[0] == "P" else t) for t in sb)
        if A != B:
            print("symmetry", name, "first asymmetric round", r)
            print("  A (mirrored) only:", sorted(set(A) - set(B))[:8])
            print("  B only:", sorted(set(B) - set(A))[:8])
            return
    print("symmetry", name, "no asymmetry in", len(S), "rounds")


if __name__ == "__main__":
    main()
