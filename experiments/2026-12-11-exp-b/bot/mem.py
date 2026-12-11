"""Per-unit map memory, built only from what this unit has sensed (docs/build-v16-2026-12-02.md 2.1).

Flat arrays indexed i = y*W + x. Static terrain is read once per tile; buildings and bots are refreshed for every tile in
vision each turn. Symmetry (rotation / mirror x / mirror y) is narrowed from seen core, wall and ore only (symm.py) and gives the enemy
core only once every candidate left agrees. tmpl.board(mem) turns these arrays into the template board (tmpl.py)."""
from fcode import EntityType, Position

import ledger
import log
import symm
import tmpl
from const import (CD, D8, LINE_CAP, E_EMPTY, E_TI, E_UNK, E_VOLT, E_WALL, E_VOID, ENV_CODE, K_BAR, K_CONV, K_CORE, K_HARV, K_MINE, K_NONE, K_SPIKE, K_SPLIT,
                   KIND_CODE, T_ENEMY, T_NONE, T_OWN, TURRETS, DIR8, K_SENT, K_GUN)


assert (symm.E_UNK, symm.E_WALL, symm.E_TI, symm.E_VOLT) == (E_UNK, E_WALL, 3, 4)
assert (tmpl.K_CORE, tmpl.K_HARV, tmpl.K_MINE, tmpl.E_VOID) == (K_CORE, K_HARV, K_MINE, E_VOID)

