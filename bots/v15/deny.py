"""land.deny (v107, docs/build-v107-deny-targets-2026-12-01.md): a barrier / spike / mine on a tile of the enemy's fixed
expansion before the enemy gets there.

Why: the top teams expand in a fixed order (experiments/2026-12-01-expansion-targets/: over 72 map x team cells the first
three harvester tiles repeat at a median rate of 1.00, first-round IQR median 2 rounds; docs/expansion-targets-2026-12-01.md).
A tile they always take at about the same round can be taken first: a barrier on an ore they harvest or on a 1-wide
corridor to their ores (3 Ti), a spike beside the line they always lay (20 Ti). targets.json ranks such tiles by the
r<200 income they carry (a model: it ignores re-routing, barrier breaking and counter-spikes).

What: per seat, a list of (x, y, kind, give_up[, gate]) with kind "b" barrier, "s" spike, "m" mine. The builder numbered
by the seat's "n" option (not the raider, not in the squad, not on an economy map, after a scripted order ends) takes the
tiles in list order: it walks to an orthogonal neighbour and builds the tile once (not again after it is gone). A tile is
dropped when it already holds a building (mine: done; the enemy's: too late), when the round passes its give_up round, or
when it was not done within TRY of my land.deny turns on it. Seat options: "n" (builder number, default land.deny_n), "from"
(first round), "keep" (the stock the build must leave, default 0), "gate_tur": (r_by, tiles) - nothing until this
builder knows an enemy turret on one of the tiles, and the whole list dropped if none by r_by (tjorn B: Clankers' spikes
(11,16) r13 / (12,17) r16 by my opening ores; TF / RUSHT / CUTT build none there). Tile gates (5th element): None = always; "nosent" =
dropped once this builder knows an enemy sentinel; "sent" = only once it knows one.
Marks: DL land.deny build / drop / gate / go (the first walk turn of a tile, then every 8th with my position).
A seat may have several entries (same core), one per builder number: each builder takes the entry with its number.
Setting: land.deny = (r_end, ((core_x, core_y), tiles[, opts]), ...) or False."""
from fcode import EntityType, Position

from mapmem import K_BARR, K_MINE, K_TUR
from run_dlog import dl

TRY = 60        # my land.deny turns on one tile (walk + build) before it is dropped
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _init(b):
    c = b.core_xy()
    if c is None:
        return None
    if b.num is None:
        return None
    W, H = b.W, b.mem.H
    for e in b.dn_cfg[1:]:
        if tuple(e[0]) != tuple(c):
            continue
        o = e[2] if len(e) > 2 and isinstance(e[2], dict) else {}
        if int(o.get("n", b.cfg["land"]["deny_n"])) != b.num:
            continue            # a seat may list several entries, one per builder
        b.dn_n = b.num
        b.dn_from = int(o.get("from", 0))
        b.dn_keep = int(o.get("keep", 0))
        b.dn_gate = tuple(o["gate_tur"]) if o.get("gate_tur") else None
        out = []
        for t in e[1]:
            x, y = t[0], t[1]
            if 0 <= x < W and 0 <= y < H:
                out.append((y * W + x, t[2] if len(t) > 2 else "b", int(t[3]) if len(t) > 3 else 10 ** 6,
                            t[4] if len(t) > 4 else None))
        return out
    return []


def _sent(b):
    return any(et == EntityType.SENTINEL for et, _d in b.mem.eturrets.values())


