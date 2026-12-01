#!/usr/bin/env python3
"""Events of the first rounds of one replay (place / build_action / stdout / move) with the unit's team, kind and birth
round: does a builder act on the round it is spawned?  python3 -I early.py REPLAY [LAST_ROUND]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

d = D.decode(sys.argv[1], with_entities=True)
last = int(sys.argv[2]) if len(sys.argv) > 2 else 1
ids = {l["id"]: (l["team"], l["kind"], l["born"], (l["x"], l["y"])) for l in d["lifetimes"]}
for e in d["events"]:
    if e[0] <= last and e[1] in ("stdout", "stdout_error", "place", "build_action"):
        print(e[:2], ids.get(e[2]), str(e[3:])[:140])
for l in d["lifetimes"]:
    if l["kind"] == "builder_bot" and l["born"] <= last:
        print("builder", l["team"], "born", l["born"], (l["x"], l["y"]), "path", l.get("path", [])[:3])
