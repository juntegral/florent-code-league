"""Runtime economy planner: pure Python, no game imports (docs/build-own-econ-plan-2026-12-02.md 7절).

Self-contained so that any bot can copy this one file in (bots/v15/econ_rt_plan.py is a byte copy; bots/v16 may copy
it too). Grid in (the tiles a unit has seen), plan out (routes of conveyors and the ore each one feeds); every search
takes a node budget so a caller can bound the time spent in one turn.

Interface (tiles are (x, y) tuples; directions are "north" / "east" / "south" / "west"; terrain codes 0 empty, 1 wall,
2 titanium ore, 4 voltium ore, 5 void; building kinds are strings "conveyor", "harvester", ...):
    p = Planner(W, H, core)                       core = top-left tile of our 2x2 core
    p.see_tile(t, code)                           a tile seen (call for every tile in vision; cheap when known)
    p.see_building(t, mine, kind)                 a building seen on t (ours or not)
    p.others_ores, p.others_inl                   sets the caller fills from the team store (other builders' claims)
    job = p.plan_pick(near, budget=20000)         -> (ore, [(tile, dir), ...] from the joining end outward, inlet) | None
    p.commit(job)                                 reserve its tiles and the ore; p.abort(job, bad_tile) gives it back
    p.plan_pulse(budget)                          -> (ore, [(tile, dir), ...]) a route of its own to a planned harvester
    p.frontier()                                  -> tiles next to unseen tiles on our side (where to look next)
    p.walk_step(pos, goals, passable, budget)     -> next tile of a shortest walk to any goal, or None
    p.inlet_mask(), Planner.pack_ore(t), Planner.unpack_ore(v)   claim words for a 32-bit team store

Model behind it (rules/register.jsonl, replay-checked in tools/econ_plan/sim.py): a conveyor moves one 10 Ti stack a
round, a harvester gives one every 4 rounds to an orthogonally adjacent receiver that does not face it, the core takes
from a conveyor on one of the 8 tiles beside its footprint that faces it; so one inlet route feeds CAP = 4 harvesters.
Pick rule: the known, unclaimed titanium ore on our side of the board with the shortest new route (one multi-source BFS
from the free inlets and from route tiles whose inlet has room), ties to the ore nearer the builder."""
from collections import deque

CAP = 4
N4 = ((0, -1), (1, 0), (0, 1), (-1, 0))
DNAME = {(0, -1): "north", (1, 0): "east", (0, 1): "south", (-1, 0): "west"}
DELTA = {v: k for k, v in DNAME.items()}


