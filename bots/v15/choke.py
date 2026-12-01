"""choke.mines (v61, docs/build-v61-choke-2026-11-29.md; params.py "choke"): mines on a map's narrowest crossing.

The tiles come from the map's override set (mapcfg.MAPCFG, engine coordinates, both seats listed). One builder (number
choke.n, not the raider, not in the squad, not on an economy map) lays them until r_end: it keeps the tiles listed for my
core's position (the map's set lists each seat), walks to an orthogonal neighbour of the nearest one still without a building of mine and
lays a mine there while the stock after the mine still pays a harvester (dec_claim.mine_gate's rule). A tile it cannot
reach or build on within TRY rounds of its first try is skipped. Marks: dl choke.mines mine / skip."""
from fcode import Position

from mapmem import K_MINE
from run_dlog import dl

TRY = 30        # rounds a tile may take (walk + build) before it is skipped
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _init(b):
    """The tile indices listed for my core (choke.mines[1:] = ((core x, core y), tiles) per seat), or None while my core is
    not known. A core position the map's set does not list keeps nothing."""
    c = b.core_xy()
    if c is None:
        return None
    W, H = b.W, b.mem.H
    for core, tiles in b.ch_cfg[1:]:
        if tuple(core) == tuple(c):
            return [y * W + x for x, y in tiles if 0 <= x < W and 0 <= y < H]
    return []


def step(b, ct, r):
    """The choke builder's turn: True when the turn is used (a mine laid, a step taken or a wait beside the tile)."""
    cfg = b.ch_cfg
    if r > cfg[0] or b.num != b.cfg["choke"]["n"]:
        return False
    if b.ch_todo is None:
        b.ch_todo = _init(b)
        if b.ch_todo is None:
            return False
    mem = b.mem
    W = b.W
    todo = [v for v in b.ch_todo if mem.bkind[v] == 0 and mem.env[v] != 2]
    b.ch_todo = todo
    if not todo:
        return False
    if ct.get_global_resources() - ct.get_mine_cost() < ct.get_harvester_cost():
        return False
    pos = ct.get_position()
    if b.cfg["choke"].get("order"):     # choke.order (v93): the listed order, not the nearest tile
        v = todo[0]
    else:
        v = min(todo, key=lambda i: (abs(i % W - pos.x) + abs(i // W - pos.y), i))
    r0 = b.ch_first.setdefault(v, r)
    P = Position(v % W, v // W)
    if r - r0 > TRY:
        b.ch_todo = [i for i in todo if i != v]
        dl(b.cfg, ct, "choke.mines", "skip", "at=%d,%d why=time" % (P.x, P.y), None, b)
        return False
    if abs(P.x - pos.x) + abs(P.y - pos.y) == 1:
        if not ct.can_act():
            return True
        if ct.can_build_mine(P):
            ct.build_mine(P)
            mem.set_building(v, -1, K_MINE, 1, 0)
            b.did = True
            b.stats["choke_mines"] = b.stats.get("choke_mines", 0) + 1
            dl(b.cfg, ct, "choke.mines", "mine", "at=%d,%d ti=%d" % (P.x, P.y, ct.get_global_resources()), None, b)
            b.ch_todo = [i for i in todo if i != v]
            return True
        return False            # a bot or a building stands on it: other work this turn (TRY skips it in the end)
    stands = set()
    for dx, dy in N4:
        x, y = P.x + dx, P.y + dy
        if 0 <= x < W and 0 <= y < mem.H and mem.env[y * W + x] not in (2, 5):
            stands.add(y * W + x)
    if not stands:
        b.ch_todo = [i for i in todo if i != v]
        return False
    res = b.go(ct, stands, ("choke", v))
    return res in ("moved", "wait")
