"""throw.raid (v67, docs/build-v67-throwmaps-2026-11-30.md; params.py "throw"): the top teams' launcher raid on the
width-2 pit maps (andoya, sognefjord), for my side.

Why: on those maps every top team throws builders across the pit onto the enemy side and the landed builders spike the
enemy's lines (decoded top-vs-top games: the winner built 10-20 spikes on the loser's side by r200; against us 11-30;
we threw 0-2). A local copy of that raid (experiments/2026-11-30-v67-throw/thx_main.py) beat V65 in 16 of 16 games.

What (config per seat: (core_x, core_y), launcher tile L, wait tile Q (orthogonal neighbour of L), landing tiles T):
- The core spawns one raider at each scheduled round (first, first + period, ... cap raiders; CoreHook, before the core's
  own turn) when the stock pays a builder + keep. Each unit runs its own instance, so the spawn round is the shared
  signal: a builder whose first turn is one round after a scheduled round is a raider (Raider), not a Builder.
- A raider walks to Q, builds the launcher on L when there is none (the stock pays it) and waits on Q.
- My launcher on L (ThrowLauncher) throws the builder standing on Q onto the next landing tile of the list (round the
  list: the top teams' landings spread over several tiles, and a team that mines one tile kills only one raider).
- A landed raider (the pit between it and its first tile) takes the free tile touching the most enemy conveyors /
  splitters / harvesters it sees (not touching the enemy core, R-SPK placement), walks beside it and builds a spike when
  the stock pays a spike + keep; with none in sight it walks toward the enemy core (the map's mirror of mine). It never
  self-destructs: a cap of 3 spikes per raider then self-destruct, and a self-destruct after 60 idle rounds, each won
  fewer local games (thx copy 12 of 16 against 14 of 16; sognefjord seat B against V65 lost 2 of 2 against won 2 of 2;
  experiments/2026-11-30-v67-throw/README.md), though each live spike adds 10% and a builder 20% to my cost scale.
Marks: dl throw.raid spawn / launcher / throw / spike.

v103 (docs/build-v103-siege-rollout-2026-12-01.md): a seat entry may carry a 5th element, a dict of per-seat options:
  "sched": (first, period, cap)  this seat's raider rounds (else the tuple's own three),
  "siege": False | (dmax, bar, hvd)  this seat's throw.siege (else the map's throw.siege),
  "E": (x, y)  the enemy core's top-left (else the mirror of mine across the pit).
  "keep": Ti  the stock a raider spawn must leave above the builder's cost (else throw.keep).
L None (and Q any tile toward the enemy) is a walking raider: no launcher, it walks to the enemy core's ring at once
(the walkable maps). Mark: dl throw.raid walk (its first turn)."""
from fcode import EntityType, Position
import mines
import world_econ

from run_dlog import dl

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
LINE = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.HARVESTER)
BFS_CAP = 1200


def opts(e):
    """The per-seat options of a seat entry (v103), {} when it has none."""
    return e[4] if e is not None and len(e) > 4 else {}


def sched(cfg, e=None):
    t = opts(e).get("sched") or cfg["throw"]["raid"]
    return set(range(t[0], t[0] + t[1] * t[2], t[1]))


def seat_of(cfg, core):
    """The (core, L, Q, T) entry of my seat, or None."""
    for e in cfg["throw"]["raid"][3:]:
        if tuple(e[0]) == tuple(core):
            return e
    return None


def _my_core(ct):
    """My core's top-left from what I see (a builder is born beside it), or None."""
    try:
        me = ct.get_team()
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.CORE:
                q = ct.get_position(bid)
                xs, ys = [], []
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        p = Position(q.x + dx, q.y + dy)
                        if 0 <= p.x < ct.get_map_width() and 0 <= p.y < ct.get_map_height() and ct.is_in_vision(p) \
                                and ct.get_tile_building_id(p) == bid:
                            xs.append(p.x)
                            ys.append(p.y)
                return (min(xs), min(ys)) if xs else (q.x, q.y)
    except Exception:
        return None
    return None


