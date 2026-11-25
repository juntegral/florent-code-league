#!/usr/bin/env python3
"""SHIP3 (rng.seed id, rng.yield id: the default) after the seeding step against v14: the seed test's control games
(v15 id_base_s9 vs early_sentinel, seat A, seed 1 and 1b, --tle 10; seed_work) against the step 1-2 v14 games of the same
entry, opponent, map, seat and seed (experiments/2026-11-22-v15-step12/id_v14_s9.jsonl, --tle 0, no turn was cut).
  python3 -I ship3_after_seed.py WORK_DIR"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402

v14 = {}
for ln in open(os.path.join(ROOT, "experiments/2026-11-22-v15-step12/id_v14_s9.jsonl")):
    r = json.loads(ln)
    if r["a"].endswith("v14/id_base_s9.py") and "early_sentinel" in r["b"] and r["seed"] == 1:
        v14[r["map"]] = r
n = same = 0
for mp in ("senja", "fano", "dovre", "hallands"):
    for sd in ("1", "1b"):
        p = os.path.join(sys.argv[1], "ship3_%s_%s.replay26" % (mp, sd))
        f = branch.fidelity(v14[mp]["replay_path"], p)
        ok = f["first_divergence"] is None and f["rounds_server"] == f["rounds_local"]
        n += 1
        same += ok
        print("%-9s seed %-2s first divergence %s rounds %d/%d %s" % (mp, sd, f["first_divergence"], f["rounds_server"],
                                                                     f["rounds_local"], "SAME" if ok else "DIFF"))
print("SHIP3 after the seeding step = v14: %d / %d" % (same, n))
