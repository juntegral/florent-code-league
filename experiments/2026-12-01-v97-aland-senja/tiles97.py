"""Where enemy builders step near our aland pocket / senja gaps, and which of those tiles our own buildings use.
Per (map, our seat): tiles within D (BFS steps) of a corridor tile, outside walls; for each, the number of LOST games
where an enemy builder stood there by r<=RMAX (and its median first round), and the number of ALL our games (v>=60)
where a building of ours stood there by r400.   python3 -I tiles97.py MAP SEAT [D] [RMAX]"""
import collections, json, os, sys, statistics, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loss  # noqa: E402

m, s = sys.argv[1], sys.argv[2]
D = int(sys.argv[3]) if len(sys.argv) > 3 else 4
RMAX = int(sys.argv[4]) if len(sys.argv) > 4 else 200
W = loss.walk(m)
src = set(loss.CORR[m][s])
dist = {t: 0 for t in src}
fr = list(src)
while fr:
    nf = []
    for (x, y) in fr:
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in W and n not in dist and dist[(x, y)] < D:
                dist[n] = dist[(x, y)] + 1
                nf.append(n)
    fr = nf
rows = [json.loads(l) for l in open(loss.ROOT + "/ops/scoreboard_rows.jsonl")]
seen = set()
enemy = collections.defaultdict(list)
ours = collections.Counter()
ng = nl = 0
for r in rows:
    if r.get("map") != m or r.get("seat") != s or (r.get("ver") or 0) < 60 or r["gid"] in seen:
        continue
    seen.add(r["gid"])
    d = loss.load(r)
    e = "B" if s == "A" else "A"
    ng += 1
    mine = set()
    for ev in d["events"]:
        if ev[1] == "place" and ev[3] == s and ev[0] <= 400 and ev[4] not in ("builder_bot", "mine") and (ev[5], ev[6]) in dist:
            mine.add((ev[5], ev[6]))
    ours.update(mine)
    if r["result"] != 0.0:
        continue
    nl += 1
    first = {}
    for lf in d["lifetimes"]:
        if lf["team"] != e or lf["kind"] != "builder_bot":
            continue
        for (R, x, y) in [[lf["born"], lf["x"], lf["y"]]] + lf.get("path", []):
            if R <= RMAX and (x, y) in dist and (x, y) not in first:
                first[(x, y)] = R
            elif (x, y) in dist and R <= RMAX:
                first[(x, y)] = min(first[(x, y)], R)
    for t, R in first.items():
        enemy[t].append((R, r["opp"][:4]))
print("%s %s: %d games, %d lost; tiles within %d steps of the crossing" % (m, s, ng, nl, D))
for t, v in sorted(enemy.items(), key=lambda kv: (-len(kv[1]), kv[0])):
    rs = [a for a, _ in v]
    print("  %-9s d%d  lost-games %2d  first r%3d med r%3d  ours %2d/%d  %s" % (t, dist[t], len(v), min(rs), statistics.median(rs),
          ours[t], ng, dict(collections.Counter(b for _, b in v))))
