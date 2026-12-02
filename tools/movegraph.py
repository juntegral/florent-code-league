#!/usr/bin/env python3
"""v131 movement graph (docs/build-v131-movegraph-2026-12-02.md; user idea docs/RULINGS.md 2026-12-02 00:3x UTC).

Every bot-standable tile of a rotation map is a node; edges carry a cost (rounds, Ti):
  walk  u -> v   v a cardinal neighbour of u (builders move only N/E/S/W, florent-docs.md:990)      cost (1 round, 0 Ti)
  hop   u -> T   the builder on u builds a launcher on a cardinal neighbour L of u (builds go only on an orthogonal
                 neighbour, R-LAU / florent-docs.md:1774), the launcher does not act the round it is built (R-LAU-06),
                 the next round it picks the builder up (r^2 <= 2 of L: u is) and throws it to a standable tile T with
                 |L - T|^2 <= 26, measured from the launcher (florent-docs.md:1100); over a pit only when the pit is at
                 most PIT_CROSSABLE_TILES = 2 wide (florent-docs.md:833-835).                       cost (2 rounds, 1 launcher)
A launcher costs floor(20 x scale) Ti; with the launcher destroyed the turn it throws (TF's cadence, docs/build-v109-
raider-tempo-2026-12-01.md 1) every hop pays the same price, so Ti = hops x price and the Pareto front (rounds, Ti) of a
tile is, per hop budget k = 0..K, the fewest rounds with at most k hops.

Standable: terrain empty / Ti ore / Voltium ore and not a core's 2x2 footprint (walls, void and cores are not passable,
florent-docs.md:960-984). A launcher may stand on any standable tile (ore included: not checked in the engine, an
over-estimate of the hop's reach, read in the enemy's favour). Buildings are not in the static graph (mgraph.py corrects
the walk layer at run time).

Rounds R(src, t, k): from a builder standing on a tile of src and able to act, the fewest rounds until it stands on t
able to act; a builder born on round s (it first acts at s + 1) is first seen on t at round s + R.

Sources per map: c0 / c1 = the spawn ring of the map file's core 0 / 1 (the tiles 8-adjacent to the 2x2 footprint, the
core spawns on any, florent-docs.md:903); o<i> = the i-th ore cluster (8-connected ore tiles, sorted by the nearer core's
walking distance, then position) as a multi-source over its ore tiles; k<i> = choke tiles: tools/chokes.py when present
(not in this tree at v131), else the articulation points of the walk graph that separate the two spawn rings, the up to
CHOKES of them with the smallest |d(c0) - d(c1)| (the contested middle), each one source.

Planes per source (each W x H uint8, 255 = unreachable): rounds with at most k hops for k = 0..K, then rounds with any
number of hops (plane K + 1), then per lam in LAMS the (rounds, hops) of the route minimising rounds + hops x PRICE / lam
over any number of hops (Dijkstra; ties to fewer rounds).
Output: bots/v15/mgraph_d_<map>.py per map (B64 = base64(zlib(uint8 [src][plane][y * W + x]))) and
bots/v15/mgraph_data.py (the index: names, sizes, sources, hop budget). Standard library only.
  python3 -I tools/movegraph.py [--check] [--map NAME] [--table NAME]
--check: compute and print the sizes, write nothing. --table NAME: print walk / 1-hop / 4-hop reach of c0 and c1 on NAME."""
import base64
import glob
import os
import sys
import zlib
from collections import deque

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

K = 4               # hop budgets 0..K
THROW_R2 = 26       # launcher throw radius^2 (florent-docs.md:1100)
PIT_OK = 2          # PIT_CROSSABLE_TILES
HOP_ROUNDS = 2      # build (round t) + throw (round t + 1); the builder acts again at t + 2
CHOKES = 4          # at most this many choke sources per map
UNREACH = 255
# the weighted view (docs/build-v131-movegraph-2026-12-02.md 2.3): lam = Ti a round is worth, early / mid / late (the
# median income per round of 18 team-games, experiments/2026-12-02-v131-movegraph/lam.py); price = one launcher at the
# opening scale 1.2 (one builder spawned; local probe: scale 120.0, launcher 24 Ti)
LAMS = (4.3, 8.0, 11.4)
LAM_NAMES = ("early", "mid", "late")
PRICE = 24
CAP = 254
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)


