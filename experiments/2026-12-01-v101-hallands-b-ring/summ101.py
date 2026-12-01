"""v101 (copy of v94 summ94.py, + gate count): per cell (puppet slug, or map seat opponent) and arm: us W/n, per seed W/L with round / Ti, paired flips vs v75
(L->W, W->L), switch fires (games with a ring / icpt mark), errors (tb, tle, pup err).
  python3 -I summ94.py RES.jsonl ..."""
import collections
import json
import sys

rows = []
for f in sys.argv[1:]:
    for l in open(f):
        if l.strip():
            rows.append(json.loads(l))
cell = collections.defaultdict(dict)
for o in rows:
    j = o["job"].split()
    if j[0] == "pup":
        key, seed, arm = j[1], int(j[2]), j[3]
    else:
        key, seed, arm = "%s_%s_%s" % (j[4], j[1], j[2]), int(j[3]), j[5]
    cell[key].setdefault(arm, {})[seed] = o
bad = 0
for key in sorted(cell):
    base = cell[key].get("v75", {})
    for arm in sorted(cell[key], key=lambda a: (a != "v75", a)):
        g = cell[key][arm]
        s = []
        lw = wl = fired = gated = 0
        for sd in sorted(g):
            o = g[sd]
            if "err" in o:
                s.append("%d:ERR" % sd)
                bad += 1
                continue
            bad += o["tb"] + o["tle"]
            s.append("%d:%s%s%d/%d" % (sd, "W" if o["win"] else "L", "c" if o["cond"] == "core_destroyed" else "t",
                                       o["turns"], (o["ti_us"] or 0) // 10))
            fired += 1 if o["ring"] else 0
            gated += 1 if o.get("gate") else 0
            if arm != "v75" and sd in base and "win" in base[sd]:
                lw += base[sd]["win"] == 0 and o["win"] == 1
                wl += base[sd]["win"] == 1 and o["win"] == 0
        w = sum(o.get("win", 0) for o in g.values())
        extra = "" if arm == "v75" else " | L->W %d W->L %d" % (lw, wl)
        errs = sum(o.get("tb", 0) + o.get("tle", 0) + o.get("pup_err", 0) for o in g.values())
        print("%-26s %-6s %d/%d fired %d gate %d err %d%s | %s" % (key, arm, w, len(g), fired, gated, errs, extra, " ".join(s)))
print("errors (tb+tle+ERR):", bad)
