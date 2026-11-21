#!/usr/bin/env python3
"""The home at each departure (analysis definition of experiments/2026-11-21-homecut-why/go_home.py, unchanged) for the
v11 server games (version 10) of games_v11.games(), combat maps only (oresund: no strike).
  python3 -I experiments/2026-11-21-v11-server/go_home_v11.py OUT.jsonl"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-homecut-why"))
sys.path.insert(0, HERE)
import go_home  # noqa: E402
import games_v11  # noqa: E402


def main():
    G = [g for g in games_v11.games() if g["version"] == 10 and g["map"] != "oresund"]
    with mp.Pool(2) as pool:
        res = pool.map(go_home.one, G, chunksize=1)
    with open(sys.argv[1], "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    print("games %d, refused %d, with a departure %d" % (len(G), sum(1 for x in res if "refused" in x),
                                                        sum(1 for x in res if x.get("deps"))))


if __name__ == "__main__":
    main()
