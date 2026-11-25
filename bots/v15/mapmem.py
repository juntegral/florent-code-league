"""Per-unit map memory: terrain, buildings, symmetry candidates, enemy turrets, path danger and found mines."""
from fcode import Direction, EntityType, Environment, Position

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)
DIDX = {Direction.NORTH: 0, Direction.EAST: 1, Direction.SOUTH: 2, Direction.WEST: 3}

ENV_UNKNOWN = 0
ENV_EMPTY = 1
ENV_WALL = 2
ENV_TI = 3
ENV_VOLT = 4
ENV_VOID = 5

ENVMAP = {Environment.EMPTY: 1, Environment.WALL: 2, Environment.ORE_TITANIUM: 3, Environment.ORE_VOLTIUM: 4}
if hasattr(Environment, "VOID"):
    ENVMAP[Environment.VOID] = 5

K_CORE = 1
K_CONV = 2
K_SPLIT = 3
K_HARV = 4
K_BARR = 5
K_TUR = 6
K_MINE = 7
K_OTHER = 8

KINDMAP = {EntityType.CORE: 1, EntityType.CONVEYOR: 2, EntityType.SPLITTER: 3, EntityType.HARVESTER: 4,
           EntityType.BARRIER: 5, EntityType.GUNNER: 6, EntityType.SENTINEL: 6, EntityType.LAUNCHER: 6,
           EntityType.SPIKE: 6, EntityType.MINE: 7}


