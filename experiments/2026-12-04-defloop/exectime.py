"""Our bots' per-turn exec time (replay bot_output exec_time_us) over a set of local replays: turns, mean, p99, turns
over 8 ms and over the 10 ms limit (--tle 10). Compares builds run on the same maps under the same machine load.
  python3 -I exectime.py REPLAY...   (seat from the file name: <map>_<A|B>_<opp>_<seed>.r26)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode, read_replay  # noqa: E402


def main():
    allt = []
    for p in sys.argv[1:]:
        seat = os.path.basename(p).split("_")[-3]
        ids = {lf["id"] for lf in decode(p, with_entities=True)["lifetimes"] if lf["team"] == seat}
        ts = []
        for turn in read_replay(p).get("turns", []):
            for u in turn.get("updates", []):
                bo = u.get("bot_output")
                if bo and bo.get("id") in ids and bo.get("exec_time_us") is not None:
                    ts.append(bo["exec_time_us"])
        allt += ts
        if len(sys.argv) <= 6 and ts:
            ts.sort()
            print("%-28s turns %6d mean %5d p99 %6d >8ms %4d >10ms %4d" % (
                os.path.basename(p), len(ts), sum(ts) / len(ts), ts[int(len(ts) * .99)],
                sum(1 for x in ts if x > 8000), sum(1 for x in ts if x > 10000)))
    allt.sort()
    n = len(allt)
    print("ALL turns %d mean %.0f p99 %d p999 %d >8ms %d >10ms %d" % (
        n, sum(allt) / n, allt[int(n * .99)], allt[int(n * .999)], sum(1 for x in allt if x > 8000),
        sum(1 for x in allt if x > 10000)))


main()
