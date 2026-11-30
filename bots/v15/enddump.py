"""end.dump (v74, docs/build-v74-endgame-harvesters-2026-11-30.md): the endgame harvester dump for the second tiebreak.

At r1000 the winner is the team with more titanium collected, then more live harvesters (any ore, connected or not), then
more titanium stored (docs/florent-docs.md:21; experiments/2026-11-30-tiebreak/README.md). Titanium spent is not taken
off the score, so in the last rounds the stock is worth more as harvesters, as long as no build that still delivers to
the core loses its titanium. This module plays that:

* A builder walks to free ore tiles it can reach by r999 (the map's static board, enddump_data.BOARD, minus the ore of the
  race orders of both seats and every building it has seen) and builds a harvester on each when the stock pays. A
  builder moves or acts in a round, not both (docs/florent-docs.md:990, :1440): arriving at a stand takes the round of the
  last step, the build the next one. It plans a greedy tour over the stands (tiles beside free ore) and takes the first
  stand that gives the most builds by r999, then the earliest.
* When it may leave its job:
  - race order on (no enemy seen, S_CTRL != DROP) and the builder's own order done: at once (a builder whose order ends in
    a self-destruct keeps it when no build is reachable). It builds only after the last op of the whole seat's order
    (team end), so no pulse is made dearer or starved of stock.
  - otherwise (contact maps, normal play): not before end.contact_from (980), and only when the walk just fits
    (round >= 999 - distance - 2): defence before ~r980 is untouched.
* The core spawns one dump builder when no own builder can: after the team end (race) or from end.contact_from, on the
  spawn tile nearest a free stand, when the stock pays the builder (contact maps: also one harvester at the scale after
  it + end.keep) and the walk and the build end by r999. It names the new id XOR MAGIC in S_NEWID: that builder is a dump
  builder from birth (never a race index or a normal worker).
Marks (debug.mark): "end-dump b r<round> plan n=<builds> first=<x,y> t1=<round> d=<steps> race=<0|1>",
"end-dump b r<round> harvester x,y", "end-dump core r<round> spawn-plan ...", "end-dump core r<round> spawn x,y d=<steps>"."""
from fcode import Direction, EntityType, Position

import comms
from enddump_data import BOARD

DIRS = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
DXY = ((0, -1), (1, 0), (0, 1), (-1, 0))
BLOCK = (EntityType.HARVESTER, EntityType.BARRIER, EntityType.GUNNER, EntityType.SENTINEL, EntityType.LAUNCHER,
         EntityType.SPIKE)
MAGIC = 0x3D0C5EED  # the core's dump spawn names the new id XOR MAGIC in S_NEWID (no other writer uses this value)
PLAN_FROM = 900      # no planning before this round
LAST = 999           # the last round a build counts (the game ends after r999's turns)
DROP = 0x7ACE0D20    # race_sched.DROP (kept equal; a race unit met the enemy)
CPU_PLAN = 3000      # no plan (one BFS) in a turn that has used this much CPU already (us)


def _sched_tiles(name):
    """Ore tiles the race orders of both seats build harvesters on (they are not free at the end)."""
    import race_sched
    out = set()
    tabs = [race_sched.SCHEDS.get(name) or {}, race_sched.SCHEDS_V74.get(name) or {}]
    for tab in tabs:
        for seat in tab.values():
            for ops in seat["ops"].values():
                for a in ops:
                    if a[0] in ("p", "q"):
                        out.add((a[3], a[4]))
                    elif a[0] == "b" and a[2] == "harvester":
                        out.add((a[3], a[4]))
    return out


def _sched_blk(name):
    """Tiles the race orders of both seats put a blocking building on (end.sched_blk, v77: the gotland seal's barriers
    and spikes stand between the end builder and the free ore; a plan through them walked into the barrier at r918)."""
    import race_sched
    kinds = {et.value for et in BLOCK}
    out = set()
    for tab in (race_sched.SCHEDS.get(name) or {}, race_sched.SCHEDS_V74.get(name) or {}):
        for seat in tab.values():
            for ops in seat["ops"].values():
                for a in ops:
                    if a[0] == "b" and a[2] in kinds:
                        out.add((a[3], a[4]))
    return out


def _team_end(seat):
    return max([a[2] if a[0] in ("p", "q") else a[1] for ops in seat["ops"].values() for a in ops], default=0)


def _my_core(ct):
    if ct.get_entity_type() == EntityType.CORE:
        p = ct.get_position()
        return p.x, p.y
    h = comms.unpack_head(ct.read_store(comms.S_HEAD))
    if h[2]:
        return h[0], h[1]
    me = ct.get_team()
    for i in ct.get_nearby_buildings():
        if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me:
            p = ct.get_position(i)
            return p.x, p.y
    return None


