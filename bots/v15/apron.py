"""core.apron and spike.trap (v136, docs/build-v136-core-apron-2026-12-02.md; params.py "apron").

Why (user review 2026-12-02 02:4x UTC, docs/RULINGS.md ④ ⑤): dovre A vs Fable (8eb799a5 g3): Fable's builders stand at
(5,4)/(5,5) from r193 and fill the empty tiles beside my core - barriers (4,3) r197 / (2,4) r199 on my free entrance tiles,
then sentinels (4,5) r223, (5,3) r237, (2,5) r303 on tiles that held only my 5-HP mines - while my stock was 1,075-1,365
Ti and none of my builders was home (all four on lines / ores, Chebyshev 5+ from my core r150-r224). The core spends only
through target_builders (a worker count) and the builders' tasks; nothing turns surplus Ti into my own buildings on the
tiles in front of my core. tjorn B vs O(1) (3a8dc32c g2): O(1) barriers (18,15) r74, (18,12) r92, (19,13) r97, (17,15)
r113, (19,14) r116 on my spawn ring, spikes (18,16) r106 / (16,16) r112, sentinels (20,13) r148 / (20,11) r161, core lost
r186; no builder of mine answered. The user: "do not leave empty space in front of our ground ... or, the moment you see
an enemy unit approaching, go by the shortest path and put a spike or sentinel into that space at once."

core.apron = (r_from, ch, keep, cap, gap[, opts]) or False (MAPCFG "<map>@<core>" or a map; opts may name the seat):
- Apron tiles: tiles within Chebyshev `ch` of my 2x2 core block (ring = 1), in bounds, EMPTY environment (not wall / pit /
  ore), no building, no unit, and NOT
  * one of `ring_keep` (opts, default 2) free ring tiles kept for my core's spawns (those farthest from the enemy core),
  * an entrance tile (comms.entrance_tiles: every line of mine ends on one) unless opts "ent" is True or the tile is hot,
  * the tile a conveyor / splitter of mine faces (a line tip), or an orthogonal neighbour of a harvester of mine (its
    outlets: local dovre A v Fable puppet, a barrier on (2,5) beside harvester (1,5) cost the line laid there later),
  * a tile whose fill would cut a passable tile of the area (Chebyshev ch + 2) off from its rim (my builders' ways out
    and in: a 4-way flood from the rim over tiles without a building other than conveyor / splitter / my mine).
  Hot tile: within Chebyshev 2 of an enemy builder seen, or within Chebyshev 1 of an enemy building (not a conveyor /
  splitter) standing within Chebyshev 2 of my core block (the barriers stacked on my ring). Hot tiles come first (nearest
  the enemy first) and take my spike; the others front first (nearest the enemy core): my spike while fewer than opts
  "spikes" (default 2) spikes of mine stand within Chebyshev ch of my core block, then my barrier (3 Ti, +1% scale; an
  enemy builder needs 15 hits of 2 to dig one out). Why spikes first: with barriers only, the dovre A v Fable puppet game
  lost the spike spots land.intercept needs ((4,3): v128's guard spike) and went W -> L on Ti; a spike on a front tile
  both takes the tile and strikes the builders that stand beside it.
- Proactive: from r_from, when the core sees an apron tile, the stock pays a builder + min(tiles, fill) barriers + keep,
  no apron builder of mine was spawned within `gap` rounds and fewer than `cap` were spawned: the core spawns one apron
  builder (a worker number, S_NEWNUM bit 13) on the free ring tile nearest the first apron tile. Reactive (opts "react",
  default True): a hot tile with the stock paying a builder + a spike + keep_r (default 30) spawns it at once (gap and keep
  not asked), unless home.guard is set for this seat and an enemy builder is in sight (home.guard answers that; no double
  spawn), or a builder of mine already stands within Chebyshev 1 of a hot tile.
- The apron builder (Builder branch "apron", before the core heal): walks to an orthogonal neighbour of the first apron
  tile it sees (one that keeps an exit after the build: never walls itself in) and builds my barrier / spike there; a
  proactive barrier obeys world_econ.hold ("apron") and keeps `keep` // 2 after its price. At most opts "fill" (default 8)
  buildings; after opts "for" (default 80) rounds or 3 turns with no apron tile in sight it plays on as a normal builder
  (opts "sd" True: it self-destructs instead when no enemy builder is in sight: its +20% scale and its worker number go
  back).
Marks: DL core.apron spawn / react / fill / done (and skip once per reason).

spike.trap = True or False: a builder's can_build_spike / barrier / sentinel / gunner / launcher / harvester answer False
for a tile orthogonally beside it when that build would leave it no passable orthogonal neighbour (the tjorn B builder of
server 3a8dc32c g2 built spikes (13,15) r72 and (14,14) r76 around its stand (13,14) - walls on its two other sides - and
stood there to the end of the game). Wraps the controller of builder units (botcore), so every branch that asks
can_build_* first is covered. Mark: DL spike.trap refuse (once per tile)."""
from fcode import EntityType, Environment, Position

