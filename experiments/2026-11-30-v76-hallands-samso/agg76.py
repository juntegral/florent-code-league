"""v76 tally (run72.py lines): per (map, arm, opponent) the games of ARM, with seat, seed, W/L, Ti us/them (c<round> for a
core kill), our harvesters at r200 / r400 and the first land.mines mark; then the unsafe lines (Traceback, V3 errors,
over10, TLE, exit != 0).  python3 -I agg76.py ARM[,ARM] RES.jsonl [...]"""
import collections, json, sys
arms = set(sys.argv[1].split(","))
agg = collections.defaultdict(list)
bad = 0
n = 0
for f in sys.argv[2:]:
    for l in open(f):
        r = json.loads(l)
        n += 1
        if r.get("tb") or sum((r.get("err") or {}).values()) or r.get("tle") or sum((r.get("over10") or {}).values()) \
                or r.get("exit") or "winner" not in r:
            bad += 1
            print("BAD", r["map"], r["seed"], r["A"], r["B"], r.get("tb"), r.get("err"), r.get("tle"), r.get("over10"),
                  r.get("exit"))
            if "winner" not in r:
                continue
        for us in "AB":
            th = "B" if us == "A" else "A"
            if r[us] in arms and (r[th] not in arms or us == "A"):
                cp = r.get("cp" + us) or [[0, 0]] * 3
                lm = r.get("m" + us) or {}
                lmr = min([v for k, v in lm.items() if k.startswith("land.mines mine")] or [0])
                agg[(r["map"], r[us], r[th])].append(
                    "%s%ss%s:%d/%d%s h%d/%d%s" % ("W" if r["winner"] == us else "L", us, r["seed"], r["ti" + us], r["ti" + th],
                                                 "" if r["cond"].startswith("tita") else "c%d" % r["turns"], cp[0][1],
                                                 cp[1][1], " m%d" % lmr if lmr else ""))
for k, v in sorted(agg.items()):
    print("%-9s %-7s v %-11s %d/%d  %s" % (k[0], k[1], k[2], sum(x[0] == "W" for x in v), len(v), " | ".join(v)))
print("games", n, "bad", bad)
