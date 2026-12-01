"""Static map classifier for the 15 rotation maps (docs/mapclass-2026-12-01.md).
python3 -I tools/mapclass.py   -> experiments/2026-12-01-mapclass/mapclass.json (+ prints a table)
Board = file rows with the pit's VOID columns put in (as tools/mapid_build.py). Passable = not WALL, not VOID (ore tiles
and core tiles are walkable); walking is 4-connected (bots/v15/mapmem.py nbrs). Throw range = GameConstants.PIT_CROSSABLE_TILES
(fcode _types.py = 2): a launcher throws over a VOID run of at most that many tiles. gap = the shortest straight (row/column)
run of VOID tiles between a tile reachable from core 0 and a tile reachable from core 1; wall_gap = same for any
non-passable run (wall or void, informational: walls are not pits). choke = min vertex cut (unit node capacities) between the cores."""
import collections, glob, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec as mc  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools"))
from mapid_build import board  # noqa: E402

try:
    sys.path.insert(0, os.path.join(ROOT, ".venv/lib/python3.13/site-packages"))
    from fcode._types import GameConstants
    THROW = GameConstants.PIT_CROSSABLE_TILES
except Exception:
    THROW = 2
CHOKE_MAX = 4  # min cut <= this -> walkable-choke
INF = 10 ** 9


def bfs(ok, w, h, srcs):
    d = {s: 0 for s in srcs}
    q = collections.deque(srcs)
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and ok(nx, ny) and (nx, ny) not in d:
                d[(nx, ny)] = d[(x, y)] + 1
                q.append((nx, ny))
    return d


def min_cut(ok, w, h, srcs, snks, cap=64):
    """Max flow with unit node capacities from srcs to snks (cores' own tiles are free), Edmonds-Karp, stops at cap."""
    free = set(srcs) | set(snks)
    def nid(x, y, o): return (y * w + x) * 2 + o
    adj = collections.defaultdict(dict)
    def add(a, b, c):
        adj[a][b] = adj[a].get(b, 0) + c
        adj[b].setdefault(a, 0)
    for y in range(h):
        for x in range(w):
            if not ok(x, y):
                continue
            add(nid(x, y, 0), nid(x, y, 1), cap if (x, y) in free else 1)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and ok(nx, ny):
                    add(nid(x, y, 1), nid(nx, ny, 0), cap)
    S, T = -1, -2
    for x, y in srcs: add(S, nid(x, y, 0), cap)
    for x, y in snks: add(nid(x, y, 1), T, cap)
    flow = 0
    while flow < cap:
        par = {S: None}
        q = collections.deque([S])
        while q and T not in par:
            a = q.popleft()
            for b, c in adj[a].items():
                if c > 0 and b not in par:
                    par[b] = a
                    q.append(b)
        if T not in par:
            break
        b = T
        while par[b] is not None:
            a = par[b]
            adj[a][b] -= 1
            adj[b][a] += 1
            b = a
        flow += 1
    return flow


def gaps(grid, w, h, ra, rb, voidonly):
    """Shortest run (tiles) of non-passable (void only, or any) tiles in a row/column between a tile in ra and one in rb."""
    best, where = INF, None
    lines = [[(x, y) for x in range(w)] for y in range(h)] + [[(x, y) for y in range(h)] for x in range(w)]
    for ln in lines:
        last, lastc = None, 0
        for i, p in enumerate(ln):
            if p in ra or p in rb:
                if last is not None and ((last in ra and p in rb) or (last in rb and p in ra)):
                    run = [grid[q[1]][q[0]] for q in ln[lastc + 1:i]]
                    if run and (not voidonly or all(t == mc.VOID for t in run)) and len(run) < best:
                        best, where = len(run), (last, p)
                last, lastc = p, i
            elif grid[p[1]][p[0]] not in (mc.WALL, mc.VOID):
                last = None  # passable but unreachable from either core: breaks the line
    return (best if best < INF else None), where


def analyse(name):
    m = mc.read(os.path.join(ROOT, "maps", name + ".map26"))
    w, h, g, cores = board(m)
    ok = lambda x, y: g[y][x] not in (mc.WALL, mc.VOID)
    cs = sorted(cores)
    c0, c1 = (cs[0][1], cs[0][2]), (cs[1][1], cs[1][2])
    foot = lambda c: [(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1) if 0 <= c[0] + dx < w and 0 <= c[1] + dy < h and ok(c[0] + dx, c[1] + dy)]
    d0, d1 = bfs(ok, w, h, foot(c0)), bfs(ok, w, h, foot(c1))
    walk = d0.get(c1)
    r = {"size": [w, h], "pit": m["pit"], "core0": list(c0), "core1": list(c1), "walk_dist": walk}
    r["throw_range"] = THROW
    gv, wv = gaps(g, w, h, set(d0), set(d1), True)
    ga, wa = gaps(g, w, h, set(d0), set(d1), False)
    r["pit_gap"], r["pit_gap_at"] = gv, wv
    r["any_gap"], r["any_gap_at"] = ga, wa
    r["throw_ok"] = gv is not None and gv <= THROW
    r["choke_cut"] = min_cut(ok, w, h, foot(c0), foot(c1)) if walk is not None else None
    ores = {"ti": [], "volt": []}
    for y in range(h):
        for x in range(w):
            k = {mc.TI: "ti", mc.VOLT: "volt"}.get(g[y][x])
            if k:
                ores[k].append((x, y))
    for k, lst in ores.items():
        a = [(d0.get(p, INF), d1.get(p, INF)) for p in lst]
        r[k] = {"total": len(lst),
                "side0": sum(1 for x, y in a if x < INF and x < y - 2), "side1": sum(1 for x, y in a if y < INF and y < x - 2),
                "central": sum(1 for x, y in a if x < INF and y < INF and abs(x - y) <= 2),
                "unreach_both": sum(1 for x, y in a if x == INF and y == INF),
                "nearest0": min((x for x, _ in a if x < INF), default=None), "nearest1": min((y for _, y in a if y < INF), default=None)}
    # sealed maps: walls/void split the sides, so use straight-line side by x/y nearest core for unreachable ores
    r["central_ore"] = r["ti"]["central"] + r["volt"]["central"]
    if walk is None:
        lab = "throw-only" if r["throw_ok"] else "sealed"
    elif r["choke_cut"] <= CHOKE_MAX:
        lab = "walkable-choke"
    else:
        lab = "walkable-open"
    r["class"] = lab
    r["flags"] = ["center-contest"] if r["central_ore"] else []
    return r


def main():
    names = sorted(os.path.basename(p)[:-6] for p in glob.glob(os.path.join(ROOT, "maps", "*.map26")))
    out = {n: analyse(n) for n in names}
    od = os.path.join(ROOT, "experiments", "2026-12-01-mapclass")
    os.makedirs(od, exist_ok=True)
    with open(os.path.join(od, "mapclass.json"), "w") as f:
        json.dump({"throw_range": THROW, "choke_max": CHOKE_MAX, "maps": out}, f, indent=1)
    for n, r in out.items():
        print("%-11s %-14s walk=%-5s pitgap=%-4s anygap=%-4s cut=%-4s ti=%s/%s/c%s v=%s/%s/c%s near=%s/%s %s" % (
            n, r["class"], r["walk_dist"], r["pit_gap"], r["any_gap"], r["choke_cut"], r["ti"]["side0"], r["ti"]["side1"],
            r["ti"]["central"], r["volt"]["side0"], r["volt"]["side1"], r["volt"]["central"], r["ti"]["nearest0"],
            r["volt"]["nearest0"], r["flags"]))


if __name__ == "__main__":
    main()
