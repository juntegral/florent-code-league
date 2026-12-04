"""Per-unit map memory, built only from what this unit has sensed (docs/build-v16-2026-12-02.md 2.1).

Flat arrays indexed i = y*W + x. Static terrain is read once per tile; buildings and bots are refreshed for every tile in
vision each turn. Symmetry (rotation / mirror x / mirror y) is narrowed from seen core, wall and ore only (symm.py) and gives the enemy
core only once every candidate left agrees. tmpl.board(mem) turns these arrays into the template board (tmpl.py)."""
from fcode import EntityType, Position

import symm
import tmpl
from const import (CD, D8, E_UNK, E_WALL, E_VOID, ENV_CODE, K_CONV, K_CORE, K_HARV, K_MINE, K_NONE, K_SPIKE,
                   KIND_CODE, T_ENEMY, T_NONE, T_OWN, TURRETS, DIR8, K_SENT, K_GUN)


assert (symm.E_UNK, symm.E_WALL, symm.E_TI, symm.E_VOLT) == (E_UNK, E_WALL, 3, 4)
assert (tmpl.K_CORE, tmpl.K_HARV, tmpl.K_MINE, tmpl.E_VOID) == (K_CORE, K_HARV, K_MINE, E_VOID)


class Mem:
    def __init__(self, ct):
        self.W = W = ct.get_map_width()
        self.H = H = ct.get_map_height()
        self.N = N = W * H
        self.team = ct.get_team()
        self.env = bytearray(N)
        self.bk = bytearray(N)
        self.bt = bytearray(N)
        self.bdir = bytearray(N)          # conveyor/splitter facing as card index + 1 (0 = none / not cardinal)
        self.bid = {}                     # tile -> entity id of buildings seen this turn
        self.full = {}                    # inlet tile -> round its line was last seen full (see_full)
        self.ebot = {}                    # tile -> id of enemy builder seen this turn
        self.obot = set()                 # tiles of own builders seen this turn (others)
        self.vis = []                     # tiles in vision this turn
        self.net = {}                     # own conveyor tile -> card dir (ever seen / built); repair memory
        self.harv = set()                 # own harvester tiles ever seen / built
        self.broken = {}                  # tile -> ('c', dir) | ('h', 0): own piece seen missing, round
        self.eturret = {}                 # enemy turret tile -> (kind, round last seen)
        self.efacing = {}                 # enemy sentinel / gunner tile -> facing (D8 index)
        self.ebuild = {}                  # enemy non-turret building tile -> (kind, round)  (barriers, conveyors, harv)
        self.core = None                  # own core top-left (x, y)
        self.ecore = None                 # enemy core top-left when seen
        self.syms = list(symm.SYMS)
        self.evid = set()                 # seen wall / ore tiles (symmetry evidence, symm.py)
        self.round = 0
        self.ore = set()                  # ore tiles known (Ti and Voltium)
        self.emine = {}                   # tile -> round: hidden enemy mine found by a failed build check (builder.probe)
        self.pit = None
        try:
            self.pit = ct.get_pit()
        except Exception:
            self.pit = None

    # ---------------------------------------------------------------- geometry
    def idx(self, x, y):
        return y * self.W + x

    def xy(self, i):
        return i % self.W, i // self.W

    def inb(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H

    def nb4(self, i):
        x, y = i % self.W, i // self.W
        out = []
        for d, (dx, dy) in enumerate(CD):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.W and 0 <= ny < self.H:
                out.append((ny * self.W + nx, d))
        return out

    def nb8(self, i):
        x, y = i % self.W, i // self.W
        out = []
        for dx, dy in D8:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.W and 0 <= ny < self.H:
                out.append(ny * self.W + nx)
        return out

    def cheb(self, a, b):
        W = self.W
        return max(abs(a % W - b % W), abs(a // W - b // W))

    def man(self, a, b):
        W = self.W
        return abs(a % W - b % W) + abs(a // W - b // W)

    def d2(self, a, b):
        W = self.W
        dx, dy = a % W - b % W, a // W - b // W
        return dx * dx + dy * dy

    def pos(self, i):
        return Position(i % self.W, i // self.W)

    def core_tiles(self, c):
        if c is None:
            return []
        x, y = c
        return [self.idx(x + a, y + b) for b in (0, 1) for a in (0, 1) if self.inb(x + a, y + b)]

    def core_cheb(self, i, c):
        """Chebyshev distance from tile i to the 2x2 core with top-left c."""
        x, y = i % self.W, i // self.W
        dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
        dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
        return max(dx, dy)

    def core_d2(self, i, c):
        x, y = i % self.W, i // self.W
        dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
        dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
        return dx * dx + dy * dy

    # ---------------------------------------------------------------- symmetry
    def image(self, i, s):
        return symm.image(self.W, self.H, i, s)

    def core_image(self, s):
        return symm.core_image(self.W, self.H, self.core, s)

    def enemy_core_guess(self):
        """The enemy core when seen, or when every symmetry candidate left agrees on it (symm.py); else None.
        Nothing is assumed while the candidates disagree (user ruling 2026-12-02 21:0x)."""
        return symm.agreed_core(self.syms, self.W, self.H, self.core, self.ecore)

    def sym_probe(self):
        """Unseen tiles whose sight would drop a symmetry candidate (symm.probe_tiles)."""
        return symm.probe_tiles(self.syms, self.env, self.W, self.H, self.evid, self.core)

    # ---------------------------------------------------------------- sensing
    def sense(self, ct, r):
        self.round = r
        W = self.W
        env, bk, bt, bdir = self.env, self.bk, self.bt, self.bdir
        vis = []
        for p in ct.get_nearby_tiles():
            i = p.y * W + p.x
            vis.append(i)
            if env[i] == E_UNK:
                try:
                    e = ENV_CODE.get(ct.get_tile_env(p), 1)
                except Exception:
                    continue
                env[i] = e
                if e == 3 or e == 4:
                    self.ore.add(i)
                if e == E_WALL or e == 3 or e == 4:
                    self.evid.add(i)
                if len(self.syms) > 1:
                    self.syms = symm.check_tile(self.syms, env, W, self.H, i)
        self.vis = vis
        # remember what stood here before, to see own pieces go missing
        prev_own = {}
        for i in vis:
            if bt[i] == T_OWN and (bk[i] == K_CONV or bk[i] == K_HARV):
                prev_own[i] = bk[i]
            bk[i] = K_NONE
            bt[i] = T_NONE
            bdir[i] = 0
        bid = {}
        me = self.team
        for b in ct.get_nearby_buildings():
            try:
                p = ct.get_position(b)
                et = ct.get_entity_type(b)
                tm = ct.get_team(b)
            except Exception:
                continue
            k = KIND_CODE.get(et, 0)
            t = T_OWN if tm == me else T_ENEMY
            if k == K_CORE:
                if t == T_OWN:
                    self.core = (p.x, p.y)
                else:
                    self.ecore = (p.x, p.y)
                for j in self.core_tiles((p.x, p.y)):
                    bk[j] = K_CORE
                    bt[j] = t
                    bid[j] = b
                continue
            i = p.y * W + p.x
            bk[i] = k
            bt[i] = t
            bid[i] = b
            if k == K_CONV:
                try:
                    d = ct.get_direction(b)
                    for c in range(4):
                        if CARD_DIRS[c] == d:
                            bdir[i] = c + 1
                except Exception:
                    pass
            elif t == T_ENEMY and (k == K_SENT or k == K_GUN):
                try:
                    d = ct.get_direction(b)
                    for c in range(8):
                        if DIR8[c] == d:
                            self.efacing[i] = c
                except Exception:
                    pass
        self.bid = bid
        if r % 3 == 0:
            self.see_full(ct, r)
        # hidden enemy mines stay marked until a seen building stands there or a probe finds the tile free
        for i in list(self.emine):
            if bk[i] == K_NONE:
                bk[i] = K_MINE
                bt[i] = T_ENEMY
            elif not (bk[i] == K_MINE and bt[i] == T_ENEMY):
                del self.emine[i]
        # own pieces: memory and missing pieces
        for i in vis:
            k = bk[i]
            if bt[i] == T_OWN:
                if k == K_CONV and bdir[i]:
                    self.net[i] = bdir[i] - 1
                    self.broken.pop(i, None)
                elif k == K_HARV:
                    self.harv.add(i)
                    self.broken.pop(i, None)
            elif bt[i] == T_ENEMY:
                if k in TURRETS:
                    self.eturret[i] = (k, r)
                elif k != K_MINE:
                    self.ebuild[i] = (k, r)
            if bt[i] != T_ENEMY:
                self.eturret.pop(i, None)
                self.ebuild.pop(i, None)
            if k == K_NONE or bt[i] == T_ENEMY:
                if i in self.net:
                    self.broken[i] = ("c", self.net[i], r)
                if i in self.harv:
                    self.broken[i] = ("h", 0, r)
        # bots
        ebot = {}
        obot = set()
        myid = ct.get_id()
        for u in ct.get_nearby_units():
            try:
                if ct.get_entity_type(u) != EntityType.BUILDER_BOT or u == myid:
                    continue
                p = ct.get_position(u)
                tm = ct.get_team(u)
            except Exception:
                continue
            i = p.y * W + p.x
            if tm == me:
                obot.add(i)
            else:
                ebot[i] = u
        self.ebot = ebot
        self.obot = obot
        if len(self.syms) > 1:
            self.syms = symm.check_core(self.syms, env, W, self.H, self.core, self.ecore)

    # ---------------------------------------------------------------- tile questions
    def walkable(self, i):
        e = self.env[i]
        if e == E_WALL or e == E_VOID:
            return False
        k = self.bk[i]
        if k == K_NONE or k == K_CONV or k == 3:
            return True
        return k == K_MINE and self.bt[i] == T_OWN

    def buildable(self, i):
        """Empty of buildings (own mine counts as free: destroy is free) and not wall/void."""
        e = self.env[i]
        if e == E_WALL or e == E_VOID:
            return False
        k = self.bk[i]
        return k == K_NONE or (k == K_MINE and self.bt[i] == T_OWN)

    def fire_line(self, i):
        """Tile on the line of a known enemy sentinel (5 straight / 4 diagonal along its facing, not blocked by walls
        or buildings, cannot turn: docs/florent-docs.md 1092, R-TUR-02, R-SEN-03) or gunner (3 / 2, first target)."""
        for j, (k, _) in self.eturret.items():
            if k != K_SENT and k != K_GUN:
                continue
            c = self.efacing.get(j)
            if c is None:
                continue
            dx, dy = D8[c]
            reach = (4 if dx and dy else 5) if k == K_SENT else (2 if dx and dy else 3)
            jx, jy = j % self.W, j // self.W
            ix, iy = i % self.W, i // self.W
            for n in range(1, reach + 1):
                if jx + dx * n == ix and jy + dy * n == iy:
                    return True
        return False

    def spike_danger(self, i):
        """Tile within Chebyshev 1 of a known enemy spike."""
        if not self.eturret:
            return False
        for j, (k, _) in self.eturret.items():
            if k == K_SPIKE and self.cheb(i, j) <= 1:
                return True
        return False

    def connected(self):
        """Own conveyors whose arrows lead into the own core (as remembered), computed once per round."""
        if getattr(self, "_conn_r", -1) == self.round:
            return self._conn
        W, H = self.W, self.H
        coreset = set(self.core_tiles(self.core)) if self.core is not None else set()
        ok = {}
        for c in self.net:
            if c in ok:
                continue
            trail = []
            t = c
            res = False
            while True:
                if t in coreset:
                    res = True
                    break
                if t in ok:
                    res = ok[t]
                    break
                if self.bk[t] != K_CONV or self.bt[t] != T_OWN or t in trail:
                    res = False
                    break
                trail.append(t)
                d = self.bdir[t] - 1 if self.bdir[t] else self.net.get(t, -1)
                if d < 0:
                    break
                dx, dy = CD[d]
                x, y = t % W + dx, t // W + dy
                if not (0 <= x < W and 0 <= y < H):
                    break
                t = y * W + x
            for u in trail:
                ok[u] = res
        self._conn = {c for c, v in ok.items() if v}
        self._conn_r = self.round
        return self._conn

    def loads(self):
        """inlet tile -> harvesters feeding its line, and conveyor -> inlet, for conveyors that reach the core. A
        conveyor moves one stack a round and a harvester gives one every 4 rounds (R-HAR-02), so one line carries at
        most 4 harvesters (docs/build-own-econ-plan-2026-12-02.md 1)."""
        if getattr(self, "_load_r", -1) == self.round:
            return self._load, self._inlet
        conn = self.connected()
        W = self.W
        coreset = set(self.core_tiles(self.core)) if self.core is not None else set()
        inlet = {}
        for c in conn:
            if c in inlet:
                continue
            trail = []
            t = c
            res = None
            n = 0
            while t in conn and n < 200:
                if t in inlet:
                    res = inlet[t]
                    break
                trail.append(t)
                d = self.bdir[t] - 1 if self.bdir[t] else self.net.get(t, 0)
                dx, dy = CD[d]
                nt = (t // W + dy) * W + (t % W + dx)
                if nt in coreset:
                    res = t
                    break
                t = nt
                n += 1
            for u in trail:
                inlet[u] = res
        load = {}
        for h in self.harv:
            if h in self.broken:
                continue
            seen = set()
            for v, d in self.nb4(h):
                i = inlet.get(v)
                if i is not None and i not in seen:
                    seen.add(i)
                    load[i] = load.get(i, 0) + 1
        for i, rr in self.full.items():
            if self.round - rr <= 150:
                load[i] = max(load.get(i, 0), 4)
        self._load, self._inlet, self._load_r = load, inlet, self.round
        return load, inlet

    def see_full(self, ct, r):
        """Lines seen carrying a stack on (nearly) every tile are full: one line takes one stack a round, four
        harvesters fill it (R-HAR-02), more add nothing. Each builder's memory holds only the harvesters and conveyors
        it has seen, so loads() undercounts lines others built: local inari v75 (b1d767c) r162, ~30 harvesters, 16
        counted, chains planned onto an inlet whose load read 'none' ended at loads 13/6/5/5/4/4/2 at r500 (26
        harvesters' worth of 40; v75 75,310 to our 62,140). Server v124 vs Clankers inari: loads 9/8/6/4/4/4/2/1, 38
        harvesters, 67.5 a round to their 70 with 26 (scratchpad entload.py). Four or more of a line's tiles in sight,
        85%+ of them holding a stack: full (loads() reads 4+ for 150 rounds); under 60%: not."""
        if self.core is None:
            return
        load, inlet = self.loads()
        seen = {}
        for t, b in self.bid.items():
            i = inlet.get(t)
            if i is None or self.bk[t] != K_CONV or self.bt[t] != T_OWN:
                continue
            try:
                full = ct.get_stored_resource(b) is not None
            except Exception:
                continue
            a = seen.setdefault(i, [0, 0])
            a[0] += 1
            a[1] += 1 if full else 0
        for i, (n, f) in seen.items():
            if n < 4:
                continue
            if f >= 0.85 * n:
                self.full[i] = r
            elif f < 0.6 * n:
                self.full.pop(i, None)

    def own_assets(self):
        """Tiles of own harvesters and conveyors that are believed standing, plus the core."""
        out = [i for i in self.net if i not in self.broken]
        out += [i for i in self.harv if i not in self.broken]
        return out


CARD_DIRS = None


def _init():
    global CARD_DIRS
    from const import CARD
    CARD_DIRS = CARD


_init()
