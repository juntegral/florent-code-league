"""Builder 4's end walk on varanger seat B: every monotone 20-step path (west / north) from (27,35) at r975 to (15,27) at
r995 over passable tiles (no wall, no harvester), with the removals it can make on the way: at round t a building
beside it whose last stack that reaches the core left it before t (trace.py's last_useful < t; destroy() is free and
uses no cooldown, R-DES-01), never the tile it stands on. Cost model (scale points: conveyor / splitter 1, harvester 5,
builder 20; doc 1334): builder 3's pulse at round u (976-995) costs floor((S_u - 5) / 5) with S_u = 362 - removals made
before u; builder 4's three end harvesters (r996 / r997 / r999, after builder 3's death and its (27,33) removal at r996)
cost floor(S / 5) at S = 341 - removals, then +5 each. Prints the paths that spend least (and TF's path for reference).
  python3 -I walks.py TRACE.txt"""
import itertools, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bots", "v15"))
from enddump_data import BOARD  # noqa: E402

w, h, t = BOARD["varanger"]
L, KIND = {}, {}
for line in open(sys.argv[1]):
    m = re.match(r"\((\d+), (\d+)\)\s+(\w+)\s+last_useful\s+(-?\d+)", line)
    if m:
        p = (int(m.group(1)), int(m.group(2)))
        KIND[p], L[p] = m.group(3), int(m.group(4))


def passable(p):
    x, y = p
    return 0 <= x < w and 0 <= y < h and t[y * w + x] not in "15" and KIND.get(p) != "harvester"


def plan(path):
    """removals (round, tile) greedily as early as possible along the path, and the total spend"""
    done, rem = set(), []
    for k, p in enumerate(path):
        r = 975 + k
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (p[0] + d[0], p[1] + d[1])
            if q in KIND and KIND[q] != "harvester" and q not in done and L[q] < r and q not in path[k:k + 1]:
                # never remove a tile the walk still has to step on (it stays passable either way: removal is fine)
                done.add(q)
                rem.append((r, q))
    spend = 0
    for u in range(976, 996):
        s = 362 - sum(1 for r, _ in rem if r < u)
        spend += (s - 5) // 5
    s = 341 - len(rem)
    for _ in range(3):
        spend += s // 5
        s += 5
    return spend, rem


best = []
for west in itertools.combinations(range(20), 12):
    p, path, ok = (27, 35), [(27, 35)], True
    for i in range(20):
        p = (p[0] - 1, p[1]) if i in west else (p[0], p[1] - 1)
        if not passable(p):
            ok = False
            break
        path.append(p)
    if ok and path[-1] == (15, 27):
        sp, rem = plan(path)
        best.append((sp, -len(rem), path, rem))
best.sort()
TF = [(27, 35)] + [(x, 35) for x in range(26, 18, -1)] + [(19, 34), (19, 33), (19, 32), (19, 31), (19, 30), (18, 30),
                                                           (18, 29), (17, 29), (16, 29), (15, 29), (15, 28), (15, 27)]
sp, rem = plan(TF)
print("paths", len(best), "TF path spend", sp, "removals", rem)
for sp, n, path, rem in best[:8]:
    print(sp, -n, rem)
    print("   ", path)
