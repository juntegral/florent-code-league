"""land.ring (v94, docs/build-v94-ring-intercept-2026-12-01.md): spikes on the four diagonal corner tiles of my core at
the start, then a few approach mines; laid again when gone, until r_end.

Why: Pantheon (ladder #3) sends one builder to my core by r8-13; it stands there and puts spikes on my core's entrance
band (Chebyshev 2) by r9-14, later sentinels that kill my core (server: we 8-165 on the six open maps, 120 core kills;
docs/pantheon-center-2026-12-01.md). "we eat rocks" builds a spike on each diagonal corner of its own core at r2-6 and
1-2 mines on the approach, and beats Pantheon on fano 16/18 and hallands 7/8. A spike needs no ammo and hits every enemy
on its 8 neighbours for 12 every 4 rounds (R-SPK-01), bots first (R-SPK-03): four corner spikes cover all 8 tiles of the
entrance ring and the band around the corners, where Pantheon's builder stands to build. Corner tiles are not core
entrances (not orthogonally beside the core), so my conveyors still reach the core.

What: the builder numbered by the seat's "n" option (default 0; not the raider, not in the squad, not on an economy map,
after a scripted order ends) builds the seat's listed tiles: (x, y) or (x, y, "s") a spike, (x, y, "m") a mine. The
nearest of the first HEAD tiles that have no building goes first; it builds from any tile within Chebyshev 1 (not its
own), else walks to a neighbour of the tile. Each build leaves the stock at least `keep` (seat option, default 0).
A tile not done within TRY rounds rests REST rounds. Seat option "gate": r2 (v94 sognefjord): wait until an enemy builder
is seen within r2 of my core. v101 (hallands B, docs/build-v101-hallands-b-ring-2026-12-01.md): "gate_by": only a
sighting up to that round opens the gate (later: the ring stays off); "from": the first round the ring builder acts;
"gate_tur": (k_any, k_gun) waits for an enemy turret within Chebyshev k_any of my core block, or a sentinel / gunner within
k_gun (_gate_tur); "orth": True builds only from an orthogonal neighbour and walks only to one (can_build_spike / can_build_mine take an
orthogonally adjacent tile; without it a builder standing diagonally to its tile steps back and forth until TRY ends:
hallands B v RUSHT, r17-38 between (25,26) and (25,27) for (24,25)). Off by default (heimaey A plays as v94).
v105 (docs/build-v105-heimaey-orth-sogn-h-2026-12-01.md): "then": R - after this builder's first ring build, no ring turn
before round R (heimaey A: "orth" alone builds all five tiles by r32 and loses RUSHT / the mirror with Ti collected 0).
Marks: DL land.ring spike / mine / rest / gate.
Setting: land.ring = (r_end, ((core_x, core_y), tiles[, {"n": k, "keep": t}]), ...) or False."""
from fcode import EntityType, Position

from mapmem import K_MINE, K_TUR
from run_dlog import dl

TRY = 20
REST = 40
HEAD = 4


def _cheb(ax, ay, bx, by):
    return max(abs(ax - bx), abs(ay - by))


def _init(b):
    c = b.core_xy()
    if c is None:
        return None
    W, H = b.W, b.mem.H
    for e in b.rg_cfg[1:]:
        if tuple(e[0]) != tuple(c):
            continue
        o = e[2] if len(e) > 2 and isinstance(e[2], dict) else {}
        b.rg_n = int(o.get("n", 0))
        b.rg_keep = int(o.get("keep", 0))
        b.rg_gate = o.get("gate")       # None, or r2: wait until an enemy builder is seen within r2 of my core
        b.rg_gate_tur = o.get("gate_tur")  # v101: None, or (k_any, k_gun): wait for an enemy turret near my core
        b.rg_gate_by = o.get("gate_by")  # v101: None, or the last round a gate sighting counts (no sighting: never on)
        b.rg_from = int(o.get("from", 0))  # v101: the first round the ring builder may act
        b.rg_orth = bool(o.get("orth", False))  # v101: build from / walk to orthogonal neighbours only (engine rule)
        b.rg_then = int(o.get("then", 0))  # v105: after my first ring build, no ring turn before this round
        b.rg_now = bool(o.get("now", False))  # v121: build in the same turn as the step that reaches the stand
        out = []
        for t in e[1]:
            x, y = t[0], t[1]
            if 0 <= x < W and 0 <= y < H:
                out.append((y * W + x, t[2] if len(t) > 2 else "s"))
        return out
    return []


def _gate(b, ct, r):
    """Seat option "gate": r2. The ring starts once this builder sees an enemy builder within r2 of my core (a raider on
    its way in); a game with no such visit pays nothing. Stays on. Mark: DL land.ring gate."""
    c = b.core_xy()
    me = ct.get_team()
    try:
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            if (q.x - c[0]) ** 2 + (q.y - c[1]) ** 2 <= b.rg_gate:
                b.rg_on = True
                dl(b.cfg, ct, "land.ring", "gate", "foe=%d,%d" % (q.x, q.y), (q.x, q.y), b)
                return True
    except Exception:
        return False
    return False


