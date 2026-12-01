"""Archetype opponents (docs/archetypes-2026-12-01.md): reactive rule-based copies of the top teams' observed patterns, for
local tests and tools/gate.py only. Never an upload.

An archetype plays V75 (bots/v15, the entry's sets with mapcfg.MAPCFG) for every unit, except:
- the core spawns archetype builders on its schedule (before V75's own core turn; the new id XOR (MAGIC + k) goes in
  S_NEWID, the enddump trick, so the builder knows it is archetype builder number k at its first turn);
- those builders run the archetype's behaviour (Spiker / Sentry below);
- my launchers that are not V75's (V75 V75 has raid.ferry off, lau.snatch builds only on odd tiles within Chebyshev 4 of my
  core, throw.raid only on its MAPCFG L tiles) throw the archetype builder beside them toward the enemy core (Hop);
- SENTRY: my sentinels within Chebyshev 6 of the enemy core fire at the core first (ArchSentinel), never holding fire.
Nothing of bots/v15 is changed: V75 itself plays as before.

SPIKER (Clankers, docs/build-v87, docs/build-v88): V75's economy (regrow / relink rebuild cut lines) plus raiders from r25
every 20 rounds (cap 14) that walk, or hop by launcher when the walk is long or absent, to the enemy half and spike the
free tile touching the most enemy conveyors / splitters / harvesters they see (re-scanned every turn: a rebuilt line is
spiked again); with none in sight they patrol the ring 3-5 of the enemy core, then the enemy-side ores.
SENTRY (TF, docs/build-v86, docs/build-v88): a runner at r2 (then r45, r90, r140, r190, r260) hops by a launcher chain to
the enemy core, walks to a tile beside a sentinel seat within Chebyshev 1-4 of the enemy core block whose line holds a core
tile, builds sentinels there (up to 5 per runner), heals them; runner k >= 1 first walks to a flank waypoint (another
route). A dead runner is replaced by the next on the schedule.
FASTECO (Merch): V75 with no raids and the economy switches (see main_fasteco.py) - no behaviour module.

Marks (stdout): `arch <mode> spawn k=<k>`, `arch hop build`, `arch hop throw`, `arch spike at=`, `arch sentinel at=`."""
import sys

from fcode import Direction, EntityType, Position

import comms
import mapid
from arch_data import MAPS
from mapcfg import MAPCFG

MAGIC = 0x5A1C0DE5
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
LINE = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.HARVESTER)
DIRS = tuple(Direction)
BFS_CAP = 2600

ARCH = {
    "spiker": {"sched": tuple(range(25, 305, 20)), "keep": 40, "hop_min": 24, "hop_keep": 60},
    "sentry": {"sched": (2, 45, 90, 140, 190, 260), "keep": 10, "hop_min": 6, "hop_keep": 10, "cap": 5},
}


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


