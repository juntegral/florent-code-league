"""choke.mines (v61, docs/build-v61-choke-2026-11-29.md; params.py "choke"): mines on a map's narrowest crossing.

The tiles come from the map's override set (mapcfg.MAPCFG, engine coordinates, both seats listed). One builder (number
choke.n, not the raider, not in the squad, not on an economy map) lays them until r_end: it keeps the tiles listed for my
core's position (the map's set lists each seat), walks to an orthogonal neighbour of the nearest one still without a building of mine and
lays a mine there while the stock after the mine still pays a harvester (dec_claim.mine_gate's rule). A tile it cannot
reach or build on within TRY rounds of its first try is skipped. Marks: dl choke.mines mine / skip.
v96 gate: a seat entry may carry a third element {"gate": (r_by, r2)}; its tiles written (x, y, "S") (a spike) or
(x, y, "M") (a mine) are kept out of the list until this builder has seen an enemy builder within r2 of a tile of my core
(2x2 from core_xy) by round r_by (then they stay in; never seen by r_by: never laid). Mark: dl choke.mines gate.
The same dict may carry "n": that seat's choke builder (else choke.n) and "nosent": True (the gated tiles not yet laid are
dropped for good once this builder knows an enemy sentinel: TF builds one by my core at r9 on fano A, Pantheon /
Clankers none by r60). v120: "from": the round that seat's choke builder starts (default 0; dovre B 36, after that
builder's own opening work, docs/build-v120-dovre-b-ore-2026-12-01.md); "near": a tile is started only while the builder is within this
Manhattan distance of it (no long detour; never started = never laid). A tile written (x, y, "T") is a mine laid only once this builder knows an enemy sentinel (v96: the
v64 TF tiles (9,3) (9,4) (10,4) on fano A stand beside the way east to the Ti ore (11,5); off in fano MAPCFG).
v127: a tile written (x, y, "L") is gated like "S"/"M" and gets a launcher (odd x + y: a lau.snatch launcher, which
throws an enemy builder beside it onto my mine and retires after lau.snatch[1] idle rounds) while the stock after the
launcher still pays a harvester; a launcher tile still to do goes first. Mark: dl choke.mines launcher. v127 also: a
seat may have several entries, one per builder ("n"; a builder no entry names takes the first, as before), and a gate
dict may carry "at": (x, y), the tile the gate's r2 is measured from instead of my core's 2x2. No tile was written "L",
no seat had two entries and no gate had "at" before v127 (same play). Note: choke.order (v93) never reached cfg
(the "choke" group lists mines and n only), so tiles have always been taken nearest first."""
from fcode import EntityType, Position

from mapmem import K_MINE, K_OTHER, K_TUR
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
    ents = [e for e in b.ch_cfg[1:] if tuple(e[0]) == tuple(c)]
    if len(ents) > 1:
        # v127: several entries for one seat, one per builder ("n"): mine if it names me, else the first (as before)
        own = [e for e in ents if len(e) > 2 and isinstance(e[2], dict) and e[2].get("n") == b.num]
        ents = own or ents[:1]
    for e in ents:
        core, tiles = e[0], e[1]
        if tuple(core) == tuple(c):
            if len(e) > 2 and isinstance(e[2], dict) and e[2].get("gate"):
                b.ch_gate = tuple(e[2]["gate"])           # v96
                if e[2].get("at"):
                    b.ch_gate_at = tuple(e[2]["at"])      # v127: the gate's r2 is measured from this tile, not my core
                b.ch_nosent = bool(e[2].get("nosent"))    # v96: no gated tile once an enemy sentinel is known
            if len(e) > 2 and isinstance(e[2], dict) and "n" in e[2]:
                b.ch_n = int(e[2]["n"])                   # v96: this seat's choke builder (else choke.n)
            if len(e) > 2 and isinstance(e[2], dict) and "from" in e[2]:
                b.ch_from = int(e[2]["from"])             # v120: this seat's choke builder starts at this round (else 0)
            if len(e) > 2 and isinstance(e[2], dict) and "near" in e[2]:
                b.ch_near = int(e[2]["near"])             # v120: start a tile only from within this Manhattan distance
            out = []
            for t in tiles:
                x, y = t[0], t[1]
                if 0 <= x < W and 0 <= y < H:
                    out.append(y * W + x)
                    if len(t) > 2 and t[2] in ("s", "S"):     # v93: (x, y, "s") = a spike there instead of a mine
                        b.ch_spike = getattr(b, "ch_spike", set()) | {y * W + x}
                    if len(t) > 2 and t[2] in ("S", "M", "L"):     # v96: gated tile (v127: "L" too)
                        b.ch_gated = getattr(b, "ch_gated", set()) | {y * W + x}
                    if len(t) > 2 and t[2] == "L":            # v127: a launcher there (a snatch launcher on odd x + y)
                        b.ch_lau = getattr(b, "ch_lau", set()) | {y * W + x}
                    if len(t) > 2 and t[2] == "T":            # v96: a mine laid only once an enemy sentinel is known
                        b.ch_tf = getattr(b, "ch_tf", set()) | {y * W + x}
            return out
    return []


def _gate(b, ct, r):
    """v96: True once an enemy builder was seen within r2 of my core's 2x2 by round r_by (checked on this builder's turns)."""
    if getattr(b, "ch_gate_on", False):
        return True
    r_by, r2 = b.ch_gate
    if r > r_by:
        return False
    c = b.core_xy()
    if c is None:
        return False
    core = [(c[0] + i, c[1] + k) for i in (0, 1) for k in (0, 1)]
    if getattr(b, "ch_gate_at", None) is not None:
        core = [b.ch_gate_at]       # v127 "at": an enemy builder within r2 of that one tile
    try:
        me = ct.get_team()
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            if min((q.x - x) ** 2 + (q.y - y) ** 2 for x, y in core) <= r2:
                b.ch_gate_on = True
                b.stats["choke_gate"] = 1
                dl(b.cfg, ct, "choke.mines", "gate", "foe=%d,%d" % (q.x, q.y), None, b)
                return True
    except Exception:
        return False
    return False


