"""edge110.py over the newest server losses per (map, our seat) of the eight target maps.
  python3 -I edgeall110.py REPLAYDIR K [MINVER]
Rows: ops/scoreboard_rows.jsonl, result 0, version >= MINVER (default 70), replay REPLAYDIR/<gid>.replay26 present; the K
newest per (map, seat). Prints one line per game and the sum per map / seat (rounds with an intruder, gap > 0, enemy
harmful builds near a critical tile while gap > 0 / <= 0)."""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import edge110  # noqa: E402

MAPS = ("sognefjord", "hallands", "samso", "fano", "heimaey", "andoya", "tjorn", "gotland")


def main():
    rd, k = sys.argv[1], int(sys.argv[2])
    mv = int(sys.argv[3]) if len(sys.argv) > 3 else 70
    by = defaultdict(list)
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        o = json.loads(line)
        if o.get("result") != 0 or o.get("map") not in MAPS or (o.get("version") or 0) < mv:
            continue
        p = os.path.join(rd, o["gid"] + ".replay26")
        if os.path.exists(p):
            by[(o["map"], o["seat"])].append((o["version"], o["gid"], o["opp"], p))
    tot = defaultdict(lambda: [0, 0, 0, 0, 0])
    for key in sorted(by):
        for (v, gid, opp, p) in sorted(by[key])[-k:]:
            try:
                _m, n_in, n_bad, _n3, first, bb, bo = edge110.one(key[1], p)
            except Exception as ex:  # noqa: BLE001
                print("skip", gid, str(ex)[:60])
                continue
            print("%-10s %s v%d %-14s %s in=%d gap>0=%d first=%s harm %d/%d" % (key[0], key[1], v, opp[:14], gid[:10], n_in,
                                                                                n_bad, first, bb, bo))
            t = tot[key]
            t[0] += 1
            t[1] += n_in
            t[2] += n_bad
            t[3] += bb
            t[4] += bo
    print("map seat games intruder_rounds gap>0 harm(gap>0) harm(gap<=0)")
    s = [0] * 5
    for key in sorted(tot):
        t = tot[key]
        print(key[0], key[1], *t)
        s = [a + b for a, b in zip(s, t)]
    print("ALL", *s)
    print("rounds with 2+ intruders each owning a threatened tile:", edge110.MULTI[0])


if __name__ == "__main__":
    main()
