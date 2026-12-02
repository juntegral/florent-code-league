"""land.mines (v67, docs/build-v67-throwmaps-2026-11-30.md; params.py "land"): mines on the tiles where the enemy's
launchers land its builders, on the width-2 pit maps (andoya, sognefjord).

Why: on those maps the top teams keep a launcher beside the pit and throw builder after builder onto my side; each
landed builder builds spikes beside my conveyors and harvesters (server v43-v49 against the top 7: 30-40 conveyors lost
by r200, 0-2 harvesters at r150, 0 games won). They land on a few tiles again and again (andoya seat A: 110 of 259
landings on (10,2); sognefjord seat A: 53 of 149 on (16,8)). A bot thrown onto an enemy mine sets it off (doc: Launcher)
and a mine does 40 = a builder's HP (R-MIN-06); Merch Trader beats Clankers on andoya by keeping one mine on (10,2) and
laying it again after each kill (decoded: 6 of 6 Clankers landings there died on arrival).

What: the builder numbered land.n (not the raider, not in the squad, not on an economy map) keeps a list of landing
tiles: the map's set for my seat (mapcfg.MAPCFG, ordered by how often the top teams landed there) and, with land.watch
> 0, every tile where it sees an enemy builder on my side within land.watch tiles of the pit (put first: the enemy
throws there). Until r_end, whenever a listed tile has no building of mine (never mined, or the mine went off), it walks
to an orthogonal neighbour of the nearest of the first three such tiles and lays a mine while the stock after the mine
keeps land.keep. A tile it cannot reach or build on within TRY rounds rests REST rounds. Titanium ore, wall and pit
tiles are left out (Voltium ore is not: the top teams land on it beside the pit, e.g. sognefjord (16,10), (15,12)). Marks: dl land.mines mine / seen / rest."""
from fcode import EntityType, Position

from mapmem import K_BARR, K_MINE, K_TUR
from run_dlog import dl

TRY = 30        # rounds a tile may take (walk + build) before it rests
REST = 60       # rounds a tile that took too long waits before it is tried again
HEAD = 3        # the nearest of the first HEAD tiles in priority order is taken
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _init(b):
    """The tile indices listed for my core (land.mines[1:] = ((core x, core y), tiles) per seat), or None while my core is
    not known. A core position the map's set does not list keeps nothing (the watch still adds tiles).
    v71: a tile may be (x, y, kind) with kind "b" (barrier) or "s" (spike) instead of a mine (b.lm_kind; the seal of
    docs/build-v71-midmaps-2026-11-30.md). Such a tile is built once more after it is gone, like a mine."""
    c = b.core_xy()
    if c is None:
        return None
    W, H = b.W, b.mem.H
    for e in b.lm_cfg[1:]:
        core, tiles = e[0], e[1]
        if tuple(core) == tuple(c):
            b.lm_n = seat_opts(b.cfg, e)[0]
            b.lm_from = int(e[2].get("from", 0)) if len(e) > 2 and isinstance(e[2], dict) else 0   # v76: seat start round
            b.lm_trig = tuple(e[2]["trig"]) if len(e) > 2 and isinstance(e[2], dict) and e[2].get("trig") else None  # v86
            b.lm_relay = e[2].get("relay") if len(e) > 2 and isinstance(e[2], dict) else None  # v96: "sent"
            # v97 (docs/build-v97-mine-doctrine-2026-12-01.md): seat option "order": the listed tiles in list order (the
            # first still without a building of mine), not the nearest of the first three; tools/minelist.py orders the
            # list by the enemy's first-visit round (deadline)
            b.lm_order = bool(e[2].get("order")) if len(e) > 2 and isinstance(e[2], dict) else False
            # v102 (docs/build-v102-mine-cuts-2026-12-01.md): seat option "cap": N - a listed tile is laid at most N times a
            # game (a tile my own lines build over or the enemy's spikes clear is re-laid 5-13 times a game on the server
            # with 0-1 kills: each lay is 6 Ti x scale and +1 % cost scale while it stands). "capx": tiles exempt from it
            # (tiles with kill evidence). Default: no cap (other maps unchanged).
            o2 = e[2] if len(e) > 2 and isinstance(e[2], dict) else {}
            b.lm_cap = int(o2["cap"]) if o2.get("cap") else 0
            b.lm_capx = set(y * W + x for x, y in o2.get("capx", ()))
            # v100 (docs/build-v100-senja-a-tf-2026-12-01.md): seat option "post" (see _post)
            b.lm_post = tuple(e[2]["post"]) if len(e) > 2 and isinstance(e[2], dict) and e[2].get("post") else None
            out = []
            for t in tiles:
                x, y = t[0], t[1]
                if 0 <= x < W and 0 <= y < H:
                    out.append(y * W + x)
                    if len(t) > 2 and t[2] in ("b", "s"):
                        b.lm_kind[y * W + x] = t[2]
            return out
    return []


