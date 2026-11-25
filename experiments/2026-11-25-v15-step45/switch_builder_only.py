#!/usr/bin/env python3
"""Why the core's `alert` DL line was added in the seeding step: switch_div45.py's pairs again, the first in-vision DL
line taken from the builders' lines only (duel_spike, duel_stop; v14's SW stream had only these) and from the guard line.
  python3 -I switch_builder_only.py ON_ROWS OFF_ROWS"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import branch  # noqa: E402
import dl_decode  # noqa: E402
from switch_div45 import key  # noqa: E402

PARAMS = os.path.join(ROOT, "bots", "v15", "params.py")
on = {key(r, "id_DA_s9.py"): r for r in map(json.loads, open(sys.argv[1]))}
n = early = 0
for r in map(json.loads, open(sys.argv[2])):
    k = key(r, "id_Doff_s9.py")
    b = on[k]
    d = branch.fidelity(b["replay_path"], r["replay_path"])["first_divergence"]
    if d is None:
        continue
    lines = dl_decode.read(b["replay_path"], PARAMS, k[0])["lines"]
    fb = min((x["round"] for x in lines if x["decision"] == "line.duel" and x["method"] == "in_vision.clocked"
              and x["chosen"] != "alert"), default=None)
    n += 1
    early += fb is None or d < fb
    print("seat %s %-18s %-22s first_div=%s first builder in_vision DL=%s" % (k[0], k[1].split("/")[-1], k[2], d, fb))
print("diverging pairs %d; first divergence before the first builder in_vision line (or no such line) %d" % (n, early))
