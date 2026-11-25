#!/usr/bin/env python3
"""Every rerun game of rerun_s0.sh (both reruns, not deduplicated as identity15.py does) against its v14 twin of the
step 1-2 grid (experiments/2026-11-22-v15-step12/id_v14_s0.jsonl): first divergence (fidelity) and result.
  python3 -I rerun_s0_cmp.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
sys.path.insert(0, HERE)
from identity15 import who  # noqa: E402

v14 = {}
for ln in open(os.path.join(ROOT, "experiments/2026-11-22-v15-step12/id_v14_s0.jsonl")):
    r = json.loads(ln)
    v, ent, seat, opp = who(r)
    v14[(ent, seat, opp, r["map"], r["seed"])] = r
n = same = 0
for ln in open(os.path.join(HERE, "rerun_s0.jsonl")):
    r = json.loads(ln)
    v, ent, seat, opp = who(r)
    t = v14[(ent, seat, opp, r["map"], r["seed"])]
    f = branch.fidelity(t["replay_path"], r["replay_path"])
    ok = f["first_divergence"] is None and t["res"] == r["res"]
    n += 1
    same += ok
    print("%-14s seat %s %-18s %-20s first_div=%s %s" % (ent, seat, opp.split("/")[-1], r["map"], f["first_divergence"],
                                                         "SAME" if ok else "DIFF"))
print("rerun games %d, same as the v14 twin %d" % (n, same))