def seat_opts(cfg, e):
    """v72 (docs/build-v72-blackout-2026-11-30.md): a seat entry may carry a third element, a dict of options for that
    seat: "n" (the land builder's number) and "first" (land.first for that seat); missing ones take land.n / land.first.
    Lets one map keep seat A's seal (builder 0, land.first) and give seat B another builder.
    v76: "from" (the round that seat's land builder starts, default 0) is read in _init (b.lm_from)."""
    o = e[2] if len(e) > 2 and isinstance(e[2], dict) else {}
    return int(o.get("n", cfg["land"]["n"])), bool(o.get("first", cfg["land"]["first"]))


def _trig(b, ct, r):
    """v86 (docs/build-v86-tf-rush-2026-12-01.md): seat option "trig": (r_by, r2). The seat's list is laid only once this
    builder has known an enemy sentinel within r2 of my core by round r_by (TF on fano seat A: a sentinel (7,6) at r9, then
    a walker past (4,11) at r18 that builds five more by my core; RUSHT / CUTT / V75 build no sentinel there). Stays on.
    Mark: DL land.mines trig."""
    r_by, r2 = b.lm_trig[0], b.lm_trig[1]
    if r > r_by:
        return False
    c = b.core_xy()
    if c is None:
        return False
    W = b.W
    for t, (et, _dr) in b.mem.eturrets.items():
        x, y = t % W, t // W
        if et == EntityType.SENTINEL and (x - c[0]) ** 2 + (y - c[1]) ** 2 <= r2:
            b.lm_trig_on = True
            dl(b.cfg, ct, "land.mines", "trig", "sentinel=%d,%d" % (x, y), None, b)
            return True
    return False


