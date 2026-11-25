#!/usr/bin/env python3
"""The differing claim-stage X pair and its reruns (rerun_x.sh): first divergence (tools/replay/branch.py fidelity) of
each game against the v14 game of the grid (id_claim_X_v14_s0.jsonl, fano, siege_drain, seat A).
  python3 -I rerun_x_cmp.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import branch  # noqa: E402


def pick(f):
    return [r for r in map(json.loads, open(os.path.join(HERE, f)))
            if r["map"] == "fano" and r["a"].endswith("/id_X_s0.py") and "siege_drain" in r["b"]]


ref = pick("id_claim_X_v14_s0.jsonl")[0]
games = [("grid claim v15", pick("id_claim_X_v15_s0.jsonl")[0]), ("grid strike v15", pick("id_strike_X_v15_s0.jsonl")[0])]
games += [("rerun " + ("/".join(r["a"].split("/")[-3:-1])), r) for r in pick("rerun_x.jsonl")]
for name, r in games:
    f = branch.fidelity(ref["replay_path"], r["replay_path"])
    print("%-28s vs grid v14: first divergence %s, result same %s" % (name, f["first_divergence"], r["res"] == ref["res"]))