import comms
import world_econ
from run_dlog import dl

APRON_BIT = 1 << 13         # S_NEWNUM bit 13 (free: bits 12-20, antilau.AL_BIT is 12): "this new builder is the apron one"
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
WALKABLE = (EntityType.CONVEYOR, EntityType.SPLITTER)
CPU_US = 5000               # skip the core scan when this turn already used this much CPU (us)
SCAN_EVERY = 4              # the core's quiet scan period (rounds); every turn while an enemy builder is in sight


def _cfg(cfg):
    v = cfg["apron"]["core"]
    if not v:
        return None
    o = v[5] if len(v) > 5 else {}
    return v[0], v[1], v[2], v[3], v[4], o


def cheb(c, x, y):
    dx = max(c[0] - x, x - c[0] - 1, 0)
    dy = max(c[1] - y, y - c[1] - 1, 0)
    return max(dx, dy)


def _enemy_core(c, W, H):
    """Point-symmetric guess of the enemy core (rotation maps; only used to order tiles front / back)."""
    return (W - 2 - c[0], H - 2 - c[1])


def plan(ct, c, ch, o, W, H):
    """[(x, y, hot)] apron tiles I see, best first (module docstring), and the list of enemy builders seen."""
    me = ct.get_team()
    R = ch + 2
    foes = []
    ebld = []
    try:
        for u in ct.get_nearby_units():
            if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                foes.append((q.x, q.y))
    except Exception:
        return [], foes
    walk = {}
    free = set()
    tips = set()
    seen = set()
    for x in range(c[0] - R, c[0] + 2 + R):
        for y in range(c[1] - R, c[1] + 2 + R):
            if not (0 <= x < W and 0 <= y < H) or cheb(c, x, y) == 0:
                continue
            P = Position(x, y)
            if not ct.is_in_vision(P):
                walk[(x, y)] = True         # unknown: counted as a way through (no fill decided on it)
                continue
            seen.add((x, y))
            env = ct.get_tile_env(P)
            if env == Environment.WALL or env == Environment.VOID:
                walk[(x, y)] = False
                continue
            b = ct.get_tile_building_id(P)
            if b is None:
                walk[(x, y)] = True
                if env == Environment.EMPTY and ct.get_tile_builder_bot_id(P) is None:
                    free.add((x, y))
                continue
            et = ct.get_entity_type(b)
            mine = ct.get_team(b) == me
            walk[(x, y)] = et in WALKABLE or (mine and et == EntityType.MINE)
            if mine and et in WALKABLE:
                try:
                    d = ct.get_direction(b).delta()
                    tips.add((x + d[0], y + d[1]))
                except Exception:
                    pass
            if not mine and et not in WALKABLE and cheb(c, x, y) <= 2:
                ebld.append((x, y))
    ent = set(comms.entrance_tiles(c[0], c[1]))
    outl = set()                        # orthogonal neighbours of my harvesters: their outlets stay open
    for x in range(c[0] - R, c[0] + 2 + R):
        for y in range(c[1] - R, c[1] + 2 + R):
            if (x, y) in seen:
                b = ct.get_tile_building_id(Position(x, y))
                if b is not None and ct.get_team(b) == me and ct.get_entity_type(b) == EntityType.HARVESTER:
                    for dx, dy in N4:
                        outl.add((x + dx, y + dy))
    ec = _enemy_core(c, W, H)

    def hot(t):
        return any(max(abs(t[0] - f[0]), abs(t[1] - f[1])) <= 2 for f in foes) or \
            any(max(abs(t[0] - e[0]), abs(t[1] - e[1])) <= 1 for e in ebld)

    ring = sorted((t for t in free if cheb(c, t[0], t[1]) == 1 and not hot(t)),
                  key=lambda t: (-(abs(t[0] - ec[0]) + abs(t[1] - ec[1])), t))
    kept = set(ring[:o.get("ring_keep", 2)])
    cand = []
    for t in free:
        if t in kept or t in tips or t in outl or cheb(c, t[0], t[1]) > ch:
            continue
        h = hot(t)
        if t in ent and not (h or o.get("ent")):
            continue
        if h:
            fd = min(abs(t[0] - f[0]) + abs(t[1] - f[1]) for f in foes + ebld)
            key = (0, fd, t)
        else:
            key = (1, abs(t[0] - ec[0]) + abs(t[1] - ec[1]), cheb(c, t[0], t[1]), t)
        cand.append((key, t, h))
    if not cand:
        return [], foes
    cand.sort()
    rim = [t for t, w in walk.items() if w and cheb(c, t[0], t[1]) == R]
    base = _flood(walk, rim, ())
    out = []
    filled = []
    for key, t, h in cand[:12]:
        reach = _flood(walk, rim, filled + [t])
        if all(u in reach for u in base if u != t and u not in filled):
            out.append((t[0], t[1], h))
            filled.append(t)
    return out, foes


