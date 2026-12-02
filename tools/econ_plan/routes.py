"""Route layout: groups of ores, each drained by its own conveyor route into one core inlet
(docs/build-own-econ-plan-2026-12-02.md 3.1절).

Why routes: one conveyor tile passes one stack (10 Ti) a round (sim.py, replay-checked), a harvester gives 10 Ti every
4 rounds, so one inlet route carries at most CAP = 4 harvesters at full rate, and the core has 8 inlets. The layout is a
capacitated routing problem: split the ores into groups of <= CAP (one group = one route = one inlet), and route each
group as a simple path that starts at its inlet and passes beside every ore of the group (a harvester gives to an
orthogonally adjacent conveyor that does not face it, R-CNV-03). The pulse ore gets a group of its own.
A route tile beside a harvester of another group is built as a splitter (it takes from its back only), so every
harvester feeds its own route only and each route's load is exactly its group size.

Search: sweep construction (ores by angle around the core, cut into groups, groups matched to inlets by angle), each
route by BFS legs (inlet -> beside ore 1 -> beside ore 2 ..., ore visiting order by brute force), routes laid one after
another (a later route avoids the earlier ones), then local search (move / swap an ore between groups, re-route) on
(ores left out, route tiles)."""
import heapq
import itertools
import math
import random

from board import N4, DIR_OF, TI

ORE_PEN = 60
CAP = 4


class Plan:
    """A layout: groups (list of ore lists, group 0 = the pulse group when pulse is set), inlet per group, the route
    tiles per group (inlet first), the splitter tiles, the ores left out."""

    def __init__(self):
        self.groups, self.inlets, self.routes = [], [], []
        self.split = set()
        self.dirs = {}
        self.out = []
        self.cost = None
        self.pulse = None