def make_unit(ct, cfg):
    """A Raider for a builder born on a scheduled round, a ThrowLauncher for my launcher on an L tile, else None."""
    if not cfg["throw"]["raid"]:
        return None
    et = ct.get_entity_type()
    r = ct.get_current_round()
    if et == EntityType.BUILDER_BOT and any((r - 1) in sched(cfg, e) for e in cfg["throw"]["raid"][3:]):
        c = _my_core(ct)
        e = seat_of(cfg, c) if c is not None else None
        if e is not None and (r - 1) in sched(cfg, e):
            return Raider(ct, cfg, e)
    elif et == EntityType.LAUNCHER:
        p = ct.get_position()
        for e in cfg["throw"]["raid"][3:]:
            if e[1] is not None and tuple(e[1]) == (p.x, p.y):
                return ThrowLauncher(ct, cfg, e)
    return None


class CoreHook:
    """The core: one raider spawn on each scheduled round, then the core's own turn."""

    def __init__(self, inner, ct, cfg):
        self.inner = inner
        self.cfg = cfg
        p = ct.get_position()
        self.e = seat_of(cfg, (p.x, p.y))
        self.sched = sched(cfg, self.e)
        self.race_mark = False      # v82: set by botcore on a race core; a mark per raider spawned beside the race order

    def __getattr__(self, k):
        return getattr(self.inner, k)

    def turn(self, ct):
        r = ct.get_current_round()
        if self.e is not None and r in self.sched:
            try:
                self.spawn(ct, r)
            except Exception:
                pass
        self.inner.turn(ct)

    def spawn(self, ct, r):
        if ct.get_global_resources() < ct.get_builder_bot_cost() + opts(self.e).get("keep", self.cfg["throw"]["keep"]):
            return
        if world_econ.hold(self, ct, "throw_spawn", ct.get_builder_bot_cost()):
            return
        c = ct.get_position()
        Q = self.e[2]
        best = None
        for dx in (-1, 0, 1, 2):
            for dy in (-1, 0, 1, 2):
                q = Position(c.x + dx, c.y + dy)
                if ct.can_spawn(q):
                    d = (q.x - Q[0]) ** 2 + (q.y - Q[1]) ** 2
                    if best is None or d < best[0]:
                        best = (d, q)
        if best is not None:
            ct.spawn_builder(best[1])
            dl(self.cfg, ct, "throw.raid", "spawn", "at=%d,%d" % (best[1].x, best[1].y))
            if self.race_mark and self.cfg["debug"]["mark"]:
                print("raid-race core r%d spawn %d,%d" % (r, best[1].x, best[1].y))


class ThrowLauncher:
    """My launcher on L: throws the builder of mine standing on Q onto the next landing tile."""

    def __init__(self, ct, cfg, e):
        self.cfg = cfg
        self.Q = tuple(e[2])
        self.T = [tuple(t) for t in e[3]]
        self.k = 0
        self.stats = {}

    def turn(self, ct):
        qp = Position(self.Q[0], self.Q[1])
        if not ct.can_act() or not ct.is_in_vision(qp):
            return
        uid = ct.get_tile_builder_bot_id(qp)
        if uid is None or ct.get_team(uid) != ct.get_team():
            return
        n = len(self.T)
        for i in range(n):
            j = (self.k + i) % n
            t = Position(self.T[j][0], self.T[j][1])
            if ct.can_launch(qp, t):
                ct.launch(qp, t)
                self.k = j + 1
                self.stats["throws"] = self.stats.get("throws", 0) + 1
                dl(self.cfg, ct, "throw.raid", "throw", "to=%d,%d" % (t.x, t.y))
                return