class Grid:
    def __init__(self, name):
        m = mapcodec.read(os.path.join(ROOT, "maps", name + ".map26"))
        self.name = name
        self.W, self.H, self.rows, cores = board(m)
        self.cores = [(x, y) for _, x, y in sorted(cores)]
        p = m["pit"]
        self.pit = None
        if p and p["width"]:
            self.pit = ("x" if p["axis"] in (0, "x") else "y", p["at"], p["width"])
        W, H = self.W, self.H
        foot = set()
        for cx, cy in self.cores:
            for dx in (0, 1):
                for dy in (0, 1):
                    foot.add((cy + dy) * W + cx + dx)
        self.foot = foot
        self.ok = [self.rows[v // W][v % W] in (0, 2, 4) and v not in foot for v in range(W * H)]

    def side(self, v):
        """-1 / +1: the side of the pit of tile v (0 on a whole board)."""
        if self.pit is None:
            return 0
        ax, at, _ = self.pit
        c = v % self.W if ax == "x" else v // self.W
        return -1 if c < at else 1

    def nbrs4(self, v):
        W, H = self.W, self.H
        x, y = v % W, v // W
        for dx, dy in N4:
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H:
                u = ny * W + nx
                if self.ok[u]:
                    yield u

    def ring(self, ci):
        W, H = self.W, self.H
        cx, cy = self.cores[ci]
        out = set()
        for fx in (cx, cx + 1):
            for fy in (cy, cy + 1):
                for dx, dy in N8:
                    x, y = fx + dx, fy + dy
                    if 0 <= x < W and 0 <= y < H and self.ok[y * W + x]:
                        out.add(y * W + x)
        return sorted(out)

    def hops(self):
        """hop[u] = sorted landing tiles of a hop from builder tile u (union over its launcher tiles L)."""
        W, H = self.W, self.H
        cross = self.pit is None or self.pit[2] <= PIT_OK
        disc = {}
        for L in range(W * H):
            if not self.ok[L]:
                continue
            lx, ly = L % W, L // W
            sl = self.side(L)
            out = []
            for dy in range(-5, 6):
                for dx in range(-5, 6):
                    if dx * dx + dy * dy > THROW_R2 or (dx == 0 and dy == 0):
                        continue
                    x, y = lx + dx, ly + dy
                    if not (0 <= x < W and 0 <= y < H):
                        continue
                    t = y * W + x
                    if not self.ok[t]:
                        continue
                    if not cross and self.side(t) != sl:
                        continue
                    out.append(t)
            disc[L] = out
        hop = {}
        for u in range(W * H):
            if not self.ok[u]:
                continue
            s = set()
            for L in self.nbrs4(u):
                s.update(disc[L])
            s.discard(u)
            hop[u] = sorted(s)
        return hop


DN = 40     # the side of the DISC1 offset table


def disc1():
    """DISC1 (bytes as a tuple of ints): the Manhattan distance from offset (dx, dy) to the throw disc of a launcher."""
    pts = [(x, y) for x in range(-5, 6) for y in range(-5, 6) if x * x + y * y <= THROW_R2]
    return tuple(min(abs(dx - x) + abs(dy - y) for x, y in pts) for dy in range(DN) for dx in range(DN))


def walk_from(g, starts):
    """Dial's buckets over the walk edges from {tile: start rounds}."""
    INF = 10 ** 9
    d = [INF] * (g.W * g.H)
    buckets = {}
    for t, r in starts.items():
        if r < d[t]:
            d[t] = r
            buckets.setdefault(r, []).append(t)
    if not buckets:
        return d
    r = min(buckets)
    top = max(buckets)
    while r <= top:
        for u in buckets.pop(r, ()):
            if d[u] != r:
                continue
            for v in g.nbrs4(u):
                if r + 1 < d[v]:
                    d[v] = r + 1
                    buckets.setdefault(r + 1, []).append(v)
                    if r + 1 > top:
                        top = r + 1
        r += 1
    return d


def layers(g, hop, src, n=K):
    """[d_0, ..., d_n]: d_k[t] = fewest rounds from src (tiles, start 0) to t with at most k hops."""
    out = [walk_from(g, {t: 0 for t in src})]
    INF = 10 ** 9
    for _ in range(n):
        prev = out[-1]
        st = {t: prev[t] for t in range(len(prev)) if prev[t] < INF}
        for u, du in list(st.items()):
            c = du + HOP_ROUNDS
            for t in hop[u]:
                if c < st.get(t, INF):
                    st[t] = c
        out.append(walk_from(g, st))
    return out


def unlimited(g, hop, src, ls):
    """Fewest rounds with any number of hops: the layers continued until they stop changing (at most 60)."""
    INF = 10 ** 9
    prev = ls[-1]
    for _ in range(60):
        st = {t: prev[t] for t in range(len(prev)) if prev[t] < INF}
        for u, du in list(st.items()):
            c = du + HOP_ROUNDS
            for t in hop[u]:
                if c < st.get(t, INF):
                    st[t] = c
        nxt = walk_from(g, st)
        if nxt == prev:
            return prev
        prev = nxt
    return prev


def weighted(g, hop, src, w_hop):
    """Dijkstra on weight = rounds + hops x price / lam (w_hop = HOP_ROUNDS + price / lam), any number of hops:
    (rounds, hops) of the cheapest route per tile (ties: fewer rounds), INF when unreachable."""
    import heapq
    INF = 10 ** 9
    n = g.W * g.H
    best = [None] * n
    pq = [(0.0, 0, 0, t) for t in src]
    heapq.heapify(pq)
    while pq:
        w, r, k, u = heapq.heappop(pq)
        if best[u] is not None:
            continue
        best[u] = (r, k)
        for v in g.nbrs4(u):
            if best[v] is None:
                heapq.heappush(pq, (w + 1, r + 1, k, v))
        for v in hop[u]:
            if best[v] is None:
                heapq.heappush(pq, (w + w_hop, r + HOP_ROUNDS, k + 1, v))
    return [(INF, INF) if b is None else b for b in best]


def clusters(g):
    W, H = g.W, g.H
    seen = set()
    out = []
    for v in range(W * H):
        if v in seen or g.rows[v // W][v % W] not in (2, 4):
            continue
        comp, q = [], [v]
        seen.add(v)
        while q:
            u = q.pop()
            comp.append(u)
            x, y = u % W, u // W
            for dx, dy in N8:
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H:
                    w = ny * W + nx
                    if w not in seen and g.rows[ny][nx] in (2, 4) and w not in g.foot:
                        seen.add(w)
                        q.append(w)
        out.append(sorted(comp))
    return out


def mincut(g, src, dst):
    """A minimum vertex cut between tile sets src and dst (unit node capacities, node splitting, Edmonds-Karp) and the
    two extreme ones: (cut nearest src, cut nearest dst), each a sorted tile list; None when the sets touch."""
    n = g.W * g.H
    S, T = 2 * n, 2 * n + 1
    cap = {}
    adj = [[] for _ in range(2 * n + 2)]

    def edge(a, b, c):
        if (a, b) not in cap:
            adj[a].append(b)
            adj[b].append(a)
            cap[(a, b)] = 0
            cap.setdefault((b, a), 0)
        cap[(a, b)] += c
    BIG = 10 ** 6
    srcs, dsts = set(src), set(dst)
    for v in range(n):
        if not g.ok[v]:
            continue
        edge(2 * v, 2 * v + 1, BIG if (v in srcs or v in dsts) else 1)
        for u in g.nbrs4(v):
            edge(2 * v + 1, 2 * u, BIG)
    for v in srcs:
        edge(S, 2 * v, BIG)
    for v in dsts:
        edge(2 * v + 1, T, BIG)
    flow = 0
    while True:
        par = {S: None}
        q = deque([S])
        while q and T not in par:
            a = q.popleft()
            for b in adj[a]:
                if b not in par and cap[(a, b)] > 0:
                    par[b] = a
                    q.append(b)
        if T not in par:
            break
        b = T
        while par[b] is not None:
            a = par[b]
            cap[(a, b)] -= 1
            cap[(b, a)] += 1
            b = a
        flow += 1
        if flow > 64:
            return None

    def side(start, fwd):
        seen = {start}
        q = deque([start])
        while q:
            a = q.popleft()
            for b in adj[a]:
                c = cap[(a, b)] if fwd else cap[(b, a)]
                if b not in seen and c > 0:
                    seen.add(b)
                    q.append(b)
        return seen
    rs = side(S, True)
    near_s = sorted(v for v in range(n) if g.ok[v] and 2 * v in rs and 2 * v + 1 not in rs)
    rt = side(T, False)
    near_t = sorted(v for v in range(n) if g.ok[v] and 2 * v + 1 in rt and 2 * v not in rt)
    return near_s, near_t


def chokes(g, d0, d1, ring0, ring1):
    """Choke tiles: tools/chokes.py's when present, else the minimum vertex cuts between the two spawn rings (the one
    nearest each core) when such a cut has at most CHOKES tiles (whole boards only; a pit map's crossing is the throw)."""
    try:
        import chokes as CH  # noqa: F401  (tools/chokes.py, built in parallel; its API is not known at v131)
        fn = getattr(CH, "chokes_for", None)
        if fn is not None:
            got = fn(g.name)
            if got:     # v129: an empty list (no choke tile on that map) falls back to the min cut below
                return [y * g.W + x for x, y in got][:2 * CHOKES], "tools/chokes.py"
    except ImportError:
        pass
    if g.pit is not None:
        return [], "none (pit)"
    cuts = mincut(g, ring0, ring1)
    if cuts is None:
        return [], "none"
    out = []
    for c in cuts:
        if 0 < len(c) <= CHOKES:
            for a in c:
                if a not in out:
                    out.append(a)
    return out, "mincut %d" % len(cuts[0])


def build(name):
    g = Grid(name)
    hop = g.hops()
    srcs = []
    for ci in (0, 1):
        srcs.append(("c%d" % ci, g.ring(ci)))
    INF = 10 ** 9
    base0 = walk_from(g, {t: 0 for t in srcs[0][1]})
    base1 = walk_from(g, {t: 0 for t in srcs[1][1]})
    cl = clusters(g)
    cl.sort(key=lambda c: (min(min(base0[t], base1[t]) for t in c), c[0]))
    for i, c in enumerate(cl):
        srcs.append(("o%d" % i, c))
    ch, how = chokes(g, base0, base1, srcs[0][1], srcs[1][1])
    for i, a in enumerate(ch):
        srcs.append(("k%d" % i, [a]))
    tab = bytearray()
    lay = {}
    for sname, tiles in srcs:
        ls = layers(g, hop, tiles)
        ls.append(unlimited(g, hop, tiles, ls))
        lay[sname] = ls
        for d in ls:
            tab.extend(UNREACH if x >= INF else min(x, CAP) for x in d)
        for lam in LAMS:
            wd = weighted(g, hop, tiles, HOP_ROUNDS + PRICE / lam)
            tab.extend(UNREACH if r >= INF else min(r, CAP) for r, _ in wd)
            tab.extend(UNREACH if r >= INF else min(k, CAP) for r, k in wd)
    blob = base64.b64encode(zlib.compress(bytes(tab), 9)).decode()
    return g, srcs, lay, blob, how


def table(g, lay):
    """Print the c0 / c1 walk, 1-hop and K-hop reach grids of one map."""
    W, H = g.W, g.H
    for s in ("c0", "c1"):
        for k in (0, 1, K):
            print("== %s %s k=%d (rounds; # wall/core, ' ' void)" % (g.name, s, k))
            d = lay[s][k]
            for y in range(H):
                row = []
                for x in range(W):
                    v = y * W + x
                    if not g.ok[v]:
                        row.append("  " + ("#" if g.rows[y][x] != 5 else " "))
                    else:
                        row.append("%3d" % d[v] if d[v] < 10 ** 9 else "  -")
                print("".join(row))


def main():
    args = sys.argv[1:]
    check = "--check" in args
    only = args[args.index("--map") + 1] if "--map" in args else None
    tname = args[args.index("--table") + 1] if "--table" in args else None
    names = sorted(os.path.basename(p)[:-6] for p in glob.glob(os.path.join(ROOT, "maps", "*.map26")))
    if only:
        names = [only]
    if tname:
        names = [tname]
    index = {}
    total = 0
    for name in names:
        g, srcs, lay, blob, how = build(name)
        if tname:
            table(g, lay)
            return 0
        INF = 10 ** 9
        far = max((x for x in lay["c0"][0] if x < INF), default=0)
        print("%-11s %dx%d pit=%s sources=%d (%s) chokes=%s blob=%d B walk-max(c0)=%d" % (
            name, g.W, g.H, g.pit, len(srcs), " ".join(s for s, _ in srcs), how, len(blob), far))
        total += len(blob)
        index[name] = (g.W, g.H, g.pit, tuple(g.cores), tuple((s, tuple(t)) for s, t in srcs))
        if not check:
            out = os.path.join(ROOT, "bots", "v15", "mgraph_d_%s.py" % name)
            with open(out, "w") as f:
                f.write('"""Generated by tools/movegraph.py (do not edit; docs/build-v131-movegraph-2026-12-02.md).\n'
                        'B64 = base64(zlib(uint8 [source][plane][y * W + x])), 255 = unreachable; planes: rounds with at\n'
                        'most k = 0..%d hops, any hops, then (rounds, hops) of the weighted route per lam in mgraph_data.LAMS."""\n\n'
                        % K)
                f.write("B64 = (\n")
                for i in range(0, len(blob), 100):
                    f.write("    %r\n" % blob[i:i + 100])
                f.write(")\n")
    print("total blob %d B" % total)
    if not check and not only:
        out = os.path.join(ROOT, "bots", "v15", "mgraph_data.py")
        with open(out, "w") as f:
            f.write('"""Generated by tools/movegraph.py (do not edit; docs/build-v131-movegraph-2026-12-02.md).\n'
                    'MAPS: name -> (width, height, pit (axis, at, width) or None, cores (top-left, map file order),\n'
                    '((source name, (tile index y * W + x, ...)), ...)). K: the largest hop budget; the tables are in\n'
                    'mgraph_d_<name>.py; LAMS / LAM_NAMES / PRICE: the lam values and launcher price of the weighted planes."""\n\n'
                    'K = %d\nHOP_ROUNDS = %d\nLAUNCHER_BASE = 20\nLAMS = %r\nLAM_NAMES = %r\nPRICE = %d\n\n'
                    % (K, HOP_ROUNDS, LAMS, LAM_NAMES, PRICE))
            f.write('# DISC1[dy * %d + dx] (dx, dy = |t - L| per axis, 0..%d): the fewest cardinal steps from offset (dx, dy) to a\n'
                    '# tile within r^2 %d of L (0 inside the throw disc); an offset beyond %d adds its excess (mgraph.hop1)\n'
                    'DISC1_N = %d\nDISC1 = %r\n\nMAPS = {\n' % (DN, DN - 1, THROW_R2, DN - 1, DN, disc1()))
            for name in sorted(index):
                f.write("    %r: %r,\n" % (name, index[name]))
            f.write("}\n")
        print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
