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
State on the builder: b.us (None or {"E", "G", "since", "gr", "src", "badg"}), b.us_bad (E -> round its bad mark ends)."""
from fcode import EntityType, Position
import world_econ
import spikes
from run_dlog import dl, p4
from params import HEAL_HP  # noqa: E402

K_SPIKE = 6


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


def _spot(b, ct, E, sp, badg):
    """(G, stands) for my spike beside E: one of mine already there first, else an empty spot with the fewest enemy
    spikes beside it (<= max_ne), not on ore, with a stand out of every known enemy spike's reach; None when none."""
    mem = b.mem
    W = b.W
    H = b.H
    pos = ct.get_position()
    en = mem.enemy_guess(b.core_xy())
    best = None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            gx = E % W + dx
            gy = E // W + dy
            if not (dx or dy) or not (0 <= gx < W and 0 <= gy < H):
                continue
            g = gy * W + gx
            if g in badg:
                continue
            mine = mem.myturrets.get(g) == EntityType.SPIKE
            if not mine:
                if not spikes.spot_ok(b, g, en) or mem.env[g] in (3, 4):
                    continue
                if _n_e(W, g, sp) > _cfg(b)["max_ne"]:
                    continue
            sd = spikes.stands(b, g, sp)
            if not sd:
                continue
            d = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in sd)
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
            b.us_bad[us["E"]] = r + _cfg(b)["bad"]
        p4(b.cfg, ct, b, "unspike end", (us["E"] % b.W, us["E"] // b.W), "why=%s src=%s" % (why, us["src"]))
    b.us = None
    b.path = None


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
            _drop(b, ct, r, "gone", bad=False)
            return False
        G = us.get("G")
        if G is not None and mem.myturrets.get(G) != EntityType.SPIKE:
            _drop(b, ct, r, "mine_lost")
            return False
        if us["gr"] is None and r - us["since"] > cf["wait"]:
            _drop(b, ct, r, "wait")         # not built in time (no way to a stand, or no titanium): back to my work
            return False
        if us["gr"] is not None and r - us["gr"] > cf["clock"]:
            _drop(b, ct, r, "clock")
            return False
    else:
        w = _want(b, ct, r, sp)
        if w is None:
            return False
        us = b.us = {"E": w[0], "G": None, "since": r, "gr": None, "src": w[1], "badg": set()}
        dl(b.cfg, ct, "spike.unspike", "on", "take_" + w[1], (w[0] % W, w[0] // W), b)
        p4(b.cfg, ct, b, "unspike take", (w[0] % W, w[0] // W), "src=%s" % w[1])
    E = us["E"]
    s = _spot(b, ct, E, sp, us["badg"]) if us["G"] is None else None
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
