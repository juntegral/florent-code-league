"""Build program: turn a route layout into a race_sched seat order (docs/build-own-econ-plan-2026-12-02.md 3.2절).

Each builder takes routes in turn. A route is laid outward (stand on the inlet side, build the next tile, step onto it:
the chain carries stacks from the first round) or inward (walk to the far end, lay back toward the core), whichever
starts nearer the builder. A harvester is built from the first route tile beside it once that tile is a conveyor (it
feeds at once, R-HAR-02/03). Walks are BFS over tiles a builder may stand on (no wall, no core, no ore of the plan:
harvesters block, doc Builder Bot "Passable terrain"). Routes go to builders by list scheduling (the builder free
first takes the next route, routes nearest the core first). Ops carry round 0 here; timing.py fixes the rounds from
the model so that no op waits on money long enough to be skipped (race_sched STUCK 25).
The pulse: the builder nearest the pulse ore when its routes are done walks beside it and runs a budgeted pulse
("q", r0, r1, x, y, keep: rebuild the harvester every round while the stock keeps `keep`), race_sched v62."""
from collections import deque

from board import N4

D4 = {(0, -1): "north", (1, 0): "east", (0, 1): "south", (-1, 0): "west"}


class Scheduler:
    def __init__(self, board, core, plan):
        self.b = board
        self.core = tuple(core)
        self.foot = board.foot(core)
        self.p = plan
        self.ores = set(o for g in plan.groups for o in g) | set(board.ores(2)) | set(board.ores(4))
        self.others = set()

    def stand_ok(self, t):
        return self.b.open(*t) and t not in self.foot and t not in self.ores

    def walk(self, a, goals, avoid=()):
        """Shortest walk (list of tiles after a) from a to any goal tile."""
        if a in goals:
            return []
        prev = {a: None}
        q = deque([a])
        while q:
            t = q.popleft()
            for dx, dy in N4:
                u = (t[0] + dx, t[1] + dy)
                if u in prev or not self.stand_ok(u) or u in avoid:
                    continue
                prev[u] = t
                if u in goals:
                    path = []
                    while u != a:
                        path.append(u)
                        u = prev[u]
                    return path[::-1]
                q.append(u)
        return None

    def kind(self, t):
        return "splitter" if t in self.p.split else "conveyor"

    def route_ops(self, pos, gi, inward):
        """Ops for laying route GI from POS. Returns (ops, end position, rounds estimate)."""
        r = self.p.routes[gi]
        harv = [o for o in self.p.groups[gi] if o not in self.p.out]
        done_h = set()
        ops = []

        def adj(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1

        def go(goals, avoid=()):
            nonlocal pos
            w = self.walk(pos, set(goals), set(avoid) | self.others)
            if w is None:
                w = self.walk(pos, set(goals), avoid)
            if w is None:
                raise RuntimeError("no walk from %s to %s" % (pos, sorted(goals)[:3]))
            for t in w:
                ops.append(("m", 0, t[0], t[1]))
            if w:
                pos = w[-1]

        def harvest_here(built):
            for o in harv:
                if o not in done_h and adj(o, pos) and pos in built:
                    ops.append(("b", 0, "harvester", o[0], o[1], None))
                    done_h.add(o)

        built = set()
        if not inward:
            # stand beside r[0] (not on it), build it, step on; then build ahead and step
            nb = {(r[0][0] + dx, r[0][1] + dy) for dx, dy in N4} - {r[0]}
            nb = {t for t in nb if self.stand_ok(t) and (len(r) < 2 or t != r[1])} or {r[1]}
            go(nb, avoid={r[0]})
            for k, t in enumerate(r):
                ops.append(("b", 0, self.kind(t), t[0], t[1], self.p.dirs[t]))
                built.add(t)
                ops.append(("m", 0, t[0], t[1]))
                pos = t
                harvest_here(built)
        else:
            far = r[-1]
            go({far})
            for k in range(len(r) - 1, 0, -1):
                t, nxt = r[k], r[k - 1]
                ops.append(("m", 0, nxt[0], nxt[1]))
                pos = nxt
                ops.append(("b", 0, self.kind(t), t[0], t[1], self.p.dirs[t]))
                built.add(t)
                # harvesters beside t: build from nxt if adjacent, else they wait for a later tile
                for o in harv:
                    if o not in done_h and adj(o, t) and adj(o, pos):
                        ops.append(("b", 0, "harvester", o[0], o[1], None))
                        done_h.add(o)
            # r[0]: stand on r[1] (a conveyor now) or beside, build it
            if len(r) > 1:
                ops.append(("m", 0, r[1][0], r[1][1]))
                pos = r[1]
            else:
                go({(r[0][0] + dx, r[0][1] + dy) for dx, dy in N4} - {r[0]})
            ops.append(("b", 0, self.kind(r[0]), r[0][0], r[0][1], self.p.dirs[r[0]]))
            built.add(r[0])
        # harvesters still to build: walk beside each (stand on a built route tile or any free tile beside the ore)
        for o in harv:
            if o in done_h:
                continue
            nb = {(o[0] + dx, o[1] + dy) for dx, dy in N4}
            go({t for t in nb if self.stand_ok(t)})
            ops.append(("b", 0, "harvester", o[0], o[1], None))
            done_h.add(o)
        return ops, pos

    def program(self, nb, spawn_rounds=None, route_order=None, inward_pref=None, pulse=None, assign=None, pulse2=None):
        """Seat order for NB builders. route_order: group indices in build order (default: most harvesters per route
        tile first). assign: optional builder index per route (else list scheduling by estimated rounds)."""
        ring = self.b.ring(self.core)
        gis = [gi for gi, r in enumerate(self.p.routes) if r]
        if route_order is None:
            route_order = sorted(gis, key=lambda gi: (len(self.p.routes[gi]) / max(1, len(self.p.groups[gi]))))
        spawn_rounds = spawn_rounds or list(range(nb))
        route_tiles = set(x for rr in self.p.routes if rr for x in rr)
        pos = [None] * nb
        spawn = [None] * nb
        t_est = [float(r) for r in spawn_rounds]
        ops = [[] for _ in range(nb)]
        used_spawn = set()
        for j, gi in enumerate(route_order):
            k = assign[j] if assign else min(range(nb), key=lambda i: t_est[i])
            r = self.p.routes[gi]
            if pos[k] is None:
                cands = [t for t in ring if t not in used_spawn and t not in route_tiles] or \
                        [t for t in ring if t not in used_spawn]
                st = min(cands, key=lambda t: abs(t[0] - r[0][0]) + abs(t[1] - r[0][1]))
                used_spawn.add(st)
                pos[k] = spawn[k] = st
            d_in = abs(pos[k][0] - r[0][0]) + abs(pos[k][1] - r[0][1])
            d_out = abs(pos[k][0] - r[-1][0]) + abs(pos[k][1] - r[-1][1])
            inward = (inward_pref or {}).get(gi, d_out < d_in)
            mine = set(x for j2, g2 in enumerate(route_order) if (assign[j2] if assign else None) == k
                       for x in self.p.routes[g2])
            self.others = (route_tiles - mine - set(r)) if assign else set()
            o, p2 = self.route_ops(pos[k], gi, inward)
            ops[k] += o
            pos[k] = p2
            t_est[k] += len(o)
        keep_k = [k for k in range(nb) if spawn[k] is not None]
        deaths = {k: 0 for k in keep_k}
        self.pulser = None
        if pulse is not None:
            po, r0, r1, keep = pulse
            k = min(keep_k, key=lambda i: abs(pos[i][0] - po[0]) + abs(pos[i][1] - po[1]) + 0.01 * t_est[i])
            nbh = {(po[0] + dx, po[1] + dy) for dx, dy in N4}
            self.others = set()
            w = self.walk(pos[k], {t for t in nbh if self.stand_ok(t)})
            for t in w or []:
                ops[k].append(("m", 0, t[0], t[1]))
            ops[k].append(("q", r0, r1, po[0], po[1], keep))
            deaths[k] = r1 + 1
            self.pulser = keep_k.index(k)
        # builders that got no route are not spawned; renumber
        seat = {"spawns": [(spawn_rounds[k], spawn[k][0], spawn[k][1]) for k in keep_k],
                "deaths": [deaths[k] for k in keep_k],
                "ops": {n: ops[k] for n, k in enumerate(keep_k)}}
        if pulse2 is not None:
            # a late builder: spawned at R, lays its own short route from a free inlet to the side of a standing
            # harvester (outward, tiles beside other harvesters are splitters), then pulses that harvester
            r = pulse2["route"]
            ring = [t for t in self.b.ring(self.core) if t not in route_tiles and t not in r]
            st = min(ring, key=lambda t: abs(t[0] - r[0][0]) + abs(t[1] - r[0][1]))
            self.p.dirs.update(pulse2["dirs"])
            self.p.split |= set(pulse2["split"])
            save = self.p.routes, self.p.groups
            self.p.routes, self.p.groups = [r], [[]]
            self.others = set()
            o2, _ = self.route_ops(st, 0, False)
            self.p.routes, self.p.groups = save
            po = pulse2["ore"]
            pos2 = (o2[-1][2], o2[-1][3]) if o2 and o2[-1][0] == "m" else st
            nbh = {(po[0] + dx, po[1] + dy) for dx, dy in N4}
            if pos2 not in nbh:
                w = self.walk(pos2, {t for t in nbh if self.stand_ok(t)})
                for t in w or []:
                    o2.append(("m", 0, t[0], t[1]))
            o2.append(("q", pulse2["r0"], pulse2["r1"], po[0], po[1], pulse2["keep"]))
            n = len(seat["spawns"])
            seat["spawns"].append((pulse2["spawn"], st[0], st[1]))
            seat["deaths"].append(pulse2["r1"] + 1)
            seat["ops"][n] = o2
        return seat


def make_order(board, core, plan, nb, **kw):
    s = Scheduler(board, core, plan)
    return s.program(nb, **kw), s
