"""spike.unspike (v34e, docs/build-v34e-2026-11-29.md): a builder removes a known enemy spike that blocks its work or stands
near my core, by building a spike of mine beside it from a stand out of every known enemy spike's reach and healing that
spike while the enemy one stands.

Mechanism (rule facts: rules/register.jsonl R-SPK-01, R-SPK-03, R-HEAL-01; docs/florent-docs.md:1708, :1028): a spike
strikes its 8 neighbours every 4 rounds for 12; on a tile without an enemy bot it hits the enemy building there, so the
enemy spike and mine hit each other (40 HP each: 4 strikes). A builder heals +4 HP a turn for 1 Ti on an orthogonal tile:
16 HP per 4 rounds against 12 (one enemy spike beside mine) or 24 (two), so mine outlasts the enemy one, and the healer
stands at Chebyshev 2 from the enemy spike, out of its reach. Why (experiments/2026-11-29-v34e/README.md): of 75 builders
of ours killed by spikes in the v32 server losses, 66 walked into the reach of a spike that already stood (most for 70+
rounds) and stayed to build a conveyor or heal; 44 of the 75 died to 9 spikes that each killed more than one.

Sources of a target (an enemy spike E in my memory, not held bad):
  job   the next conveyor / harvester tile of my task is in E's reach (a conveyor there dies in two strikes)
  ld    the tile of the home alert I answer (rebuild / relink, not a duel) is in E's reach
  zone  E stands within `radius` (Chebyshev) of my core block, and no friendly builder I see is nearer to E
  trunk (unspike.trunk Z > 0, v106; checked first) E stands on or beside a cut trunk tile (b.us_cut: a tile where my
        conveyor / splitter was lost within Chebyshev Z of my core block, not laid again), and no friendly builder I see
        is nearer to E. Its bad mark is unspike.wait rounds, not unspike.bad. When E is gone the builder re-lays the cut
        conveyors beside E (b.us_relay), each in its old facing, a tile with a feeder first (relay()).
State on the builder: b.us (None or {"E", "G", "since", "gr", "src", "badg"}), b.us_bad (E -> round its bad mark ends)."""
from fcode import EntityType, Position
import world_econ
import spikes
import reconnect
from run_dlog import dl, p4
from params import HEAL_HP  # noqa: E402

K_SPIKE = 6
from mapmem import DIRS, K_CONV, K_HARV, K_SPLIT  # noqa: E402  (bdir = DIRS index + 1)
CUT_AGE = 300       # unspike.trunk: a cut tile not laid again within this many rounds is forgotten (the line moved on)
RELAY_CLOCK = 60    # unspike.trunk: rounds after the target went within which the re-lay is tried


