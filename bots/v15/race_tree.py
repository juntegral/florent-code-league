"""race.tree (v84, docs/build-v84-joseki-tree-2026-12-01.md): a joseki tree on a race order. A seat order may carry
branches (seat["tree"], a list): an observation predicate and the order the builder switches to when it fires. While no
branch fires the order plays as before; a deviation no branch covers keeps today's behaviour (STUCK skip, race-drop ->
race.adopt).

Branch fields:
  name   the mark name ("race-branch <name> r<round> b<k> ..." when it fires)
  by     the last round the branch may fire
  spike  an enemy spike seen on my half within Chebyshev `d` of a tile of `near` (a list of tiles), or of one of my
         own next `k` order tiles when near == "next"
  gunner the same predicate on an enemy gunner (a branch with both fires on either)
  do     "duel": the order switches to a counter-spike (below); "ops": the builder's remaining order is replaced by
         `ops[k]` (the same op tuples as the seat order, absolute rounds, run late as the order runs)
  src    where the reply was taken from (the server game)

The duel (copied from Coreflood 7cbefafc g1 seat B and Clankers 520111ec g7 seat B, server v61: both answered our early
spikes beside their centre ore with a spike of theirs beside each, r22-36, and ours died r35-49): build a spike of mine
on a tile beside the enemy spike E (the fewest other enemy spikes beside it, not ore, not a tile of my order), from a
stand tile orthogonally beside it and out of every known enemy spike's reach; heal it (+4 HP, 1 Ti) from the stand while
E stands. The two spikes strike each other (12 HP every 4 rounds, 40 HP each); the heal keeps mine alive. Ends: E gone
("gone"), DUEL_CLOCK rounds after the branch fired or DUEL_AFTER after my spike went up ("clock"), no spot / no stand / no way there ("nospot"), my spike
lost twice ("lost"). Then the builder walks back to the tile its order expects (the last move tile before its index)
and goes on with the order late (after the cap: normal play, race.adopt). Marks: "race-branch <name> r<round> b<k>
E=x,y", "race-duel b<k> r<round> build|end <why> ..."."""
from fcode import Direction, EntityType, Environment, Position
import mines

DUEL_CLOCK = 45     # rounds a duel may last after its branch fired
DUEL_WAIT = 22      # rounds to reach the stand and build the spike before giving up
DUEL_AFTER = 20     # rounds a duel may last after my spike went up (two spikes kill each other in 4 strikes, 13-16)
BACK_WAIT = 14      # rounds the walk back to the order may go without getting closer
BFS_R = 7           # the walk's search box (Chebyshev from me)
ORTH = ((0, -1), (1, 0), (0, 1), (-1, 0))


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def enemy_of(ct, kind):
    me = ct.get_team()
    out = []
    for b in ct.get_nearby_buildings():
        if ct.get_team(b) != me and ct.get_entity_type(b) == kind:
            p = ct.get_position(b)
            out.append((p.x, p.y))
    return out


def in_reach(t, spk):
    return any(cheb(t, s) <= 1 for s in spk)


