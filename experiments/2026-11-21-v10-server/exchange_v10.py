#!/usr/bin/env python3
"""Pressure episodes (experiments/2026-11-21-homecut-why/exchange.py one(), unchanged definitions) for the v10 server games
(version 9) of scene_server.games(), combat maps only, so that the section-8 baselines of
experiments/2026-11-21-homecut-selection/calc.py (computed on version 5) can be recounted on v10 with the same detector.
  python3 -I experiments/2026-11-21-v10-server/exchange_v10.py OUT.jsonl"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-homecut-why"))
sys.path.insert(0, HERE)
import exchange  # noqa: E402
import scene_server  # noqa: E402


def main():
    G = [g for g in scene_server.games() if g["version"] == 9 and g["map"] != "oresund"]
    with mp.Pool(2) as pool:
        res = pool.map(exchange.one, G, chunksize=1)
    n = 0
    with open(sys.argv[1], "w") as fh:
        for x in res:
            for o in x.get("episodes", []):
                fh.write(json.dumps(o, sort_keys=True) + "\n")
                n += 1
    print("games %d, refused %d, episodes %d" % (len(G), sum(1 for x in res if "refused" in x), n))


if __name__ == "__main__":
    main()
