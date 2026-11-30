#!/usr/bin/env python3
"""Evaluate edits of a seat order vs an idle opponent (Ti collected, stock, Tracebacks), both seats of DATA files.
Edits (repeatable): --dropconv K R  (drop builder K's conveyor / splitter builds after round R; K = -1: every builder)
                    --dropharv K R  (drop builder K's harvester builds after round R)
  python3 -I probe.py MAP BASE SCR DATA.py [DATA.py ...] [--dropconv K R] [--dropharv K R]"""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v62-race-opt"))
from evalsched import Evaluator, load_scheds  # noqa: E402
ap = argparse.ArgumentParser()
ap.add_argument("map")
ap.add_argument("base")
ap.add_argument("scr")
ap.add_argument("data", nargs="+")
ap.add_argument("--dropconv", nargs=2, type=int, action="append", default=[])
ap.add_argument("--dropharv", nargs=2, type=int, action="append", default=[])
a = ap.parse_args()
sc = load_scheds(os.path.join(ROOT, "bots", "v15", "race_sched_data.py"))
start = {}
for f in a.data:
    start.update(load_scheds(f)[a.map])
sc[a.map] = {**sc[a.map], **start}
ev = Evaluator(a.base, a.scr, sc)


def edit(seat):
    s = dict(seat, ops={k: list(v) for k, v in seat["ops"].items()})
    for kinds, lst in ((("conveyor", "splitter"), a.dropconv), (("harvester",), a.dropharv)):
        for K, R in lst:
            for k in s["ops"]:
                if K in (-1, k):
                    s["ops"][k] = [op for op in s["ops"][k] if not (op[0] == "b" and op[2] in kinds and op[1] > R)]
    return s


cands = []
for core, seat in sorted(start.items()):
    cands += [(a.map, core, seat), (a.map, core, edit(seat))]
for c, v in zip(cands, ev.run(cands)):
    print(c[1], "edited" if cands.index(c) % 2 else "as is ", v)
