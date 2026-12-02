#!/usr/bin/env python3
"""List the time-limit events of a replay with the unit that ran over (kind, birth round, birth tile).
  python3 -I tle143.py REPLAY"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

dd = D.decode(sys.argv[1], with_entities=True)
kind = {lf["id"]: (lf["team"], lf["kind"], lf["born"], lf["x"], lf["y"]) for lf in dd["lifetimes"]}
for e in dd["events"]:
    if e[1] == "tle":
        print(e, kind.get(e[2]))