def _post(b, ct, r):
    """v100 (docs/build-v100-senja-a-tf-2026-12-01.md): seat option "post": (waypoints, r_by, seal, land, r_hold, r_end
    [, first, zone]). v100b: empty waypoints = no walk (until on, None: the seat's list as before); "zone": tiles where an
    enemy builder (one thrown in) turns the post on too (a builder walking through the seal tiles does not).
    senja seat A v TF (server 0-16, one game): TF seals its side of the y12-13 gap (spike (22,13) r12, barrier (23,13) r14)
    and throws two builders onto (18,10) at r17 and r20; they build the sentinels that kill my core r156-164. A mine there
    kills a thrown builder on arrival (doc: Mine; v97 S4), but only a builder already beside it by r16 is in time.
    Until r_by the land builder walks the waypoints (fixed: my builders walk unknown tiles as open and went round by
    (22,2) in V75) to the last one, a neighbour of the landing tile that sees the seal; a game where it sees an enemy
    barrier / turret on a seal tile by r_by turns the post on (mark DL land.mines post), else the seat's list goes on as
    before after r_by. On: the landing tiles are mined again whenever the mine is gone (both throws, and any later one)
    until r_end; until r_hold the builder waits beside them. Returns True / False (turn used or not) or None (the normal
    list decides)."""
    wps, r_by, seal, land, r_hold, r_end = b.lm_post[:6]
    W = b.W
    mem = b.mem
    if not getattr(b, "lm_post_on", False):
        if r > r_by:
            return None
        for x, y in seal:
            v = y * W + x
            if mem.bteam[v] == 2 and mem.bkind[v] in (K_BARR, K_TUR):
                b.lm_post_on = True
                dl(b.cfg, ct, "land.mines", "post", "seal=%d,%d" % (x, y), None, b)
                break
        zone = b.lm_post[7] if len(b.lm_post) > 7 else ()
        if not getattr(b, "lm_post_on", False):
            for x, y in zone:
                if _enemy_bot_on(b, ct, Position(x, y)):
                    b.lm_post_on = True     # v100b: an enemy builder on the landing zone (8th element; a thrown one)
                    dl(b.cfg, ct, "land.mines", "post", "bot=%d,%d" % (x, y), None, b)
                    break
        if not wps and not getattr(b, "lm_post_on", False):
            return None             # v100b: no walk: until the trigger the seat's list goes on exactly as before
        if not getattr(b, "lm_post_on", False):
            pos = ct.get_position()
            k = getattr(b, "lm_post_k", 0)
            while k < len(wps) - 1 and (pos.x, pos.y) == tuple(wps[k]):
                k += 1
            b.lm_post_k = k
            x, y = wps[k]
            res = b.go(ct, {y * W + x}, ("post", k))
            return res in ("moved", "wait", "here")
    if r > r_end:
        return None
    for x, y in land:
        v = y * W + x
        if mem.bkind[v] != 0 or ct.get_global_resources() - ct.get_mine_cost() < b.cfg["land"]["keep"]:
            continue
        P = Position(x, y)
        pos = ct.get_position()
        if len(land) > 1 and _enemy_bot_on(b, ct, P):
            continue                # v100b: a thrown builder stands on it: the next landing tile (its way out)
        if abs(x - pos.x) + abs(y - pos.y) != 1:
            stands = set()
            for dx, dy in N4:
                sx, sy = x + dx, y + dy
                if 0 <= sx < W and 0 <= sy < mem.H and mem.env[sy * W + sx] not in (2, 5):
                    stands.add(sy * W + sx)
            res = b.go(ct, stands, ("post", v)) if stands else "nopath"
            if res not in ("moved", "wait"):
                continue
            pos = ct.get_position()
            if abs(x - pos.x) + abs(y - pos.y) != 1:
                return True
        if ct.can_act() and ct.can_build_mine(P):
            ct.build_mine(P)        # (also in the turn I stepped beside it)
            mem.set_building(v, -1, K_MINE, 1, 0)
            b.did = True
            b.stats["land_mines"] = b.stats.get("land_mines", 0) + 1
            dl(b.cfg, ct, "land.mines", "mine", "at=%d,%d k=post ti=%d" % (x, y, ct.get_global_resources()), None, b)
            return True
        if r <= r_hold:
            return True             # beside it: wait for the cooldown / the landed bot to step off
    if r <= r_hold and wps:
        x, y = wps[-1]
        res = b.go(ct, {y * W + x}, ("post", -1))
        return res in ("moved", "wait", "here")
    return None


def _enemy_bot_on(b, ct, P):
    """v100b: True when an enemy builder bot stands on P (in my vision)."""
    try:
        if not ct.is_in_vision(P):
            return False
        i = ct.get_tile_builder_bot_id(P)
        return i is not None and ct.get_team(i) != ct.get_team()
    except Exception:
        return False


def post_first(b, ct, r):
    """v100: with the post on and its 7th element true, until r_hold a landing tile without my mine goes ahead of the
    antilau sentinel (Builder.turn calls this before antilau.step): TF's second builder lands r20, 3 rounds after the
    first set the mine off, and the sentinel walk took those rounds (P1: the second builder lived)."""
    p = getattr(b, "lm_post", None)
    if p is None or len(p) < 7 or not p[6] or not getattr(b, "lm_post_on", False) or b.num != b.lm_n or r > p[4]:
        return False
    W = b.W
    if not any(b.mem.bkind[y * W + x] == 0 for x, y in p[3]):
        return False
    return bool(_post(b, ct, r))


