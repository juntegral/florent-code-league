"""Network layout: which ores get harvesters and which conveyors carry their stacks to the core
(docs/build-own-econ-plan-2026-12-02.md 3.1절).

Rules used (register): a harvester gives its stack to an orthogonally adjacent conveyor that does not face it
(R-CNV-03, R-HAR-04); a conveyor beside the core facing it delivers (R-CNV-02); a conveyor moves one stack a round, so
one inlet chain carries at most 10 Ti a round = 4 harvesters (10 Ti / 4 rounds each) (sim.py, replay-checked).

Method (greedy capacity-limited Steiner forest): the pulse site first (the ore whose own chain to a free inlet is
shortest; the chain is kept apart from every other harvester), then the other ores one at a time, cheapest first: the
cost of an ore is the number of new conveyor tiles on the shortest path (BFS) from a free tile beside it to the
network (a conveyor whose inlet still has room) or to a free inlet; a tile on ore costs ORE_PEN (it would waste the
ore). Ties go to the ore nearer the core. Every new conveyor also takes the stacks of any harvester beside it."""
from collections import deque

from board import N4, DIR_OF, TI

ORE_PEN = 50
CAP = 4


class Layout:
    def __init__(self, board, core, ores=None, pulse=None, cap=CAP, avoid=(), inlet_cap=None, seed=0, noise=0.0):
        self.b = board
        self.core = tuple(core)
        self.foot = board.foot(core)
        self.inl = dict(board.inlets(core))          # inlet tile -> direction into the core
        self.ores = list(ores) if ores is not None else [t for t in board.ores(TI) if board.half_of(core, t)]
        self.cap = cap
        self.inlet_cap = inlet_cap or {}
        self.conv = {}       # tile -> direction
        self.split = set()   # conveyor tiles built as splitters (take from the back only: insulated from harvesters)
        self.root = {}       # conveyor tile -> inlet tile it drains into
        self.harv = []       # harvester tiles, in the order they were added
        self.feeds = {}      # harvester -> list of conveyor tiles it gives to
        self.pulse = None    # (ore, chain tiles from the ore side to the inlet)
        self.avoid = set(avoid)
        self.order = []      # (ore, path tiles added) in the order added
        self.seed, self.noise = seed, noise
        if pulse is not False:
            self._add_pulse(pulse)
        self._grow()

    # ---- helpers ---------------------------------------------------------------------------------------------------
    def free(self, t):
        return (self.b.open(*t) and t not in self.foot and t not in self.conv and t not in self.harv
                and t not in self.avoid)

    def is_ore(self, t):
        return t in self.ores_set

    def load(self, inlet):
        n = 0.0
        for h, fs in self.feeds.items():
            if self.pulse and h == self.pulse[0]:
                continue
            if fs:
                n += sum(1 for f in fs if self.root.get(f) == inlet) / len(fs)
        return n

    def cap_of(self, inlet):
        return self.inlet_cap.get(inlet, self.cap)

    def takes(self, t, src):
        """Conveyor on t takes from src (it does not face src); a splitter only from its back."""
        d = self.conv[t]
        dx, dy = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}[d]
        if t in self.split:
            return (t[0] - dx, t[1] - dy) == src
        return (t[0] + dx, t[1] + dy) != src

    def receivers(self, h):
        out = []
        for dx, dy in N4:
            t = (h[0] + dx, h[1] + dy)
            if t in self.conv and self.takes(t, h):
                out.append(t)
        return out

    def _refeed(self):
        self.feeds = {h: self.receivers(h) for h in self.harv}

    # ---- path search -----------------------------------------------------------------------------------------------
    def _bfs(self, starts, ok_target, block=()):
        """0-1 style BFS (Dijkstra with small weights) from START tiles (free tiles beside the ore) over free tiles to a
        tile for which ok_target(prev, t) holds (an existing conveyor / a free inlet). Returns (cost, path) with path
        the new tiles from the start to the last new tile, plus the target as the last element."""
        import heapq
        pq = []
        for s in starts:
            c = ORE_PEN if self.is_ore(s) else 1
            heapq.heappush(pq, (c, s, (s,)))
        seen = {}
        while pq:
            c, t, path = heapq.heappop(pq)
            if t in seen and seen[t] <= c:
                continue
            seen[t] = c
            if t in self.inl and t not in self.conv and ok_target(None, t):
                return c, list(path) + [None]
            for dx, dy in N4:
                u = (t[0] + dx, t[1] + dy)
                if u in self.conv:
                    if ok_target(t, u):
                        return c, list(path) + [u]
                    continue
                if not self.free(u) or u in block or u in path:
                    continue
                cu = c + (ORE_PEN if self.is_ore(u) else 1)
                if u not in seen or seen[u] > cu:
                    heapq.heappush(pq, (cu, u, path + (u,)))
        return None

    def _lay(self, path, inlet_dir=None):
        """Point each new tile at the next; the last new tile points into the target (a conveyor or the core)."""
        tiles = path[:-1]
        tgt = path[-1]
        for i, t in enumerate(tiles):
            if i + 1 < len(tiles):
                n = tiles[i + 1]
                self.conv[t] = DIR_OF[(n[0] - t[0], n[1] - t[1])]
            elif tgt is not None:
                self.conv[t] = DIR_OF[(tgt[0] - t[0], tgt[1] - t[1])]
            else:
                self.conv[t] = self.inl[t]
        root = self.root[tgt] if tgt is not None else tiles[-1]
        for t in tiles:
            self.root[t] = root
            if self.pulse and t not in self.pulse[1] and abs(t[0] - self.pulse[0][0]) + abs(t[1] - self.pulse[0][1]) == 1:
                self.split.add(t)    # beside the pulse harvester: takes from its back only
        return root

    def _starts(self, o):
        return [(o[0] + dx, o[1] + dy) for dx, dy in N4 if self.free((o[0] + dx, o[1] + dy))]

    # ---- pulse site ------------------------------------------------------------------------------------------------
    def _add_pulse(self, want=None):
        best = None
        cands = [want] if want else self.ores
        self.ores_set = set(self.ores)
        for o in cands:
            others = set(self.ores) - {o}
            r = self._bfs(self._starts(o), lambda prev, t: prev is None and t in self.inl, block=others)
            if r is None:
                continue
            c, path = r
            key = (c, abs(o[0] - self.core[0]) + abs(o[1] - self.core[1]))
            if best is None or key < best[0]:
                best = (key, o, path)
        if best is None:
            return
        _, o, path = best
        self._lay(path)
        self.harv.append(o)
        self.pulse = (o, path[:-1])
        # a pulse-chain tile beside another ore is a splitter (back = the tile before it, or the pulse ore): that
        # ore's harvester cannot give into the pulse chain
        for t in path[:-1]:
            if any((t[0] + dx, t[1] + dy) in self.ores_set and (t[0] + dx, t[1] + dy) != o for dx, dy in N4):
                self.split.add(t)
        # another chain may pass beside the pulse harvester as splitters (_lay); it never points into the pulse chain
        self._refeed()
        self.order.append((o, path[:-1]))

    # ---- the other ores --------------------------------------------------------------------------------------------
    def _grow(self):
        """Add the ores one at a time, cheapest path first (cost + noise); a path that would overload an inlet
        (CAP harvesters, the stacks of harvesters beside two chains counted by halves) is undone and the ore waits."""
        import random
        rnd = random.Random(self.seed)
        self.ores_set = set(self.ores)
        todo = [o for o in self.ores if o not in self.harv]
        pulse_tiles = set(self.pulse[1]) if self.pulse else set()
        banned = set()
        while todo:
            cands = []
            for o in todo:
                rec = [t for t in ((o[0] + dx, o[1] + dy) for dx, dy in N4)
                       if t in self.conv and t not in pulse_tiles and self.takes(t, o)]
                if rec:
                    cands.append(((0, self._dist(o)), o, None))
                    continue

                def ok(prev, t):
                    if t in pulse_tiles:
                        return False
                    if prev is None:
                        return t in self.inl and self.cap_of(t) > 0
                    return self.takes(t, prev) and self.load(self.root[t]) + 1 <= self.cap_of(self.root[t])
                r = self._bfs(self._starts(o), ok)
                if r is None:
                    continue
                cands.append(((r[0] + rnd.random() * self.noise, self._dist(o)), o, r[1]))
            cands = [c for c in cands if (c[1], c[2] and tuple(c[2][:-1])) not in banned]
            if not cands:
                break
            cands.sort(key=lambda c: c[0])
            placed = False
            for _, o, path in cands:
                snap = (dict(self.conv), dict(self.root), set(self.split))
                if path is not None:
                    self._lay(path)
                self.harv.append(o)
                self._refeed()
                if all(self.load(i) <= self.cap_of(i) + 1e-9 for i in self.inl if i in self.conv) and self.feeds[o]:
                    self.order.append((o, path[:-1] if path else []))
                    todo.remove(o)
                    placed = True
                    break
                self.conv, self.root, self.split = snap
                self.harv.pop()
                self._refeed()
                banned.add((o, path and tuple(path[:-1])))
            if not placed:
                break

    def _dist(self, o):
        return abs(o[0] - self.core[0] - 0.5) + abs(o[1] - self.core[1] - 0.5)

    # ---- report ----------------------------------------------------------------------------------------------------
    def leaks(self):
        """Splitter side outputs that another chain's tile would take (stacks leaking across chains)."""
        out = []
        for t in self.split:
            d = self.conv[t]
            order = ("north", "east", "south", "west")
            i = order.index(d)
            for sd in (order[(i - 1) % 4], order[(i + 1) % 4]):
                dx, dy = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}[sd]
                u = (t[0] + dx, t[1] + dy)
                if u in self.conv and self.takes(u, t):
                    out.append((t, u))
        return out

    def summary(self):
        loads = {i: round(self.load(i), 2) for i in self.inl if i in self.conv}
        return {"harvesters": len(self.harv), "conveyors": len(self.conv), "pulse": self.pulse[0] if self.pulse else None,
                "pulse_chain": len(self.pulse[1]) if self.pulse else 0, "inlet_loads": loads,
                "unfed": [h for h, f in self.feeds.items() if not f], "splitters": len(self.split), "leaks": self.leaks()}

    def show(self):
        mk = {}
        arrow = {"north": "^", "south": "v", "east": ">", "west": "<"}
        for t, d in self.conv.items():
            mk[t] = arrow[d] if t not in self.split else {"north": "N", "south": "S", "east": "E", "west": "W"}[d]
        for h in self.harv:
            mk[h] = "P" if self.pulse and h == self.pulse[0] else "H"
        for t in self.foot:
            mk[t] = "C"
        return self.b.show(mk)