class Raider:
    """A raider: to Q, the launcher on L, then (landed) spikes beside the enemy's lines."""

    def __init__(self, ct, cfg, e):
        self.cfg = cfg
        self.home = ct.get_position()
        self.core = tuple(e[0])
        self.walk = e[1] is None    # v103: a walking raider (no launcher, no throw)
        self.L = tuple(e[1]) if e[1] is not None else None
        self.Q = tuple(e[2])
        W, H = ct.get_map_width(), ct.get_map_height()
        ex = W - 2 - self.core[0] if ct.get_pit() and ct.get_pit()[0] == "x" else self.core[0]
        ey = H - 2 - self.core[1] if ct.get_pit() and ct.get_pit()[0] == "y" else self.core[1]
        o = opts(e)
        self.E = tuple(o["E"]) if "E" in o else (ex, ey)   # the enemy core: the mirror of mine across the pit
        self.siege = o["siege"] if "siege" in o else cfg["throw"]["siege"]
        self.stats = {}
        self.n_mines = 0

    def reset_soft(self):
        pass

    def cheb_core(self, x, y):
        E = self.E
        return max(max(E[0] - x, 0, x - (E[0] + 1)), max(E[1] - y, 0, y - (E[1] + 1)))

    def passable(self, ct, x, y, me):
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= x < W and 0 <= y < H) or self.cheb_core(x, y) == 0:
            return False
        p = Position(x, y)
        if ct.is_in_vision(p):
            if ct.get_tile_builder_bot_id(p) is not None and (x, y) != me:
                return False
            env = ct.get_tile_env(p)
            if env.name in ("WALL", "VOID"):
                return False
            bid = ct.get_tile_building_id(p)
            if bid is not None:
                k = ct.get_entity_type(bid)
                return k in (EntityType.CONVEYOR, EntityType.SPLITTER) or \
                    (k == EntityType.MINE and ct.get_team(bid) == ct.get_team())
            return True
        return True

    def step_to(self, ct, goals):
        """siege-tle fix (docs/build-siege-tle-2026-12-01.md): the BFS of one turn is shared by every step_to of that turn
        (same start, same board: a turn ends at its first move / build) and resumed, not restarted. The answer is the
        one a fresh BFS gives (same expansion order, the first goal dequeued within BFS_CAP); the cost is one flood a
        turn at most. Before, siege_turn's barrier loop flooded the map once per unreachable target (~940 nodes, ~2 ms
        each): hallands B, the walled-in siege raider, 4 floods a turn r623 -> 377 TLE turns (clk78 puppet)."""
        pos = ct.get_position()
        start = (pos.x, pos.y)
        if start in goals:
            return "there"
        if ct.get_move_cooldown() > 0:
            return "wait"
        r = ct.get_current_round()
        B = self.__dict__.get("_bfs")
        if B is None or B[0] != r or B[1] != start:
            B = self._bfs = [r, start, [start], {start: None}, 0]
        q, prev = B[2], B[3]
        found = None
        for j in range(B[4]):           # goals this turn's BFS has already dequeued: the first one in order
            if q[j] in goals:
                found = q[j]
                break
        i = B[4]
        while found is None and i < len(q) and i < BFS_CAP:
            c = q[i]
            i += 1
            for a, b in N4:
                n = (c[0] + a, c[1] + b)
                if n in prev or not self.passable(ct, n[0], n[1], start):
                    continue
                prev[n] = c
                q.append(n)
            if c in goals:
                found = c
        B[4] = i
        if found is None:
            return "nopath"
        self._bfs = None
        n = found
        while prev[n] != start:
            n = prev[n]
        d = pos.cardinal_direction_to(Position(n[0], n[1]))
        if ct.can_move(d) and mines.step_guard(ct, d):
            ct.move(d)
            return "moved"
        return "blocked"

    def turn(self, ct):
        r = ct.get_current_round()
        pos = ct.get_position()
        keep = self.cfg["throw"]["keep"]
        if self.walk:
            if not self.stats.get("walk"):
                self.stats["walk"] = 1
                dl(self.cfg, ct, "throw.raid", "walk", "to=%d,%d" % self.E)
        elif not ct.pit_separates(pos, self.home):
            lp = Position(self.L[0], self.L[1])
            if ct.is_in_vision(lp) and ct.get_tile_building_id(lp) is None:
                if self.step_to(ct, {self.Q}) == "there" and ct.can_act() and \
                        ct.get_global_resources() >= ct.get_launcher_cost() + keep and ct.can_build_launcher(lp) and \
                        not world_econ.hold(self, ct, "throw_lau", ct.get_launcher_cost()):
                    ct.build_launcher(lp)
                    dl(self.cfg, ct, "throw.raid", "launcher", "at=%d,%d" % (lp.x, lp.y))
                return
            self.step_to(ct, {self.Q})
            return
        if self.siege:
            return self.siege_turn(ct, pos, keep)
        me = ct.get_team()
        lines = set()
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) != me and ct.get_entity_type(bid) in LINE:
                q = ct.get_position(bid)
                lines.add((q.x, q.y))
        best = None
        for a in lines:
            for dx, dy in N8:
                s = (a[0] + dx, a[1] + dy)
                sp = Position(s[0], s[1])
                if self.cheb_core(*s) <= 1 or not (0 <= s[0] < ct.get_map_width() and 0 <= s[1] < ct.get_map_height()):
                    continue
                if not ct.is_in_vision(sp) or ct.get_tile_env(sp).name != "EMPTY" or ct.get_tile_building_id(sp) is not None:
                    continue
                if ct.get_tile_builder_bot_id(sp) is not None and s != (pos.x, pos.y):
                    continue
                sc = sum(1 for ex, ey in N8 if (s[0] + ex, s[1] + ey) in lines)
                key = (-sc, abs(s[0] - pos.x) + abs(s[1] - pos.y), s)
                if best is None or key < best[0]:
                    best = (key, s)
        if best is not None:
            s = best[1]
            sp = Position(s[0], s[1])
            stands = {(s[0] + a, s[1] + b) for a, b in N4 if self.passable(ct, s[0] + a, s[1] + b, (pos.x, pos.y))}
            if (pos.x, pos.y) in stands:
                if ct.can_act() and ct.get_global_resources() >= ct.get_spike_cost() + keep and ct.can_build_spike(sp) \
                        and not world_econ.hold(self, ct, "throw_spike", ct.get_spike_cost()):
                    ct.build_spike(sp)
                    self.stats["spikes"] = self.stats.get("spikes", 0) + 1
                    dl(self.cfg, ct, "throw.raid", "spike", "at=%d,%d" % (s[0], s[1]))
                return
            self.step_to(ct, stands)
            return
        E = self.E
        W, H = ct.get_map_width(), ct.get_map_height()
        goals = {(E[0] + a, E[1] + b) for a in range(-3, 5) for b in range(-3, 5)
                 if self.cheb_core(E[0] + a, E[1] + b) == 3 and 0 <= E[0] + a < W and 0 <= E[1] + b < H}
        self.step_to(ct, goals)

    # ---- v98 throw.siege: the landed raider works the enemy core's ring (O(1) vs Clankers, 48a73b2b g1)
    def entrances(self):
        E = self.E
        return ((E[0] - 1, E[1]), (E[0] - 1, E[1] + 1), (E[0] + 2, E[1]), (E[0] + 2, E[1] + 1),
                (E[0], E[1] - 1), (E[0] + 1, E[1] - 1), (E[0], E[1] + 2), (E[0] + 1, E[1] + 2))

    def _free(self, ct, s, me_xy):
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= s[0] < W and 0 <= s[1] < H):
            return False
        sp = Position(s[0], s[1])
        if not ct.is_in_vision(sp) or ct.get_tile_building_id(sp) is not None:
            return False
        if ct.get_tile_builder_bot_id(sp) is not None and s != me_xy:
            return False
        return True

    def _place(self, ct, pos, s, kind, keep, why):
        """Walk to an orthogonal stand of s and build kind (spike / barrier) there. True when the turn is used."""
        sp = Position(s[0], s[1])
        stands = {(s[0] + a, s[1] + b) for a, b in N4 if self.passable(ct, s[0] + a, s[1] + b, (pos.x, pos.y))}
        if (pos.x, pos.y) in stands:
            if kind == "spike":
                cost, can, do = ct.get_spike_cost(), ct.can_build_spike, ct.build_spike
            else:
                cost, can, do = ct.get_barrier_cost(), ct.can_build_barrier, ct.build_barrier
            if ct.can_act() and ct.get_global_resources() >= cost + keep and can(sp) and \
                    not world_econ.hold(self, ct, "throw_spike", cost):
                do(sp)
                self.stats["siege_" + kind] = self.stats.get("siege_" + kind, 0) + 1
                dl(self.cfg, ct, "throw.siege", kind, "at=%d,%d d=%d %s" % (s[0], s[1], self.cheb_core(*s), why))
            return True
        if not stands:
            return False
        return self.step_to(ct, stands) in ("moved", "wait", "blocked")

    def siege_turn(self, ct, pos, keep):
        dmax, bar, hvd = self.siege
        me = ct.get_team()
        me_xy = (pos.x, pos.y)
        lines, hv, mine_sp = set(), set(), set()
        for bid in ct.get_nearby_buildings():
            k = ct.get_entity_type(bid)
            q = ct.get_position(bid)
            if ct.get_team(bid) != me:
                if k in LINE:
                    lines.add((q.x, q.y))
                    if k == EntityType.HARVESTER and self.cheb_core(q.x, q.y) <= hvd:
                        hv.add((q.x, q.y))
            elif k == EntityType.SPIKE:
                mine_sp.add((q.x, q.y))
        ent = self.entrances()
        covered = {(a[0] + dx, a[1] + dy) for a in mine_sp for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        cand = set()
        E = self.E
        for a in range(-dmax - 1, dmax + 3):
            for b in range(-dmax - 1, dmax + 3):
                s = (E[0] + a, E[1] + b)
                if 2 <= self.cheb_core(*s) <= dmax + 1:
                    cand.add(s)
        if bar == 2:        # O(1) (48a73b2b g1 r74/r83, 0c420e6e g5 r80/r82): a barrier on the core-side ore first
            ore = []
            for a in range(-3, 5):
                for b in range(-3, 5):
                    t = (E[0] + a, E[1] + b)
                    if 1 <= self.cheb_core(*t) <= 3 and self._free(ct, t, me_xy) and \
                            ct.get_tile_env(Position(t[0], t[1])).name == "ORE_TITANIUM":
                        ore.append((abs(t[0] - pos.x) + abs(t[1] - pos.y), t))
            for _, t in sorted(ore):
                if self._place(ct, pos, t, "barrier", keep, "ore"):
                    return
        best = None
        for s in cand:
            d = self.cheb_core(*s)
            if not self._free(ct, s, me_xy) or ct.get_tile_env(Position(s[0], s[1])).name != "EMPTY":
                continue
            nb = [(s[0] + ex, s[1] + ey) for ex, ey in N8]
            nh = sum(1 for t in nb if t in hv)
            if d > dmax and not nh:
                continue
            sc = 3 * nh + 2 * sum(1 for t in nb if t in lines) + sum(1 for t in nb if t in ent and t not in covered)
            if sc <= 0:
                continue
            key = (-sc, d, abs(s[0] - pos.x) + abs(s[1] - pos.y), s)
            if best is None or key < best[0]:
                best = (key, s)
        if best is not None and self._place(ct, pos, best[1], "spike", keep, "sc=%d" % -best[0][0]):
            return
        if bar:
            bt = []
            for t in ent:
                if self._free(ct, t, me_xy) and ct.get_tile_env(Position(t[0], t[1])).name == "EMPTY":
                    bt.append((0, abs(t[0] - pos.x) + abs(t[1] - pos.y), t))
            for a in range(-3, 5):
                for b in range(-3, 5):
                    t = (E[0] + a, E[1] + b)
                    if 1 <= self.cheb_core(*t) <= 3 and self._free(ct, t, me_xy) and \
                            ct.get_tile_env(Position(t[0], t[1])).name == "ORE_TITANIUM":
                        bt.append((1, abs(t[0] - pos.x) + abs(t[1] - pos.y), t))
            for _, _, t in sorted(bt):
                if self._place(ct, pos, t, "barrier", keep, "ent" if t in ent else "ore"):
                    return
        W, H = ct.get_map_width(), ct.get_map_height()
        goals = {(E[0] + a, E[1] + b) for a in range(-3, 5) for b in range(-3, 5)
                 if self.cheb_core(E[0] + a, E[1] + b) == 3 and 0 <= E[0] + a < W and 0 <= E[1] + b < H}
        if me_xy not in goals:
            self.step_to(ct, goals)
        elif not self.stats.get("waited"):
            self.stats["waited"] = 1
            dl(self.cfg, ct, "throw.siege", "wait", "at=%d,%d" % me_xy)
