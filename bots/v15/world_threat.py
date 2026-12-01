"""world_threat: where the enemy turrets this unit knows can hit, one shared map per unit (docs/hypotheses-2026-11-25.md
D3; docs/architecture-v15.md 3.3, the world_threat row). It writes facts only and calls no decision; the decisions that
need the reach of enemy spikes or turret lines (dec_line line.hold, dec_claim chain.ring and chain.risk, defend's
sentinel answer) ask threat() instead of each counting it again.

The map is kept on the unit's MapMem (mem.threat) and is recomputed only when the enemy turrets it knows changed: MapMem
and Builder.read_comms add 1 to mem.tver wherever they change mem.eturrets (the places that also set danger_dirty), so a
turn that asks threat() with no change pays one comparison. Nothing is computed for a unit that never asks (every
switch off: SHIP3D), so the base bot does no extra work.

Masks are Python ints, bit i = tile i (i = y * W + x), as the bitmask style of the winning team's code (architecture 2):
  spike_reach  the 8 neighbours of every known enemy spike (R-SPK-01: a spike strikes its 8 neighbours; R-SPK-04 the
               same 8 tiles for barriers), the same tiles as MapMem.rebuild_reach and rebuild_blocked count, without
               their age rule (every known spike; spikes.enemy_spikes(mem) is the same list)
  line_reach   the firing tiles of every known enemy sentinel and gunner with a known facing, from the engine's raw
               pattern ct.get_attackable_tiles_from (R-TUR-02: a gunner 3 straight / 2 diagonal, a sentinel 5 / 4;
               R-SEN-03: a sentinel line is not stopped by walls or buildings), the same tiles as MapMem.rebuild_danger
               gives turret_line_cost; lines[t] is the mask of the one turret on tile t
  spikes, sentinels, gunners   the tiles of the known enemy spikes, sentinels, gunners (in mem.eturrets order)
A turret known only from the core's report (Builder.read_comms: kind unknown, no facing) is a sentinel tile with no line.

debug.threat_check (diagnosis only) compares the masks with MapMem's own counts on every builder turn (check)."""
from fcode import EntityType, Position

from mapmem import K_CONV as K_CONV_, K_HARV as K_HARV_


class Threat:
    __slots__ = ("ver", "spikes", "sentinels", "gunners", "spike_reach", "line_reach", "lines")


def bits(m):
    """The tiles of a mask, in increasing order."""
    out = []
    while m:
        low = m & -m
        out.append(low.bit_length() - 1)
        m ^= low
    return out


def has(m, i):
    return (m >> i) & 1 == 1


def ring8(W, H, i):
    """Mask of the 8 neighbours of tile i inside the map."""
    x = i % W
    y = i // W
    m = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H:
                m |= 1 << ((y + dy) * W + x + dx)
    return m