class Board:
    """The static board of a map and what this unit has seen on it."""

    def __init__(self, ct, name, race, sched_blk=False):
        W, H, tiles = BOARD[name]
        self.W, self.H = W, H
        self.tiles = tiles
        self.race = race                    # True: a race order is on (no contact so far)
        self.occ = set()                    # tile index with a building seen
        self.blk = set()                    # tile index with a blocking building seen
        if race and sched_blk:
            self.blk |= {y * W + x for x, y in _sched_blk(name)}
        excl = _sched_tiles(name) if race else set()
        self.ore = [y * W + x for y in range(H) for x in range(W) if tiles[y * W + x] in "24" and (x, y) not in excl]
        self.half = None
        c = _my_core(ct)
        if not race and c is not None:
            # contact maps: only ore on my half (nearer my core than the other seat's, a point-mirror guess)
            self.half = (c, (W - 2 - c[0], H - 2 - c[1]))

    def walkable(self, i):
        return self.tiles[i] == "0" and i not in self.blk

    def see(self, ct, mem=None):
        """Buildings in sight (and those in my map memory) into occ / blk."""
        W = self.W
        me = ct.get_team()
        for b in ct.get_nearby_buildings():
            try:
                p = ct.get_position(b)
                et = ct.get_entity_type(b)
            except Exception:
                continue
            i = p.y * W + p.x
            self.occ.add(i)
            if et in BLOCK or (et == EntityType.CORE and ct.get_team(b) != me):
                self.blk.add(i)
        if mem is not None and getattr(mem, "W", None) == W:
            for i in self.ore:
                if mem.bkind[i]:
                    self.occ.add(i)

    def free_ore(self, mem=None):
        out = []
        W = self.W
        for i in self.ore:
            if i in self.occ:
                continue
            if mem is not None and getattr(mem, "W", None) == W and mem.bkind[i]:
                continue
            if self.half is not None:
                x, y = i % W, i // W
                (cx, cy), (ex, ey) = self.half
                if abs(x - cx) + abs(y - cy) >= abs(x - ex) + abs(y - ey):
                    continue
            out.append(i)
        return out

    def stands(self, free, danger=None):
        """Stand tile index -> list of free ore beside it."""
        W, H = self.W, self.H
        st = {}
        for o in free:
            x, y = o % W, o // W
            for dx, dy in DXY:
                u, v = x + dx, y + dy
                if 0 <= u < W and 0 <= v < H:
                    j = v * W + u
                    if self.walkable(j) and (danger is None or not danger[j]):
                        st.setdefault(j, []).append(o)
        return st

    def bfs(self, srcs, limit):
        """Walk distance from the source tiles (sources themselves need not be walkable), up to limit steps."""
        W, H = self.W, self.H
        dist = {s: 0 for s in srcs}
        q = list(srcs)
        k = 0
        while k < len(q):
            u = q[k]
            k += 1
            d = dist[u] + 1
            if d > limit:
                continue
            x, y = u % W, u // W
            for dx, dy in DXY:
                a, b = x + dx, y + dy
                if 0 <= a < W and 0 <= b < H:
                    j = b * W + a
                    if j not in dist and self.walkable(j):
                        dist[j] = d
                        q.append(j)
        return dist