_NB = {}                              # (4|8, W, H, offsets) -> per-tile neighbour tuples (nb4 / nb8)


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
        self.stall = {}                   # own conveyor tile in sight -> (stack id it holds, round first seen there)
        self.doubt = {}                   # remembered line tile out of sight behind a stalled stack -> round (see_stalls)
        self.spiker = {}                  # enemy builder id -> [spikes seen placed, tile, round last seen, tile held since]
        self.epark = {}                   # enemy builder id -> [tile, round it came there] (every seen enemy builder)
        self.spk_new = []                 # this round: (builder id, its tile, new spike tile) (see_spikers)
        try:
            self.is_bot = ct.get_entity_type() == EntityType.BUILDER_BOT
        except Exception:
            self.is_bot = False
        self.pit = None
        try:
            self.pit = ct.get_pit()
        except Exception:
            self.pit = None
        self.fx = self.fy = False         # seat frame (set_frame): flip x / y that brings our core to the bottom-right
        self.o4 = (0, 1, 2, 3)            # CD indices in seat-frame order N, E, S, W
        self.cd4 = tuple((d, CD[d][0], CD[d][1]) for d in self.o4)
        self.d8 = D8                      # D8 offsets in seat-frame order
        self._fkey = None
        ledger.attach(self)               # self.lg: income ledger; self.ecut: enemy harvester / belt tiles seen gone

    # ---------------------------------------------------------------- geometry
    def idx(self, x, y):
        return y * self.W + x

    def xy(self, i):
        return i % self.W, i // self.W

    def inb(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H

    def nb4(self, i):
        c = self.__dict__.get("_nb4c")
        if c is None or c[0] is not self.cd4:
            W, H = self.W, self.H
            tab = _NB.get((4, W, H, self.cd4))
            if tab is not None:
                c = self._nb4c = (self.cd4, tab)
                return tab[i]
            tab = []
            for j in range(self.N):
                x, y = j % W, j // W
                out = []
                for d, dx, dy in self.cd4:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H:
                        out.append((ny * W + nx, d))
                tab.append(tuple(out))
            _NB[(4, W, H, self.cd4)] = tab
            c = self._nb4c = (self.cd4, tab)
        return c[1][i]

    def nb8(self, i):
        c = self.__dict__.get("_nb8c")
        if c is None or c[0] is not self.d8:
            W, H = self.W, self.H
            tab = _NB.get((8, W, H, self.d8))
            if tab is not None:
                c = self._nb8c = (self.d8, tab)
                return tab[i]
            tab = []
            for j in range(self.N):
                x, y = j % W, j // W
                out = []
                for dx, dy in self.d8:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H:
                        out.append(ny * W + nx)
                tab.append(tuple(out))
            _NB[(8, W, H, self.d8)] = tab
            c = self._nb8c = (self.d8, tab)
        return c[1][i]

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

    def inlet_routes(self, gone=None):
        """Inlets (the 8 tiles orthogonally beside our core) a line can still reach: the inlet and a 4-connected walk
        from it to a tile 3 from the core (Chebyshev) are free of walls, void and enemy buildings (a conveyor cannot go
        on any of them; docs/florent-docs.md 1376: a barrier blocks, only its 30 HP removes it). Unknown tiles count as
        free. gone: an enemy building tile taken as removed. Number of such inlets."""
        c = self.core
        if c is None:
            return 8
        env, bk, bt = self.env, self.bk, self.bt
        core = set(self.core_tiles(c))

        def free(i):
            if i in core or env[i] == E_WALL or env[i] == E_VOID:
                return False
            return i == gone or bt[i] != T_ENEMY or bk[i] in (K_NONE, K_MINE)
        seen = set()
        n = 0
        for ct_ in core:
            for i, _ in self.nb4(ct_):
                if i in core or i in seen or not free(i):
                    continue
                # flood from this inlet inside the 3-ring; every inlet the flood touches shares its verdict
                comp, stack, out = {i}, [i], False
                while stack:
                    v = stack.pop()
                    if self.core_cheb(v, c) >= 3:
                        out = True
                        break
                    for w, _ in self.nb4(v):
                        if w not in comp and free(w):
                            comp.add(w)
                            stack.append(w)
                for ct2 in core:
                    for j, _ in self.nb4(ct2):
                        if j not in core and j in comp and j not in seen:
                            seen.add(j)
                            n += 1 if out else 0
        return n

    def unseal_tiles(self, starved=False):
        """Our core sealed (no inlet a line can reach, inlet_routes() 0), or starved (no titanium delivered for a
        while, core.turn) with some inlet shut: the enemy buildings within 2 of the core whose removal alone gives an
        inlet back (more inlets than now). Server v130 Pantheon lofoten B: 9 of 12 ring tiles under barriers from
        r200, two inlets still open, 170 Ti collected r40-r410 and no unseal (experiments/2026-12-04-weak/seal.txt). Server v137 Fable lofoten A: barriers on 6 of 8 inlets r46-r81 (the other
        two in the map corner behind them), 170 Ti collected r50-r400; Merch hallands A r88-r130 the same, 190 to r1000.
        Only those a builder can answer from out of enemy spike reach (safe_stand; a guarded one waits for the answer
        to its spike).
        Empty while one inlet is open. {tile: (inlets it gives back, safe_stand)}, once a round."""
        key = (self.round, starved)
        if getattr(self, "_unseal", (None, None))[0] == key:
            return self._unseal[1]
        out = {}
        base = self.inlet_routes() if self.core is not None else 8
        if base == 0 or (starved and base < 8):
            for i in self._near_core(2):
                if self.bt[i] == T_ENEMY and self.bk[i] not in (K_NONE, K_MINE, K_CORE):
                    n = self.inlet_routes(i)
                    st = self.safe_stand(i) if n > base else 0
                    if st:
                        out[i] = (n, st)
        self._unseal = (key, out)
        return out

    def safe_stand(self, i):
        """How a builder can take enemy building i down from out of every known enemy spike's 8 tiles, joined to a tile 3
        from the core by a walk on such tiles: 2 a stand orthogonally beside i (hits, or a spike from there), 1 only a
        spike site beside i (Chebyshev 1, buildable, not an inlet) with such a stand beside it, 0 neither. Local puppet
        mt137_hallands_A: the barrier giving most inlets back, (2,0), had its stands under the spike (4,1) or shut in
        the map corner; three builders picked it at r132 and found no safe walk (DEF.far). Server v137 Merch hallands A
        (sealed r130-r1000): every inlet barrier's stands lay in the reach of the spikes (4,1), (4,3), (2,4)."""
        spk = [j for j, (k, _) in self.eturret.items() if k == K_SPIKE]
        c = self.core
        memo = {}

        def ok(v):
            return self.walkable(v) and not any(self.cheb(v, j) <= 1 for j in spk)

        def out(v0):
            if v0 in memo:
                return memo[v0]
            res = False
            if ok(v0):
                comp, stack = {v0}, [v0]
                while stack:
                    v = stack.pop()
                    if self.core_cheb(v, c) >= 3:
                        res = True
                        break
                    for w, _ in self.nb4(v):
                        if w not in comp and ok(w):
                            comp.add(w)
                            stack.append(w)
            memo[v0] = res
            return res
        if any(out(v) for v, _ in self.nb4(i)):
            return 2
        core = self.core_tiles(c)
        for s in self.nb8(i):
            if not self.buildable(s) or self.env[s] in (E_TI, E_VOLT) or any(self.man(s, x) == 1 for x in core):
                continue
            if any(out(v) for v, _ in self.nb4(s)):
                return 1
        return 0

    def _near_core(self, rad):
        x0, y0 = self.core
        out = []
        for y in range(y0 - rad, y0 + 2 + rad):
            for x in range(x0 - rad, x0 + 2 + rad):
                if self.inb(x, y):
                    out.append(y * self.W + x)
        return out

    def core_d2(self, i, c):
        x, y = i % self.W, i // self.W
        dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
        dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
        return dx * dx + dy * dy

    # ---------------------------------------------------------------- seat frame
    def set_frame(self):
        """Seat frame: flip x (fx) / flip y (fy) so our core lies in the bottom-right quarter. Server maps are point- or
        line-symmetric, so the enemy seat's frame is ours composed with the map's symmetry, and a tie broken in frame
        coordinates (ck, o4, d8: scan rows then columns ascending, N-E-S-W first) picks the symmetric image of the
        tile / direction the other seat picks, and leans toward the enemy's side of the map. Ties broken on absolute
        coordinates lean toward the top-left for both seats: toward the middle for the seat whose core is bottom-right
        and toward its own corner for the other. In local v16 mirror games the seats parted at r1-r2 (spawn tile,
        first hop; tjorn, fano, aland, ...), and on the server (v130-v140 top-5) seat A, top-left on the local copies of
        the server maps, won 27% to seat B's 49% (docs/analysis-2026-12-04-variance.md 4). The bottom-right frame keeps
        seat B's former choices and gives seat A their mirror image. Local vs v75 seed 1, 7 server maps + 8 bank maps,
        both seats: before A 8/15 B 12/15; top-left frame (A's old leaning for both) A 9/15 B 7/15; this frame A 11/15
        B 10/15, Ti collected at r150 on the server maps A 973 / B 974 (before 857 / 961). A core centre on a centre
        line leaves that axis to the symmetry: rotation flips it with the other axis, a mirror leaves it (unknown:
        left)."""
        c = self.core
        if c is None:
            return
        s = self.syms[0] if len(self.syms) == 1 else None
        if s is None and self.ecore is not None:
            hit = [t for t in self.syms if symm.core_image(self.W, self.H, c, t) == self.ecore]
            s = hit[0] if len(hit) == 1 else None
        key = (c, s)
        if key == self._fkey:
            return
        self._fkey = key
        sx, sy = 2 * c[0] + 2 - self.W, 2 * c[1] + 2 - self.H
        fx, fy = sx < 0, sy < 0
        if sx == 0:
            fx = fy if s == "rot" else False
        if sy == 0:
            fy = fx if s == "rot" else False
        self.fx, self.fy = fx, fy
        o4 = tuple(((d + 2) % 4 if (fy if d % 2 == 0 else fx) else d) for d in range(4))
        self.o4 = o4
        self.cd4 = tuple((d, CD[d][0], CD[d][1]) for d in o4)
        self.d8 = tuple((-dx if fx else dx, -dy if fy else dy) for dx, dy in D8)

    def ck(self, i):
        """Tile i's index in the seat frame (set_frame): the tie-break key that is the same for symmetric tiles."""
        x, y = i % self.W, i // self.W
        if self.fx:
            x = self.W - 1 - x
        if self.fy:
            y = self.H - 1 - y
        return y * self.W + x

    def ckxy(self, x, y):
        return self.ck(y * self.W + x)

    def order(self, tiles):
        """tiles (a set / dict of tile indices) in seat-frame order: a loop that keeps the first of equal scores picks
        the symmetric image of the other seat's pick (set / dict order follows the absolute index)."""
        return sorted(tiles, key=self.ck)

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
        # tiles in sight last round (a spike there that was not one then was placed since: see_spikers)
        pvis = set(self.vis) if self.round == r - 1 else None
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
        prev_en = {}
        pspk = set()
        for i in vis:
            if bt[i] == T_ENEMY and bk[i] == K_SPIKE:
                pspk.add(i)
            if bt[i] == T_OWN and (bk[i] == K_CONV or bk[i] == K_HARV):
                prev_own[i] = bk[i]
            elif bt[i] == T_ENEMY and (bk[i] == K_CONV or bk[i] == K_HARV or bk[i] == K_SPLIT):
                prev_en[i] = (bk[i], bdir[i])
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
        doubt = self.doubt
        for i in vis:
            k = bk[i]
            if doubt and i in doubt:
                del doubt[i]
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
        # ledger (ledger.py): enemy harvesters / belts that stood in sight and are gone now
        gone = {}
        for i, v in prev_en.items():
            if not (bt[i] == T_ENEMY and (bk[i] == K_CONV or bk[i] == K_HARV or bk[i] == K_SPLIT)):
                gone[i] = v
        ledger.observe(self, r, gone)
        if r % 50 == 0 and (not self.is_bot or self.lg.ecut):
            log.dl(ct, "LEDGER", *ledger.mark_args(self))
        if r & 1 and self.is_bot:
            self.see_stalls(ct, r)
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
        self.see_spikers(r, vis, pvis, pspk)
        if len(self.syms) > 1:
            self.syms = symm.check_core(self.syms, env, W, self.H, self.core, self.ecore)
        self.set_frame()

    def see_spikers(self, r, vis, pvis, pspk):
        """Enemy builders that place spikes by our pieces (defense.threat_list "spiker"). A spike on a tile we saw last
        round without one was built since, by a builder orthogonally next to it (builds are orthogonal only, docs/
        florent-docs.md 1774); every enemy builder on its 4 sides is noted with one more spike. Server v153 Coreflood
        hallands: three enemy builders placed 87 spikes that killed 336 of our pieces and took 12 damage in all; the
        spikes were destroyed by their own side (74 of 89, median life 22 rounds) before our side spike came, so the
        builder, not the spike, is what stays to be answered (experiments/2026-12-04-ideas/batch1.md H1).
        Also keeps, per noted builder, the tile it holds and the round it came there (act_bot waits for 2 rounds)."""
        self.spk_new = []
        sp = self.spiker
        if pvis is not None:
            bk, bt, ebot = self.bk, self.bt, self.ebot
            for i in vis:
                if bk[i] != K_SPIKE or bt[i] != T_ENEMY or i in pspk or i not in pvis:
                    continue
                for j, _ in self.nb4(i):
                    u = ebot.get(j)
                    if u is None:
                        continue
                    e = sp.get(u)
                    if e is None:
                        e = sp[u] = [0, j, r, r]
                    e[0] += 1
                    self.spk_new.append((u, j, i))
        ep = self.epark
        for j, u in self.ebot.items():
            e = ep.get(u)
            if e is None or e[0] != j:
                ep[u] = [j, r]
        if sp:
            for j, u in self.ebot.items():
                e = sp.get(u)
                if e is not None:
                    if e[1] != j:
                        e[1], e[3] = j, r
                    e[2] = r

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
        # a harvester beside several lines gives its stacks to them in turn (round robin, R-HAR-02): each line gets
        # its share, 1 / (lines it touches). Counted whole on every line before, so local varanger A vs v75 read
        # lines of 2.5 and 3.5 (replay) as 4+: no pulse site and no receiver all game, 40,280 Ti unspent at r1000.
        load = {}
        for h in self.harv:
            if h in self.broken:
                continue
            seen = set()
            for v, d in self.nb4(h):
                i = inlet.get(v)
                if i is not None:
                    seen.add(i)
            for i in seen:
                load[i] = load.get(i, 0) + 1.0 / len(seen)
        for i, rr in self.full.items():
            if self.round - rr <= 150:
                load[i] = max(load.get(i, 0), LINE_CAP)
        self._load, self._inlet, self._load_r = load, inlet, self.round
        return load, inlet

    def see_stalls(self, ct, r):
        """A stack that sits 4+ rounds on one of our conveyors in sight: the line is blocked ahead. Walk its arrows;
        the first tile in sight that takes no stack (empty, or our own mine / spike / barrier) is a gap (m.broken),
        facing as net remembers it, or else toward the neighbour that reaches the core. net and broken hold only what
        this builder saw itself: server v130 vs TF dovre A, (12,13) empty r568-r999 with (11,13) east into it, our
        builders saw it in 358 of those rounds, 15 of them by one that had seen the conveyor standing (the others
        were born later or never near it), so nobody put it back (scratchpad agD/know.py, runs.py). When the walk
        leaves our sight on remembered conveyors and the stack has sat 8+ rounds, the first unseen tile is doubted
        (m.doubt): s_repair goes to look at it, and the gap found there is repaired or its harvesters relinked."""
        if self.core is None:
            return
        old = self.stall
        new = {}
        walk = []
        bk, bt = self.bk, self.bt
        for t, b in self.bid.items():
            if bk[t] != K_CONV or bt[t] != T_OWN:
                continue
            try:
                sid = ct.get_stored_resource_id(b)
            except Exception:
                continue
            if sid is None:
                continue
            o = old.get(t)
            if o is not None and o[0] == sid:
                new[t] = o
                if r - o[1] >= 4:
                    walk.append((t, r - o[1]))
            else:
                new[t] = (sid, r)
        self.stall = new
        for u in [u for u, rr in self.doubt.items() if r - rr > 40]:
            del self.doubt[u]
        if not walk:
            return
        done = set()
        vs = set(self.vis)
        coreset = set(self.core_tiles(self.core))
        for t, age in walk[:8]:
            if t in done:
                continue
            g = self.gap_walk(t, r, done, vs, coreset)
            if g is None:
                continue
            if g[1] >= 0:
                log.dl(ct, "GAP.stall", self.xy(g[0]), "d=%d" % g[1], "from", self.xy(t))
            elif age >= 8 and g[0] not in self.doubt:
                self.doubt[g[0]] = r
                log.dl(ct, "GAP.doubt", self.xy(g[0]), "from", self.xy(t), "age=%d" % age)

    def gap_walk(self, t, r, done, vs, coreset):
        """Follow the arrows from own conveyor t to the first tile that takes no stack; a gap there in sight goes
        into broken: (tile, dir). The walk reaches the core only through remembered tiles out of sight: (first such
        tile, -1). Else None (core reached in sight, loop, head-on, wall, ore, a building, no direction known)."""
        W, H = self.W, self.H
        bk, bt, bdir = self.bk, self.bt, self.bdir
        trail = set()
        unseen = None
        for _ in range(60):
            if t in done:
                return None
            done.add(t)
            trail.add(t)
            d = bdir[t] - 1 if (bk[t] == K_CONV and bdir[t]) else self.net.get(t, -1)
            if d < 0:
                return None
            x, y = t % W + CD[d][0], t // W + CD[d][1]
            if not (0 <= x < W and 0 <= y < H):
                return None
            u = y * W + x
            if u in coreset:
                return None if unseen is None else (unseen, -1)
            if u in trail:
                return None
            if unseen is None and u not in vs:
                unseen = u
            k = bk[u]
            if k == K_CONV and bt[u] == T_OWN:
                du = bdir[u] - 1 if bdir[u] else self.net.get(u, -1)
                if du >= 0 and u % W + CD[du][0] == t % W and u // W + CD[du][1] == t // W:
                    return None               # head-on: no repair puts that right
                t = u
                continue
            if u not in vs or self.env[u] != E_EMPTY:
                return None
            if not (k == K_NONE or (bt[u] == T_OWN and k in (K_MINE, K_SPIKE, K_BAR))):
                return None
            du = self.net.get(u)
            if du is None:
                du = self.bridge(u, t, coreset)
                if du is None:
                    return None               # no facing known: track_orphans / pick_ore relink its harvesters
                self.net[u] = du
            self.broken[u] = ("c", du, r)
            return u, du
        return None

    def bridge(self, u, src, coreset):
        """Facing for a conveyor on gap u (fed from src) toward the core or a neighbouring own conveyor that reaches
        it and does not face u; None when no neighbour does."""
        W = self.W
        conn = self.connected()
        alt = None
        for v, d in self.nb4(u):
            if v == src:
                continue
            if v in coreset:
                return d
            if v in conn and self.bk[v] == K_CONV and self.bt[v] == T_OWN and alt is None:
                dv = self.bdir[v] - 1 if self.bdir[v] else self.net.get(v, -1)
                if dv >= 0 and (v % W + CD[dv][0], v // W + CD[dv][1]) != (u % W, u // W):
                    alt = d
        return alt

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
