"""The home-cut answer, builder side (v10; docs/selection-argument-homecut.md 5.2). Called from Builder.turn after core
healing (emergency) and before pulse and tasks; squad builders and economy maps never answer.

A builder answers one alert at a time: the tile the core named it for (head bits 29-31 = my number, the tile in S_SQUAD
bits 19-31: homestate.py), or a hit line tile of mine it sees outside the core's vision (it reports it with R_THREAT so
the core counts it). What to do is read on the spot from the tile, not from the message:
  heal (line.heal)       my conveyor / harvester / splitter on the tile: stand on an orthogonal neighbour (heal reaches
                         orthogonal tiles only, R-HEAL-01) and heal when hp <= max - HEAL_HP (a heal adds HEAL_HP: no heal
                         is wasted). With k >= 3 attackers nobody stays alone (g = ceil(k/2) healers hold it). Released
                         when hp > max - HEAL_HP and no enemy builder is in my vision.
  rebuild (line.rebuild) (a) the tile I answered dies: a conveyor (same direction) or harvester goes back on it at once,
                         never within the 8 tiles of a live enemy spike (R-SPK-01); a conveyor may go under an enemy
                         builder (R-BLD-02). (b) one of my harvesters that delivered at the last output-period check
                         (FLOW_WINDOW = 4 rounds, doc:1219) no longer reaches the core after a conveyor of mine was lost:
                         R_REOPEN once for its ore (the core reopens a closed ore on it: core_unit.process_reports).
  duel (line.duel)       an enemy spike touching my line or ring: my spike on a free tile beside it, the builder on a tile
                         out of the enemy spike's reach beside mine, healing it, until the enemy spike is gone (spike vs
                         spike: 12 every 4 rounds each, R-SPK-01, and my +HEAL_HP a round, R-HEAL-01). Paid only when the
                         salvo's titanium stays covered once the stock has reached the departure gate (strike.need_ti,
                         the rule spike.forward already uses: spikes.py).
  ring (ring.hold)       after the first enemy barrier on my ring or the first entrance conveyor lost: conveyors pointing
                         into the core on the free entrance tiles (no building goes on an occupied tile, R-BLD-04;
                         conveyors do not block movement, doc:1366-1376). Paid by the same rule as the duel spike.
The rest of the numbers are rules: hit damage 2 (R-SCALE-03), one action or one move a round (R-ACT-01), store writes
seen one round later (R-STORE-03: an alert I just released is not taken again from the store for 2 rounds, the write
round and the read round)."""
from fcode import EntityType, Position

import answer
from run_dlog import dl
import comms
import homestate
import spikes
import strike
from mapmem import DIRS, K_CONV, K_HARV, K_SPLIT, K_TUR

from params import LINEK, STORE_LAG  # noqa: E402 (params.py world_rules)


def _st(b):
    s = b.stats
    for k in ("ld_take_core", "ld_take_self", "ld_heals", "ld_rebuilds", "ld_reopen", "ld_duel_spikes", "ld_ring_conv",
              "ld_release", "ld_rounds"):
        s.setdefault(k, 0)
    return s