def _gate_tur(b, ct, r):
    """Seat option "gate_tur": (k_any, k_gun) (v101). The ring starts once this builder knows (mapmem.eturrets: seen, not
    seen gone) an enemy turret within Chebyshev k_any of my core block, or an enemy sentinel / gunner within k_gun: an
    intruder already building at my core (hallands B: Clankers' line spikes at Chebyshev 2-3 r95-106, TF's sentinel at
    Chebyshev 4 r80; RUSHT / the V75 mirror: spikes at Chebyshev 4-6 and sentinels only from r190). Mark: DL land.ring gate."""
    c = b.core_xy()
    ka, kg = b.rg_gate_tur
    W = b.W
    for i, (et, _dr) in b.mem.eturrets.items():
        x, y = i % W, i // W
        d = max(c[0] - x, x - c[0] - 1, c[1] - y, y - c[1] - 1, 0)
        if d <= ka or (d <= kg and et in (EntityType.SENTINEL, EntityType.GUNNER)):
            b.rg_on = True
            dl(b.cfg, ct, "land.ring", "gate", "tur=%s at=%d,%d d=%d" % (str(et).split(".")[-1], x, y, d), (x, y), b)
            return True
    return False


def step(b, ct, r):
    """True when the turn is used (a spike / mine built or a step toward its tile)."""
    if r > b.rg_cfg[0]:
        return False
    if b.rg_list is None:
        b.rg_list = _init(b)
        if b.rg_list is None:
            return False
    if not b.rg_list or b.num != b.rg_n:
        return False
    if r < getattr(b, "rg_from", 0):
        return False
    if r < getattr(b, "rg_then", 0) and b.stats.get("ring", 0) >= 1:
        return False                # v105 "then": the first tile now, the rest only from that round (builder 0's line first)
    gt = getattr(b, "rg_gate_tur", None)
    if (getattr(b, "rg_gate", None) is not None or gt is not None) and not getattr(b, "rg_on", False):
        gb = getattr(b, "rg_gate_by", None)
        if gb is not None and r > gb:
            return False            # v101: no sighting by the seat's "gate_by" round: the ring stays off
        if not ((gt is not None and _gate_tur(b, ct, r)) or (b.rg_gate is not None and _gate(b, ct, r))):
            return False
    mem = b.mem
    W, H = b.W, mem.H
    todo = []
    for v, k in b.rg_list:
        if b.rg_rest.get(v, -1) > r or mem.env[v] in (2, 3, 5) or mem.bkind[v] != 0:
            continue
        todo.append((v, k))
    if not todo:
        return False
    pos = ct.get_position()
    head = todo[:HEAD]
    orth = getattr(b, "rg_orth", False)
    # build now: any head tile within Chebyshev 1 (not my own tile)
    got = _build_now(b, ct, head, orth, pos)
    if got is not None:
        return got
    v, k = min(head, key=lambda t: (_cheb(t[0] % W, t[0] // W, pos.x, pos.y), t[0]))
    c = ct.get_spike_cost() if k == "s" else ct.get_mine_cost()
    if ct.get_global_resources() - c < b.rg_keep:
        return False
    r0 = b.rg_first.setdefault(v, r)
    x, y = v % W, v // W
    if r - r0 > TRY:
        b.rg_rest[v] = r + REST
        b.rg_first.pop(v, None)
        dl(b.cfg, ct, "land.ring", "rest", "at=%d,%d" % (x, y), (x, y), b)
        return False
    stands = set()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            sx, sy = x + dx, y + dy
            if orth and dx and dy:
                continue        # v101 "orth": stand only on the tile's orthogonal neighbours
            if (dx or dy) and 0 <= sx < W and 0 <= sy < H and mem.env[sy * W + sx] not in (2, 5):
                stands.add(sy * W + sx)
    if not stands:
        b.rg_rest[v] = r + REST
        return False
    res = b.go(ct, stands, ("ring", v))
    if res == "moved" and getattr(b, "rg_now", False):
        # v121 seat option "now": the step and the build in one turn (the move and the action are separate cooldowns;
        # samso A: TF's launcher, built r7, acts after my builders in r8 and lands its walker on (9,10))
        _build_now(b, ct, head, orth, ct.get_position(), " now=1")
    return res in ("moved", "wait")


def _build_now(b, ct, head, orth, pos, tag=""):
    """Build a head tile within Chebyshev 1 of pos (orthogonal with orth): True when built, False when the stock is short
    (the turn is not used), None when no tile can be built now."""
    if not ct.can_act():
        return None
    mem = b.mem
    W = b.W
    for v, k in head:
        x, y = v % W, v // W
        if (x, y) == (pos.x, pos.y) or _cheb(x, y, pos.x, pos.y) > 1:
            continue
        if orth and abs(x - pos.x) + abs(y - pos.y) != 1:
            continue        # v101 "orth": the engine builds a spike / mine only on an orthogonal neighbour
        c = ct.get_spike_cost() if k == "s" else ct.get_mine_cost()
        if ct.get_global_resources() - c < b.rg_keep:
            return False
        P = Position(x, y)
        try:
            ok = ct.can_build_spike(P) if k == "s" else ct.can_build_mine(P)
        except Exception:
            ok = False
        if not ok:
            continue
        if k == "s":
            ct.build_spike(P)
            mem.set_building(v, -1, K_TUR, 1, 0)
        else:
            ct.build_mine(P)
            mem.set_building(v, -1, K_MINE, 1, 0)
        b.did = True
        b.rg_first.pop(v, None)
        b.stats["ring"] = b.stats.get("ring", 0) + 1
        dl(b.cfg, ct, "land.ring", "spike" if k == "s" else "mine",
           "at=%d,%d ti=%d%s" % (x, y, ct.get_global_resources(), tag), (x, y), b)
        return True
    return None
