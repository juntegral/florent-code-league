"""Debug-copy check (RAID.tie marks from a scratch copy of the bot that prints every near-tie at a pick): the true-board
(cut, stall) of every tied spot (reroute_check.judge), next to what the raider's memory gave.
  python3 -I tie_truth.py REPLAY..."""
import ast
import os
import re
import sys

sys.argv, files = sys.argv[:1], sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reroute_check as rc  # noqa: E402

PAT = re.compile(r"DL (\d+) \d+ RAID\.tie @\S+ (\d+) (\[.*\])")
for p in files:
    seat = os.path.basename(p).split("_")[-3]
    th = "B" if seat == "A" else "A"
    d = rc.decode(p, with_entities=True)
    for r, ln in rc.dl_lines(p, seat, d["lifetimes"]):
        mm = PAT.search(ln)
        if not mm:
            continue
        r = int(mm.group(1))
        for (xy, sc, k) in ast.literal_eval(mm.group(3)):
            print(os.path.basename(p), "r%d" % r, xy, "score", sc, "bot stall/cut", k, "true stall/cut", rc.judge(d, r, xy, th))
