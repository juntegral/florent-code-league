#!/usr/bin/env python3
"""Summary of rungames15.py rows of the safety runs: games, failed runs, tracebacks, stdout errors, caught exceptions of
our units (V3 report lines), timed-out turns, the max unit-turn time of our side (replay exec time, us) per entry.
  python3 -I safety_sum.py ROWS.jsonl..."""
import collections
import json
import sys


def main():
    rows = [json.loads(ln) for f in sys.argv[1:] for ln in open(f)]
    by = collections.defaultdict(lambda: collections.Counter())
    mx = collections.defaultdict(int)
    worst = (0, None)
    for r in rows:
        seat = "A" if "/v15/" in r["a"] else "B"
        ent = (r["a"] if seat == "A" else r["b"]).split("/")[-1]
        c = by[ent]
        c["games"] += 1
        c["exit!=0"] += r["exit"] != 0
        c["traceback"] += bool(r.get("stderr_tb"))
        rp = r.get("replay") or {}
        c["stdout_errors"] += rp.get("stdout_errors", 0)
        c["caught_errors"] += (r.get("caught_errors") or {}).get(seat, 0)
        c["tle_turns"] += sum((rp.get("tle_turns") or {}).values())
        us = (rp.get("max_exec_us") or {}).get(seat, 0)
        mx[ent] = max(mx[ent], us)
        if us > worst[0]:
            worst = (us, "%s seat %s vs %s %s" % (ent, seat, (r["b"] if seat == "A" else r["a"]).split("/")[-1], r["map"]))
    tot = collections.Counter()
    for ent in sorted(by):
        c = by[ent]
        tot.update(c)
        print("%-20s games %3d  exit!=0 %d  traceback %d  stdout_err %d  caught %d  tle_turns %d  max_unit_turn_us %d" % (
            ent, c["games"], c["exit!=0"], c["traceback"], c["stdout_errors"], c["caught_errors"], c["tle_turns"],
            mx[ent]))
    print("TOTAL games %d  exit!=0 %d  traceback %d  stdout_err %d  caught %d  tle_turns %d  max_unit_turn_us %d (%s)" % (
        tot["games"], tot["exit!=0"], tot["traceback"], tot["stdout_errors"], tot["caught_errors"], tot["tle_turns"],
        worst[0], worst[1]))


if __name__ == "__main__":
    main()