def step(b, ct, r):
    """The choke builder's turn: True when the turn is used (a mine laid, a step taken or a wait beside the tile)."""
    cfg = b.ch_cfg
    if r > cfg[0]:
        return False
    if b.ch_todo is None:
        b.ch_todo = _init(b)
        if b.ch_todo is None:
            return False
    if b.num != getattr(b, "ch_n", b.cfg["choke"]["n"]):
        return False
    if r < getattr(b, "ch_from", 0):
        return False        # v120 seat option "from": the builder's own opening work first (dovre B: its r10 mine)
    mem = b.mem
    W = b.W
    todo = [v for v in b.ch_todo if mem.bkind[v] == 0 and mem.env[v] != 2]
    b.ch_todo = todo
    gated = getattr(b, "ch_gated", None)
    if gated and getattr(b, "ch_nosent", False) and any(et == EntityType.SENTINEL for et, _d in mem.eturrets.values()):
        b.ch_gated = None                               # v96 "nosent": TF's signature; the gated tiles are dropped for good
        b.ch_todo = [v for v in b.ch_todo if v not in gated]
        todo = [v for v in todo if v not in gated]
        dl(b.cfg, ct, "choke.mines", "gate", "off=sentinel", None, b)
        gated = None
    tf = getattr(b, "ch_tf", None)
    if tf:
        if any(et == EntityType.SENTINEL for et, _d in mem.eturrets.values()):
            b.ch_tf = None                              # v96 "T": TF's signature seen; its tiles join the list
            dl(b.cfg, ct, "choke.mines", "gate", "tf=sentinel", None, b)
        else:
            todo = [v for v in todo if v not in tf]
    if gated and getattr(b, "ch_gate", None) is not None and not _gate(b, ct, r):
        todo = [v for v in todo if v not in gated]     # v96: gated tiles wait for the gate (dropped for good after r_by)
    if not todo:
        return False
    spk = getattr(b, "ch_spike", ())
    if ct.get_global_resources() - ct.get_mine_cost() < ct.get_harvester_cost():
        return False
    pos = ct.get_position()
    lau = getattr(b, "ch_lau", ())
    lt = [i for i in todo if i in lau]
    if lt:
        v = lt[0]                       # v127: a launcher tile first (it has to stand before the foe walks past)
    elif b.cfg["choke"].get("order"):     # choke.order (v93): the listed order, not the nearest tile
        v = todo[0]
    else:
        v = min(todo, key=lambda i: (abs(i % W - pos.x) + abs(i // W - pos.y), i))
    P = Position(v % W, v // W)
    if v in lau and ct.get_global_resources() - ct.get_launcher_cost() < ct.get_harvester_cost():
        return False        # v127 "L": the launcher waits for its price (the mine's check above is the cheaper one)
    near = getattr(b, "ch_near", None)
    if near is not None and v not in b.ch_first and abs(P.x - pos.x) + abs(P.y - pos.y) > near:
        return False        # v120 seat option "near": start a tile only from within this Manhattan distance (no long detour)
    r0 = b.ch_first.setdefault(v, r)
    if r - r0 > TRY:
        b.ch_todo = [i for i in b.ch_todo if i != v]
        dl(b.cfg, ct, "choke.mines", "skip", "at=%d,%d why=time" % (P.x, P.y), None, b)
        return False
    if abs(P.x - pos.x) + abs(P.y - pos.y) == 1:
        if not ct.can_act():
            return True
        if v in lau:                                # v127 launcher tile
            if not ct.can_build_launcher(P):
                return False
            ct.build_launcher(P)
            mem.set_building(v, -1, K_OTHER, 1, 0)
            b.did = True
            b.stats["choke_lau"] = b.stats.get("choke_lau", 0) + 1
            dl(b.cfg, ct, "choke.mines", "launcher", "at=%d,%d ti=%d" % (P.x, P.y, ct.get_global_resources()), None, b)
            b.ch_todo = [i for i in b.ch_todo if i != v]
            return True
        if v in spk and ct.can_build_spike(P):      # v93 spike tile (the corner ring)
            ct.build_spike(P)
            mem.set_building(v, -1, K_TUR, 1, 0)
        elif v not in spk and ct.can_build_mine(P):
            ct.build_mine(P)
            mem.set_building(v, -1, K_MINE, 1, 0)
        else:
            return False            # a bot or a building stands on it: other work this turn (TRY skips it in the end)
        b.did = True
        b.stats["choke_mines"] = b.stats.get("choke_mines", 0) + 1
        dl(b.cfg, ct, "choke.mines", "mine", "at=%d,%d ti=%d" % (P.x, P.y, ct.get_global_resources()), None, b)
        b.ch_todo = [i for i in b.ch_todo if i != v]
        return True
    stands = set()
    for dx, dy in N4:
        x, y = P.x + dx, P.y + dy
        if 0 <= x < W and 0 <= y < mem.H and mem.env[y * W + x] not in (2, 5):
            stands.add(y * W + x)
    if not stands:
        b.ch_todo = [i for i in b.ch_todo if i != v]
        return False
    res = b.go(ct, stands, ("choke", v))
    return res in ("moved", "wait")