def tour(W, stands, first, t1, bf, used):
    """Greedy count of builds from stand `first` (first build at round t1): the next one beside the same stand a round
    later, else at the Manhattan-nearest stand with free ore left, d steps away: d rounds of steps, then the build."""
    done = set(used)
    n = 0
    t = t1
    cur = first
    while t <= LAST:
        left = [o for o in stands[cur] if o not in done]
        if not left:
            best = None
            cx, cy = cur % W, cur // W
            for s, os in stands.items():
                if s == cur or all(o in done for o in os):
                    continue
                d = abs(s % W - cx) + abs(s // W - cy)
                if best is None or d < best[0]:
                    best = (d, s)
            if best is None:
                break
            t = max(t + best[0], bf)
            cur = best[1]
            continue
        done.add(left[0])
        n += 1
        t += 1
    return n


class Dumper:
    """The dump of one unit. pre(ct, unit) -> True when it played the builder's turn; post(ct, unit) after the core's
    own turn (the dump spawn)."""

    def __init__(self, cfg, name, born=False):
        self.cfg = cfg
        self.ec = cfg["end"]
        self.name = name
        self.born = born
        self.mark = cfg["debug"]["mark"]
        self.board = None
        self.active = False
        self.race_mode = False
        self.bf = LAST
        self.next_plan = 0
        self.plan_d = None
        self.target = None       # (stand index, ore index)
        self.built = set()
        self.spawned = False
        self.spawn_plan = None
        self.off = False

    def _mode(self, ct, unit):
        """(race, team end, my order done) for this unit now."""
        import race_sched
        drop = ct.read_store(comms.S_CTRL) == DROP
        if isinstance(unit, race_sched.RaceBuilder) and unit.fb is None and not drop:
            seat = getattr(unit, "seat", None)
            return True, (_team_end(seat) if seat else 0), unit.i >= len(unit.ops)
        if isinstance(unit, race_sched.RaceCore) and unit.fb is None and not drop:
            return True, unit.end, unit.next >= len(unit.seat["spawns"])
        if self.born and not drop and self.cfg["race"]["sched"]:
            c = _my_core(ct)
            seat = race_sched.seat_for_cfg(self.cfg, self.cfg["race"]["sched"], c[0], c[1]) if c else None
            if seat:
                return True, _team_end(seat), True
        return False, 0, True

    def _board(self, ct, race):
        if self.board is None or self.board.race != race:
            old = self.board
            self.board = Board(ct, self.name, race, self.ec["sched_blk"])
            if old is not None:
                self.board.occ |= old.occ
                self.board.blk |= old.blk
        return self.board

    # ---- builder
    def plan(self, ct, r, bf, mem=None):
        """Choose the first stand / ore: the most builds by r999, then the earliest first build. Returns the count."""
        bd = self.board
        W = bd.W
        free = [o for o in bd.free_ore(mem) if o not in self.built]
        st = bd.stands(free, getattr(mem, "danger", None) if mem is not None else None)
        self.target = None
        self.plan_d = None
        if not st:
            return 0
        pos = ct.get_position()
        dist = bd.bfs([pos.y * W + pos.x], LAST - r + 1)
        best = None
        for d, s in sorted((dist[s], s) for s in st if s in dist)[:8]:
            t1 = max(r + d, bf)          # d rounds of steps (r .. r + d - 1), the build the round after
            if t1 > LAST:
                continue
            n = tour(W, st, s, t1, bf, self.built)
            key = (n, -t1, -d)
            if n and (best is None or key > best[0]):
                best = (key, s, d, t1, n)
        if best is None:
            return 0
        _, s, d, t1, n = best
        self.target = (s, st[s][0])
        self.plan_d = d
        if self.mark:
            print("end-dump b r%d plan n=%d first=%d,%d t1=%d d=%d race=%d" % (r, n, s % W, s // W, t1, d, bd.race))
        return n

    def pre(self, ct, unit):
        if self.off or ct.get_entity_type() != EntityType.BUILDER_BOT:
            return False
        r = ct.get_current_round()
        if r < PLAN_FROM:
            return False
        race, te, done = self._mode(ct, unit)
        bd = self._board(ct, race)
        mem = getattr(unit, "mem", None) or getattr(getattr(unit, "fb", None), "mem", None)
        if not self.active:
            if not done:
                return False
            late = max(self.ec["contact_from"], LAST - (self.plan_d or 0) - 2)
            if not race and not self.born and r < self.ec["contact_from"] - 25:
                return False
            if r < self.next_plan and (race or self.plan_d is None or r < late):
                return self.born
            if ct.get_cpu_time_elapsed() > CPU_PLAN:
                return self.born
            bd.see(ct, mem)
            bf = te + 1 if race else r
            n = self.plan(ct, r, bf, mem)
            self.next_plan = r + 4
            if not n:
                return self.born       # a dump builder with nothing to do idles (it holds no race index)
            if not race and not self.born and r < max(self.ec["contact_from"], LAST - self.plan_d - 2):
                return False
            self.active = True
            self.race_mode = race
            self.bf = bf
        return self.play(ct, r)

    def play(self, ct, r):
        bd = self.board
        W = bd.W
        bd.see(ct)
        if self.target is not None and (self.target[1] in bd.occ or self.target[0] in bd.blk):
            self.plan(ct, r, self.bf)
        if self._build(ct, r):
            return True                  # a build ends the builder's round (no step after it)
        if self.target is None:
            if ct.get_cpu_time_elapsed() < CPU_PLAN:
                self.plan(ct, r, self.bf)
            if self.target is None:
                return True
        pos = ct.get_position()
        here = pos.y * W + pos.x
        s = self.target[0]
        if here == s or ct.get_move_cooldown() > 0:
            return True
        dist = bd.bfs([s], LAST - r + 2)
        cur = dist.get(here)
        opts = []
        for k, (dx, dy) in enumerate(DXY):
            a, b = pos.x + dx, pos.y + dy
            if 0 <= a < W and 0 <= b < bd.H:
                j = b * W + a
                if j in dist and (cur is None or dist[j] < cur):
                    opts.append((dist[j], k, j))
        opts.sort()
        for _, k, j in opts:
            if ct.can_move(DIRS[k]):
                ct.move(DIRS[k])
                return True
        for _, k, j in opts[:1]:
            if ct.get_tile_building_id(Position(j % W, j // W)) is not None:
                bd.blk.add(j)            # a building on the next step: walk round it from the next turn on
        return True

    def _build(self, ct, r):
        if r < self.bf:
            return False
        bd = self.board
        W = bd.W
        cost = ct.get_harvester_cost()
        keep = 0 if self.race_mode or r >= LAST - 3 else self.ec["keep"]
        if ct.get_global_resources() < cost + keep:
            return False
        free = set(bd.free_ore()) if self.race_mode else None
        pos = ct.get_position()
        for dx, dy in DXY:
            a, b = pos.x + dx, pos.y + dy
            if not (0 <= a < W and 0 <= b < bd.H):
                continue
            j = b * W + a
            if bd.tiles[j] not in "24" or j in bd.occ or j in self.built or (free is not None and j not in free):
                continue
            p = Position(a, b)
            if ct.can_build_harvester(p):
                ct.build_harvester(p)
                self.built.add(j)
                bd.occ.add(j)
                bd.blk.add(j)
                if self.mark:
                    print("end-dump b r%d harvester %d,%d" % (r, a, b))
                if self.target is not None and self.target[1] == j:
                    self.target = None
                    if ct.get_cpu_time_elapsed() < CPU_PLAN:
                        self.plan(ct, r, self.bf)
                return True
        return False

    # ---- core
    def _ring(self, ct, bd, dist):
        """The spawn tiles around my 2x2 core that the distance field reaches, nearest first: [(d, x, y)]."""
        p = ct.get_position()
        cx, cy = p.x, p.y
        out = []
        for x in range(cx - 1, cx + 3):
            for y in range(cy - 1, cy + 3):
                if (cx <= x <= cx + 1 and cy <= y <= cy + 1) or not (0 <= x < bd.W and 0 <= y < bd.H):
                    continue
                j = y * bd.W + x
                if j in dist:
                    out.append((dist[j], x, y))
        out.sort()
        return out

    def post(self, ct, unit):
        if self.off or self.spawned or not self.ec["spawn"] or ct.get_entity_type() != EntityType.CORE:
            return
        r = ct.get_current_round()
        if r < PLAN_FROM:
            return
        race, te, done = self._mode(ct, unit)
        if race:
            if not done or r <= te:
                return
        elif r < self.ec["contact_from"] - 25:
            return
        bd = self._board(ct, race)
        if self.spawn_plan is None or self.spawn_plan[0] != race:
            if ct.get_cpu_time_elapsed() > CPU_PLAN:
                return
            mem = getattr(unit, "mem", None)
            bd.see(ct, mem)
            free = bd.free_ore(mem)
            st = bd.stands(free)
            ring = self._ring(ct, bd, bd.bfs(list(st), 40))
            self.spawn_plan = (race, ring)
            if self.mark:
                print("end-dump core r%d spawn-plan free=%d stands=%d ring=%s" % (r, len(free), len(st), ring[:3]))
        ring = self.spawn_plan[1]
        if not ring:
            self.spawned = True
            return
        # spawned at round t, the builder steps in t .. t + d - 1 and builds in t + d
        if r + ring[0][0] > LAST:
            self.spawned = True
            return
        if not race and r < max(self.ec["contact_from"], LAST - ring[0][0] - 2):
            return
        bcost = ct.get_builder_bot_cost()
        sc = float(ct.get_scale_percent())
        if sc > 10:
            sc = sc / 100.0
        hcost = int(20 * (sc + 0.2)) + 1        # a harvester at the scale after the builder's +20%
        need = bcost if race else bcost + hcost + self.ec["keep"]
        if ct.get_global_resources() < need:
            return
        for d, x, y in ring:
            if r + d > LAST:
                break
            p = Position(x, y)
            if ct.can_spawn(p):
                nid = ct.spawn_builder(p)
                ct.write_store(comms.S_NEWID, (nid ^ MAGIC) & comms.M32)
                self.spawned = True
                if self.mark:
                    print("end-dump core r%d spawn %d,%d d=%d" % (r, x, y, d))
                return


def is_dump_born(ct):
    """A builder the core spawned for the dump (its id named in S_NEWID with MAGIC)."""
    return ct.read_store(comms.S_NEWID) == ((ct.get_id() ^ MAGIC) & comms.M32)


def make(ct, cfg, name, born=False):
    """A Dumper for this unit, or None when end.dump is off or the map has no board."""
    if not cfg["end"]["dump"]:
        return None
    nm = name or cfg["race"]["sched"] or None
    if nm not in BOARD:
        return None
    return Dumper(cfg, nm, born)
