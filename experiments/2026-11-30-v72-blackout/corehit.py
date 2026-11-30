"""What hit a core in a local replay: fire events aimed at the core's 2x2 block and builder attacks on it, by shooter.
  python3 -I corehit.py REPLAY TEAM"""
import collections, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
d = decode.decode(sys.argv[1])
tm = sys.argv[2]
c = [tuple(x["pos"]) for x in d["header"]["cores"] if x["team"] == tm][0]
blk = {(c[0] + i, c[1] + j) for i in (0, 1) for j in (0, 1)}
f = collections.Counter()
first = {}
for e in d["events"]:
    if e[1] == "fire" and (e[6], e[7]) in blk:
        k = (e[2], e[3], e[4], e[5])
    elif e[1] == "attack" and (e[6], e[7]) in blk:
        k = (e[3], "builder", e[4], e[5])
    else:
        continue
    f[k] += 1
    first.setdefault(k, e[0])
for k, n in f.most_common(12):
    print(k, n, "first r%d" % first[k])
print("cores", d["header"]["cores"], "result", d["result"].get("winner"), d["result"].get("win_condition"), d["result"].get("turns"))
