#!/usr/bin/env python3
"""The home at each departure (analysis definition of experiments/2026-11-21-homecut-why/go_home.py, unchanged) for the
v10 server games (version 9) of scene_server.games(), combat maps only (oresund: no strike).
  python3 -I experiments/2026-11-21-v10-server/go_home_v10.py OUT.jsonl"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-homecut-why"))
sys.path.insert(0, HERE)
import go_home  # noqa: E402
import scene_server  # noqa: E402


def main():
    G = [g for g in scene_server.games() if g["version"] == 9 and g["map"] != "oresund"]
    with mp.Pool(2) as pool:
        res = pool.map(go_home.one, G, chunksize=1)
    with open(sys.argv[1], "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    print("games %d, refused %d, with a departure %d" % (len(G), sum(1 for x in res if "refused" in x),
                                                        sum(1 for x in res if x.get("deps"))))


if __name__ == "__main__":
    main()