def _flood(walk, rim, block):
    bl = set(block)
    seen = set(t for t in rim if t not in bl)
    q = list(seen)
    i = 0
    while i < len(q):
        x, y = q[i]
        i += 1
        for dx, dy in N4:
            n = (x + dx, y + dy)
            if n not in seen and n not in bl and walk.get(n):
                seen.add(n)
                q.append(n)
    return seen


# ----------------------------------------------------------------------------------------------------------- the core
def init(core, cfg):
    core.ap_cfg = _cfg(cfg)
    core.ap_n = 0
    core.ap_last = -999
    core.ap_scan = -99
    core.ap_todo = []
    core.ap_foes = []
    core.ap_marks = set()


def core_step(core, ct, r):
    """True when the core spawned an apron builder this turn."""
    st = core.ap_cfg
    if st is None or core.eco:
        return False
    r_from, ch, keep, cap, gap, o = st
    if o.get("seat") is not None and tuple(o["seat"]) != (core.cx, core.cy):
        return False
    if r < r_from or core.ap_n >= cap:
        return False
    c = (core.cx, core.cy)
    try:
        if ct.get_cpu_time_elapsed() > CPU_US:
            return False
        if r - core.ap_scan >= SCAN_EVERY or core.ap_foes or any(
                ct.get_team(u) != ct.get_team() and ct.get_entity_type(u) == EntityType.BUILDER_BOT
                for u in ct.get_nearby_units()):
            core.ap_scan = r
            core.ap_todo, core.ap_foes = plan(ct, c, ch, o, core.W, core.H)
    except Exception:
        return False
    todo = core.ap_todo
    if not todo:
        return False
    hot = [t for t in todo if t[2]]
    ti = ct.get_global_resources()
    bc = ct.get_builder_bot_cost()
    why = None
    if hot and o.get("react", True):
        hg = getattr(core, "hg_cfg", None)
        if hg and core.ap_foes and (len(hg) <= 6 or hg[6] is None or tuple(hg[6]) == c):
            return _mark(core, ct, "skip", "hguard", hot[0])      # home.guard answers an enemy builder by my core
        if _mine_beside(ct, hot):
            return _mark(core, ct, "skip", "home", hot[0])
        if ti >= bc + ct.get_spike_cost() + o.get("keep_r", 30) and r - core.ap_last >= o.get("gap_r", 6):
            why = "react"
    if why is None:
        if r - core.ap_last < gap:
            return False
        n = min(len(todo), o.get("fill", 8))
        if ti < bc + n * ct.get_barrier_cost() + keep:
            return False
        why = "spawn"
    free = [n for n in range(core.n_max) if n not in core.workers]
    if not free:
        return _mark(core, ct, "skip", "full", todo[0])
    num = free[0]
    t0 = todo[0]
    best = None
    bd = 0
    for dx in range(-1, 3):
        for dy in range(-1, 3):
            if 0 <= dx <= 1 and 0 <= dy <= 1:
                continue
            x, y = core.cx + dx, core.cy + dy
            if x < 0 or y < 0 or x >= core.W or y >= core.H:
                continue
            p = Position(x, y)
            if not ct.can_spawn(p):
                continue
            d = abs(x - t0[0]) + abs(y - t0[1])
            if best is None or d < bd:
                best, bd = p, d
    if best is None:
        return _mark(core, ct, "skip", "ring", t0)
    import antilau
    import dec_claim
    new_id = ct.spawn_builder(best)
    ct.write_store(comms.S_NEWID, new_id & comms.M32)
    ct.write_store(comms.S_NEWNUM, (num & 63) | APRON_BIT | dec_claim.core_ring_bits(core)
                   | (antilau.AL_BIT if core.al_on else 0))
    core.newnum = (num & 63) | APRON_BIT        # write_all keeps the bit while this builder is the newest
    core.workers[num] = {"id": new_id, "last": r + 2, "idle": -1, "born": r}
    dec_claim.core_worker_new(core, num, r)
    core.n_spawned += 1
    core.last_spawn = r
    core.ap_n += 1
    core.ap_last = r
    te = min((abs(f[0] - t0[0]) + abs(f[1] - t0[1]) for f in core.ap_foes), default=-1)
    tu = abs(best.x - t0[0]) + abs(best.y - t0[1])    # walk to a stand beside t0 (dist - 1) + the build round
    dl(core.cfg, ct, "core.apron", why, "n=%d at=%d,%d first=%d,%d tiles=%d hot=%d ti=%d tu=%d te=%d" % (
        num, best.x, best.y, t0[0], t0[1], len(todo), len(hot), ti, tu + 1, te), (best.x, best.y))
    return True


