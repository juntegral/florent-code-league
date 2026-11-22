#!/usr/bin/env python3
"""Compare the reruns of the differing nd2 pair (rerun_nd2_div.sh) with the first v14 and v15 games of that pair
(id_line_nd2_v1?_s0.jsonl): first divergence (tools/replay/branch.py fidelity) and the CLI results.
  python3 -I nd2_rerun_cmp.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import branch  # noqa: E402


def pick(f):
    for ln in open(os.path.join(HERE, f)):
        r = json.loads(ln)
        if "spike_raider" in r["a"] and r["map"] == "bank/b10_rot_30x20":
            yield r


games = [("v14 first", next(pick("id_line_nd2_v14_s0.jsonl"))), ("v15 first", next(pick("id_line_nd2_v15_s0.jsonl")))]
for k, r in enumerate(pick("nd2_rerun.jsonl")):
    games.append(("%s rerun %d" % (r["b"].split("/")[-2], k // 2 + 1), r))
ref = games[0][1]
for name, r in games:
    fid = branch.fidelity(ref["replay_path"], r["replay_path"])
    res = r["res"]
    print("%-14s vs v14 first: first_div=%s diff=%s  b_titanium=%s b_buildings=%s" % (
        name, fid["first_divergence"], (fid["diff"] or [])[:2], res["b_titanium"], res["b_buildings"]))