def spawn_tile(cfg, cx, cy, num):
    """v100: seat option "spawn": (number, (x, y)) - the core spawns that builder on that ring tile (when free), the
    nearest one to the land builder's post (senja A: (20,5), 10 steps from (19,10); its V75 tile (17,4) is 14 steps with
    the conveyor builder in the way). None when no seat option says so."""
    lm = cfg["land"]["mines"]
    if not lm:
        return None
    for e in lm[1:]:
        if tuple(e[0]) == (cx, cy) and len(e) > 2 and isinstance(e[2], dict) and e[2].get("spawn"):
            for n, xy in e[2]["spawn"]:     # ((number, (x, y)), ...)
                if n == num:
                    return xy
    return None


def _relay(b, ct):
    """v96 seat option "relay": "sent": True once this builder knows an enemy sentinel (anywhere). Stays on.
    Mark: DL land.mines relay."""
    if getattr(b, "lm_relay_on", False):
        return True
    W = b.W
    for t, (et, _dr) in b.mem.eturrets.items():
        if et == EntityType.SENTINEL:
            b.lm_relay_on = True
            dl(b.cfg, ct, "land.mines", "relay", "sentinel=%d,%d" % (t % W, t // W), None, b)
            return True
    return False


def _cost(ct, k):
    if k == "b":
        return ct.get_barrier_cost()
    if k == "s":
        return ct.get_spike_cost()
    return ct.get_mine_cost()


def _strip(ct, band, me_pos):
    """(axis, lo, hi) of my side's band of `band` tiles next to the pit, or None (no pit, or watch off)."""
    if band <= 0:
        return None
    try:
        pit = ct.get_pit()
    except Exception:
        return None
    if not pit:
        return None
    axis, at, w = pit
    c = me_pos.x if axis == "x" else me_pos.y
    if c < at:
        return (axis, at - band, at - 1)
    return (axis, at + w, at + w + band - 1)


def _watch(b, ct, r):
    """Enemy builders I see in my side's band next to the pit: their tiles go to the front of the list."""
    st = b.lm_strip
    if st is None:
        return
    axis, lo, hi = st
    me = ct.get_team()
    W = b.W
    try:
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            c = q.x if axis == "x" else q.y
            if lo <= c <= hi:
                v = q.y * W + q.x
                if v not in b.lm_seen:
                    b.lm_seen.append(v)
                    dl(b.cfg, ct, "land.mines", "seen", "at=%d,%d" % (q.x, q.y), None, b)
    except Exception:
        return


def step(b, ct, r):
    """The land builder's turn: True when the turn is used (a mine laid, a step taken or a wait beside the tile)."""
    cfg = b.lm_cfg
    if getattr(b, "lm_post_on", False) and b.num == b.lm_n:
        res = _post(b, ct, r)       # v100: on after the seal was seen; stays on when antilau.mode turns land.mines off
        if res is not None or not cfg:
            return bool(res)
    if not cfg or r > cfg[0]:
        return False
    if b.lm_list is None:
        b.lm_list = _init(b)        # also sets b.lm_n from my seat's options (v72)
        if b.lm_list is None:
            return False
        b.lm_strip = _strip(ct, int(b.cfg["land"]["watch"] or 0), ct.get_position()) if b.lm_list is not None else None
    if b.num != b.lm_n and not b.lm_force:
        return False
    if r < getattr(b, "lm_from", 0):
        return False                # v76: the seat's "from" option (hallands: after my first harvesters are built)
    if getattr(b, "lm_trig", None) is not None and not getattr(b, "lm_trig_on", False) and not _trig(b, ct, r):
        return False                # v86: the seat's "trig" option (fano A: TF's early sentinel by my core)
    if getattr(b, "lm_post", None) is not None:
        res = _post(b, ct, r)       # v100: the seat's "post" option (senja A: TF's gap seal, its landing tile)
        if res is not None:
            return res
    _watch(b, ct, r)
    mem = b.mem
    W = b.W
    todo = []
    once = getattr(b, "lm_relay", None) == "sent" and not _relay(b, ct)
    done = getattr(b, "lm_done", ())
    for v in b.lm_seen + b.lm_list:
        if v in todo or b.lm_rest.get(v, -1) > r:
            continue
        if once and v in done:
            continue                    # v96: laid once already; again only after an enemy sentinel is known
        if mem.env[v] in (2, 3, 5) or (mem.bkind[v] == K_MINE and mem.bteam[v] == 1):
            continue
        if mem.bkind[v] != 0:
            continue                    # a building stands there (mine or enemy): nothing to lay
        vx, vy = v % W, v // W
        if any(mem.bkind[(vy + dy) * W + vx + dx] == K_TUR and mem.bteam[(vy + dy) * W + vx + dx] == 2
               for dx in (-1, 0, 1) for dy in (-1, 0, 1)
               if (dx or dy) and 0 <= vx + dx < W and 0 <= vy + dy < mem.H):
            continue                    # v144: an enemy turret beside the tile kills the mine (audit 2026-12-02: 2,221
            #                             listed mines re-laid beside enemy spikes, about 13,300 Ti, 0 kills)
        cap = getattr(b, "lm_cap", 0)
        if cap and v not in b.lm_capx and b.lm_cnt.get(v, 0) >= cap:
            if v not in b.lm_capped:
                b.lm_capped.add(v)
                dl(b.cfg, ct, "land.mines", "cap", "at=%d,%d n=%d" % (v % W, v // W, b.lm_cnt[v]), None, b)
            continue                    # v102: laid `cap` times already this game
        todo.append(v)
    if not todo:
        return False
    pos = ct.get_position()
    if getattr(b, "lm_order", False):
        v = todo[0]                 # v97: list order (deadline order)
    else:
        v = min(todo[:HEAD], key=lambda i: (abs(i % W - pos.x) + abs(i // W - pos.y), i))
    kd = b.lm_kind.get(v)
    if ct.get_global_resources() - _cost(ct, kd) < b.cfg["land"]["keep"]:
        return False
    r0 = b.lm_first.setdefault(v, r)
    P = Position(v % W, v // W)
    if r - r0 > TRY:
        b.lm_rest[v] = r + REST
        b.lm_first.pop(v, None)
        dl(b.cfg, ct, "land.mines", "rest", "at=%d,%d" % (P.x, P.y), None, b)
        return False
    if abs(P.x - pos.x) + abs(P.y - pos.y) == 1:
        if not ct.can_act():
            return True
        if kd == "b" and ct.can_build_barrier(P):
            ct.build_barrier(P)
            mem.set_building(v, -1, K_BARR, 1, 0)
        elif kd == "s" and ct.can_build_spike(P):
            ct.build_spike(P)
            mem.set_building(v, -1, K_TUR, 1, 0)
        elif kd is None and ct.can_build_mine(P):
            ct.build_mine(P)
            mem.set_building(v, -1, K_MINE, 1, 0)
        else:
            return False        # a bot or an unseen building stands on it: other work this turn (TRY rests it)
        b.did = True
        b.lm_first.pop(v, None)
        b.lm_done = getattr(b, "lm_done", set()) | {v}     # v96 relay
        b.lm_cnt[v] = b.lm_cnt.get(v, 0) + 1                # v102 cap
        b.stats["land_mines"] = b.stats.get("land_mines", 0) + 1
        dl(b.cfg, ct, "land.mines", "mine", "at=%d,%d k=%s ti=%d" % (P.x, P.y, kd or "m", ct.get_global_resources()), None, b)
        return True
        return False            # a bot or an unseen building stands on it: other work this turn (TRY rests it)
    stands = set()
    for dx, dy in N4:
        x, y = P.x + dx, P.y + dy
        if 0 <= x < W and 0 <= y < mem.H and mem.env[y * W + x] not in (2, 5):
            stands.add(y * W + x)
    if not stands:
        b.lm_rest[v] = r + REST
        return False
    res = b.go(ct, stands, ("land", v))
    return res in ("moved", "wait")