def _mine_beside(ct, hot):
    me = ct.get_team()
    try:
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                if any(max(abs(q.x - t[0]), abs(q.y - t[1])) <= 1 for t in hot):
                    return True
    except Exception:
        return False
    return False


def _mark(core, ct, method, why, t):
    if why not in core.ap_marks:
        core.ap_marks.add(why)
        dl(core.cfg, ct, "core.apron", method, why, (t[0], t[1]))
    return False


# -------------------------------------------------------------------------------------------------- the apron builder
def builder_init(b, ct, r):
    b.ap = {"r0": r, "n": 0, "empty": 0, "bad": set(), "foe_r": -99}


def step(b, ct, r):
    """The apron branch. True: it took this turn. Ends the role (b.ap_role False) when done."""
    st = _cfg(b.cfg)
    if st is None:
        b.ap_role = False
        return False
    r_from, ch, keep, cap, gap, o = st
    a = b.ap
    if a is None:
        builder_init(b, ct, r)
        a = b.ap
    c = b.core_xy()
    if c is None:
        return False
    try:
        todo, foes = plan(ct, c, ch, o, b.W, b.H)
    except Exception:
        todo, foes = [], []
    if foes:
        a["foe_r"] = r
    todo = [t for t in todo if (t[0], t[1]) not in a["bad"]]
    if r - a["r0"] > o.get("for", 80) or a["n"] >= o.get("fill", 8):
        return _done(b, ct, r, "time" if a["n"] < o.get("fill", 8) else "fill")
    if not todo:
        a["empty"] += 1
        if a["empty"] >= 3:
            return _done(b, ct, r, "empty")
        return False
    a["empty"] = 0
    x, y, hot = todo[0]
    W = b.W
    g = y * W + x
    spk = hot or _my_spikes(ct, c, ch) < o.get("spikes", 2)    # the front tiles take my spikes, the rest my barriers
    kind = "spike" if spk else "barrier"
    cost = ct.get_spike_cost() if spk else ct.get_barrier_cost()
    if not hot:
        if ct.get_global_resources() < cost + keep // 2:
            return False
        if world_econ.hold(b, ct, "apron", cost):
            return False
    mem = b.mem
    stands = []
    for v, d in mem.nbrs(g):
        if not b.standable(v) or v in mem.mines:
            continue
        if any(b.standable(u) for u, _d in mem.nbrs(v) if u != g):
            stands.append(v)                # a stand that keeps a way out after the build
    if not stands:
        a["bad"].add((x, y))
        return False
    res = b.go(ct, set(stands), ("ap", g))
    if res == "nopath":
        a["bad"].add((x, y))
        return False
    if res != "here":
        return True
    if not ct.can_act():
        return True
    if ct.get_global_resources() < cost:
        return True
    P = Position(x, y)
    ok = ct.can_build_spike(P) if spk else ct.can_build_barrier(P)
    if not ok:
        a["bad"].add((x, y))
        return False
    if spk:
        ct.build_spike(P)
        mem.set_building(g, -1, 6, 1, 0)
        mem.myturrets[g] = EntityType.SPIKE
        a["spk"] = a.get("spk", 0) + 1
    else:
        ct.build_barrier(P)
        mem.set_building(g, -1, 5, 1, 0)
    b.did = True
    a["n"] += 1
    b.stats["apron"] = b.stats.get("apron", 0) + 1
    dl(b.cfg, ct, "core.apron", "fill", "%s n=%d ti=%d" % (kind, a["n"], ct.get_global_resources()), (x, y), b)
    return True


