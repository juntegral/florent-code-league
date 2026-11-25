"""Our side's max exec time per unit turn (replay result max_exec_us, decode.py) in the identity grids: per game, OFF
(id_mark) vs shadow ON (id_r3s) of this build, and the base (2273e11 id_mark). Machine numbers (local load; not a verdict).
  python3 -I experiments/2026-11-25-build-r3shadow/cpu.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, ent):
    out = {}
    for ln in open(os.path.join(HERE, "rows_%s.jsonl" % name)):
        r = json.loads(ln)
        for seat, me, opp in (("A", r["a"], r["b"]), ("B", r["b"], r["a"])):
            if me.endswith("/" + ent):
                out[(seat, opp.split("/")[-1], r["map"])] = r["replay"]["max_exec_us"][seat]
    return out


b = load("idbase", "id_mark.py")
o = load("idoff", "id_mark.py")
s = load("idr3s", "id_r3s.py")
d = sorted(((s[k] - o[k]), k) for k in o)
print("$ python3 -I experiments/2026-11-25-build-r3shadow/cpu.py")
print("games %d; our max us: base %d, off %d, shadow %d" % (len(o), max(b.values()), max(o.values()), max(s.values())))
print("shadow - off per game (us): min %d, median %d, max %d" % (d[0][0], d[len(d) // 2][0], d[-1][0]))
print("largest shadow - off:", d[-1])
print("smallest:", d[0])
