#!/usr/bin/env python3
"""Compute and cache the per-round series (rr.series) of version-5 band combat games.
  --reference   every allowed game EXCEPT the 8 selected ones (used by expect.py; run before any selected game is read)
  --selected    the 8 selected games; each one only if its expectation file expect/<label>.md already exists
Two worker processes. The cache is outside the repo (rr.CACHE)."""
import multiprocessing as mp
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rr  # noqa: E402


def one(g):
    t = time.time()
    try:
        s = rr.cached_series(g)
        return g["gid"], "ok", s["turns"], round(time.time() - t, 2)
    except rr.Refused as e:
        return g["gid"], "refused: %s" % e, 0, 0.0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    sel = {g["gid"]: g for g in rr.selection()}
    if mode == "--reference":
        games = [g for g in rr.band_games() if g["map"] != rr.ECO_MAP and g["gid"] not in sel and not g["held_out"]]
    elif mode == "--selected":
        games = []
        for g in sel.values():
            if not os.path.isfile(os.path.join(rr.HERE, "expect", g["label"] + ".md")):
                print("%s: no expectation file yet, not read" % g["label"])
                continue
            games.append(g)
    else:
        sys.exit(__doc__)
    t0 = time.time()
    with mp.Pool(2) as pool:
        res = pool.map(one, games, chunksize=4)
    ok = [x for x in res if x[1] == "ok"]
    print("%s: %d games, %d series ok, %d refused/missing, %.1f s wall" % (mode, len(games), len(ok), len(res) - len(ok),
                                                                         time.time() - t0))
    for x in res:
        if x[1] != "ok":
            print("  ", x[0], x[1])


if __name__ == "__main__":
    main()