class Router:
    def __init__(self, board, core, ores=None, cap=CAP):
        self.b = board
        self.core = tuple(core)
        self.foot = board.foot(core)
        self.inl = dict(board.inlets(core))
        self.ores = list(ores) if ores is not None else [t for t in board.ores(TI) if board.half_of(core, t)]
        self.ore_set = set(board.ores(TI)) | set(board.ores(4))
        self.cap = cap
        self.cx, self.cy = core[0] + 0.5, core[1] + 0.5

    def angle(self, t):
        return math.atan2(t[1] + 0 - self.cy, t[0] - self.cx)

    def ok_tile(self, t, used):
        return self.b.open(*t) and t not in self.foot and t not in used

    # ---- one route ---------------------------------------------------------------------------------------------------
    def leg(self, src, goals, used, body):
        """Shortest path (tiles after src) from src to any tile in GOALS over free tiles not in USED / BODY and not on
        ore (BFS). Returns (cost, tiles) or None."""
        from collections import deque
        prev = {src: None}
        q = deque([src])
        while q:
            t = q.popleft()
            for dx, dy in N4:
                u = (t[0] + dx, t[1] + dy)
                if u in prev or u in body or u in self.ore_set or not self.ok_tile(u, used):
                    continue
                prev[u] = t
                if u in goals:
                    path = []
                    while u != src:
                        path.append(u)
                        u = prev[u]
                    return len(path), path[::-1]
                q.append(u)
        return None

    def route(self, inlet, ores, used, harv):
        """Best simple route from INLET passing beside every ore (brute force over visiting orders, <= 4! = 24).
        A tile already beside an ore of the group serves it. Returns (cost, tiles) or None."""
        if not self.ok_tile(inlet, used):
            return None
        best = None
        for perm in itertools.permutations(ores):
            body = [inlet]
            cost = ORE_PEN if inlet in self.ore_set else 1
            okp = True
            for o in perm:
                if any(abs(o[0] - t[0]) + abs(o[1] - t[1]) == 1 for t in body):
                    continue
                goals = {(o[0] + dx, o[1] + dy) for dx, dy in N4}
                r = self.leg(body[-1], goals, used | harv, set(body))
                if r is None:
                    okp = False
                    break
                cost += r[0]
                body += r[1]
            if okp and (best is None or cost < best[0]):
                best = (cost, body)
            if best is not None and len(ores) >= 4 and cost <= len(body):
                pass
        return best

    # ---- a whole layout --------------------------------------------------------------------------------------------
    def build(self, groups, inlets, pulse=None, order=None):
        """Lay the routes of GROUPS on INLETS one after another (ORDER: group indices; default nearest group first).
        Returns a Plan (cost = (ores left out, route tiles))."""
        p = Plan()
        p.pulse = pulse
        harv = set(o for g in groups for o in g)
        used = set()
        n = len(groups)
        order = order or sorted(range(n), key=lambda i: min(self.d(o) for o in groups[i]) if groups[i] else 0)
        routes = [None] * n
        out = []
        for i in order:
            g = groups[i]
            if not g:
                continue
            r = self.route(inlets[i], g, used, harv)
            if r is None:
                out += g
                continue
            routes[i] = r[1]
            used |= set(r[1])
            # the route tiles are not ore (ORE_PEN keeps them off), but if one is, that ore is lost
            for t in r[1]:
                if t in harv:
                    harv.discard(t)
        p.groups = [list(g) for g in groups]
        p.inlets = list(inlets)
        p.routes = routes
        p.out = out
        self.orient(p)
        p.cost = (len(out), sum(len(r) for r in routes if r))
        return p

    def d(self, o):
        return abs(o[0] - self.cx) + abs(o[1] - self.cy)

    def orient(self, p):
        """Directions: each route tile points to the one before it (toward the inlet); the inlet points into the core.
        Splitters: a route tile beside a harvester of another group (or beside the pulse ore, for other routes)."""
        p.dirs = {}
        owner = {}
        for gi, r in enumerate(p.routes):
            if not r:
                continue
            for k, t in enumerate(r):
                if k == 0:
                    p.dirs[t] = self.inl[t]
                else:
                    a = r[k - 1]
                    p.dirs[t] = DIR_OF[(a[0] - t[0], a[1] - t[1])]
                owner[t] = gi
        hg = {}
        for gi, g in enumerate(p.groups):
            if p.routes[gi]:
                for o in g:
                    hg[o] = gi
        p.split = set()
        for t, gi in owner.items():
            for dx, dy in N4:
                h = (t[0] + dx, t[1] + dy)
                if h in hg and hg[h] != gi:
                    p.split.add(t)
        # a splitter must have its back on its own route (or its own ore): the tile after it on the route, or for the
        # route's last tile, an ore of its own group behind it; otherwise it would take nothing: keep it a conveyor
        for gi, r in enumerate(p.routes):
            if not r:
                continue
            for k, t in enumerate(r):
                if t not in p.split:
                    continue
                dx, dy = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}[p.dirs[t]]
                back = (t[0] - dx, t[1] - dy)
                ok = (k + 1 < len(r) and r[k + 1] == back) or (back in p.groups[gi])
                own_feed = [o for o in p.groups[gi] if abs(o[0] - t[0]) + abs(o[1] - t[1]) == 1 and o != back]
                if not ok or own_feed:
                    p.split.discard(t)
        p.owner = owner
        # one receiver per harvester: of the route tiles beside a harvester that would take its stacks, keep the one
        # nearest the inlet on its own route; make the others splitters (back = the next tile of their route) when
        # that closes them to the harvester. Then the harvester's choice is never between two receivers (the case the
        # model does not match exactly, validate_model.py).
        D = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
        idx = {}
        for gi, r in enumerate(p.routes):
            if r:
                for k, t in enumerate(r):
                    idx[t] = (gi, k)

        def takes(t, h):
            dx, dy = D[p.dirs[t]]
            if t in p.split:
                return (t[0] - dx, t[1] - dy) == h
            return (t[0] + dx, t[1] + dy) != h
        for h, gi in hg.items():
            rec = [(h[0] + dx, h[1] + dy) for dx, dy in N4]
            rec = [t for t in rec if t in idx and takes(t, h)]
            if len(rec) < 2:
                continue
            own = [t for t in rec if idx[t][0] == gi]
            keep = min(own or rec, key=lambda t: idx[t][1])
            for t in rec:
                if t == keep:
                    continue
                g2, k = idx[t]
                r = p.routes[g2]
                dx, dy = D[p.dirs[t]]
                back = (t[0] - dx, t[1] - dy)
                if k + 1 < len(r) and r[k + 1] == back and back != h:
                    # the splitter's own harvesters (other than through the back) would be cut off too
                    others = [o for o in p.groups[g2] if abs(o[0] - t[0]) + abs(o[1] - t[1]) == 1 and o != h]
                    if not others:
                        p.split.add(t)

    # ---- construction + local search -----------------------------------------------------------------------------------
    def sweep(self, pulse, start=0.0, sizes=None, rnd=None):
        """Groups by angle: the non-pulse ores sorted by angle from START, cut into groups of the given sizes; the
        inlets sorted by angle are matched in the same order; the pulse group takes the inlet left nearest to it."""
        rest = [o for o in self.ores if o != pulse]
        rest.sort(key=lambda o: (self.angle(o) - start) % (2 * math.pi))
        ninl = len(self.inl) - (1 if pulse else 0)
        k = math.ceil(len(rest) / self.cap)
        k = min(max(k, 1), ninl)
        if sizes is None:
            base, extra = divmod(len(rest), k)
            sizes = [base + (1 if i < extra else 0) for i in range(k)]
        groups, i = [], 0
        for s in sizes:
            groups.append(rest[i:i + s])
            i += s
        return groups

    def clusters(self, pulse):
        """8-connected clusters of the non-pulse ores (an ore cluster is one place for a route to pass)."""
        rest = [o for o in self.ores if o != pulse]
        seen, out = set(), []
        for o in rest:
            if o in seen:
                continue
            comp, st = [], [o]
            seen.add(o)
            while st:
                t = st.pop()
                comp.append(t)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        u = (t[0] + dx, t[1] + dy)
                        if u in rest and u not in seen:
                            seen.add(u)
                            st.append(u)
            out.append(comp)
        return out

    def pack(self, pulse, rnd):
        """Groups from clusters: clusters by angle (random start), first-fit into bins of CAP, a cluster larger than the
        room left split; at most (inlets - pulse) groups."""
        cl = self.clusters(pulse)
        start = rnd.random() * 2 * math.pi
        cl.sort(key=lambda c: ((self.angle((sum(o[0] for o in c) / len(c), sum(o[1] for o in c) / len(c))) - start)
                               % (2 * math.pi)))
        ninl = len(self.inl) - (1 if pulse else 0)
        groups = []
        for c in cl:
            c = sorted(c, key=self.d)
            placed = False
            for g in groups:
                if len(g) + len(c) <= self.cap and rnd.random() < 0.8:
                    g += c
                    placed = True
                    break
            if not placed:
                groups.append(list(c))
        while len(groups) > ninl:      # too many groups: merge the two smallest (over CAP: the planner's LS fixes)
            groups.sort(key=len)
            a = groups.pop(0)
            groups[0] += a
        return groups

    def assign_inlets(self, groups, pulse, rnd=None):
        inls = sorted(self.inl, key=lambda t: self.angle(t))
        gl = list(groups)
        res = [None] * len(gl)
        free = list(inls)
        pi = None
        if pulse:
            pi = min(free, key=lambda t: abs(t[0] - pulse[0]) + abs(t[1] - pulse[1]))
            free.remove(pi)
        # match groups to inlets by angle of the group centroid (greedy, nearest angle)
        cent = [(sum(o[0] for o in g) / len(g), sum(o[1] for o in g) / len(g)) if g else (self.cx, self.cy) for g in gl]
        order = sorted(range(len(gl)), key=lambda i: self.d(cent[i]))
        for i in order:
            if not gl[i]:
                continue
            best = min(free, key=lambda t: (abs(t[0] - cent[i][0]) + abs(t[1] - cent[i][1])))
            res[i] = best
            free.remove(best)
        return res, pi

    def layout(self, pulse, groups, inlets=None, pinlet=None, order=None):
        if inlets is None:
            inlets, pinlet = self.assign_inlets(groups, pulse)
        gs = ([[pulse]] if pulse else []) + groups
        il = ([pinlet] if pulse else []) + inlets
        if order is not None and pulse:
            order = [0] + [i + 1 for i in order]
        return self.build(gs, il, pulse=pulse, order=order)

    def search(self, pulse, iters=300, seed=0, starts=16):
        """Sweep starts, then local search: move one ore to another group / swap two ores / re-pick an inlet."""
        rnd = random.Random(seed)
        best = None
        for s in range(starts):
            g = self.pack(pulse, rnd) if s % 2 == 0 else self.sweep(pulse, start=2 * math.pi * s / starts)
            if any(len(x) > self.cap for x in g):
                continue
            p = self.layout(pulse, g)
            if best is None or p.cost < best[1].cost:
                best = (g, p, None)
        g, p, _ = best
        inlets, pinlet = self.assign_inlets(g, pulse)
        order = sorted(range(len(g)), key=lambda i: min(self.d(o) for o in g[i]) if g[i] else 0)
        cur = (g, inlets, pinlet, p, order)
        for it in range(iters):
            g2 = [list(x) for x in cur[0]]
            il2 = list(cur[1])
            pin2 = cur[2]
            ord2 = list(cur[4])
            mv = rnd.random()
            if mv < 0.12:
                i, j = rnd.randrange(len(ord2)), rnd.randrange(len(ord2))
                ord2[i], ord2[j] = ord2[j], ord2[i]
            elif mv < 0.45:
                a = rnd.randrange(len(g2))
                if not g2[a]:
                    continue
                b = rnd.randrange(len(g2))
                if a == b or len(g2[b]) >= self.cap:
                    continue
                o = g2[a].pop(rnd.randrange(len(g2[a])))
                g2[b].append(o)
            elif mv < 0.85:
                a, b = rnd.randrange(len(g2)), rnd.randrange(len(g2))
                if a == b or not g2[a] or not g2[b]:
                    continue
                i, j = rnd.randrange(len(g2[a])), rnd.randrange(len(g2[b]))
                g2[a][i], g2[b][j] = g2[b][j], g2[a][i]
            else:
                a = rnd.randrange(len(g2))
                free = [t for t in self.inl if t not in il2 and t != pin2]
                if not free:
                    a2 = rnd.randrange(len(g2))
                    il2[a], il2[a2] = il2[a2], il2[a]
                else:
                    il2[a] = rnd.choice(free)
            if any(il is None for il, gg in zip(il2, g2) if gg):
                continue
            p2 = self.layout(pulse, g2, il2, pin2, ord2)
            if p2.cost <= cur[3].cost:
                cur = (g2, il2, pin2, p2, ord2)
        return cur[3]


def show(board, p):
    mk = {}
    arrow = {"north": "^", "south": "v", "east": ">", "west": "<"}
    for t, d in p.dirs.items():
        mk[t] = arrow[d] if t not in p.split else {"north": "N", "south": "S", "east": "E", "west": "W"}[d]
    for g in p.groups:
        for o in g:
            if o not in p.out:
                mk[o] = "H"
    if p.pulse:
        mk[p.pulse] = "P"
    return board.show(mk)
