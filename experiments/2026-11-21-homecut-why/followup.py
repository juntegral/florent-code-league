#!/usr/bin/env python3
"""Two reads of episodes.jsonl (observational; our heals in v4d come only from builder.py heal_adjacent, a builder
that happens to stand beside a hurt tile with nothing else done that turn, bots/v4d/builder.py:933-944, :1279-1280):
  1. HIT episodes: was the tile killed, by whether we healed it at least once (and by attackers in one round).
  2. HIT kills that cut harvesters: was the cut ever undone before our FIRE / the end, and was the tile rebuilt.
Usage: python3 -I experiments/2026-11-21-homecut-why/followup.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tables import group  # noqa: E402


def main():
    eps = [json.loads(l) for l in open(os.path.join(HERE, "episodes.jsonl"))]
    for grp in ("weak4_lost", "weak4_won", "5m_lev_won"):
        H = [o for o in eps if o["type"] == "HIT" and group(o) == grp]
        print("%s HIT episodes %d" % (grp, len(H)))
        for name, sel in (("healed >= 1", lambda o: o["heals"] > 0), ("not healed", lambda o: o["heals"] == 0)):
            for k, ks in (("1 hit/round", lambda o: o["max_per_round"] == 1), ("2+ hits/round", lambda o: o["max_per_round"] >= 2)):
                T = [o for o in H if sel(o) and ks(o)]
                print("   %-12s %-14s episodes %3d, tile killed %3d" % (name, k, len(T), sum(1 for o in T if o["killed"])))
        K = [o for o in H if o["killed"] and o["loss"]["drop"] > 0]
        print("   cutting kills %d: cut undone %d (restore rounds: <= 10 %d, 11-50 %d, > 50 %d), never %d; the tile rebuilt by us %d" % (
            len(K), sum(1 for o in K if o["loss"]["restore"] is not None),
            sum(1 for o in K if o["loss"]["restore"] is not None and o["loss"]["restore"] <= 10),
            sum(1 for o in K if o["loss"]["restore"] is not None and 10 < o["loss"]["restore"] <= 50),
            sum(1 for o in K if o["loss"]["restore"] is not None and o["loss"]["restore"] > 50),
            sum(1 for o in K if o["loss"]["restore"] is None), sum(1 for o in K if o["loss"]["rebuilt_after"] is not None)))


if __name__ == "__main__":
    main()
