"""track.share (docs/nypc-port-plan-2026-12-01.md P1): the core shares the enemy builder it sees on my side, and each
builder keeps a small board of intruders and narrows where each one is heading.

Why: our home builders answer only enemy builders in their own sight (vision r2 20, about 4.5 tiles: icpt.step,
zguard._ctx and defend all read ct.get_nearby_units()). The core sees r2 36, but it writes an enemy builder's tile to the
store (S_ENEMY kind 2) only while it is being hit (core_unit.sense: hp < max or r < threat_until), and builders never read
kind 2 (Builder.read_comms reads kind 1 only). So an intruder building a spike or a sentinel more than ~4.5 tiles from
every builder of mine goes unanswered until its turret stands (the user's fano A review, docs/RULINGS.md 2026-12-01 16:1x:
"(3,7)에 센티넬 깔 때까지 한참 그냥 서 있는데도"; first answer 12-18 rounds after the first intrusion in the losses,
docs/exchange-2026-12-01.md). Source of the method: the NYPC 2026 2nd-place bot's opponent tracking
(OPP_TRACKING.md; mybot.cpp update_opponent_movement_estimate 685-760): every observed step u -> v narrows the set of
destinations the step is consistent with; an empty intersection means a new order and the set starts again; a unit that
stands still is held, not dropped. Their game shows every step and moves by a fixed shortest path; ours shows only what
is in sight and the enemy walks as it likes, so a step is "consistent with t" when it shortened the walking distance to t
(a weaker test: the sets are wider).

What:
  core   CoreUnit.sense calls core_pick each round: of the enemy builders it sees within r2 of my core and on my side of
         the map (Manhattan to my core + 2 <= to the enemy core), the nearest to my core (ties: the one picked last
         round, then the tile). write_all writes it with core_word into the S_ENEMY threat tile as kind 2 when the core
         writes no other threat this round, or on odd rounds when it writes a turret (the core's own tvalid / tkind /
         alarm are not changed: world_econ and defend read them). Mark: DL track.share pick (once per new tile).
  builder  read_core puts the core's kind-2 tile on the board (b.trk) stamped one round back (a store value is read one
         round after it is written, R-STORE-03); note() adds the builder's own sightings. Entries are joined by
         distance (Manhattan <= rounds between + 2); an entry not seen for `stale` rounds is dropped.
  use    foes(b, r) = the live entries' last tiles; lingered(e) = its last two sightings within Chebyshev 1 and 3
         rounds; cands(b, e, crit, r) = the critical tiles it is heading to (walking distance, a window of Chebyshev BOX
         around it; a builder that stood still is building: the critical tiles within Chebyshev 2 of it).
         icpt.step adds the board's lingering intruders it does not see itself (mark DL track.share use).
Setting: track.share = (r2, stale) or False (params.py)."""
from collections import deque

from fcode import EntityType

from mapmem import K_CONV, K_SPLIT
from run_dlog import dl

SIDE = 2          # an intruder is nearer my core than the enemy core by at least this (Manhattan), as zguard
HIST = 4          # sightings kept per entry
BOX = 8           # the window of the walking distances (Chebyshev around the intruder)


def cfg_of(cfg):
    return cfg["track"]["share"]


def _man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


