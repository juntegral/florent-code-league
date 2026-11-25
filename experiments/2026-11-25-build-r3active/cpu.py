"""Our side's max exec time per unit turn (replay result max_exec_us, decode.py) in the identity grids (cpu.soft_us 10^9,
--tle 0): base (177a62b id_mark), off (id_mark), shadow (id_r3s) and active R3 (id_r3a) of this build; per game active - off.
Machine numbers with local load mixed in (not a verdict). The upload-shaped numbers (soft_us 5000, --tle 10) are in
counts.md section 6.
  python3 -I experiments/2026-11-25-build-r3active/cpu.py"""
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
a = load("idr3a", "id_r3a.py")
d = sorted(((a[k] - o[k]), k) for k in o)
print("$ python3 -I experiments/2026-11-25-build-r3active/cpu.py")
print("games %d; our max us: base %d, off %d, shadow %d, active %d" % (len(o), max(b.values()), max(o.values()),
                                                                       max(s.values()), max(a.values())))
print("active - off per game (us): min %d, median %d, max %d" % (d[0][0], d[len(d) // 2][0], d[-1][0]))
print("largest active - off:", d[-1])
print("smallest:", d[0])
