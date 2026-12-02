"""Group the ores by exact set partition (docs/build-own-econ-plan-2026-12-02.md 3.1절).

Route cost of a group on an inlet ~ the shortest chain inlet -> beside ore a -> beside ore b ... (best visiting order)
with BFS distances on the bare map (ore tiles not walkable for a route), precomputed from every inlet and every tile
beside an ore. Candidate groups: every set of <= CAP ores whose spread (largest pairwise step distance) is at most
SPREAD. Then a branch and bound picks disjoint groups with distinct inlets covering every ore, least total cost.
The routes are then laid for real (routes.Router.build) in the routing order that gives the fewest tiles."""
import itertools
from collections import deque

from board import N4


def bfs_map(router, src):
    dist = {src: 0}
    q = deque([src])
    while q:
        t = q.popleft()
        for dx, dy in N4:
            u = (t[0] + dx, t[1] + dy)
            if u in dist or u in router.ore_set or not router.ok_tile(u, ()):
                continue
            dist[u] = dist[t] + 1
            q.append(u)
    return dist


class Partitioner:
    def __init__(self, router, pulse, spread=14, cap=4):
        self.ro = router
        self.pulse = pulse
        self.ores = [o for o in router.ores if o != pulse]
        self.cap = cap
        self.spread = spread
        self.side = {o: [(o[0] + dx, o[1] + dy) for dx, dy in N4 if router.ok_tile((o[0] + dx, o[1] + dy), ())
                         and (o[0] + dx, o[1] + dy) not in router.ore_set] for o in router.ores}
        srcs = set(router.inl) | set(t for o in router.ores for t in self.side[o])
        self.dm = {s: bfs_map(router, s) for s in srcs}

    def d_set(self, a_tiles, b_tiles):
        best = 10 ** 6
        for a in a_tiles:
            m = self.dm[a]
            for b in b_tiles:
                v = m.get(b)
                if v is not None and v < best:
                    best = v
        return best

    def gcost(self, inlet, group):
        """Approximate tiles of the route of GROUP on INLET (best visiting order)."""
        best = 10 ** 6
        for perm in itertools.permutations(group):
            c = 1
            cur = [inlet]
            for o in perm:
                if any(abs(o[0] - t[0]) + abs(o[1] - t[1]) == 1 for t in cur):
                    continue
                dd = self.d_set(cur, self.side[o])
                if dd >= 10 ** 6:
                    c = 10 ** 6
                    break
                c += dd
                # the route now ends at the side tile reached (any of them; keep all as an approximation)
                cur = [t for t in self.side[o] if self.d_set(cur, [t]) == dd]
            best = min(best, c)
        return best

    def candidates(self):
        ores = self.ores
        n = len(ores)
        out = []
        for k in range(1, self.cap + 1):
            for comb in itertools.combinations(range(n), k):
                g = [ores[i] for i in comb]
                if k > 1 and max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in g for b in g) > self.spread:
                    continue
                out.append(frozenset(g))
        return out

    def solve(self, inlets, ninl_max, time_limit=60, topk=30):
        import time
        cands = self.candidates()
        costs = {}
        for g in cands:
            for i in inlets:
                c = self.gcost(i, list(g))
                if c < 10 ** 6:
                    costs[(g, i)] = c
        t0 = time.time()
        by_ore = {o: [] for o in self.ores}
        for (g, i), c in costs.items():
            for o in g:
                by_ore[o].append((c / len(g), c, g, i))
        for o in by_ore:
            by_ore[o].sort(key=lambda x: (x[0], x[1]))
        best = [10 ** 9, None]
        sols = []          # (cost, chosen) of the TOPK best complete partitions found
        # lower bound per ore: its cheapest share
        lb_ore = {o: (by_ore[o][0][0] if by_ore[o] else 10 ** 6) for o in self.ores}

        def rec(left, used_inl, chosen, cost):
            if time.time() - t0 > time_limit:
                return
            if not left:
                sols.append((cost, list(chosen)))
                sols.sort(key=lambda x: x[0])
                del sols[topk:]
                if len(sols) >= topk:
                    best[0] = sols[-1][0]
                return
            if len(used_inl) >= ninl_max:
                return
            lb = cost + sum(lb_ore[o] for o in left)
            if lb >= best[0]:
                return
            o = min(left, key=lambda x: len(by_ore[x]))
            for share, c, g, i in by_ore[o]:
                if i in used_inl or not g <= left:
                    continue
                chosen.append((g, i, c))
                used_inl.add(i)
                rec(left - g, used_inl, chosen, cost + c)
                used_inl.discard(i)
                chosen.pop()
        rec(frozenset(self.ores), set(), [], 0)
        return sols


def best_layout(router, pulse, pinlet=None, spread=12, time_limit=60, topk=40, orders=24, seed=0, log=print):
    """Pulse route on PINLET (default: the inlet whose route to the pulse ore is shortest), the other ores by
    set partition (top-K approximate partitions), each laid for real in several routing orders; best real plan."""
    import random
    rnd = random.Random(seed)
    if pinlet is None:
        best = None
        for i in router.inl:
            p = router.build([[pulse]], [i], pulse=pulse)
            if p.cost[0] == 0 and (best is None or p.cost[1] < best[1]):
                best = (i, p.cost[1])
        pinlet = best[0]
    pt = Partitioner(router, pulse, spread=spread)
    inl = [i for i in router.inl if i != pinlet]
    sols = pt.solve(inl, len(inl), time_limit=time_limit, topk=topk)
    log("partitions %d, approx costs %s" % (len(sols), [c for c, _ in sols[:8]]))
    best = None
    for ci, (c, chosen) in enumerate(sols):
        groups = [[pulse]] + [sorted(g) for g, i, cc in chosen]
        inlets = [pinlet] + [i for g, i, cc in chosen]
        n = len(chosen)
        ords = [sorted(range(1, n + 1), key=lambda k: chosen[k - 1][2])]
        for _ in range(orders):
            o = list(range(1, n + 1))
            rnd.shuffle(o)
            ords.append(o)
        for o in ords:
            p = router.build(groups, inlets, pulse=pulse, order=[0] + o)
            if best is None or p.cost < best.cost:
                best = p
                log("  partition %d approx %d real %s" % (ci, c, p.cost))
    return best
