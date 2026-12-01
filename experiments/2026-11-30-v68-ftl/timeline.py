"""One decoded game (cache made by losses.py): builds, deaths (with the shooter at the dead tile that round), core hits.
  python3 -I timeline.py MATCHPREFIX GAME R0 R1 [nobelts]"""
import glob, json, sys, collections
DEC = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v68/dec"
p = glob.glob("%s/%s*_game_%s.replay26.json" % (DEC, sys.argv[1], sys.argv[2]))[0]
r0, r1 = int(sys.argv[3]), int(sys.argv[4])
nob = len(sys.argv) > 5
d = json.load(open(p))
cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
print("cores", cores)
fires = collections.defaultdict(list)
for e in d["events"]:
    if e[1] == "fire":
        fires[(e[0], e[6], e[7])].append("%s%s(%d,%d)" % (e[2], e[3][:4], e[4], e[5]))
    if e[1] == "attack":
        fires[(e[0], e[6], e[7])].append("%sbot(%d,%d)" % (e[3], e[4], e[5]))
corehit = collections.Counter()
out = []
for e in d["events"]:
    if not r0 <= e[0] <= r1:
        continue
    if e[1] == "damage" and e[4] == "core":
        corehit[(e[3], tuple(fires.get((e[0], e[5], e[6]), ["?"])))] += 1
    if e[1] in ("place", "remove") and not (nob and e[4] == "conveyor"):
        s = "r%d %s %s %s(%d,%d)" % (e[0], "+" if e[1] == "place" else "-", e[3], e[4][:4], e[5], e[6])
        if e[1] == "remove":
            k = [f for rr in (e[0], e[0] - 1) for f in fires.get((rr, e[5], e[6]), [])]
            s += " by " + ",".join(sorted(set(k))) if k else ""
        out.append(s)
    if e[1] == "mine":
        out.append("r%d MINE at (%d,%d)" % (e[0], e[4], e[5]))
print(" | ".join(out))
print("core hits:", dict(corehit))
for k in (r0, (r0 + r1) // 2, r1):
    if k < len(d["rounds"]):
        x = d["rounds"][k]
        print("r%d" % k, {t: (x[t]["titanium"], x[t]["titanium_collected"], x[t]["voltium_collected"], x[t]["ammo"], x[t]["core_hp"], x[t]["kinds"]) for t in "AB"})