def _cheb1(W, a, t):
    return abs(a % W - t % W) <= 1 and abs(a // W - t // W) <= 1


def _spiked(b, t):
    W = b.W
    return any(_cheb1(W, s, t) for s in spikes.enemy_spikes(b.mem))


def _core_vision(b, x, y):
    c = b.core_xy()
    if c is None:
        return False
    return min((x - c[0] - dx) ** 2 + (y - c[1] - dy) ** 2 for dx in (0, 1) for dy in (0, 1)) <= homestate.CORE_VIS_R2


def _enemy_builders(b, ct):
    me = ct.get_team()
    out = []
    for u in ct.get_nearby_units():
        if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
            p = ct.get_position(u)
            out.append(p.y * b.W + p.x)
    return out


def _friends_beside(b, ct, t):
    me = ct.get_team()
    myid = ct.get_id()
    n = 0
    for v, d in b.mem.nbrs(t):
        try:
            bot = ct.get_tile_builder_bot_id(Position(v % b.W, v // b.W))
        except Exception:
            bot = None
        if bot is not None and bot != myid and ct.get_team(bot) == me:
            n += 1
    return n


def _duel_pay(b, ct):
    """A duel spike's titanium (line.duel2 / line.duel3 / ring.corners). v13 chain.duel_pay (docs/selection-argument-5.md
    13.2 O7, E3: early, the investment comes first): below the departure stock a duel spike does not take the titanium
    of the next harvester either (Ti >= spike cost + harvester cost, both at the engine's current prices)."""
    cost = ct.get_spike_cost()
    if not _pay_ok(b, ct, cost):
        return False
    if b.cfg["chain"]["duel_pay"]:
        stock = ct.get_global_ammo() // 2 + ct.get_global_voltium()
        if stock < b.cfg["strike"]["depart_volt"] and ct.get_global_resources() < cost + ct.get_harvester_cost():
            _st(b)["ld_duel_pay_wait"] = _st(b).get("ld_duel_pay_wait", 0) + 1
            return False
    return True


def _pay_ok(b, ct, cost):
    """A spike or a pre-emption conveyor is paid only if the salvo's titanium stays covered once the stock has reached
    the departure gate (the rule of spikes.forward: strike.need_ti)."""
    ti = ct.get_global_resources()
    if ti < cost:
        return False
    stock = ct.get_global_ammo() // 2 + ct.get_global_voltium()
    if stock >= b.cfg["strike"]["depart_volt"]:
        return ti - cost >= strike.need_ti(ct, b.cfg["strike"]["guns"])
    return True


def take(b, T, r, src):
    mem = b.mem
    was = None
    if mem.bteam[T] == 1 and mem.bkind[T] in LINEK:
        was = (mem.bkind[T], mem.bdir[T])
    b.ld = {"T": T, "src": src, "since": r, "was": was, "g": None}
    b.path = None
    st = _st(b)
    st["ld_take_core" if src == "core" else "ld_take_self"] += 1
    b.ev("ld take %s (%d,%d) was=%s" % (src, T % b.W, T // b.W, was))


def release(b, r, why="", refuse=False):
    """Done with the alert. refuse: this builder cannot answer it (no path, no spot, the switch for that kind is off, the
    tile is not what the core saw); for a core-named alert the core is told (R_THREAT, status R_THREAT_REFUSE) and names
    another builder or nobody, and I do not take that tile again while the core still carries it to me."""
    ld = b.ld
    if ld is None:
        return
    T = ld["T"]
    if ld["src"] == "self":
        b.queue.append({"typ": comms.R_THREAT, "x": T % b.W, "y": T // b.W, "sent": 0, "k": 0})
    elif refuse:
        b.queue.append({"typ": comms.R_THREAT, "x": T % b.W, "y": T // b.W, "sent": 0, "k": comms.R_THREAT_REFUSE})
        b.ld_refused.add(T)
    if refuse and (b.cfg["debug"]["report"] or b.cfg["debug"]["log"]):
        # diagnosis 2 (docs/selection-argument-2.md 5.5, report lines only): refusals by reason (nostand, nopath, ...)
        k = "ld_refuse_" + "".join(c if c.isalnum() else "_" for c in why)
        b.stats[k] = b.stats.get(k, 0) + 1
    b.ld_rel = (T, r)
    b.ld = None
    b.path = None
    _st(b)["ld_release"] += 1
    b.ev("ld release (%d,%d) %s" % (T % b.W, T // b.W, why))


def observe(b, ct, r):
    """Every turn of a home builder: learn the core's alert, see hits outside the core's vision, report lost flow."""
    hc = homestate.switches(b.cfg)
    W = b.W
    cls, num = comms.unpack_home_head(b.head_raw)
    ax, ay, valid = comms.unpack_home_alert(b.sq_raw)
    if cls == comms.HC_INTACT:
        b.ld_refused.clear()
    if valid and b.num is not None and 0 <= ax < W and 0 <= ay < b.H:
        T = ay * W + ax
        if num != b.num:
            b.ld_refused.discard(T)          # the core names someone else for it: my refusal has been read
        elif T not in b.ld_refused:
            rel = b.ld_rel
            guard = (hc["duel2"] or hc["duel3"]) and b.ld is not None and b.ld.get("g") is not None and b.ld["T"] != T
            if guard:
                # v12 line.duel2 (5.4 items 2-3): the builder that placed a duel spike heals it until one of the duel's
                # own ends (the spike clock, its spike or the enemy spike gone), each of which refuses the alert so the
                # core ends that target. Taking another alert here dropped the duel silently, and the core named a
                # second builder that re-dueled the same enemy spike after the first spike was lost (scene.txt "AGAIN",
                # b26 spike_mine A: builder 1 left (10,5) for (5,6) at r35, builder 3 re-dueled it at r63)
                _st(b)["ld_duel2_keep"] = _st(b).get("ld_duel2_keep", 0) + 1
            elif (b.ld is None or b.ld["T"] != T) and not (rel is not None and rel[0] == T and r - rel[1] <= STORE_LAG):
                take(b, T, r, "core")
    if hc["heal"] and b.ld is None and b.num is not None and b.num not in b.ctrl["pulsers"] \
            and b.num not in b.ctrl["cull"]:
        self_sense(b, ct, r)
    if hc["rebuild"]:
        reopen_check(b, ct, r)
    if hc["duel3"]:
        duel3_sense(b, ct, r)


def _deliv_tiles(b, r):
    """line.duel3: the tiles of my lines that deliver now: every harvester of mine that delivered (Builder.delivered)
    and the conveyors from it to the core (my map)."""
    mem = b.mem
    W = b.W
    conn = b.connected(r)
    out = set()
    for h in mem.harv:
        if not b.delivered(h, r):
            continue
        out.add(h)
        for v, d in mem.nbrs(h):
            if v not in conn:
                continue
            j = v
            for _ in range(64):
                if j in out and j != v:
                    break
                out.add(j)
                dd = mem.bdir[j] - 1
                if dd < 0:
                    break
                nx = mem.step(j, dd)
                if nx < 0 or not (mem.bkind[nx] == K_CONV and mem.bteam[nx] == 1):
                    break
                j = nx
    return out


def duel3_sense(b, ct, r):
    """v13 line.duel3 (docs/selection-argument-5.md 5.2 as amended in 13.2 O1-O2): an enemy spike in my vision, out of the
    core's vision, on the 8 neighbours of a tile of a line of mine that was delivering (at the last output-period check,
    FLOW_WINDOW = 4 rounds, doc:1219) or of a tile my task has placed: tell the core once (R_THREAT status
    R_THREAT_DUEL3). The core names a duel on it (line.duel2's rules, once per spike and game: HomeState.d3). Spikes
    with a spike of mine beside them are left (spikes.my_spike_near: a duel is on or was)."""
    if r % homestate.FLOW_WINDOW == 0:
        b.ld_dtiles = _deliv_tiles(b, r)
    mem = b.mem
    W = b.W
    tk = b.task
    placed = tk.get("placed", ()) if tk is not None else ()
    for s, (et, dr) in list(mem.eturrets.items()):
        if et != EntityType.SPIKE or s in b.d3_sent:
            continue
        x = s % W
        y = s // W
        if _core_vision(b, x, y):
            continue
        P = Position(x, y)
        try:
            if not ct.is_in_vision(P):
                continue
        except Exception:
            continue
        via = None
        for t in b.ld_dtiles:
            if _cheb1(W, s, t):
                via = ("deliv", t)
                break
        if via is None:
            for t in placed:
                if _cheb1(W, s, t) and mem.bteam[t] == 1:
                    via = ("task", t)
                    break
        if via is None or spikes.my_spike_near(mem, s) is not None:
            continue
        b.d3_sent.add(s)
        b.queue.append({"typ": comms.R_THREAT, "x": x, "y": y, "sent": 0, "k": comms.R_THREAT_DUEL3})
        _st(b)["ld_duel3_report"] = _st(b).get("ld_duel3_report", 0) + 1
        b.ev("ld duel3 report (%d,%d) via %s (%d,%d)" % (x, y, via[0], via[1] % W, via[1] // W))


def self_sense(b, ct, r):
    """A real HP drop on my line building outside the core's vision, that I can reach in time (homestate.reach_ok with
    no alert latency) and that has fewer than g healers beside it: I answer it and tell the core (R_THREAT, hit)."""
    mem = b.mem
    W = b.W
    last = b.ld_hp
    pos = ct.get_position()
    me_i = pos.y * W + pos.x
    eb = None
    best = None
    for bid in ct.get_nearby_buildings():
        info = mem.reg.get(bid)
        if info is None or info[2] != 1 or info[1] not in LINEK:
            continue
        t = info[0][0]
        try:
            hp = ct.get_hp(bid)
        except Exception:
            continue
        prev = last.get(bid)
        last[bid] = hp
        if prev is None or hp >= prev:
            continue
        x = t % W
        y = t // W
        if _core_vision(b, x, y) or _spiked(b, t):
            continue
        if eb is None:
            eb = _enemy_builders(b, ct)
        kadj = sum(1 for e in eb if abs(e % W - x) + abs(e // W - y) == 1)
        k = max(1, kadj, -(-(prev - hp) // homestate.HIT_DMG))
        d = abs(x - pos.x) + abs(y - pos.y)
        if not homestate.reach_ok(d, 0, hp, k):
            continue
        g = homestate.g_of(k)
        if _friends_beside(b, ct, t) >= g:
            continue
        if g >= 2 and t != me_i:
            continue          # k >= 3: nobody goes alone
        if best is None or d < best[0]:
            best = (d, t)
    if best is not None:
        t = best[1]
        take(b, t, r, "self")
        b.queue.append({"typ": comms.R_THREAT, "x": t % W, "y": t // W, "sent": 0, "k": comms.R_THREAT_HIT})


def reopen_check(b, ct, r):
    mem = b.mem
    dl = b.ld_deliv
    if r % homestate.FLOW_WINDOW == 0 and mem.harv:
        for h in mem.harv:
            if b.delivered(h, r):
                dl.add(h)
    if not dl or not any(x[1] == 1 and x[0] in (K_CONV, K_SPLIT) for x in b.lost_now):
        return
    W = b.W
    for h in list(dl):
        if h not in mem.harv:
            dl.discard(h)
            continue
        if not b.delivered(h, r):
            dl.discard(h)
            xy = (h % W, h // W)
            if xy in b.board_closed:
                b.queue.append({"typ": comms.R_REOPEN, "x": xy[0], "y": xy[1], "sent": 0})
                _st(b)["ld_reopen"] += 1
                b.ev("ld reopen (%d,%d)" % xy)


def _stand(b, t):
    mem = b.mem
    sp = spikes.enemy_spikes(mem)
    out = [v for v, d in mem.nbrs(t) if b.standable(v) and v not in mem.mines and not spikes.in_reach(b.W, v, sp)]
    if not out:
        out = [v for v, d in mem.nbrs(t) if b.standable(v) and v not in mem.mines]
    return out


def _walk(b, ct, r, t, key):
    st = _stand(b, t)
    if not st:
        release(b, r, "nostand", refuse=True)
        return False
    res = b.go(ct, set(st), key)
    if res == "nopath":
        release(b, r, "nopath", refuse=True)
        return False
    return True


def respond(b, ct, r):
    """Returns True when the turn was used."""
    ld = b.ld
    if ld is None:
        return False
    hc = homestate.switches(b.cfg)
    mem = b.mem
    W = b.W
    T = ld["T"]
    P = Position(T % W, T // W)
    _st(b)["ld_rounds"] += 1
    pos = ct.get_position()
    here = pos.y * W + pos.x
    adj = mem.dir_between(here, T) >= 0
    tur = mem.eturrets.get(T)
    if not ct.is_in_vision(P) and ld.get("g") is None and (tur is None or tur[0] != EntityType.SPIKE) \
            and not (mem.bteam[T] == 1 and mem.bkind[T] in LINEK):
        # a tile the core named that my map does not show as mine or as an enemy spike: walk until I see it, then read
        # it on the spot (dropping it here would make the core name me again every STORE_LAG rounds)
        return _walk(b, ct, r, T, ("ld", T))
    if tur is not None and tur[0] == EntityType.SPIKE:
        return duel(b, ct, r) if hc["duel"] else _drop(b, r, "duel off")
    if ld.get("g") is not None:
        return duel(b, ct, r)
    if hc["corners"] and _is_corner(b, T):
        return corner(b, ct, r)
    if mem.bteam[T] == 1 and mem.bkind[T] in LINEK:
        if ld["was"] is None:
            ld["was"] = (mem.bkind[T], mem.bdir[T])
        if not hc["heal"]:
            return _drop(b, r, "heal off")
        if not ct.is_in_vision(P):
            return _walk(b, ct, r, T, ("ld", T))
        bid = ct.get_tile_building_id(P)
        if bid is None:
            return _walk(b, ct, r, T, ("ld", T))
        hp = ct.get_hp(bid)
        mx = ct.get_max_hp(bid)
        eb = _enemy_builders(b, ct)
        kadj = sum(1 for e in eb if abs(e % W - P.x) + abs(e // W - P.y) == 1)
        if kadj >= 3 and _friends_beside(b, ct, T) + (1 if adj else 0) < homestate.g_of(kadj):
            return _drop(b, r, "k>=3 alone")
        if adj:
            if hp <= mx - homestate.HEAL_HP and ct.can_heal(P):
                ct.heal(P)
                b.did = True
                _st(b)["ld_heals"] += 1
                return True
            if hp > mx - homestate.HEAL_HP and not eb:
                release(b, r, "healed")
                return False
            return True
        return _walk(b, ct, r, T, ("ld", T))
    if mem.bkind[T] == 0:
        c = b.core_xy()
        entr = comms.entrance_tiles(c[0], c[1]) if c is not None else []
        if ld["was"] is not None and hc["rebuild"]:
            return rebuild(b, ct, r, adj)
        if hc["ring"] and (T % W, T // W) in entr:
            return ring(b, ct, r, adj, entr)
        return _drop(b, r, "empty")
    return _drop(b, r, "occupied")


def _is_corner(b, T):
    c = b.core_xy()
    if c is None:
        return False
    return (T % b.W, T // b.W) in ((c[0] - 1, c[1] - 1), (c[0] + 2, c[1] - 1), (c[0] - 1, c[1] + 2), (c[0] + 2, c[1] + 2))


def corner(b, ct, r):
    """v13 ring.corners (docs/selection-argument-4.md 5.3, trigger of docs/selection-argument-5.md 5.4): the core named a
    corner tile of my ring; the duel's enemy spike is the one at d2 beside it, the spot is the corner itself, the rest is
    line.duel2's (n_e = 1, heal from outside reach, the 14-round clock). Every end is a refusal (once per corner)."""
    ld = b.ld
    T = ld["T"]
    if "E" not in ld:
        W = b.W
        c = b.core_xy()
        cand = [s for s in spikes.enemy_spikes(b.mem) if _cheb1(W, s, T) and
                max(max(c[0] - s % W, 0, s % W - (c[0] + 1)), max(c[1] - s // W, 0, s // W - (c[1] + 1))) == 2]
        if not cand:
            return _drop(b, r, "corner no spike")
        ld["E"] = min(cand)
        ld["spot"] = T
    return duel(b, ct, r)


def _drop(b, r, why):
    release(b, r, why, refuse=True)
    return False


def rebuild(b, ct, r, adj):
    mem = b.mem
    W = b.W
    ld = b.ld
    T = ld["T"]
    P = Position(T % W, T // W)
    if _spiked(b, T):
        return _drop(b, r, "spike reach")
    if not adj:
        return _walk(b, ct, r, T, ("ldr", T))
    kind, dr = ld["was"]
    if not ct.can_act():
        return True
    if kind == K_HARV:
        cost = ct.get_harvester_cost()
        if ct.get_global_resources() < cost:
            return True
        if ct.can_build_harvester(P):
            ct.build_harvester(P)
            mem.set_building(T, -1, K_HARV, 1, 0)
            b.did = True
            _st(b)["ld_rebuilds"] += 1
            return True
        return _drop(b, r, "cannot rebuild harvester")
    if dr <= 0:
        return _drop(b, r, "no direction")
    cost = ct.get_conveyor_cost()
    if ct.get_global_resources() < cost:
        return True
    if ct.can_build_conveyor(P, DIRS[dr - 1]):
        ct.build_conveyor(P, DIRS[dr - 1])
        mem.set_building(T, -1, K_CONV, 1, dr)
        b.did = True
        _st(b)["ld_rebuilds"] += 1
        b.ev("ld rebuild (%d,%d)" % (T % W, T // W))
        return True
    return _drop(b, r, "cannot rebuild conveyor")


def ring(b, ct, r, adj, entr):
    mem = b.mem
    W = b.W
    c = b.core_xy()
    pos = ct.get_position()
    sp = spikes.enemy_spikes(mem)      # never inside a live enemy spike's reach (its strike costs the enemy nothing: P7)
    if homestate.switches(b.cfg)["ring2"]:
        # v12 ring.hold2 (docs/selection-argument-3.md 5.4): only the tile the core named (the core keeps the tiles
        # lost after a placement, HomeState.ring_lost, out of its alerts; the builder does not know them, so it does not
        # pick another tile as ring.hold does). Implementation choice, not in the design text: it keeps rule 3 of 5.4
        # with no new message.
        T = b.ld["T"]
        if not (mem.env[T] == 1 and mem.bkind[T] == 0 and T not in mem.mines and not spikes.in_reach(W, T, sp)):
            return _drop(b, r, "ring2 tile not free")
        free = [(0, T)]
        entr = ()
    else:
        free = []
    for x, y in entr:
        if 0 <= x < W and 0 <= y < b.H:
            i = y * W + x
            if mem.env[i] == 1 and mem.bkind[i] == 0 and i not in mem.mines and not spikes.in_reach(W, i, sp):
                free.append((abs(x - pos.x) + abs(y - pos.y), i))
    if not free:
        release(b, r, "ring full")
        return False
    free.sort()
    t = free[0][1]
    if t != b.ld["T"]:
        b.ld["T"] = t
        adj = mem.dir_between(pos.y * W + pos.x, t) >= 0
    P = Position(t % W, t // W)
    d = homestate.into_core_dir(P.x, P.y, c[0], c[1])
    if not adj:
        return _walk(b, ct, r, t, ("ldg", t))
    if not _pay_ok(b, ct, ct.get_conveyor_cost()):
        release(b, r, "ring unpaid")       # not a refusal: the core names a builder again once it is paid for
        return False
    if not ct.can_act():
        return True
    if ct.can_build_conveyor(P, d):
        ct.build_conveyor(P, d)
        mem.set_building(t, -1, K_CONV, 1, DIRS.index(d) + 1)
        b.did = True
        _st(b)["ld_ring_conv"] += 1
        b.ev("ld ring conveyor (%d,%d)" % (P.x, P.y))
        return True
    return _drop(b, r, "ring cannot build")


def _live_enemy_spikes(b, ct, gi, T):
    """Enemy spikes other than T on the 8 neighbours of gi that this turn sees."""
    W = b.W
    me = ct.get_team()
    n = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x = gi % W + dx
            y = gi // W + dy
            j = y * W + x
            if (dx or dy) and 0 <= x < W and 0 <= y < b.H and j != T:
                P = Position(x, y)
                try:
                    if ct.is_in_vision(P):
                        bid = ct.get_tile_building_id(P)
                        if bid is not None and ct.get_team(bid) != me and ct.get_entity_type(bid) == EntityType.SPIKE:
                            n += 1
                except Exception:
                    pass
    return n


def duel(b, ct, r):
    mem = b.mem
    W = b.W
    ld = b.ld
    T = ld.get("E", ld["T"])       # ring.corners: the alert tile is the corner, the target the enemy spike beside it
    cn = "spot" in ld
    sp = spikes.enemy_spikes(mem)
    hc = homestate.switches(b.cfg)
    d3 = hc["duel3"] and not cn and not _core_vision(b, T % W, T // W)
    if T not in sp:
        # line.duel3: the core cannot see an out-of-vision target go, so the end is a refusal (it ends the target for the
        # game, HomeState.duel_done); in the core's vision the core sees it itself (v12); ring.corners: a refusal too
        release(b, r, "enemy spike gone", refuse=d3 or cn)
        return False
    duel2 = hc["duel2"] or d3 or cn      # line.duel3 and ring.corners run line.duel2's rules (5.2 item 2)
    g = ld.get("g")
    if g is not None:
        if g not in mem.myturrets:
            if duel2:
                return _drop(b, r, "duel2 my spike gone")   # a refusal: the core ends this target (HomeState.duel_done)
            release(b, r, "my spike gone")    # the core names a builder again while the enemy spike stands
            return False
        if duel2 and r - ld["gr"] >= answer.spike_clock(EntityType.SPIKE):
            # v12 line.duel2 (docs/selection-argument-3.md 5.4 item 3): the spike clock (14) has run since my spike went
            # up and the enemy spike still stands: it is being healed or out-hit (P18); let it go, my spike stays (the
            # core takes the target out of its duel alerts for the game: HomeState.duel_done)
            _st(b)["ld_duel2_stop"] = _st(b).get("ld_duel2_stop", 0) + 1
            dl(b.cfg, ct, "line.duel", "out_vision.clocked" if d3 else "in_vision.clocked", "duel_stop", None, b)
            return _drop(b, r, "duel2 clock")
        pos = ct.get_position()
        here = pos.y * W + pos.x
        if mem.dir_between(here, g) >= 0 and not spikes.in_reach(W, here, sp):
            P = Position(g % W, g // W)
            bid = ct.get_tile_building_id(P)
            if bid is not None and ct.get_hp(bid) <= ct.get_max_hp(bid) - homestate.HEAL_HP and ct.can_heal(P):
                ct.heal(P)
                b.did = True
                _st(b)["ld_heals"] += 1
            return True
        sd = spikes.stands(b, g, sp)
        if not sd:
            return _drop(b, r, "no guard stand")
        res = b.go(ct, set(sd), ("ldd", g))
        if res == "nopath":
            return _drop(b, r, "guard nopath")
        return True
    en = mem.enemy_guess(b.core_xy())
    pos = ct.get_position()
    best = None
    others = [s2 for s2 in sp if s2 != T]
    if duel2 and spikes.my_spike_near(mem, T) is not None:
        return _drop(b, r, "duel2 dueled")    # one spike of mine per enemy spike and game (5.4 item 3)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            gx = T % W + dx
            gy = T // W + dy
            if cn and gy * W + gx != ld["spot"]:
                continue                # ring.corners: the corner is the only spot
            if (dx or dy) and 0 <= gx < W and 0 <= gy < b.H:
                gi = gy * W + gx
                if duel2 and spikes.in_reach(W, gi, others):
                    continue            # line.duel2 (5.4 item 1): n_e = 1 only; with n_e >= 2 one healer loses (P18)
                if d3 and _core_vision(b, gx, gy):
                    continue            # line.duel3: its spikes stand out of the core's vision (in it: line.duel2's share)
                if gi not in ld.get("bad", ()) and spikes.spot_ok(b, gi, en):
                    sd = spikes.stands(b, gi, sp)
                    if sd:
                        d = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in sd)
                        if best is None or (d, gi) < best[:2]:
                            best = (d, gi, sd)
    if best is None:
        return _drop(b, r, "no duel spot")
    gi, sd = best[1], best[2]
    pos_i = pos.y * W + pos.x
    if pos_i in sd and not _duel_pay(b, ct):
        return True           # beside the spot, waiting for the titanium (the salvo's share is never touched)
    res = b.go(ct, set(sd), ("ldd", gi))
    if res == "nopath":
        ld.setdefault("bad", set()).add(gi)
        return True                        # another spot next round; none left: "no duel spot"
    if res != "here":
        return True
    if not ct.can_act() or ct.get_global_resources() < ct.get_spike_cost():
        return True
    if b.cfg["chain"]["duel_pay"] and not _duel_pay(b, ct):
        return True
    P = Position(gi % W, gi // W)
    if duel2 and _live_enemy_spikes(b, ct, gi, T) > 0:
        # line.duel2 (5.4 item 1): n_e = 1 checked on what this turn sees, right before the build (my map may not hold
        # an enemy spike placed since; added after the scene games found two placements with n_e = 2)
        ld.setdefault("bad", set()).add(gi)
        return True
    if ct.can_build_spike(P):
        ct.build_spike(P)
        mem.set_building(gi, -1, 6, 1, 0)
        mem.myturrets[gi] = EntityType.SPIKE
        b.did = True
        ld["g"] = gi
        ld["gr"] = r
        _st(b)["ld_duel_spikes"] += 1
        dl(b.cfg, ct, "line.duel", "out_vision.clocked" if d3 else "in_vision.clocked", "duel_spike", (gi % W, gi // W),
           b)
        if d3:
            _st(b)["ld_duel3_spikes"] = _st(b).get("ld_duel3_spikes", 0) + 1
        if cn:
            _st(b)["ld_corner_spikes"] = _st(b).get("ld_corner_spikes", 0) + 1
        if b.logon:
            b.ev("ld duel spike (%d,%d) on (%d,%d)%s ne=%d" % (gi % W, gi // W, T % W, T // W,
                                                              " d3" if d3 else " corner" if cn else "",
                                                              _live_enemy_spikes(b, ct, gi, T) + 1))
        return True
    ld.setdefault("bad", set()).add(gi)    # something stands there that my map does not show
    return True