class MapMem:
    def __init__(self, ct):
        self.W = ct.get_map_width()
        self.H = ct.get_map_height()
        n = self.W * self.H
        self.N = n
        self.env = [0] * n
        self.bid = [0] * n
        self.bkind = [0] * n
        self.bteam = [0] * n      # 0 none, 1 mine, 2 enemy
        self.bdir = [0] * n       # 0 none, 1..4 = DIRS index + 1 (conveyor, splitter)
        self.pre = bytearray(n)   # 1 = terrain preset from the pit (not used for symmetry checks)
        self.nb = [None] * n
        self.reg = {}             # building id -> (tiles, kind, team, dir)
        self.lost = []            # (kind, team, tile) of buildings seen disappearing (debug)
        # line.relay (R3, dec_line.relay_note; off unless the builder sets r3): (tile, direction 1..4, F1) of my conveyors
        # seen disappearing, copied before clear_building wipes them; F1 = an enemy spike this memory held stood within
        # Chebyshev 1 of the tile at that turn (the spikes held before any tile of this sweep was cleared)
        self.r3 = False
        self.lost3 = []
        self.conv = set()         # my conveyor tiles
        self.harv = set()         # my harvester tiles
        self.eharv = set()        # enemy harvester tiles (v14 gate.ahead: builders count them in their heartbeats)
        self.me = ct.get_team()
        self.cands = [1, 2, 3]    # symmetry candidates: 1 rotation, 2 left-right, 3 up-down
        self.my_core = None
        self.enemy_core = None
        self.eturrets = {}        # tile -> (EntityType, Direction) of an enemy turret seen there
        self.danger = None        # list of extra path cost per tile, or None when no enemy turret is known
        self.danger_dirty = False
        self.tver = 0             # world_threat: +1 whenever eturrets changes (the map is recomputed only then)
        self.threat = None        # world_threat.Threat of this memory (world_threat.threat)
        self.blocked = set()      # c3.narrow: tiles in reach of a known enemy spike (empty on economy maps or when off)
        self.blocked_on = False   # set by the builder on combat maps with c3.narrow
        self.blocked_age = 60
        self.blocked_r = -1
        self.tur_seen = {}        # enemy turret tile -> round it was last in my vision
        # v13 chain.avoid (docs/selection-argument-5.md 5.1): the 8 tiles around every enemy spike this unit knows (the
        # same count as c3.narrow's blocked set, its own switch); spikes_gone = enemy spike tiles seen empty this turn
        self.reach_on = False
        self.reach = set()
        self.reach_r = -1
        self.spikes_gone = []
        self.mines = set()        # tiles where an enemy mine was found and not yet cleared
        self.new_eturrets = []
        self.myturrets = {}       # tile -> EntityType of my turrets seen there
        pit = ct.get_pit()
        if pit is not None:
            axis, at, width = pit
            for k in range(at, at + width):
                if axis == "x":
                    for y in range(self.H):
                        if 0 <= k < self.W:
                            self.env[y * self.W + k] = 5
                            self.pre[y * self.W + k] = 1
                else:
                    for x in range(self.W):
                        if 0 <= k < self.H:
                            self.env[k * self.W + x] = 5
                            self.pre[k * self.W + x] = 1

    # ---- geometry
    def nbrs(self, i):
        t = self.nb[i]
        if t is None:
            W = self.W
            x = i % W
            y = i // W
            n = []
            if y > 0:
                n.append((i - W, 0))
            if x < W - 1:
                n.append((i + 1, 1))
            if y < self.H - 1:
                n.append((i + W, 2))
            if x > 0:
                n.append((i - 1, 3))
            t = tuple(n)
            self.nb[i] = t
        return t

    def step(self, i, d):
        """Index of the tile one step from i in direction d (0..3), or -1 when off the map."""
        W = self.W
        x = i % W + DX[d]
        y = i // W + DY[d]
        if x < 0 or y < 0 or x >= W or y >= self.H:
            return -1
        return y * W + x

    def dir_between(self, a, b):
        """Direction index of the step from tile a to the adjacent tile b, or -1."""
        W = self.W
        dx = b % W - a % W
        dy = b // W - a // W
        if dx == 0 and dy == -1:
            return 0
        if dx == 1 and dy == 0:
            return 1
        if dx == 0 and dy == 1:
            return 2
        if dx == -1 and dy == 0:
            return 3
        return -1

    # ---- symmetry
    def partner_xy(self, c, x, y):
        if c == 1:
            return self.W - 1 - x, self.H - 1 - y
        if c == 2:
            return self.W - 1 - x, y
        return x, self.H - 1 - y

    def core_partner_xy(self, c, cx, cy):
        """Top-left of the enemy 2x2 core when the symmetry is c."""
        if c == 1:
            return self.W - 2 - cx, self.H - 2 - cy
        if c == 2:
            return self.W - 2 - cx, cy
        return cx, self.H - 2 - cy

    def sym_code(self):
        return self.cands[0] if len(self.cands) == 1 else 0

    def enemy_guess(self, mycore):
        if self.enemy_core is not None:
            return self.enemy_core
        if self.cands and mycore is not None:
            return self.core_partner_xy(self.cands[0], mycore[0], mycore[1])
        return None

    def set_enemy_core(self, ex, ey):
        self.enemy_core = (ex, ey)
        if self.my_core is not None:
            keep = [c for c in self.cands if self.core_partner_xy(c, self.my_core[0], self.my_core[1]) == (ex, ey)]
            if keep:
                self.cands = keep

    # ---- buildings
    def set_building(self, i, b, kind, team, d):
        self.bid[i] = b
        self.bkind[i] = kind
        self.bteam[i] = team
        self.bdir[i] = d
        if kind == K_CONV and team == 1:
            self.conv.add(i)
        else:
            self.conv.discard(i)
        if kind == K_HARV and team == 1:
            self.harv.add(i)
        else:
            self.harv.discard(i)
        if kind == K_HARV and team == 2:
            self.eharv.add(i)
        else:
            self.eharv.discard(i)

    def clear_building(self, i):
        self.myturrets.pop(i, None)
        if i in self.eturrets:
            del self.eturrets[i]
            self.danger_dirty = True
            self.tver += 1
        self.bid[i] = 0
        self.bkind[i] = 0
        self.bteam[i] = 0
        self.bdir[i] = 0
        self.conv.discard(i)
        self.harv.discard(i)
        self.eharv.discard(i)

    # ---- sensing
    def sense(self, ct):
        """Update memory from what this unit sees. Returns (new_ores, new_enemy_core).
        new_ores: list of (x, y, kind) newly seen free ore tiles, kind 0 titanium / 1 voltium."""
        W = self.W
        env = self.env
        new_env = []
        vis = []
        for t in ct.get_nearby_tiles():
            i = t.y * W + t.x
            vis.append(i)
            if env[i] == 0:
                env[i] = ENVMAP.get(ct.get_tile_env(t), 1)
                new_env.append(i)
        self.new_eturrets = []
        ids = ct.get_nearby_buildings()
        idset = set(ids)
        new_enemy = None
        bid_now = self.bid
        for b in ids:
            info = self.reg.get(b)
            if info is not None:
                # known building: put it back if its tile was cleared by mistake
                t0 = info[0][0]
                if bid_now[t0] != b:
                    for t in info[0]:
                        self.set_building(t, b, info[1], info[2], info[3])
                continue
            p = ct.get_position(b)
            k = KINDMAP.get(ct.get_entity_type(b), K_OTHER)
            team = 1 if ct.get_team(b) == self.me else 2
            d = 0
            if k == K_CONV or k == K_SPLIT:
                d = DIDX.get(ct.get_direction(b), -1) + 1
            if k == K_CORE:
                tl = []
                for dx in (0, 1):
                    for dy in (0, 1):
                        x = p.x + dx
                        y = p.y + dy
                        if x < self.W and y < self.H:
                            self.set_building(y * W + x, b, k, team, 0)
                            tl.append(y * W + x)
                self.reg[b] = (tl, k, team, 0)
                if team == 1:
                    self.my_core = (p.x, p.y)
                elif self.enemy_core is None:
                    new_enemy = (p.x, p.y)
                    self.set_enemy_core(p.x, p.y)
            else:
                self.set_building(p.y * W + p.x, b, k, team, d)
                self.reg[b] = ([p.y * W + p.x], k, team, d)
                if k == K_TUR and team == 1:
                    self.myturrets[p.y * W + p.x] = ct.get_entity_type(b)
                if k == K_TUR and team == 2:
                    et = ct.get_entity_type(b)
                    dr = None
                    if et == EntityType.SENTINEL or et == EntityType.GUNNER:
                        dr = ct.get_direction(b)
                    self.eturrets[p.y * W + p.x] = (et, dr)
                    self.danger_dirty = True
                    self.tver += 1
                    self.new_eturrets.append((p.x, p.y, et))
        if (self.blocked_on or self.reach_on) and self.eturrets:
            r = ct.get_current_round()
            for i in vis:
                if i in self.eturrets:
                    self.tur_seen[i] = r
        bid = self.bid
        bkind = self.bkind
        sp3 = None
        if self.r3:
            sp3 = [t for t, (et, dr) in self.eturrets.items() if et == EntityType.SPIKE]
        for i in vis:
            b = bid[i]
            if b != 0 and b not in idset and bkind[i] != K_CORE:
                if b > 0:
                    self.lost.append((bkind[i], self.bteam[i], i))
                    if sp3 is not None and bkind[i] == K_CONV and self.bteam[i] == 1:
                        x = i % W
                        y = i // W
                        f1 = any(abs(s % W - x) <= 1 and abs(s // W - y) <= 1 for s in sp3)
                        self.lost3.append((i, self.bdir[i], f1))
                if self.reach_on and i in self.eturrets and self.eturrets[i][0] == EntityType.SPIKE:
                    self.spikes_gone.append(i)
                self.clear_building(i)
        # symmetry
        if len(self.cands) > 1:
            pre = self.pre
            for i in new_env:
                if pre[i]:
                    continue
                x = i % W
                y = i // W
                for c in list(self.cands):
                    px, py = self.partner_xy(c, x, y)
                    j = py * W + px
                    if pre[j]:
                        continue
                    e2 = env[j]
                    if e2 != 0 and e2 != env[i] and len(self.cands) > 1:
                        self.cands.remove(c)
        ores = []
        for i in new_env:
            e = env[i]
            if (e == 3 or e == 4) and self.bkind[i] == 0:
                ores.append((i % W, i // W, 0 if e == 3 else 1))
        return ores, new_enemy

    # ---- c3.narrow: spike reach
    def rebuild_blocked(self, r):
        """The 8 neighbours of every known enemy spike: its strike hits a bot there for 12 (R-SPK-01). An enemy spike is
        never on my core's 4x4 block (R-SPK-02), so the ring beside my core is reached only from Chebyshev 2. A spike not
        in my vision for blocked_age rounds may be gone: its reach lapses until it is seen again."""
        self.blocked_r = r
        bl = set()
        if self.blocked_on:
            W = self.W
            H = self.H
            for i, (et, dr) in self.eturrets.items():
                if et != EntityType.SPIKE or r - self.tur_seen.get(i, r) > self.blocked_age:
                    continue
                x = i % W
                y = i // W
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H:
                            bl.add((y + dy) * W + x + dx)
        self.blocked = bl

    def live_spikes(self, r, age):
        """Enemy spikes this unit knows, less those not in its vision for more than age rounds (c3.age: a spike not seen
        for a while may be gone, its reach lapses until it is seen again)."""
        return [i for i, (et, dr) in self.eturrets.items()
                if et == EntityType.SPIKE and r - self.tur_seen.get(i, r) <= age]

    def rebuild_reach(self, r, age):
        """chain.avoid: the 8 neighbours of every live known enemy spike (R-SPK-01), the set rebuild_blocked counts."""
        self.reach_r = r
        W = self.W
        H = self.H
        rc = set()
        for i in self.live_spikes(r, age):
            x = i % W
            y = i // W
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H:
                        rc.add((y + dy) * W + x + dx)
        self.reach = rc
        return rc

    # ---- danger (path costs near enemy turrets)
    def rebuild_danger(self, ct, spike_cost, line_cost):
        self.danger_dirty = False
        if self.blocked_on:
            self.rebuild_blocked(ct.get_current_round())
        if not self.eturrets:
            self.danger = None
            return
        W = self.W
        H = self.H
        dg = [0] * self.N
        for i, (et, dr) in self.eturrets.items():
            x = i % W
            y = i // W
            if et == EntityType.SPIKE:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx = x + dx
                        ny = y + dy
                        if 0 <= nx < W and 0 <= ny < H:
                            j = ny * W + nx
                            if dg[j] < spike_cost:
                                dg[j] = spike_cost
            elif dr is not None:
                try:
                    tiles = ct.get_attackable_tiles_from(Position(x, y), dr, et)
                except Exception:
                    tiles = []
                for t in tiles:
                    if 0 <= t.x < W and 0 <= t.y < H:
                        j = t.y * W + t.x
                        if dg[j] < line_cost:
                            dg[j] = line_cost
        self.danger = dg
