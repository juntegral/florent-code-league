"""v89: what each of our builders built in a round window (build_action joined to place by round and tile), and the
marks (stdout) each printed there, for one replay and seat.
  python3 -I who89.py REPLAY SEAT R0 R1"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

rep, us, r0, r1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
d = decode.decode(rep, with_entities=True)
placed = {}
for e in d["events"]:
    if e[1] == "place" and e[3] == us:
        placed[(e[0], e[5], e[6])] = e[4]
by = collections.defaultdict(list)
for e in d["events"]:
    if e[1] == "build_action" and e[3] == us and r0 <= e[0] <= r1:
        by[e[2]].append("r%d %s %d,%d" % (e[0], placed.get((e[0], e[4], e[5]), "?")[:4], e[4], e[5]))
o = decode.overlays(rep)
marks = collections.defaultdict(list)
for r, uid, text in o["stdout"]:
    if o["team"].get(uid) == us and r0 <= r <= r1:
        for ln in text.splitlines():
            if "mapid" not in ln:
                marks[uid].append("r%d %s" % (r, " ".join(ln.split()[1:4])))
for b in sorted(set(by) | set(marks)):
    print("u%s builds(%d): %s" % (b, len(by[b]), "; ".join(by[b][:40])))
    if marks[b]:
        print("    marks: %s" % "; ".join(marks[b][:12]))