class Planner:
    def __init__(self, W, H, core, cap=CAP):
        self.W, self.H = W, H
        self.core = tuple(core)
        cx, cy = core
        self.cap = cap
        self.foot = {(cx + i, cy + k) for i in (0, 1) for k in (0, 1)}
        self.env = {}             # tile -> terrain code (seen tiles only)
        self.route = {}           # planned conveyor tile -> (dir, inlet)
        self.load = {}            # inlet -> harvesters planned on it
        self.claimed = set()      # ores with a planned harvester
        self.taken = set()        # tiles planned for anything (routes + claimed ores)
        self.dead_ore = set()     # ores given up
        self.pulse = None         # (ore, route tiles) of the pulse route
        self.bseen = {}           # tile -> (mine, kind) of buildings seen
        self.blocked = set()
        self.others_ores = set()
        self.others_inl = set()
        self.cap_of = {}          # inlet -> its own cap (the pulse inlet: 1, so the pulse has room)
        # the enemy core is the image of ours under the board's symmetry (rotation or a mirror, unknown which):
        # "our side" = nearer our core than every candidate
        # (each candidate is dropped as soon as two seen tiles disagree with its symmetry: see_tile)
        self.syms = {"rot": (W - 2 - cx, H - 2 - cy), "mx": (W - 2 - cx, cy), "my": (cx, H - 2 - cy)}
        self.syms = {k: c for k, c in self.syms.items() if abs(c[0] - cx) + abs(c[1] - cy) > 3}
        self.enemy = list(self.syms.values())
        self.inlets = []
        for (x, y) in sorted(self.foot):
            for dx, dy in N4:
                t = (x + dx, y + dy)
                if t not in self.foot and 0 <= t[0] < W and 0 <= t[1] < H:
                    self.inlets.append((t, DNAME[(-dx, -dy)]))

    # ---- what is known -------------------------------------------------------------------------------------------
    def image(self, sym, t):
        if sym == "rot":
            return (self.W - 1 - t[0], self.H - 1 - t[1])
        if sym == "mx":
            return (self.W - 1 - t[0], t[1])
        return (t[0], self.H - 1 - t[1])

    def see_tile(self, t, code):
        if t in self.env:
            return
        self.env[t] = code
        if len(self.syms) > 1:
            for sym in list(self.syms):
                u = self.image(sym, t)
                if u in self.env and self.env[u] != code:
                    del self.syms[sym]
                    self.enemy = list(self.syms.values())
                    if len(self.syms) <= 1:
                        break

    def see_building(self, t, mine, kind):
        self.bseen[t] = (mine, kind)

    def mine_side(self, t):
        d0 = abs(t[0] - self.core[0] - 0.5) + abs(t[1] - self.core[1] - 0.5)
        return all(d0 < abs(t[0] - e[0] - 0.5) + abs(t[1] - e[1] - 0.5) for e in self.enemy)

    def open(self, t):
        return 0 <= t[0] < self.W and 0 <= t[1] < self.H and self.env.get(t, 1) not in (1, 5)

    def buildable(self, t):
        """A route may run here: seen, empty (not ore), not the core, not planned, no building seen."""
        return (self.env.get(t) == 0 and t not in self.foot and t not in self.taken and t not in self.blocked
                and t not in self.bseen)

    def takes(self, t, src):
        dx, dy = DELTA[self.route[t][0]]
        return (t[0] + dx, t[1] + dy) != src

    def free_ores(self):
        return [o for o, e in self.env.items() if e == 2 and o not in self.claimed and o not in self.dead_ore
                and o not in self.others_ores and o not in self.bseen and self.mine_side(o)]

    # ---- planning ------------------------------------------------------------------------------------------------
    def plan_pick(self, near, budget=20000):
        cands = self.free_ores()
        if not cands:
            return None
        pt = set(self.pulse[1]) if self.pulse else set()
        # an ore beside a route tile that takes from it (inlet with room) costs nothing
        free = []
        for o in cands:
            for dx, dy in N4:
                t = (o[0] + dx, o[1] + dy)
                if t in self.route and t not in pt and self.takes(t, o) and self.load.get(self.route[t][1], 0) < self.cap_of.get(self.route[t][1], self.cap):
                    free.append((abs(o[0] - near[0]) + abs(o[1] - near[1]), o, t))
        if free:
            free.sort()
            _, o, t = free[0]
            return (o, [], self.route[t][1])
        prev, dist = {}, {}
        q = deque()
        for t, d in self.inlets:
            if t in self.taken or self.env.get(t) != 0 or t in self.others_inl or t in self.bseen or t in self.blocked:
                continue
            if self.load.get(t, 0) >= self.cap_of.get(t, self.cap):
                continue
            prev[t] = ("inlet", d, t)
            dist[t] = 1
            q.append(t)
        for t, (d, inl) in self.route.items():
            if self.load.get(inl, 0) >= self.cap_of.get(inl, self.cap) or t in pt:
                continue
            for dx, dy in N4:
                u = (t[0] + dx, t[1] + dy)
                if u in dist or not self.buildable(u) or not self.takes(t, u):
                    continue
                prev[u] = ("join", t, inl)
                dist[u] = 1
                q.append(u)
        want = {}
        for o in cands:
            for dx, dy in N4:
                want.setdefault((o[0] + dx, o[1] + dy), []).append(o)
        found = []
        best_d = None
        n = 0
        while q and n < budget:
            t = q.popleft()
            n += 1
            if best_d is not None and dist[t] > best_d:
                break
            if t in want:
                for o in want[t]:
                    found.append((dist[t], abs(o[0] - near[0]) + abs(o[1] - near[1]), o, t))
                best_d = dist[t]
                continue
            for dx, dy in N4:
                u = (t[0] + dx, t[1] + dy)
                if u in dist or not self.buildable(u):
                    continue
                dist[u] = dist[t] + 1
                prev[u] = ("step", t)
                q.append(u)
        if not found:
            return None
        found.sort()
        _, _, o, end = found[0]
        path = []
        t = end
        while True:
            path.append(t)
            p = prev[t]
            if p[0] != "step":
                break
            t = p[1]
        path.reverse()
        first = prev[path[0]]
        tiles = []
        inl = first[2]
        for k, t in enumerate(path):
            if k == 0:
                if first[0] == "inlet":
                    d = first[1]
                else:
                    j = first[1]
                    d = DNAME[(j[0] - t[0], j[1] - t[1])]
            else:
                a = path[k - 1]
                d = DNAME[(a[0] - t[0], a[1] - t[1])]
            tiles.append((t, d))
        return (o, tiles, inl)

    def commit(self, job):
        o, tiles, inl = job
        for t, d in tiles:
            self.route[t] = (d, inl)
            self.taken.add(t)
        self.claimed.add(o)
        self.taken.add(o)
        self.load[inl] = self.load.get(inl, 0) + 1

    def abort(self, job, bad=None, left=None):
        """Give a job back: its route tiles not built yet (LEFT, default all) and the ore; never plan on BAD."""
        o, tiles, inl = job
        keep = set(t for t, _ in tiles) if left is None else set(left)
        for t, _d in tiles:
            if t in keep and t in self.route:
                del self.route[t]
                self.taken.discard(t)
        self.claimed.discard(o)
        self.taken.discard(o)
        if self.load.get(inl, 0) > 0:
            self.load[inl] -= 1
        if bad is not None:
            self.blocked.add(bad)

    def plan_pulse(self, budget=20000):
        """A route of its own from a free inlet to the side of a planned harvester, never beside two harvesters
        (a second one would feed it). Commits it. Returns (ore, tiles) or None."""
        free = [(t, d) for t, d in self.inlets if t not in self.taken and self.env.get(t) == 0 and t not in self.bseen
                and t not in self.others_inl]
        harv = self.claimed
        best = None
        n = 0
        for inl, d0 in free:
            prev = {inl: None}
            q = deque([inl])
            while q and n < budget:
                t = q.popleft()
                n += 1
                hit = [h for h in harv if abs(h[0] - t[0]) + abs(h[1] - t[1]) == 1]
                if hit:
                    path = []
                    u = t
                    while u is not None:
                        path.append(u)
                        u = prev[u]
                    path.reverse()
                    if best is None or len(path) < len(best[1]):
                        best = (hit[0], path, d0)
                    break
                for dx, dy in N4:
                    u = (t[0] + dx, t[1] + dy)
                    if u in prev or not self.buildable(u):
                        continue
                    if sum(1 for h in harv if abs(h[0] - u[0]) + abs(h[1] - u[1]) == 1) > 1:
                        continue
                    prev[u] = t
                    q.append(u)
        if best is None:
            return None
        o, path, d0 = best
        tiles = []
        for k, t in enumerate(path):
            d = d0 if k == 0 else DNAME[(path[k - 1][0] - t[0], path[k - 1][1] - t[1])]
            tiles.append((t, d))
            self.route[t] = (d, path[0])
            self.taken.add(t)
        self.pulse = (o, [t for t, _ in tiles])
        return o, tiles

    # ---- walking -------------------------------------------------------------------------------------------------
    def frontier(self):
        out = set()
        for t, e in self.env.items():
            if e in (1, 5):
                continue
            for dx, dy in N4:
                u = (t[0] + dx, t[1] + dy)
                if u not in self.env and 0 <= u[0] < self.W and 0 <= u[1] < self.H and self.mine_side(u):
                    out.add(t)
                    break
        return out

    def walk_step(self, pos, goals, passable, budget=4000):
        """Next tile of a shortest 4-way walk from POS to any tile of GOALS over tiles where passable(t) holds."""
        if pos in goals:
            return pos
        prev = {pos: None}
        q = deque([pos])
        n = 0
        while q and n < budget:
            t = q.popleft()
            n += 1
            for dx, dy in N4:
                u = (t[0] + dx, t[1] + dy)
                if u in prev or not passable(u):
                    continue
                prev[u] = t
                if u in goals:
                    while prev[u] != pos:
                        u = prev[u]
                    return u
                q.append(u)
        return None

    # ---- claim words (a 32-bit team store) -------------------------------------------------------------------------
    @staticmethod
    def pack_ore(t):
        return 0 if t is None else ((t[0] << 8) | t[1]) + 1

    @staticmethod
    def unpack_ore(v):
        if not v:
            return None
        v -= 1
        return (v >> 8, v & 255)

    def inlet_mask(self):
        m = 0
        for b, (t, _d) in enumerate(self.inlets):
            if self.load.get(t, 0) > 0 or t in self.route:
                m |= 1 << b
        return m

    def inlets_of_mask(self, m):
        return {t for b, (t, _d) in enumerate(self.inlets) if m >> b & 1}