class Tree:
    def __init__(self, rb, branches):
        self.rb = rb
        self.br = branches
        self.espk = {}       # remembered enemy spikes (x, y) -> round last seen
        self.done = set()    # enemy spikes a duel has been started on (never taken twice)
        self.duel = None
        self.back = None     # [tile, start round, last round closer, best distance]
        self.fired = []
        # the seat order's build tiles (every builder's): never a duel spot (a spike of mine on (3,12) cut the core
        # feed of the x=0 line in the first test); its move tiles: a spot only when no other is left
        ops = [a for v in rb.seat["ops"].values() for a in v]
        self.keep = {(a[3], a[4]) for a in ops if a[0] == "b"} | {(a[3], a[4]) for a in ops if a[0] == "p"}
        self.walk = {(a[2], a[3]) for a in ops if a[0] == "m"}

    # ---------------------------------------------------------------- sensing
    def _sense(self, ct, r):
        sp = enemy_of(ct, EntityType.SPIKE)
        for s in sp:
            self.espk[s] = r
        for s in list(self.espk):
            if s not in sp:
                try:
                    if ct.is_in_vision(Position(s[0], s[1])):
                        del self.espk[s]
                except Exception:
                    pass
        return sp

    def _mine_half(self, ct, t):
        W, west = self.rb.half
        return (t[0] < W / 2) == west

    def _next_tiles(self, k):
        rb = self.rb
        out = []
        for a in rb.ops[rb.i:]:
            if a[0] == "m":
                out.append((a[2], a[3]))
            elif a[0] == "b":
                out.append((a[3], a[4]))
            if len(out) >= k:
                break
        return out

    def _friend_nearer(self, ct, E):
        me = ct.get_team()
        myid = ct.get_id()
        pos = ct.get_position()
        md = abs(pos.x - E[0]) + abs(pos.y - E[1])
        try:
            for u in ct.get_nearby_units():
                if u == myid or ct.get_team(u) != me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                    continue
                p = ct.get_position(u)
                d = abs(p.x - E[0]) + abs(p.y - E[1])
                if d < md or (d == md and u < myid):
                    return True
        except Exception:
            return False
        return False

    def _hit(self, ct, b, sp, gn):
        cand = []
        if b.get("spike"):
            cand += [(E, "spike") for E in sp]
        if b.get("gunner"):
            cand += [(E, "gunner") for E in gn]
        if not cand:
            return None
        near = b["near"]
        tiles = self._next_tiles(b.get("k", 4)) if near == "next" else near
        d = b.get("d", 1)
        for E, kind in sorted(cand):
            if E in self.done or not self._mine_half(ct, E):
                continue
            if any(cheb(E, t) <= d for t in tiles):
                if b.get("do", "duel") == "duel" and (kind != "spike" or self._friend_nearer(ct, E)):
                    continue
                return E, kind
        return None

    # ---------------------------------------------------------------- the turn
    def turn(self, ct, r, cap):
        """True when this turn went to the tree (a duel, or the walk back to the order)."""
        rb = self.rb
        sp = self._sense(ct, r)
        if self.duel is None and self.back is None:
            if (cap and r > cap) or rb.i >= len(rb.ops):
                return False
            gn = None
            for b in self.br:
                if r > b["by"]:
                    continue
                if gn is None:
                    gn = enemy_of(ct, EntityType.GUNNER) if any(x.get("gunner") for x in self.br) else []
                h = self._hit(ct, b, sp, gn)
                if h is None:
                    continue
                E = h[0]
                self.fired.append(b["name"])
                if rb.mark:
                    print("race-branch %s r%d b%s %s=%d,%d i=%d/%d" % (b["name"], r, rb.k, h[1], E[0], E[1], rb.i,
                                                                    len(rb.ops)))
                if b.get("do", "duel") == "ops":
                    import race_sched
                    rb.ops = race_sched._expand(b["ops"].get(rb.k, []))
                    rb.i = 0
                    rb.stuck = 0
                    self.done.add(E)
                    return False
                self.done.add(E)
                self.duel = {"E": E, "G": None, "S": None, "since": r, "built": None, "n": 0, "bad": set(),
                             "name": b["name"]}
                break
            if self.duel is None:
                return False
        if self.duel is not None:
            self._duel(ct, r)
            if self.duel is not None:
                return True
        if self.back is not None and cap and r > cap:
            self.back = None
            return False         # after the cap: the caller drops to normal play (race.adopt)
        if self.back is not None:
            return self._back(ct, r)
        return False

    # ---------------------------------------------------------------- the duel
    def _end(self, ct, r, why):
        rb = self.rb
        d = self.duel
        if rb.mark:
            print("race-duel b%s r%d end %s E=%d,%d built=%s n=%d" % (rb.k, r, why, d["E"][0], d["E"][1], d["built"], d["n"]))
        self.duel = None
        t = None
        for a in reversed(rb.ops[:rb.i]):
            if a[0] == "m":
                t = (a[2], a[3])
                break
        if t is None:
            p = ct.get_position()
            t = (p.x, p.y)
        self.back = [t, r, r, None]

    def _spot(self, ct, E, bad):
        W, H = ct.get_map_width(), ct.get_map_height()
        me = ct.get_team()
        spk = list(self.espk)
        pos = ct.get_position()
        order = set(self._next_tiles(40)) | self.walk
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                g = (E[0] + dx, E[1] + dy)
                if not (dx or dy) or not (0 <= g[0] < W and 0 <= g[1] < H) or g in bad:
                    continue
                P = Position(g[0], g[1])
                try:
                    env = ct.get_tile_env(P)
                    bid = ct.get_tile_building_id(P)
                except Exception:
                    continue
                mine = bid is not None and ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.SPIKE
                if not mine and (env != Environment.EMPTY or bid is not None or g in self.keep):
                    continue
                ne = sum(1 for s in spk if cheb(s, g) <= 1)
                stands = []
                for ox, oy in ORTH:
                    v = (g[0] + ox, g[1] + oy)
                    if not (0 <= v[0] < W and 0 <= v[1] < H) or in_reach(v, spk):
                        continue
                    try:
                        if ct.get_tile_env(Position(v[0], v[1])) == Environment.WALL:
                            continue
                        vb = ct.get_tile_building_id(Position(v[0], v[1]))
                        if vb is not None and ct.get_entity_type(vb) not in (EntityType.CONVEYOR, EntityType.SPLITTER):
                            continue
                    except Exception:
                        continue
                    stands.append(v)
                if not stands:
                    continue
                dist = min(abs(v[0] - pos.x) + abs(v[1] - pos.y) for v in stands)
                key = (0 if mine else 1, ne, 1 if g in order else 0, dist, g)
                if best is None or key < best[0]:
                    best = (key, g, stands)
        return best

    def _duel(self, ct, r):
        rb = self.rb
        d = self.duel
        E = d["E"]
        if E not in self.espk:
            self._end(ct, r, "gone")
            return
        if r - d["since"] > DUEL_CLOCK or (d["built"] is not None and r - d["built"] > DUEL_AFTER):
            self._end(ct, r, "clock")
            return
        if d["built"] is None and r - d["since"] > DUEL_WAIT:
            self._end(ct, r, "wait")
            return
        me = ct.get_team()
        G = d["G"]
        if G is not None:
            try:
                gb = ct.get_tile_building_id(Position(G[0], G[1]))
                ok = gb is not None and ct.get_team(gb) == me and ct.get_entity_type(gb) == EntityType.SPIKE
            except Exception:
                ok = True
            if d["built"] is not None and not ok:
                d["n"] += 1
                if d["n"] >= 2:
                    self._end(ct, r, "lost")
                    return
                d["bad"].add(G)
                d["G"] = None
                d["built"] = None
                G = None
        if G is None:
            s = self._spot(ct, E, d["bad"])
            if s is None:
                self._end(ct, r, "nospot")
                return
            d["G"] = G = s[1]
            d["S"] = s[2]
        pos = ct.get_position()
        here = (pos.x, pos.y)
        stands = [v for v in d["S"] if not in_reach(v, self.espk)]
        if not stands:
            d["bad"].add(G)
            d["G"] = None
            return
        if here not in stands:
            if not self._walk(ct, set(stands)):
                d["bad"].add(G)
                d["G"] = None
            return
        P = Position(G[0], G[1])
        if not ct.can_act():
            return
        if d["built"] is None:
            try:
                gb = ct.get_tile_building_id(P)
                mine = gb is not None and ct.get_team(gb) == me and ct.get_entity_type(gb) == EntityType.SPIKE
            except Exception:
                mine = False
            if mine:
                d["built"] = r
                return
            if ct.get_global_resources() >= ct.get_spike_cost() and ct.can_build_spike(P):
                ct.build_spike(P)
                d["built"] = r
                if rb.mark:
                    print("race-duel b%s r%d build %d,%d E=%d,%d" % (rb.k, r, G[0], G[1], E[0], E[1]))
            return
        try:
            gb = ct.get_tile_building_id(P)
            if gb is not None and ct.get_hp(gb) <= ct.get_max_hp(gb) - 4 and ct.can_heal(P):
                ct.heal(P)
        except Exception:
            pass

    # ---------------------------------------------------------------- walking
    def _walk(self, ct, goal):
        """One step on a shortest way (orthogonal, passable tiles, out of every known enemy spike's reach except the
        goal's own tiles) toward a goal tile; False when there is no way in the search box."""
        pos = ct.get_position()
        start = (pos.x, pos.y)
        W, H = ct.get_map_width(), ct.get_map_height()
        spk = list(self.espk)
        prev = {start: None}
        q = [start]
        hit = None
        while q and hit is None:
            nq = []
            for t in q:
                for dx, dy in ORTH:
                    u = (t[0] + dx, t[1] + dy)
                    if u in prev or not (0 <= u[0] < W and 0 <= u[1] < H) or cheb(u, start) > BFS_R:
                        continue
                    try:
                        ok = ct.is_tile_passable(Position(u[0], u[1]))
                    except Exception:
                        ok = False
                    if not ok or (u not in goal and in_reach(u, spk)):
                        continue
                    prev[u] = t
                    if u in goal:
                        hit = u
                        break
                    nq.append(u)
                if hit is not None:
                    break
            q = nq
        if hit is None:
            return False
        u = hit
        while prev[u] != start:
            u = prev[u]
        dd = pos.direction_to(Position(u[0], u[1]))
        if ct.can_move(dd) and mines.step_guard(ct, dd):
            ct.move(dd)
        return True

    def _back(self, ct, r):
        rb = self.rb
        g = self.back
        pos = ct.get_position()
        t = g[0]
        dist = abs(t[0] - pos.x) + abs(t[1] - pos.y)
        if dist == 0:
            self.back = None
            if rb.mark:
                print("race-duel b%s r%d back i=%d/%d" % (rb.k, r, rb.i, len(rb.ops)))
            rb.stuck = 0
            return False
        if g[3] is None or dist < g[3]:
            g[3] = dist
            g[2] = r
        if r - g[2] > BACK_WAIT or not self._walk(ct, {t}):
            self.back = None
            if rb.mark:
                print("race-duel b%s r%d back-fail i=%d/%d" % (rb.k, r, rb.i, len(rb.ops)))
            rb.drop(ct, "branch")
            rb.fb.turn(ct)
        return True