def note_lost(b, r):
    """unspike.trunk (v106): my conveyors / splitters in this turn's mem.lost within Chebyshev Z of my core block -> b.us_cut."""
    Z = _cfg(b)["trunk"]
    c = b.core_xy()
    if not Z or c is None:
        return
    W = b.W
    mem = b.mem
    for k, tm, i in mem.lost:
        if tm == 1 and k in (K_CONV, K_SPLIT) and spikes.cheb_block(i % W, i // W, c) <= Z:
            b.us_cut[i] = (r, mem.lost_cd.get(i, 0) if k == K_CONV else 0)


def _cut_now(b, r):
    """b.us_cut without the tiles laid again (a building of mine there) or older than CUT_AGE."""
    mem = b.mem
    cut = b.us_cut
    for t in [t for t, v in cut.items() if r - v[0] > CUT_AGE or (mem.bteam[t] == 1 and mem.bkind[t] in (K_CONV, K_SPLIT))]:
        del cut[t]
    return cut


def _cfg(b):
    return b.cfg["unspike"]


def _n_e(W, g, sp):
    x = g % W
    y = g // W
    return sum(1 for t in sp if abs(t % W - x) <= 1 and abs(t // W - y) <= 1)


def _reach_of(W, i, sp):
    x = i % W
    y = i // W
    return [t for t in sp if abs(t % W - x) <= 1 and abs(t // W - y) <= 1]


def _nearest_friend_closer(b, ct, E):
    """True when a friendly builder I see is nearer (Manhattan) to E than I am (ties by id)."""
    me = ct.get_team()
    myid = ct.get_id()
    W = b.W
    pos = ct.get_position()
    ex = E % W
    ey = E // W
    md = abs(pos.x - ex) + abs(pos.y - ey)
    try:
        for u in ct.get_nearby_units():
            if u == myid or ct.get_team(u) != me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            p = ct.get_position(u)
            d = abs(p.x - ex) + abs(p.y - ey)
            if d < md or (d == md and u < myid):
                return True
    except Exception:
        return False
    return False


def _want(b, ct, r, sp):
    """(E, src) for a new target, or None."""
    mem = b.mem
    W = b.W
    bad = b.us_bad
    ok = [t for t in sp if bad.get(t, -1) < r]
    if not ok:
        return None
    if _cfg(b)["trunk"] and b.us_cut:
        cut = _cut_now(b, r)
        if cut:
            tr = [e for e in ok if any(abs(e % W - t % W) <= 1 and abs(e // W - t // W) <= 1 for t in cut)]
            if tr:
                pos = ct.get_position()
                tr.sort(key=lambda e: (abs(e % W - pos.x) + abs(e // W - pos.y), e))
                for E in tr:
                    if not _nearest_friend_closer(b, ct, E):
                        return E, "trunk"
    t = b.task
    if t is not None and t.get("jobs"):
        job = t["jobs"][0]
        if job[0] in ("c", "h"):
            hit = _reach_of(W, job[1], ok)
            if hit:
                return min(hit), "job"
    ld = b.ld
    if ld is not None and ld.get("g") is None:
        T = ld.get("T")
        if T is not None and T not in sp:
            hit = _reach_of(W, T, ok)
            if hit:
                return min(hit), "ld"
    c = b.core_xy()
    if c is None:
        return None
    rad = _cfg(b)["radius"]
    zone = [e for e in ok if spikes.cheb_block(e % W, e // W, c) <= rad]
    if not zone:
        return None
    pos = ct.get_position()
    zone.sort(key=lambda e: (abs(e % W - pos.x) + abs(e // W - pos.y), e))
    for E in zone[:3]:
        if not _nearest_friend_closer(b, ct, E):
            return E, "zone"
    return None


def healers(b, ct, E):
    """unspike.trunk (v106, the fortified post): tiles of enemy builders I see within Chebyshev 1 of enemy spike E. A builder
    orthogonally beside a spike heals it +4 a round (R-HEAL-01) and my spike strikes it only 3 a round (12 per 4, R-SPK-01),
    so a healed spike outlives one spike of mine; a spike of mine beside the builder strikes the builder first on its tile
    (R-SPK-03: the bot takes the hit), 40 HP in 4 strikes. User observation 6ffd100a g6 hallands B: a Clankers builder
    parked on (23,26) against a wall, its spikes on the other three sides, r53-r102."""
    W = b.W
    ex = E % W
    ey = E // W
    out = []
    try:
        me = ct.get_team()
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            p = ct.get_position(u)
            if abs(p.x - ex) <= 1 and abs(p.y - ey) <= 1:
                out.append(p.y * W + p.x)
    except Exception:
        return []
    return out


def _spot(b, ct, E, sp, badg, heal=()):
    """(G, stands) for my spike beside E: one of mine already there first, else an empty spot with the fewest enemy
    spikes beside it (<= max_ne), not on ore, with a stand out of every known enemy spike's reach; None when none.
    heal (unspike.trunk, v106): enemy builder tiles beside E; then the spots beside those builders count too, and a spot
    beside a builder comes first (it strikes the healer, healers())."""
    mem = b.mem
    W = b.W
    H = b.H
    pos = ct.get_position()
    en = mem.enemy_guess(b.core_xy())
    best = None
    cand = set()
    for c in (E,) + tuple(heal):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                gx = c % W + dx
                gy = c // W + dy
                if (dx or dy) and 0 <= gx < W and 0 <= gy < H:
                    cand.add((dx, dy, gx, gy) if c == E else (9, 9, gx, gy))
    seen = set()
    for dx, dy, gx, gy in sorted(cand, key=lambda t: (t[3], t[2], t[0], t[1])):
        g = gy * W + gx
        if g not in seen:
            seen.add(g)
            if g in badg or g in heal or g == E:
                continue
            mine = mem.myturrets.get(g) == EntityType.SPIKE
            if not mine:
                if not spikes.spot_ok(b, g, en) or mem.env[g] in (3, 4):
                    continue
                if _n_e(W, g, sp) > _cfg(b)["max_ne"]:
                    continue
                if reconnect.seals(b, ct, g):
                    continue            # reconnect.seal (v135): my spike here would shut a builder's walk near my core
            sd = spikes.stands(b, g, sp)
            if not sd:
                continue
            d = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in sd)
            if heal:
                hh = 0 if any(abs(g % W - h % W) <= 1 and abs(g // W - h // W) <= 1 for h in heal) else 1
                key = (hh, 0 if mine else 1, _n_e(W, g, sp), d, g)
            else:
                key = (0 if mine else 1, _n_e(W, g, sp), d, g)
            if best is None or key < best[0]:
                best = (key, g, sd)
    if best is None:
        return None
    return best[1], best[2]


def _drop(b, ct, r, why, bad=True):
    us = b.us
    if us is not None:
        if bad:
            b.us_bad[us["E"]] = r + (_cfg(b)["wait"] if us["src"] == "trunk" else _cfg(b)["bad"])
        p4(b.cfg, ct, b, "unspike end", (us["E"] % b.W, us["E"] // b.W), "why=%s src=%s" % (why, us["src"]))
    b.us = None
    b.path = None


def _finish(b, ct, r, us, why):
    """unspike.finish (v136): True when the target E is in my sight with at most `hp` HP and this target was finished fewer
    than `tries` times (each True counts one)."""
    fin = _cfg(b)["finish"]
    if not fin or us.get("fin", 0) >= fin[1]:
        return False
    W = b.W
    E = us["E"]
    P = Position(E % W, E // W)
    try:
        if not ct.is_in_vision(P):
            return False
        bid = ct.get_tile_building_id(P)
        if bid is None or ct.get_team(bid) == ct.get_team():
            return False
        hp = ct.get_hp(bid)
    except Exception:
        return False
    if hp > fin[0]:
        return False
    try:
        # winning the heal race: no enemy builder on an orthogonal neighbour of the target (the only tiles it is healed
        # from, R-HEAL-01) in my sight; with one there a heal +4 a round outruns my spike's 3 a round
        me = ct.get_team()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            Q = Position(P.x + dx, P.y + dy)
            if 0 <= Q.x < b.W and 0 <= Q.y < b.H and ct.is_in_vision(Q):
                u = ct.get_tile_builder_bot_id(Q)
                if u is not None and ct.get_team(u) != me:
                    return False
    except Exception:
        return False
    us["fin"] = us.get("fin", 0) + 1
    dl(b.cfg, ct, "spike.duel", "finish", "%s hp=%d n=%d" % (why, hp, us["fin"]), (P.x, P.y), b)
    return True


def step(b, ct, r):
    """The unspike branch (after emergency, before the home alert). True: it took this turn."""
    mem = b.mem
    W = b.W
    sp = spikes.enemy_spikes(mem)
    us = b.us
    cf = _cfg(b)
    if us is not None:
        E = us["E"]
        if E not in sp:
            dl(b.cfg, ct, "spike.unspike", "on", "gone", (E % W, E // W), b)
            if us["src"] == "trunk":
                tiles = [t for t in b.us_cut if abs(E % W - t % W) <= 1 and abs(E // W - t // W) <= 1]
                if tiles:
                    b.us_relay = {"E": E, "r": r, "tiles": tiles}
            _drop(b, ct, r, "gone", bad=False)
            return False
        G = us.get("G")
        if G is not None and mem.myturrets.get(G) != EntityType.SPIKE:
            if not _finish(b, ct, r, us, "lost"):
                _drop(b, ct, r, "mine_lost")
                return False
            us["G"] = None              # unspike.finish (v136): build my spike beside it again, the target is nearly dead
            us["gr"] = None
            us["since"] = r
        if us["gr"] is None and r - us["since"] > cf["wait"]:
            _drop(b, ct, r, "wait")         # not built in time (no way to a stand, or no titanium): back to my work
            return False
        if us["gr"] is not None and r - us["gr"] > cf["clock"]:
            if not _finish(b, ct, r, us, "clock"):
                _drop(b, ct, r, "clock")
                return False
            us["gr"] = r                # unspike.finish (v136): keep healing my spike, the target is nearly dead
    else:
        if b.us_relay is not None and relay(b, ct, r, sp):
            return True
        w = _want(b, ct, r, sp)
        if w is None:
            return False
        us = b.us = {"E": w[0], "G": None, "since": r, "gr": None, "src": w[1], "badg": set()}
        dl(b.cfg, ct, "spike.unspike", "on", "take_" + w[1], (w[0] % W, w[0] // W), b)
        if w[1] == "trunk":
            dl(b.cfg, ct, "spike.unspike", "trunk", "take", (w[0] % W, w[0] // W), b)
        p4(b.cfg, ct, b, "unspike take", (w[0] % W, w[0] // W), "src=%s" % w[1])
    E = us["E"]
    heal = ()
    if us["src"] == "trunk":
        heal = tuple(healers(b, ct, E))
        G0 = us["G"]
        if heal and G0 is not None and us["gr"] is not None and r - us["gr"] >= 8 and not us.get("re") and \
                not any(abs(G0 % W - h % W) <= 1 and abs(G0 // W - h // W) <= 1 for h in heal):
            # the fortified post: my spike has struck twice and E stands, healed by a builder my spike does not reach:
            # one more spike of mine, beside that builder (once per target)
            us["re"] = True
            s2 = _spot(b, ct, E, sp, us["badg"] | {G0}, heal)
            if s2 is not None and any(abs(s2[0] % W - h % W) <= 1 and abs(s2[0] // W - h // W) <= 1 for h in heal):
                us["G"] = None
                us["gr"] = None
                us["since"] = r
                us["badg"].add(G0)
    s = _spot(b, ct, E, sp, us["badg"], heal) if us["G"] is None else None
    if us["G"] is None:
        if s is None:
            _drop(b, ct, r, "no_spot")
            return False
        G, sd = s
        if mem.myturrets.get(G) == EntityType.SPIKE:
            us["G"] = G             # a spike of mine already beside E (a duel's, or an earlier one): heal it
            us["gr"] = r
    else:
        G = us["G"]
        sd = spikes.stands(b, G, sp)
        if not sd:
            _drop(b, ct, r, "no_stand")
            return False
    res = b.go(ct, set(sd), ("us", G))
    if res == "nopath":
        if us["G"] is None:
            us["badg"].add(G)
            return True
        _drop(b, ct, r, "nopath")
        return False
    if res != "here":
        return True
    if not ct.can_act():
        return True
    P = Position(G % W, G // W)
    if us["G"] is None:
        if ct.get_global_resources() < ct.get_spike_cost() + cf["reserve"]:
            return True             # beside the spot, waiting for the titanium (the clock runs)
        c = b.core_xy() if us["src"] == "job" else None
        if c is not None and (E % W - c[0]) ** 2 + (E // W - c[1]) ** 2 > b.cfg["defense"]["rush_r2"] and \
                world_econ.hold(b, ct, "unspike", ct.get_spike_cost()):
            return True             # lam.hold_all (v85): a work-blocking enemy spike away from my core is not the answer
        if ct.can_build_spike(P):
            ct.build_spike(P)
            mem.set_building(G, -1, K_SPIKE, 1, 0)
            mem.myturrets[G] = EntityType.SPIKE
            b.did = True
            us["G"] = G
            us["gr"] = r
            b.stats["us_spikes"] = b.stats.get("us_spikes", 0) + 1
            dl(b.cfg, ct, "spike.unspike", "on", "build", (P.x, P.y), b)
            if heal and any(abs(G % W - h % W) <= 1 and abs(G // W - h // W) <= 1 for h in heal):
                dl(b.cfg, ct, "spike.unspike", "trunk", "healer", (P.x, P.y), b)
            p4(b.cfg, ct, b, "unspike build", (P.x, P.y), "E=%d,%d src=%s" % (E % W, E // W, us["src"]))
        else:
            us["badg"].add(G)
        return True
    try:
        bid = ct.get_tile_building_id(P)
        if bid is not None and ct.get_hp(bid) <= ct.get_max_hp(bid) - HEAL_HP and ct.can_heal(P):
            ct.heal(P)
            b.did = True
            b.stats["us_heals"] = b.stats.get("us_heals", 0) + 1
    except Exception:
        pass
    return True


def _fed(b, T, todo):
    """unspike.trunk relay: a conveyor of mine facing T, a harvester of mine beside T, or another tile still to re-lay
    facing T stands upstream of T (my map)."""
    mem = b.mem
    for v, dd in mem.nbrs(T):
        if mem.bteam[v] == 1 and mem.bkind[v] == K_HARV:
            return True
        if mem.bteam[v] == 1 and mem.bkind[v] == K_CONV and mem.bdir[v] > 0 and mem.step(v, mem.bdir[v] - 1) == T:
            return True
        if v in todo and b.us_cut.get(v, (0, 0))[1] > 0 and mem.step(v, b.us_cut[v][1] - 1) == T:
            return True
    return False


def relay(b, ct, r, sp):
    """unspike.trunk (v106): re-lay the cut conveyors beside the trunk target that went (b.us_relay), in their old facing,
    from an orthogonal stand; a tile with a feeder first. True: it took this turn. Ends (b.us_relay None): every tile laid,
    taken, still beside an enemy spike, without a feeder, or RELAY_CLOCK rounds passed."""
    mem = b.mem
    W = b.W
    rl = b.us_relay
    if r - rl["r"] > RELAY_CLOCK:
        b.us_relay = None
        return False
    todo = []
    for T in rl["tiles"]:
        v = b.us_cut.get(T)
        if v is None or v[1] <= 0 or mem.bkind[T] != 0:
            continue
        if any(abs(e % W - T % W) <= 1 and abs(e // W - T // W) <= 1 for e in sp):
            continue
        todo.append(T)
    pick = [T for T in todo if _fed(b, T, todo)]
    if not pick:
        b.us_relay = None
        return False
    rl["tiles"] = todo
    if ct.get_global_resources() < ct.get_conveyor_cost():
        return False                # back to my work until the titanium is there (the clock runs)
    pos = ct.get_position()
    me = pos.y * W + pos.x
    T = pick[0]
    if mem.dir_between(me, T) < 0:
        st = [v for v, d in mem.nbrs(T) if b.standable(v) and v not in mem.mines and not spikes.in_reach(W, v, sp)]
        if not st:
            rl["tiles"] = [t for t in todo if t != T]
            return False
        res = b.go(ct, set(st), ("usr", T))
        if res == "nopath":
            rl["tiles"] = [t for t in todo if t != T]
            return False
        if res != "here":
            return True
        pos = ct.get_position()
        me = pos.y * W + pos.x
        if mem.dir_between(me, T) < 0:
            return True
    if not ct.can_act():
        return True
    d = b.us_cut[T][1]
    P = Position(T % W, T // W)
    if ct.can_build_conveyor(P, DIRS[d - 1]):
        ct.build_conveyor(P, DIRS[d - 1])
        mem.set_building(T, -1, K_CONV, 1, d)
        b.did = True
        b.us_cut.pop(T, None)
        b.stats["us_relay"] = b.stats.get("us_relay", 0) + 1
        dl(b.cfg, ct, "spike.unspike", "relay", "conv", (P.x, P.y), b)
        p4(b.cfg, ct, b, "unspike relay", (P.x, P.y), "d=%d lost_r=%d" % (d, r - rl["r"]))
        rl["tiles"] = [t for t in todo if t != T]
        return True
    rl["tiles"] = [t for t in todo if t != T]
    return False