def _my_spikes(ct, c, ch):
    me = ct.get_team()
    n = 0
    try:
        for i in ct.get_nearby_buildings():
            if ct.get_team(i) == me and ct.get_entity_type(i) == EntityType.SPIKE:
                q = ct.get_position(i)
                if cheb(c, q.x, q.y) <= ch:
                    n += 1
    except Exception:
        return 99
    return n


def _done(b, ct, r, why):
    st = _cfg(b.cfg)
    o = st[5] if st else {}
    dl(b.cfg, ct, "core.apron", "done", "%s n=%d" % (why, b.ap["n"] if b.ap else 0), None, b)
    b.ap_role = False
    if o.get("sd") and r - (b.ap or {}).get("foe_r", -99) > 5:
        b.ap_sd = True
    return False


# -------------------------------------------------------------------------------------------------------- spike.trap
class TrapCT:
    """The controller of one builder turn with the can_build_* answers that would wall the builder in turned False."""

    def __init__(self, ct, cfg):
        self._ct = ct
        self._cfg = cfg

    def __getattr__(self, k):
        v = getattr(self._ct, k)
        setattr(self, k, v)
        return v

    def _ok(self, P):
        ct = self._ct
        try:
            p = ct.get_position()
            if abs(p.x - P.x) + abs(p.y - P.y) != 1:
                return True
            W, H = ct.get_map_width(), ct.get_map_height()
            for dx, dy in N4:
                n = (p.x + dx, p.y + dy)
                if n == (P.x, P.y) or not (0 <= n[0] < W and 0 <= n[1] < H):
                    continue
                Q = Position(n[0], n[1])
                env = ct.get_tile_env(Q)
                if env == Environment.WALL or env == Environment.VOID:
                    continue
                bid = ct.get_tile_building_id(Q)
                if bid is None or ct.get_entity_type(bid) in WALKABLE or (
                        ct.get_team(bid) == ct.get_team() and ct.get_entity_type(bid) == EntityType.MINE):
                    return True
        except Exception:
            return True
        dl(self._cfg, ct, "spike.trap", "refuse", "at=%d,%d" % (P.x, P.y), (P.x, P.y))
        return False

    def can_build_spike(self, P):
        return self._ct.can_build_spike(P) and self._ok(P)

    def can_build_barrier(self, P):
        return self._ct.can_build_barrier(P) and self._ok(P)

    def can_build_launcher(self, P):
        return self._ct.can_build_launcher(P) and self._ok(P)

    def can_build_harvester(self, P):
        return self._ct.can_build_harvester(P) and self._ok(P)

    def can_build_sentinel(self, P, *a):
        return self._ct.can_build_sentinel(P, *a) and self._ok(P)

    def can_build_gunner(self, P, *a):
        return self._ct.can_build_gunner(P, *a) and self._ok(P)
