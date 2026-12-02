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
        self.lost_cd = {}         # unspike.trunk (v106): tile -> facing (bdir) of my conveyor last seen lost there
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
        self.mines = set()        # tiles where an enemy mine was found and not yet cleared
        self.reuse = set()        # regrow.reuse (v46): my dead conveyors the chain plan may lay over (set by dec_claim.plan only)
        self.new_eturrets = []
        self.myturrets = {}       # tile -> EntityType of my turrets seen there
        self.mysdir = {}          # tile -> facing of my sentinels (defense.sen_face, v37: seen or built; a sentinel cannot rotate)
        # package 3 (docs/selection-argument-12.md 12.10 C1-7, C3-1): echain_ver +1 whenever an enemy chain building first
        # shows on a tile (the raider's look trigger); nav.launcher (lau_on, set by the builder like blocked_on): the 8
        # neighbours of every known enemy Launcher (lau_adj, empty when off), adjacent tile -> launcher tile (lau_of), the
        # launcher tiles seen in a rebuild (lau_known) and those new in the last one (lau_new, for the `lau known` line),
        # and the last walk's launcher verdict (lau_last: None or (kind, tile), nav.walk_bfs)
        self.echain_ver = 0
        # package 4 (docs/selection-argument-13.md 12.5 G1, 12.10 8): with k2 (line.relink, set by the builder) the tiles where
        # I saw my harvester go (harv_gone; a harvester of mine standing there again takes the tile out). Nothing of the
        # base reads it
        self.k2 = False
        self.harv_gone = set()
        self.lau_on = False
        self.lau_adj = set()
        self.lau_of = {}
        self.lau_known = set()
        self.lau_new = []
        self.lau_last = None
        # defense.stale (v118): with the switch on the builder sets seen = [-1] * N; sense then stamps every tile in my
        # vision with the round (seen[i]) and every enemy turret with the round I first held it (tur_first). None: off,
        # nothing is stamped (the base)
        self.seen = None
        self.tur_first = {}
        # cpu.hard_us (v65): the clock and the limit of the walk Builder.go_inner runs now (walk_clock None: no check, every
        # other walk) and whether that walk stopped at the limit (walk_cut; nav._walk / nav.walk_cost return None then)
        self.walk_clock = None
        self.walk_limit = 0
        self.walk_cut = False
        # nav.known_terrain (v139, kterr.py): kt = None (off), else 1 on every wall / void tile preset from the map's static
        # board and not yet seen; kt_seen counts preset tiles seen since, kt_bad the tiles seen that were not what the
        # board said (then every unseen preset is taken back out: the base's "unknown")
        self.kt = None
        self.kt_seen = 0
        self.kt_bad = 0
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

    def unload_kt(self):
        """nav.known_terrain: take every preset wall / void not yet seen back to unknown (the board did not match)."""
        kt = self.kt
        if kt is None:
            return
        env = self.env
        for i in range(self.N):
            if kt[i]:
                env[i] = 0
        self.kt = None

    # ---- buildings
    def own_mine(self, i):
        """A mine of my team stands on tile i (argument 11 12.3, R-MIN-05: my builders walk and stand on it; a build of mine
        there destroys it first, R-MIN-09). An enemy mine is never sensed (doc:1278), so a mine on my map is mine; the team
        test keeps that explicit. chain.ring "mine" (M1) and ring.cover (K1, package 4) lay mines; with both off no tile
        answers True."""
        return self.bkind[i] == K_MINE and self.bteam[i] == 1

    def set_building(self, i, b, kind, team, d):
        if team == 2 and kind in (K_CONV, K_SPLIT, K_HARV) and (self.bteam[i] != 2 or self.bkind[i] != kind):
            self.echain_ver += 1      # package 3 C1-7: a new enemy chain tile (a counter; nothing of the base reads it)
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
            self.harv_gone.discard(i)
        else:
            self.harv.discard(i)
        if kind == K_HARV and team == 2:
            self.eharv.add(i)
        else:
            self.eharv.discard(i)

    def clear_building(self, i):
        self.tur_first.pop(i, None)
        self.myturrets.pop(i, None)
        self.mysdir.pop(i, None)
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
            elif self.kt is not None and self.kt[i]:
                # nav.known_terrain: a preset wall / void seen for the first time - the base learns it here, so it joins
                # new_env (symmetry vote, same order); a tile that is not what the board said ends the preset
                self.kt[i] = 0
                self.kt_seen += 1
                e = ENVMAP.get(ct.get_tile_env(t), 1)
                if e != env[i]:
                    env[i] = e
                    self.kt_bad += 1
                    self.unload_kt()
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
                    et = ct.get_entity_type(b)
                    self.myturrets[p.y * W + p.x] = et
                    if et == EntityType.SENTINEL:
                        self.mysdir[p.y * W + p.x] = ct.get_direction(b)
                if k == K_TUR and team == 2:
                    et = ct.get_entity_type(b)
                    dr = None
                    if et == EntityType.SENTINEL or et == EntityType.GUNNER:
                        dr = ct.get_direction(b)
                    self.eturrets[p.y * W + p.x] = (et, dr)
                    if self.seen is not None and (p.y * W + p.x) not in self.tur_first:
                        self.tur_first[p.y * W + p.x] = ct.get_current_round()     # defense.stale (v118)
                    self.danger_dirty = True
                    self.tver += 1
                    self.new_eturrets.append((p.x, p.y, et))
        if self.seen is not None:
            r = ct.get_current_round()          # defense.stale (v118): the round each tile was last in my vision
            seen = self.seen
            for i in vis:
                seen[i] = r
        if self.blocked_on and self.eturrets:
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
                if self.k2 and bkind[i] == K_HARV and self.bteam[i] == 1:
                    self.harv_gone.add(i)         # package 4 G1: I saw my harvester go
                if b > 0:
                    self.lost.append((bkind[i], self.bteam[i], i))
                    if bkind[i] == K_CONV and self.bteam[i] == 1:
                        self.lost_cd[i] = self.bdir[i]    # unspike.trunk (v106): the lost conveyor's facing (re-lay)
                    if sp3 is not None and bkind[i] == K_CONV and self.bteam[i] == 1:
                        x = i % W
                        y = i // W
                        f1 = any(abs(s % W - x) <= 1 and abs(s // W - y) <= 1 for s in sp3)
                        self.lost3.append((i, self.bdir[i], f1))
                self.clear_building(i)
        # symmetry
        if len(self.cands) > 1:
            pre = self.pre
            for i in new_env:
                if pre[i]:
                    continue
                x = i % W
                y = i // W
                kt = self.kt
                for c in list(self.cands):
                    px, py = self.partner_xy(c, x, y)
                    j = py * W + px
                    if pre[j] or (kt is not None and kt[j]):
                        continue        # (kt: a preset tile not yet seen is "unknown" to the vote, as in the base)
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

    # ---- danger (path costs near enemy turrets)
    def rebuild_danger(self, ct, spike_cost, line_cost):
        self.danger_dirty = False
        if self.blocked_on:
            self.rebuild_blocked(ct.get_current_round())
        if self.lau_adj or self.lau_of:
            self.lau_adj = set()
            self.lau_of = {}
        self.lau_new = []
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
            elif et == EntityType.LAUNCHER and self.lau_on:
                # nav.launcher (argument 12 12.10 C3-1): a Launcher picks a builder up from its 8 neighbours only (R-LAU-05,
                # P45) and throws it onto its team's mine (R-MIN-06): those tiles get the spike cost and form lau_adj
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx = x + dx
                        ny = y + dy
                        if (dx or dy) and 0 <= nx < W and 0 <= ny < H:
                            j = ny * W + nx
                            if dg[j] < spike_cost:
                                dg[j] = spike_cost
                            self.lau_adj.add(j)
                            self.lau_of.setdefault(j, i)
                if i not in self.lau_known:
                    self.lau_known.add(i)
                    self.lau_new.append(i)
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
