"""Opening check for a run_set.py folder (user 2026-12-02 19:xx: home builders take the shortest path to our ores and
deliver in the fewest rounds; more hands when the ore is far).

  python3 -I experiments/2026-12-02-v16/opening.py OUT_DIR [--opp v75]

Per game (our seat): builder spawn rounds up to r60, harvester build rounds up to r60, first round our titanium
collected rises (first delivery), harvesters standing / Ti collected at r50 and r100, the walking distance (cardinal
BFS from the core ring over non-wall, non-pit tiles) to the 1st / 3rd / 5th nearest Ti ore on our half, and the same
numbers for the opponent."""
import glob
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

args = sys.argv[1:]
opp = args[args.index("--opp") + 1] if "--opp" in args else ""


def ore_dists(h, me, op):
    W, H, g = h["width"], h["height"], h["rows"]
    ct = {(me[0] + a, me[1] + b) for a in (0, 1) for b in (0, 1)}

    def d2(x, y, c):
        return min((x - c[0] - a) ** 2 + (y - c[1] - b) ** 2 for a in (0, 1) for b in (0, 1))
    dist = {}
    dq = deque()
    for (x, y) in ct:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (x + dx, y + dy)
            if v not in ct and 0 <= v[0] < W and 0 <= v[1] < H and g[v[1]][v[0]] in "024" and v not in dist:
                dist[v] = 1
                dq.append(v)
    while dq:
        u = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (u[0] + dx, u[1] + dy)
            if v in dist or v in ct or not (0 <= v[0] < W and 0 <= v[1] < H) or g[v[1]][v[0]] not in "024":
                continue
            dist[v] = dist[u] + 1
            dq.append(v)
    ds = sorted(dist[(x, y)] for y in range(H) for x in range(W)
                if g[y][x] == "2" and (x, y) in dist and d2(x, y, me) < d2(x, y, op))
    return [ds[i] if i < len(ds) else None for i in (0, 2, 4)]


tot = {"us": [0, 0, 0], "them": [0, 0, 0]}
n = 0
for f in sorted(glob.glob(os.path.join(args[0], "*%s_*.r26" % opp))):
    nm = os.path.basename(f)[:-4]
    seat = nm.split("_")[-3]
    th = "B" if seat == "A" else "A"
    d = decode.decode(f)
    h = d["header"]
    rs = d["rounds"]
    cores = {c["team"]: c["pos"] for c in h["cores"]}
    out = []
    for t, o in ((seat, th), (th, seat)):
        sp = [e[0] for e in d["events"] if e[1] == "place" and e[3] == t and e[4] == "builder_bot" and e[0] <= 60]
        hv = [e[0] for e in d["events"] if e[1] == "place" and e[3] == t and e[4] == "harvester" and e[0] <= 60]
        first = next((i for i, rr in enumerate(rs) if rr[t]["titanium_collected"] > 0), None)
        c50 = rs[min(50, len(rs) - 1)][t]
        c100 = rs[min(100, len(rs) - 1)][t]
        od = ore_dists(h, cores[t], cores[o])
        out.append("b%d@%s h@%s first=%s h50=%d c50=%d c100=%d ore=%s" % (
            len(sp), ",".join(map(str, sp)), ",".join(map(str, hv[:6])), first, c50["kinds"].get("harvester", 0),
            c50["titanium_collected"], c100["titanium_collected"], "/".join(str(x) for x in od)))
        k = "us" if t == seat else "them"
        tot[k][0] += first or 0
        tot[k][1] += c50["titanium_collected"]
        tot[k][2] += c100["titanium_collected"]
    n += 1
    print("%-28s %s || %s" % (nm, out[0], out[1]))
for k in tot:
    print("%s mean first delivery r%.1f, collected r50 %.0f, r100 %.0f (n=%d)" % (
        k, tot[k][0] / max(n, 1), tot[k][1] / max(n, 1), tot[k][2] / max(n, 1), n))