def _drop(b, ct, t, why):
    b.dn_list = [u for u in b.dn_list if u[0] != t[0]]
    W = b.W
    dl(b.cfg, ct, "land.deny", "drop", "at=%d,%d why=%s" % (t[0] % W, t[0] // W, why), (t[0] % W, t[0] // W), b)


def step(b, ct, r):
    """True when the turn is used (a build or a step toward the tile)."""
    if r > b.dn_cfg[0]:
        return False
    if b.dn_list is None:
        b.dn_list = _init(b)
        if b.dn_list is None:
            return False
    if not b.dn_list or b.num != b.dn_n or r < b.dn_from:
        return False
    mem = b.mem
    W, H = b.W, mem.H
    if b.dn_gate is not None and not getattr(b, "dn_open", False):
        r_by, gts = b.dn_gate[0], b.dn_gate[1]
        hit = [(x, y) for x, y in gts if y * W + x in mem.eturrets]
        if hit:
            b.dn_open = True
            dl(b.cfg, ct, "land.deny", "gate", "open tur=%d,%d" % hit[0], hit[0], b)
        else:
            if r > r_by:
                b.dn_list = []
                dl(b.cfg, ct, "land.deny", "gate", "off r_by=%d" % r_by, None, b)
            return False
    sent = None
    for t in list(b.dn_list):
        v, k, gu, g = t
        if mem.bkind[v] != 0:
            _drop(b, ct, t, "mine" if mem.bteam[v] == 1 else "taken")
        elif r > gu:
            _drop(b, ct, t, "late")
        elif g is not None:
            if sent is None:
                sent = _sent(b)
            if g == "nosent" and sent:
                _drop(b, ct, t, "sent")
    todo = []
    for t in b.dn_list:
        if t[3] == "sent":
            if sent is None:
                sent = _sent(b)
            if not sent:
                continue
        todo.append(t)
    if not todo:
        return False
    v, k, gu, g = todo[0]
    x, y = v % W, v // W
    cost = ct.get_barrier_cost() if k == "b" else ct.get_spike_cost() if k == "s" else ct.get_mine_cost()
    n0 = b.dn_first.get(v, 0)          # my land.deny turns on this tile (turns other branches took do not count)
    b.dn_first[v] = n0 + 1
    if n0 == 0:
        dl(b.cfg, ct, "land.deny", "go", "at=%d,%d k=%s" % (x, y, k), (x, y), b)
    if n0 > TRY:
        _drop(b, ct, todo[0], "time")
        return False
    pos = ct.get_position()
    if abs(x - pos.x) + abs(y - pos.y) == 1:
        if not ct.can_act():
            return True
        if ct.get_global_resources() - cost < b.dn_keep:
            return True             # wait beside it for the stock
        P = Position(x, y)
        try:
            ok = ct.can_build_barrier(P) if k == "b" else ct.can_build_spike(P) if k == "s" else ct.can_build_mine(P)
        except Exception:
            ok = False
        if not ok:
            return True             # a bot stands on it: wait (TRY / give_up drop it in the end)
        if k == "b":
            ct.build_barrier(P)
            mem.set_building(v, -1, K_BARR, 1, 0)
        elif k == "s":
            ct.build_spike(P)
            mem.set_building(v, -1, K_TUR, 1, 0)
        else:
            ct.build_mine(P)
            mem.set_building(v, -1, K_MINE, 1, 0)
        b.did = True
        b.stats["deny"] = b.stats.get("deny", 0) + 1
        b.dn_list = [u for u in b.dn_list if u[0] != v]
        dl(b.cfg, ct, "land.deny", "build", "at=%d,%d k=%s ti=%d" % (x, y, k, ct.get_global_resources()), (x, y), b)
        return True
    stands = set()
    for dx, dy in N4:
        sx, sy = x + dx, y + dy
        if 0 <= sx < W and 0 <= sy < H and mem.env[sy * W + sx] not in (2, 5):
            stands.add(sy * W + sx)
    if not stands:
        _drop(b, ct, todo[0], "nostand")
        return False
    res = b.go(ct, stands, ("deny", v))
    if n0 % 8 == 7:
        dl(b.cfg, ct, "land.deny", "go", "at=%d,%d pos=%d,%d res=%s" % (x, y, pos.x, pos.y, res), (x, y), b)
    return res in ("moved", "wait")
