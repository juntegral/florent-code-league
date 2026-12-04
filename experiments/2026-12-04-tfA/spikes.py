"""Enemy spikes (place / remove rounds, tile) and our spikes, up to a round, with the header cores.
  python3 -I spikes.py REPLAY LAST"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
p = sys.argv[1]; last = int(sys.argv[2])
us = os.path.basename(p)[:-4].split("_")[-1]; th = "B" if us == "A" else "A"
d = D.decode(p)
print("==", os.path.basename(p), d["header"]["width"], d["header"]["height"], "cores", d["header"]["cores"])
life = {}
for e in d["events"]:
    if e[0] > last: break
    if e[1] in ("place", "remove") and e[4] in ("spike",):
        k = (e[3], e[5], e[6])
        if e[1] == "place": life.setdefault(k, []).append([e[0], None])
        elif k in life and life[k][-1][1] is None: life[k][-1][1] = e[0]
for (side, x, y), ls in sorted(life.items(), key=lambda kv: kv[1][0][0]):
    print("  %s spike (%d,%d) %s" % ("THEM" if side == th else "us  ", x, y, " ".join("%s-%s" % (a, b if b is not None else "") for a, b in ls)))
