"""Count distinct stack ids seen on the victim's conveyor (3,1), the thief slot (4,0) and the thief sink (17,0).
usage: analyze.py <stderr file>. Steal phase = rounds after the first round an enemy building is seen on (4,0)."""
import re, sys
ours, ours2, enemy, sink = {}, {}, {}, {}
first_enemy = None
harv_round = None
for line in open(sys.argv[1]):
    m = re.match(r"F5 r=(\d+) role=(\S+) id=\d+ OBS (.*)", line)
    if not m:
        continue
    r, role, rest = int(m.group(1)), m.group(2), m.group(3)
    kv = dict(x.split("=", 1) for x in rest.split())
    if role.startswith("victim"):
        if kv["harv"] == "HARVESTER" and harv_round is None:
            harv_round = r
        if kv["enemy"].startswith("CONVEYOR:enemy") and first_enemy is None:
            first_enemy = r
        for k, dct in (("ours", ours), ("ours2", ours2), ("enemy", enemy)):
            s = kv.get(k, "nob").split(":")[-1]
            if s not in ("None", "nob", "nv"):
                dct.setdefault(s, r)
    else:
        s = kv["sink"].split(":")[-1]
        if s not in ("None", "nob", "nv"):
            sink.setdefault(s, r)
fe = first_enemy if first_enemy is not None else 10 ** 9
def cnt(d, lo, hi):
    return sum(1 for r in d.values() if lo <= r < hi)
last = max(list(ours.values()) + list(enemy.values()) + [0])
print("harvester first seen round", harv_round, "; enemy conveyor on (4,0) first seen round", first_enemy)
print("pre-steal  rounds [0,%s): ours=%d enemy=%d" % (fe, cnt(ours, 0, fe), cnt(enemy, 0, fe)))
print("steal      rounds [%s,%d]: ours=%d ours2(4,2)=%d enemy=%d" % (fe, last, cnt(ours, fe, 10**9), cnt(ours2, fe, 10**9), cnt(enemy, fe, 10**9)))
print("pre-steal ours2(4,2)=%d" % cnt(ours2, 0, fe))
print("distinct stacks reaching thief sink (17,0):", len(sink))
both = set(ours) & set(enemy)
print("stack ids seen on both (3,1) and (4,0):", len(both))
er = sorted(enemy.values())
print("first enemy stack rounds:", er[:12])
orr = sorted(r for r in ours.values() if r >= fe)
print("first ours stack rounds in steal phase:", orr[:12])