# ---------------------------------------------------------------------------------------------------------------- core
def core_pick(core, ct, r):
    """Set core.trk_pick: the enemy builder tile to share this round, or None."""
    sc = core.cfg["track"]["share"]
    core.trk_pick = None
    if not sc:
        return
    r2 = sc[0]
    c = (core.cx, core.cy)
    ec = core.mem.enemy_guess(c)
    me = ct.get_team()
    best = None
    try:
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            p = (q.x, q.y)
            if (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 > r2:
                continue
            if ec is not None and _man(p, c) + SIDE > _man(p, ec):
                continue
            last = getattr(core, "trk_last", None)
            k = (_man(p, c), 0 if last is not None and _cheb(p, last) <= 1 else 1, p[1], p[0])
            if best is None or k < best[0]:
                best = (k, p)
    except Exception:
        return
    if best is None:
        return
    p = best[1]
    core.trk_pick = p
    if getattr(core, "trk_last", None) != p:
        dl(core.cfg, ct, "track.share", "pick", "foe=%d,%d" % p, p)
    core.trk_last = p


def core_word(core, r, tx, ty, tv, tk):
    """The threat fields the core writes: its own, or the shared intruder (kind 2) when it has no other threat this
    round, or on odd rounds over a turret. A kind-2 threat of its own (an enemy builder beside a hit core) is kept."""
    p = getattr(core, "trk_pick", None)
    if p is None or not core.cfg["track"]["share"]:
        return tx, ty, tv, tk
    if tv and tk == 2:
        return tx, ty, tv, tk
    if tv and tk == 1 and (r % 2 == 0 or core.cfg["track"]["word"] == "free"):
        return tx, ty, tv, tk         # track.word "free" (v119): a reported turret is never displaced
    return p[0], p[1], 1, 2


# ------------------------------------------------------------------------------------------------------------- builder
def init(b, cfg):
    b.trk_cfg = cfg["track"]["share"]
    b.trk = []                # entries: {"p": (x, y), "r": round, "h": [(x, y, r), ...], "c": set or None, "cr": round}
    b.trk_dist = {}           # (tile index, round) -> {tile index: walking distance} (the round's cache)
    b.trk_dist_r = -1


def note(b, r, pts):
    """Put sightings (x, y) of round r on the board."""
    if not b.trk_cfg:
        return
    for p in pts:
        if any(e["r"] >= r and _man(e["p"], p) <= (e["r"] - r) + (0 if e["r"] == r else 2) for e in b.trk):
            continue                  # already on the board as newly or newer (the core's late tile, my own sighting)
        best = None
        for e in b.trk:
            if e["r"] >= r:
                continue              # an entry seen this round is another intruder
            d = _man(e["p"], p)
            if d <= (r - e["r"]) + 2 and (best is None or d < best[0]):
                best = (d, e)
        if best is None:
            b.trk.append({"p": p, "r": r, "h": [(p[0], p[1], r)], "c": None, "cr": -1})
            continue
        e = best[1]
        e["p"] = p
        e["r"] = r
        e["h"].append((p[0], p[1], r))
        if len(e["h"]) > HIST:
            e["h"].pop(0)


def read_core(b, r, en):
    """Builder.read_comms: the core's kind-2 threat tile onto the board (written last round)."""
    if not b.trk_cfg:
        return
    if en[5] and en[6] == 2:
        note(b, r - 1, [(en[3], en[4])])
    st = b.trk_cfg[1]
    b.trk = [e for e in b.trk if r - e["r"] <= st]


def foes(b, r):
    """The live entries (not older than `stale` rounds)."""
    if not b.trk_cfg:
        return []
    st = b.trk_cfg[1]
    return [e for e in b.trk if r - e["r"] <= st]


def lingered(e):
    """Its last two sightings are within Chebyshev 1 of each other and at most 3 rounds apart."""
    h = e["h"]
    if len(h) < 2:
        return False
    a, c = h[-2], h[-1]
    return c[2] - a[2] <= 3 and _cheb((a[0], a[1]), (c[0], c[1])) <= 1


def still(e):
    """Its last two sightings are the same tile, 1-3 rounds apart: it stands (builds / mends), not walks. v112: a builder
    walks one tile a round, so lingered() holds for any intruder seen two rounds in a row; a rusher walking past my core
    (RUSHT, aland A seed 1: go 34) drew my builders out (docs/build-v112-track-share-2026-12-01.md)."""
    h = e["h"]
    if len(h) < 2:
        return False
    a, c = h[-2], h[-1]
    return 1 <= c[2] - a[2] <= 3 and (a[0], a[1]) == (c[0], c[1])


def held(b, e):
    """The board's test for land.intercept: still() with a third setting element "still", else lingered()."""
    return still(e) if len(b.trk_cfg) > 2 and b.trk_cfg[2] == "still" else lingered(e)


def _dist(b, src, r):
    """Walking distances from tile src within Chebyshev BOX (cached per round). Walls, the pit and buildings other than
    conveyors / splitters stop a walk; unknown tiles are open."""
    if b.trk_dist_r != r:
        b.trk_dist = {}
        b.trk_dist_r = r
    got = b.trk_dist.get(src)
    if got is not None:
        return got
    mem = b.mem
    W, H = mem.W, mem.H
    env, bk = mem.env, mem.bkind
    sx, sy = src % W, src // W
    x0, x1, y0, y1 = sx - BOX, sx + BOX, sy - BOX, sy + BOX
    d = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        du = d[u] + 1
        ux, uy = u % W, u // W
        for nx, ny in ((ux + 1, uy), (ux - 1, uy), (ux, uy + 1), (ux, uy - 1)):
            if nx < x0 or nx > x1 or ny < y0 or ny > y1 or nx < 0 or ny < 0 or nx >= W or ny >= H:
                continue
            v = ny * W + nx
            if v in d:
                continue
            e = env[v]
            if e == 2 or e == 5:
                continue
            k = bk[v]
            if k and k != K_CONV and k != K_SPLIT:
                continue
            d[v] = du
            q.append(v)
    b.trk_dist[src] = d
    return d


def cands(b, e, crit, r):
    """The critical tiles (a set of (x, y)) entry e is heading to: its last step shortened the walking distance to them
    (intersected with the set of its earlier steps; an empty intersection starts again: a new order, NYPC 720-721); an
    entry that stood still is building: the critical tiles within Chebyshev 2. None when nothing can be said (one
    sighting)."""
    if e["cr"] == e["r"]:
        return e["c"]
    h = e["h"]
    if len(h) < 2:
        return None
    W = b.mem.W
    a, c = h[-2], h[-1]
    if (a[0], a[1]) == (c[0], c[1]):
        out = set(t for t in crit if _cheb(t, (c[0], c[1])) <= 2)
    else:
        d0 = _dist(b, a[1] * W + a[0], r)
        d1 = _dist(b, c[1] * W + c[0], r)
        out = set()
        for t in crit:
            v = t[1] * W + t[0]
            if v in d0 and v in d1 and d1[v] < d0[v]:
                out.add(t)
        if e["c"]:
            both = out & e["c"]
            if both:
                out = both
    e["c"] = out
    e["cr"] = e["r"]
    return out