def threat(mem, ct):
    """The threat map of this unit's memory; recomputed only when mem.tver changed since the last one."""
    th = mem.threat
    if th is not None and th.ver == mem.tver:
        return th
    W = mem.W
    H = mem.H
    th = Threat()
    th.ver = mem.tver
    sp, se, gu = [], [], []
    sr = 0
    lr = 0
    lines = {}
    for i, (et, dr) in mem.eturrets.items():
        if et == EntityType.SPIKE:
            sp.append(i)
            sr |= ring8(W, H, i)
            continue
        if et == EntityType.SENTINEL:
            se.append(i)
        elif et == EntityType.GUNNER:
            gu.append(i)
        else:
            continue
        if dr is None:
            continue
        try:
            tiles = ct.get_attackable_tiles_from(Position(i % W, i // W), dr, et)
        except Exception:
            tiles = []
        m = 0
        for t in tiles:
            if 0 <= t.x < W and 0 <= t.y < H:
                m |= 1 << (t.y * W + t.x)
        lines[i] = m
        lr |= m
    th.spikes = tuple(sp)
    th.sentinels = tuple(se)
    th.gunners = tuple(gu)
    th.spike_reach = sr
    th.line_reach = lr
    th.lines = lines
    mem.threat = th
    return th


def spikes_beside(th, W, i):
    """The known enemy spikes on the 8 neighbours of tile i."""
    x = i % W
    y = i // W
    return [s for s in th.spikes if abs(s % W - x) <= 1 and abs(s // W - y) <= 1 and s != i]


def check(b, ct):
    """debug.threat_check (diagnosis only, the owner of the key): on every builder turn compare threat() with what MapMem
    counts itself: the spike reach with the 8-neighbour set of rebuild_reach over every known spike (no age), and the
    tiles with a danger cost with the spike tiles, their reach and the line reach (rebuild_danger). Counts go to
    b.stats (threat_checks, threat_mismatch), which the debug.report lines print. Changes nothing the bot does."""
    if not b.cfg["debug"]["threat_check"]:
        return
    mem = b.mem
    th = threat(mem, ct)
    W = mem.W
    H = mem.H
    ref = set()
    for i, (et, dr) in mem.eturrets.items():
        if et == EntityType.SPIKE:
            x = i % W
            y = i // W
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H:
                        ref.add((y + dy) * W + x + dx)
    bad = set(bits(th.spike_reach)) != ref
    if mem.danger is not None and not mem.danger_dirty:
        dg = set(j for j, v in enumerate(mem.danger) if v > 0)
        mine = set(bits(th.spike_reach | th.line_reach)) | set(th.spikes)
        bad = bad or dg != mine
    elif mem.danger is None and not mem.danger_dirty:
        bad = bad or bool(th.spikes or th.line_reach)
    st = b.stats
    st["threat_checks"] = st.get("threat_checks", 0) + 1
    if bad:
        st["threat_mismatch"] = st.get("threat_mismatch", 0) + 1


# ---- claim.backoff (v33r, docs/build-v33r-2026-11-29.md 2)
def backoff_note(b, ct, r):
    """claim.backoff: each harvester / conveyor of mine my map saw disappear this round (MapMem.lost) on a tile inside a
    known enemy spike's or turret's reach is kept in b.bo_kill with the round."""
    th = threat(b.mem, ct)
    reach = th.spike_reach | th.line_reach
    if not reach:
        return
    for k, tm, i in b.mem.lost:
        if tm == 1 and k in (K_HARV_, K_CONV_) and has(reach, i):
            b.bo_kill[i] = r


def backoff_on(b, ct, i, r):
    """claim.backoff: tile i is kept (a building of mine died there fewer than claim.backoff rounds ago) and still inside a
    known enemy reach."""
    k = b.bo_kill.get(i)
    if k is None:
        return False
    if r - k >= b.cp.backoff:
        del b.bo_kill[i]
        return False
    th = threat(b.mem, ct)
    return has(th.spike_reach | th.line_reach, i)


# ---- v49 turret.face_multi: threat tiles on a hypothetical turret's raw line (facts only; the choice is the caller's)
def threat_tiles(mem, ct):
    """The tiles (i = y * W + x) of the enemy turrets this unit knows and of the enemy builders in its sight, cached for
    the round on mem (mem.ft_r, mem.ft)."""
    r = ct.get_current_round()
    if getattr(mem, "ft_r", None) == r:
        return mem.ft
    W = mem.W
    out = set(mem.eturrets.keys())
    try:
        me = ct.get_team()
        for u in ct.get_nearby_units():
            if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                out.add(q.y * W + q.x)
    except Exception:
        pass
    mem.ft_r = r
    mem.ft = out
    return out


def line_k(mem, ct, g, d, typ, tiles):
    """How many of tiles lie on the raw line of a turret of kind typ on tile g facing d (ct.get_attackable_tiles_from:
    R-TUR-02, gunner 3 / 2, sentinel 5 / 4). 0 on an engine error."""
    W = mem.W
    try:
        return sum(1 for q in ct.get_attackable_tiles_from(Position(g % W, g // W), d, typ) if q.y * W + q.x in tiles)
    except Exception:
        return 0
