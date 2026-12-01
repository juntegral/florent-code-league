"""mines.react (v99, docs/build-v99-reactive-mines-2026-12-01.md): a home builder lays a mine on the tile an enemy builder
near my core is about to step onto.

Why: Clankers' mines are reactive (experiments/2026-12-01-v99-reactive-mines/study_summary.txt, 476 server games v60-v71):
242 of its 376 mines killed one of our builders, 160 of those were laid on an orthogonal neighbour of the victim (Manhattan
1) while the victim stood still (210 of 242 had not moved in the 2 rounds before), and it stepped on it a median 4 rounds
later. Our own mines are pre-laid and kill 2 % (223 of 11,148). A mine costs 6 Ti at base and kills one builder
(MINE_DAMAGE 40 = BUILDER_BOT_MAX_HP); an intruder builds 57-173 Ti of spikes and turrets on my half
(docs/build-v91-claim-intercept-2026-12-01.md 2), unhit before its first harmful build in 75-100 % of our losses.

What: a home builder (not the raider, not in the squad, not on an economy map) that sees an enemy builder within Chebyshev
`rad` of my core block picks that builder's candidate next tiles: the orthogonal neighbours that are empty (no building,
no wall / pit, no builder, outside my core block). Order: the tile straight ahead when it moved since my last turn (its
heading), then a tile nearer to my nearest conveyor / splitter / harvester / core than its own tile (its target), then
the rest. When I stand orthogonally beside such a tile I lay a mine there; with `walk` 1 I may first take one step to a
tile beside it. At most `cap` mines per enemy builder (by id) per builder of mine, and only while the stock after the
mine keeps `keep` and, while a turret threat (class 2) is seen, the threat R* (world_econ.b_threat_r: the counter-sentinel
money). Marks: DL mines.react lay (the mine's tile), DL mines.react kill / gone (a mine I laid vanished from a tile I see:
kill when its enemy builder is no longer seen, else gone).
Setting: mines.react = (rad, keep, cap, walk) or False."""
from fcode import Direction, EntityType, Position

import world_econ
from mapmem import K_MINE
from run_dlog import dl

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIRS = {(0, -1): Direction.NORTH, (0, 1): Direction.SOUTH, (1, 0): Direction.EAST, (-1, 0): Direction.WEST}
MY_NET = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.HARVESTER, EntityType.CORE)


def _cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _watch(b, ct, r, seen):
    """kill / gone marks for my laid mines on tiles I see."""
    for t, (r0, fid) in list(b.rm_laid.items()):
        P = Position(t[0], t[1])
        try:
            if not ct.is_in_vision(P):
                continue
            bid = ct.get_tile_building_id(P)
        except Exception:
            continue
        if bid is not None:
            continue
        del b.rm_laid[t]
        w = "kill" if fid not in seen else "gone"
        b.stats["rmine_" + w] = b.stats.get("rmine_" + w, 0) + 1
        dl(b.cfg, ct, "mines.react", w, "at=%d,%d foe=%d laid=r%d" % (t[0], t[1], fid, r0), t, b)


def step(b, ct, r):
    """True when the turn is used (a mine laid, or a step and a mine)."""
    cfg = b.rm_cfg
    c = b.core_xy()
    if c is None:
        return False
    rad, keep, cap, walk = cfg[0], cfg[1], cfg[2], cfg[3]
    me = ct.get_team()
    foes = {}
    mine_b = set()
    try:
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            if ct.get_team(u) == me:
                mine_b.add((q.x, q.y))
            elif max(c[0] - q.x, q.x - c[0] - 1, c[1] - q.y, q.y - c[1] - 1, 0) <= rad:
                foes[u] = (q.x, q.y)
    except Exception:
        return False
    prev = b.rm_prev if b.rm_prev_r == r - 1 else {}
    b.rm_prev = foes
    b.rm_prev_r = r
    if b.rm_laid:
        _watch(b, ct, r, foes)
    if not foes or not ct.can_act():
        return False
    try:
        cost = ct.get_mine_cost()
        ti = ct.get_global_resources()
        need = keep
        if world_econ.b_threat_cls(b, ct, r) >= 2:
            need = max(need, world_econ.b_threat_r(b, ct, r))
        if ti - cost < need:
            return False
        net = []
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) == me and ct.get_entity_type(bid) in MY_NET:
                q = ct.get_position(bid)
                net.append((q.x, q.y))
    except Exception:
        return False
    if not net:
        net = [(c[0], c[1])]
    mem = b.mem
    W, H = b.W, b.H
    cands = []
    for fid, p in foes.items():
        if b.rm_n.get(fid, 0) >= cap:
            continue
        o = prev.get(fid)
        head = None
        if o is not None and abs(p[0] - o[0]) + abs(p[1] - o[1]) == 1:
            head = (2 * p[0] - o[0], 2 * p[1] - o[1])
        dp = min(abs(p[0] - n[0]) + abs(p[1] - n[1]) for n in net)
        for dx, dy in N4:
            x, y = p[0] + dx, p[1] + dy
            if not (0 <= x < W and 0 <= y < H) or (x, y) in mine_b or any(f == (x, y) for f in foes.values()):
                continue
            v = y * W + x
            if mem.env[v] in (2, 3, 4, 5) or mem.bkind[v] != 0:   # wall / ore / pit, or a building I know of
                continue
            if c[0] <= x <= c[0] + 1 and c[1] <= y <= c[1] + 1:
                continue
            if (x, y) == head:
                k = 0
            elif min(abs(x - n[0]) + abs(y - n[1]) for n in net) < dp:
                k = 1
            else:
                k = 2
            cands.append((k, x, y, fid, p))
    if not cands:
        return False
    cands.sort()
    pos = ct.get_position()
    here = (pos.x, pos.y)
    for (k, x, y, fid, p) in cands:
        if abs(here[0] - x) + abs(here[1] - y) == 1 and _lay(b, ct, r, x, y, fid, p, k, "here"):
            return True
    if walk < 1:
        return False
    # one step to a tile beside the best candidate, then the mine (only the nearest of my builders I see to that foe)
    for (k, x, y, fid, p) in cands:
        d = _cheb(here, p)
        if any(_cheb(o, p) < d for o in mine_b if o != here):
            continue
        for (dx, dy), D in DIRS.items():
            s = (here[0] + dx, here[1] + dy)
            if abs(s[0] - x) + abs(s[1] - y) != 1:
                continue
            try:
                if not ct.can_move(D):
                    continue
                ct.move(D)
            except Exception:
                continue
            b.did = True
            if _lay(b, ct, r, x, y, fid, p, k, "step"):
                return True
            return True     # the step was taken: the turn is used
    return False


def _lay(b, ct, r, x, y, fid, p, k, how):
    P = Position(x, y)
    try:
        if not ct.can_build_mine(P):
            return False
        ct.build_mine(P)
    except Exception:
        return False
    b.mem.set_building(y * b.W + x, -1, K_MINE, 1, 0)
    b.did = True
    b.rm_n[fid] = b.rm_n.get(fid, 0) + 1
    b.rm_laid[(x, y)] = (r, fid)
    b.stats["rmine_lay"] = b.stats.get("rmine_lay", 0) + 1
    dl(b.cfg, ct, "mines.react", "lay", "at=%d,%d foe=%d@%d,%d k=%d %s ti=%d" % (
        x, y, fid, p[0], p[1], k, how, ct.get_global_resources()), (x, y), b)
    return True
