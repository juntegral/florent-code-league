#!/usr/bin/env python3
"""Server scenes of v11 (server submission version 10) for the BASE switches, with the detectors of the v10 verdict
unchanged: experiments/2026-11-21-v10-server/scene_server.py one() (= v10-local scene.analyze + the server extras), run on
the 42 candidate games of games_v11.games() (version 10). bots/v11/comms.py is identical to bots/v10/comms.py (diff -q), so
the store bits read by scene.py are the same. The baselines (v10 = version 9 band, v4d = version 5 band) are the rows of
experiments/2026-11-21-v10-server/scene_server.jsonl (same detectors, same opponent submissions).
  python3 -I experiments/2026-11-21-v11-server/scene_v11.py OUT.jsonl"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402  (puts the v10-server folder on sys.path)
import scene_server  # noqa: E402

scene_server.games = games_v11.games


def main():
    G = [g for g in games_v11.games() if g["version"] == 10]
    with mp.Pool(2) as pool:
        res = pool.map(scene_server.one, G, chunksize=1)
    with open(sys.argv[1], "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    bad = [x for x in res if "refused" in x or "error" in x]
    print("games %d (v11 = version 10), refused or error %d %s" % (len(G), len(bad), bad[:3]))


if __name__ == "__main__":
    main()