class Geo:
    """The static board of this map, my core and the enemy core (top-left of each 2x2 block)."""

    def __init__(self, name, mine):
        d = MAPS[name]
        self.name = name
        self.W, self.H = d["w"], d["h"]
        self.rows = d["rows"]
        self.cls = d["cls"]
        self.me = tuple(mine)
        others = [c for c in d["cores"] if tuple(c) != self.me]
        self.E = tuple(others[0])
        self.free = bytearray(self.W * self.H)
        for y in range(self.H):
            r = self.rows[y]
            for x in range(self.W):
                self.free[y * self.W + x] = 0 if r[x] in "15" else 1
        tr = MAPCFG.get(name, {}).get("throw.raid")
        self.lau_base = set(tuple(e[1]) for e in tr[3:]) if tr else set()

    def inb(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H

    def ok(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H and self.free[y * self.W + x] == 1

    def tile(self, x, y):
        return self.rows[y][x]


def geo_of(ct):
    """(Geo, my core) of this unit, or None (unknown map, sealed map)."""
    W, H = ct.get_map_width(), ct.get_map_height()
    if ct.get_entity_type() == EntityType.CORE:
        p = ct.get_position()
        key = (W, H, p.x, p.y)
    else:
        key, _ = mapid.core_key(ct)
        if key is None:
            return None
    name = mapid.name_of(ct, key) or mapid.race_hint(ct, key)
    if name not in MAPS or MAPS[name]["cls"] == "sealed":
        return None
    if (key[2], key[3]) not in [tuple(c) for c in MAPS[name]["cores"]]:
        return None
    return Geo(name, (key[2], key[3]))


def mark(s):
    print("arch " + s)


class Spawner:
    """The core's archetype spawns: one builder per scheduled round (retried each round until the stock pays)."""

    def __init__(self, ct, geo, mode, a):
        self.geo, self.mode, self.a = geo, mode, a
        self.rounds = tuple(a["sched"])
        self.k = 0

    def pre(self, ct):
        r = ct.get_current_round()
        if self.k >= len(self.rounds) or r < self.rounds[self.k] or not ct.can_act():
            return
        if ct.get_global_resources() < ct.get_builder_bot_cost() + self.a["keep"]:
            return
        c = ct.get_position()
        E = self.geo.E
        best = None
        for dx in (-1, 0, 1, 2):
            for dy in (-1, 0, 1, 2):
                q = Position(c.x + dx, c.y + dy)
                if ct.can_spawn(q):
                    d = (q.x - E[0]) ** 2 + (q.y - E[1]) ** 2
                    if best is None or d < best[0]:
                        best = (d, q)
        if best is None:
            return
        nid = ct.spawn_builder(best[1])
        ct.write_store(comms.S_NEWID, (nid ^ (MAGIC + self.k)) & comms.M32)
        mark("%s spawn k=%d r%d at=%d,%d" % (self.mode, self.k, r, best[1].x, best[1].y))
        self.k += 1


def arch_k(ct):
    v = ct.read_store(comms.S_NEWID)
    i = ct.get_id()
    for k in range(16):
        if v == ((i ^ (MAGIC + k)) & comms.M32):
            return k
    return None


def danger(ct, me):
    """Tiles next to a visible enemy spike or launcher, and the lines of visible enemy turrets."""
    out = set()
    for bid in ct.get_nearby_buildings():
        try:
            if ct.get_team(bid) == me:
                continue
            et = ct.get_entity_type(bid)
            q = ct.get_position(bid)
            if et == EntityType.SPIKE or et == EntityType.LAUNCHER:
                for ax in (-1, 0, 1):
                    for ay in (-1, 0, 1):
                        out.add((q.x + ax, q.y + ay))
            elif et == EntityType.GUNNER or et == EntityType.SENTINEL:
                for t in ct.get_attackable_tiles_from(q, ct.get_direction(bid), et):
                    out.add((t.x, t.y))
        except Exception:
            continue
    return out


class Mover:
    """Walk (BFS on the static board + what I see) or hop (build a launcher beside me; Hop throws me)."""

    def __init__(self, ct, geo, mode, a, k):
        self.geo, self.mode, self.a, self.k = geo, mode, a, k
        self.me = ct.get_team()
        self.hop = None             # (from (x, y), round) while waiting to be thrown
        self.hop_off = -1           # no hop before this round (a hop that timed out)
        self.err = 0
        self.stats = {}
        self.n_mines = 0
        self.vis = None

    def reset_soft(self):
        self.hop = None

    def sense(self, ct):
        """blocked: visible tiles I cannot walk on; dang: danger tiles."""
        blk = set()
        mine_pos = ct.get_position()
        for p in ct.get_nearby_tiles():
            try:
                if (p.x, p.y) == (mine_pos.x, mine_pos.y):
                    continue
                if ct.get_tile_builder_bot_id(p) is not None:
                    blk.add((p.x, p.y))
                    continue
                if ct.get_tile_env(p).name in ("WALL", "VOID"):
                    blk.add((p.x, p.y))
                    continue
                bid = ct.get_tile_building_id(p)
                if bid is not None:
                    k = ct.get_entity_type(bid)
                    if not (k in (EntityType.CONVEYOR, EntityType.SPLITTER) or
                            (k == EntityType.MINE and ct.get_team(bid) == self.me)):
                        blk.add((p.x, p.y))
            except Exception:
                continue
        self.blk = blk
        self.dang = danger(ct, self.me)

    def bfs(self, ct, goals):
        """(first step (x, y), length) of a shortest walk to a goal tile, or None."""
        pos = ct.get_position()
        s = (pos.x, pos.y)
        if s in goals:
            return (s, 0)
        g = self.geo
        W = g.W
        prev = {s: None}
        q = [s]
        i = 0
        found = None
        blk, dang = self.blk, self.dang
        while i < len(q) and i < BFS_CAP:
            c = q[i]
            i += 1
            if c in goals:
                found = c
                break
            for a, b in N4:
                n = (c[0] + a, c[1] + b)
                if n in prev or not (0 <= n[0] < W and 0 <= n[1] < g.H) or not g.free[n[1] * W + n[0]]:
                    continue
                if n in blk or (n in dang and n not in goals):
                    continue
                prev[n] = c
                q.append(n)
        if found is None:
            return None
        n, ln = found, 0
        while prev[n] != s:
            n = prev[n]
            ln += 1
        return (n, ln + 1)

    def step(self, ct, n):
        pos = ct.get_position()
        if ct.get_move_cooldown() > 0:
            return False
        d = pos.cardinal_direction_to(Position(n[0], n[1]))
        if ct.can_move(d):
            ct.move(d)
            return True
        return False

    def waiting(self, ct):
        """True while I wait beside my launcher to be thrown."""
        if self.hop is None:
            return False
        pos = ct.get_position()
        if (pos.x, pos.y) != self.hop[0]:
            self.hop = None             # thrown
            return False
        if ct.get_current_round() - self.hop[1] > 4:
            self.hop = None
            self.hop_off = ct.get_current_round() + 15
            return False
        return True

    def try_hop(self, ct, goal):
        """Build a launcher on an orthogonal neighbour (nearest the goal) for Hop to throw me. True when built."""
        r = ct.get_current_round()
        if r < self.hop_off or not ct.can_act():
            return False
        if ct.get_global_resources() < ct.get_launcher_cost() + self.a["hop_keep"]:
            return False
        pos = ct.get_position()
        g = self.geo
        best = None
        for a, b in N4:
            x, y = pos.x + a, pos.y + b
            if not g.ok(x, y) or g.tile(x, y) != "0" or (x, y) in g.lau_base:
                continue
            if cheb_block(x, y, g.me) <= 5 and (x + y) % 2 == 1:
                continue                # odd tiles near my core are V75's snatch launchers
            p = Position(x, y)
            try:
                if not ct.can_build_launcher(p):
                    continue
            except Exception:
                continue
            d = (x - goal[0]) ** 2 + (y - goal[1]) ** 2
            if best is None or d < best[0]:
                best = (d, p)
        if best is None:
            return False
        ct.build_launcher(best[1])
        self.hop = ((pos.x, pos.y), r)
        mark("hop build r%d at=%d,%d" % (r, best[1].x, best[1].y))
        return True

    def advance(self, ct, goals, center):
        """Toward the goal tiles: hop when the walk is long or absent, else walk."""
        w = self.bfs(ct, goals)
        if (w is None or w[1] > self.a["hop_min"]) and self.try_hop(ct, center):
            return "hop"
        if w is not None and w[1] > 0:
            if self.step(ct, w[0]):
                return "walk"
            return "blocked"
        if w is None:
            # no walk known: one step that brings me nearer the centre (an odd tile near my core cannot hop)
            pos = ct.get_position()
            best = None
            for a, b in N4:
                x, y = pos.x + a, pos.y + b
                if self.geo.ok(x, y) and (x, y) not in self.blk:
                    d = (x - center[0]) ** 2 + (y - center[1]) ** 2
                    if best is None or d < best[0]:
                        best = (d, (x, y))
            if best is not None and self.step(ct, best[1]):
                return "nudge"
        return "none"

    def ring(self, lo, hi):
        g = self.geo
        E = g.E
        return {(x, y) for x in range(E[0] - hi, E[0] + hi + 2) for y in range(E[1] - hi, E[1] + hi + 2)
                if g.ok(x, y) and lo <= cheb_block(x, y, E) <= hi}

    def turn(self, ct):
        if ct.get_cpu_time_elapsed() > 6000:
            return
        try:
            self.act(ct)
        except Exception as e:
            self.err += 1
            if self.err <= 3:
                tb = e.__traceback__
                while tb is not None and tb.tb_next is not None:
                    tb = tb.tb_next
                print("ARCHERR %s %s:%s@%s" % (self.mode, type(e).__name__, str(e)[:80], tb.tb_lineno if tb else 0),
                      file=sys.stderr)


class Spiker(Mover):
    """SPIKER raider: spikes the enemy lines it sees; else patrols near the enemy core, then the enemy-side ores."""

    def __init__(self, ct, geo, mode, a, k):
        Mover.__init__(self, ct, geo, mode, a, k)
        g = geo
        E, M = g.E, g.me
        ores = []
        for y in range(g.H):
            for x in range(g.W):
                if g.rows[y][x] == "2":
                    de = (x - E[0]) ** 2 + (y - E[1]) ** 2
                    dm = (x - M[0]) ** 2 + (y - M[1]) ** 2
                    if de < dm:
                        ores.append((de, (x, y)))
        ores.sort()
        ring = sorted(self.ring(3, 4), key=lambda t: (t[0] - M[0]) ** 2 + (t[1] - M[1]) ** 2)
        # patrol: the ring point nearest my side, then the enemy-side ores nearest the enemy core (offset by k)
        pts = [ring[0]] if ring else []
        pts += [o for _, o in ores]
        if len(pts) > 1 and k:
            j = 1 + (k % (len(pts) - 1))
            pts = [pts[0]] + pts[j:] + pts[1:j]
        self.pts = pts or [E]
        self.pi = 0

    def act(self, ct):
        if self.waiting(ct):
            return
        self.sense(ct)
        pos = ct.get_position()
        g = self.geo
        lines = set()
        for bid in ct.get_nearby_buildings():
            try:
                if ct.get_team(bid) != self.me and ct.get_entity_type(bid) in LINE:
                    q = ct.get_position(bid)
                    lines.add((q.x, q.y))
            except Exception:
                continue
        if lines:
            best = None
            for a in lines:
                for dx, dy in N8:
                    s = (a[0] + dx, a[1] + dy)
                    if not g.inb(*s) or cheb_block(s[0], s[1], g.E) <= 1 or s in self.dang:
                        continue
                    sp = Position(s[0], s[1])
                    if not ct.is_in_vision(sp) or ct.get_tile_env(sp).name != "EMPTY" or \
                            ct.get_tile_building_id(sp) is not None:
                        continue
                    if ct.get_tile_builder_bot_id(sp) is not None:
                        continue
                    sc = sum(1 for ex, ey in N8 if (s[0] + ex, s[1] + ey) in lines)
                    key = (-sc, abs(s[0] - pos.x) + abs(s[1] - pos.y), s)
                    if best is None or key < best[0]:
                        best = (key, s)
            if best is not None:
                s = best[1]
                stands = {(s[0] + a, s[1] + b) for a, b in N4
                          if g.ok(s[0] + a, s[1] + b) and (s[0] + a, s[1] + b) not in self.blk}
                stands.discard(s)
                if (pos.x, pos.y) in stands:
                    sp = Position(s[0], s[1])
                    if ct.can_act() and ct.get_global_resources() >= ct.get_spike_cost() + self.a["keep"] and \
                            ct.can_build_spike(sp):
                        ct.build_spike(sp)
                        self.stats["spikes"] = self.stats.get("spikes", 0) + 1
                        mark("spike r%d at=%d,%d k=%d" % (ct.get_current_round(), s[0], s[1], self.k))
                    return
                w = self.bfs(ct, stands)
                if w is not None and w[1] > 0:
                    self.step(ct, w[0])
                    return
        # patrol
        t = self.pts[self.pi % len(self.pts)]
        if max(abs(t[0] - pos.x), abs(t[1] - pos.y)) <= 2:
            self.pi += 1
            t = self.pts[self.pi % len(self.pts)]
        goals = {(t[0] + a, t[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if g.ok(t[0] + a, t[1] + b)}
        if self.advance(ct, goals, t) == "none":
            self.pi += 1


class Sentry(Mover):
    """SENTRY runner: launcher chain to the enemy core, sentinels within Chebyshev 1-4 of its block, heal them."""

    def __init__(self, ct, geo, mode, a, k):
        Mover.__init__(self, ct, geo, mode, a, k)
        g = geo
        M, E = g.me, g.E
        self.built = 0
        self.seat = None
        self.flank = None
        self.flank_t = None
        if k >= 1:
            vx, vy = E[0] - M[0], E[1] - M[1]
            px, py = -vy, vx
            n = max(1.0, (px * px + py * py) ** 0.5)
            sgn = 1 if k % 2 else -1
            fx = int(round(M[0] + vx * 0.3 + sgn * 6 * px / n))
            fy = int(round(M[1] + vy * 0.3 + sgn * 6 * py / n))
            best = None
            for x in range(g.W):
                for y in range(g.H):
                    if g.ok(x, y):
                        d = (x - fx) ** 2 + (y - fy) ** 2
                        if best is None or d < best[0]:
                            best = (d, (x, y))
            self.flank = best[1] if best else None

    def seat_pick(self, ct):
        g = self.geo
        E = g.E
        pos = ct.get_position()
        core = [Position(E[0] + a, E[1] + b) for a in (0, 1) for b in (0, 1)]
        best = None
        for p in ct.get_nearby_tiles():
            x, y = p.x, p.y
            d = cheb_block(x, y, E)
            if not (1 <= d <= 4) or not g.ok(x, y) or g.tile(x, y) != "0" or (x, y) in self.dang:
                continue
            if (x, y) == (pos.x, pos.y) or (x, y) in self.blk:
                continue
            try:
                if ct.get_tile_building_id(p) is not None:
                    continue
            except Exception:
                continue
            stands = [(x + a, y + b) for a, b in N4 if g.ok(x + a, y + b) and (x + a, y + b) not in self.blk
                      and (x + a, y + b) not in self.dang and cheb_block(x + a, y + b, E) >= 1]
            if not stands:
                continue
            sd = min(abs(sx - pos.x) + abs(sy - pos.y) for sx, sy in stands)
            key = (sd + 2 * d, (x, y))
            if best is not None and key >= best[0]:
                continue
            face = None
            for dr in DIRS:
                try:
                    if any(ct.can_fire_from(p, dr, EntityType.SENTINEL, c) for c in core):
                        face = dr
                        break
                except Exception:
                    continue
            if face is None:
                continue
            best = (key, (x, y), face, set(stands))
        return best

    def heal(self, ct):
        pos = ct.get_position()
        if not ct.can_act():
            return False
        for a, b in N4:
            p = Position(pos.x + a, pos.y + b)
            try:
                if ct.can_heal(p):
                    ct.heal(p)
                    return True
            except Exception:
                continue
        return False

    def act(self, ct):
        if self.waiting(ct):
            return
        self.sense(ct)
        g = self.geo
        E = g.E
        r = ct.get_current_round()
        pos = ct.get_position()
        if self.flank is not None:
            if self.flank_t is None:
                self.flank_t = r
            if max(abs(pos.x - self.flank[0]), abs(pos.y - self.flank[1])) <= 1 or r - self.flank_t > 14:
                self.flank = None
            else:
                w = self.bfs(ct, {self.flank})
                if w is not None and w[1] > 0:
                    self.step(ct, w[0])
                    return
                self.flank = None
        d = cheb_block(pos.x, pos.y, E)
        if d > 5:
            goals = self.ring(2, 4)
            self.advance(ct, goals, (E[0], E[1]))
            return
        if self.heal(ct):
            return
        if self.built < self.a["cap"] and ct.get_global_resources() >= ct.get_sentinel_cost() + self.a["keep"]:
            s = self.seat_pick(ct)
            if s is not None:
                _, (x, y), face, stands = s
                if (pos.x, pos.y) in stands:
                    p = Position(x, y)
                    if ct.can_act() and ct.can_build_sentinel(p, face):
                        ct.build_sentinel(p, face)
                        self.built += 1
                        mark("sentinel r%d at=%d,%d k=%d n=%d" % (r, x, y, self.k, self.built))
                    return
                w = self.bfs(ct, stands)
                if w is not None and w[1] > 0:
                    self.step(ct, w[0])
                    return
        if d > 3:
            self.advance(ct, self.ring(1, 3), (E[0], E[1]))


class Hop:
    """My archetype launcher: throws the builder of mine on an orthogonal neighbour toward the enemy core block (the
    tile within reach nearest Chebyshev 3 of it, off danger tiles, at least 2 nearer), then self-destructs; none to throw
    for 6 rounds: self-destructs."""

    def __init__(self, ct, geo, mode):
        self.geo, self.mode = geo, mode
        self.r0 = None
        self.me = ct.get_team()
        self.stats = {}
        self.n_mines = 0

    def reset_soft(self):
        pass

    def score(self, x, y, sx, sy):
        d = cheb_block(x, y, self.geo.E)
        if d < 2:
            return 99
        return max(d - 3, 0) * 2 + 0.05 * ((x - sx) ** 2 + (y - sy) ** 2) ** 0.5

    def turn(self, ct):
        try:
            r = ct.get_current_round()
            if self.r0 is None:
                self.r0 = r
            p = ct.get_position()
            if ct.can_act():
                src = None
                for a, b in N4:
                    q = Position(p.x + a, p.y + b)
                    try:
                        u = ct.get_tile_builder_bot_id(q)
                    except Exception:
                        continue
                    if u is not None and ct.get_team(u) == self.me:
                        src = q
                        break
                if src is not None:
                    s0 = self.score(src.x, src.y, src.x, src.y)
                    bad = danger(ct, self.me)
                    best = None
                    for q in ct.get_nearby_tiles(26):
                        if (q.x, q.y) in bad or not self.geo.ok(q.x, q.y):
                            continue
                        s = self.score(q.x, q.y, src.x, src.y)
                        if s > s0 - 2 or (best is not None and s >= best[0]):
                            continue
                        try:
                            if ct.can_launch(src, q):
                                best = (s, q)
                        except Exception:
                            continue
                    if best is not None:
                        ct.launch(src, best[1])
                        mark("hop throw r%d from=%d,%d to=%d,%d" % (r, src.x, src.y, best[1].x, best[1].y))
                        ct.self_destruct()
                        return
            if r - self.r0 >= 6:
                ct.self_destruct()
        except Exception as e:
            print("ARCHERR hop %s:%s" % (type(e).__name__, str(e)[:80]), file=sys.stderr)


class ArchSentinel:
    """SENTRY: my sentinel near the enemy core fires at a core tile on its line first, then builders, then the rest."""

    def __init__(self, ct, geo):
        self.geo = geo
        self.tiles = None
        self.me = ct.get_team()
        self.stats = {}
        self.n_mines = 0

    def reset_soft(self):
        pass

    def turn(self, ct):
        try:
            if ct.get_global_ammo() < 10:
                return
            if self.tiles is None:
                self.tiles = ct.get_attackable_tiles()
            best = None
            for p in self.tiles:
                try:
                    bid = ct.get_tile_building_id(p)
                    uid = ct.get_tile_builder_bot_id(p)
                except Exception:
                    continue
                pr = None
                if bid is not None and ct.get_team(bid) != self.me:
                    pr = 0 if ct.get_entity_type(bid) == EntityType.CORE else 3
                    if ct.get_entity_type(bid) in (EntityType.SENTINEL, EntityType.GUNNER):
                        pr = 2
                if uid is not None and ct.get_team(uid) != self.me:
                    pr = 1 if pr is None else min(pr, 1)
                if pr is not None and (best is None or pr < best[0]):
                    best = (pr, p)
            if best is not None and ct.can_fire(best[1]):
                ct.fire(best[1])
        except Exception as e:
            print("ARCHERR sentinel %s:%s" % (type(e).__name__, str(e)[:80]), file=sys.stderr)


def make_arch_player(BasePlayer, mode, opts=None):
    """The Player class of an archetype entry: BasePlayer (V75 with MAPCFG) for every unit but the archetype's own."""
    a = dict(ARCH.get(mode, {}))
    a.update(opts or {})

    class Player:
        def __init__(self):
            self.inner = BasePlayer()
            self.u = None
            self.kind = None

        def classify(self, ct):
            if not a:
                return "base", None
            et = ct.get_entity_type()
            geo = geo_of(ct)
            if geo is None:
                return "base", None
            if et == EntityType.CORE:
                return "core", Spawner(ct, geo, mode, a)
            if et == EntityType.BUILDER_BOT:
                k = arch_k(ct)
                if k is None:
                    return "base", None
                cls = Spiker if mode == "spiker" else Sentry
                return "unit", cls(ct, geo, mode, a, k)
            p = ct.get_position()
            if et == EntityType.LAUNCHER:
                if (p.x, p.y) in geo.lau_base:
                    return "base", None
                if cheb_block(p.x, p.y, geo.me) <= 5 and (p.x + p.y) % 2 == 1:
                    return "base", None
                return "unit", Hop(ct, geo, mode)
            if et == EntityType.SENTINEL and mode == "sentry" and cheb_block(p.x, p.y, geo.E) <= 6:
                return "unit", ArchSentinel(ct, geo)
            return "base", None

        def run(self, ct):
            if self.kind is None:
                try:
                    self.kind, self.u = self.classify(ct)
                except Exception as e:
                    print("ARCHERR classify %s:%s" % (type(e).__name__, str(e)[:80]), file=sys.stderr)
                    self.kind = "base"
            if self.kind == "core":
                try:
                    self.u.pre(ct)
                except Exception as e:
                    print("ARCHERR spawn %s:%s" % (type(e).__name__, str(e)[:80]), file=sys.stderr)
                self.inner.run(ct)
            elif self.kind == "unit":
                self.u.turn(ct)
            else:
                self.inner.run(ct)

    return Player
