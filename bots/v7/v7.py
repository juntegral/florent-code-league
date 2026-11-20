"""The three v7 switches, builder side (experiments/2026-11-20-v7-diag/diagnosis.md). Rule facts (rules/register.jsonl):
a builder attack does 2 damage to an enemy building for 2 Ti (R-ATK-02, R-SCALE-03); a heal gives +4 HP to my entities
on one orthogonal tile for 1 Ti (R-HEAL-01); a spike of mine strikes its 8 neighbours every 4 rounds for 12 (R-SPK-01);
no spike on the enemy core's 4x4 block (R-SPK-02); a building on a tile where my bot stands is not hit by an enemy spike
(R-SPK-03, used only by the repair path's choice of tiles)."""
from fcode import EntityType, Position

import comms
from mapmem import K_CONV, K_TUR

TURRETS = (EntityType.SENTINEL, EntityType.GUNNER)


def cheb_core(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def spike_reach(b):
    """Tiles in reach of a known enemy spike (8 neighbours, R-SPK-01)."""
    mem = b.mem
    W = b.W
    out = set()
    for t, (et, dr) in mem.eturrets.items():
        if et == EntityType.SPIKE:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    x = t % W + dx
                    y = t // W + dy
                    if 0 <= x < W and 0 <= y < b.H:
                        out.add(y * W + x)
    return out


def audit(b, ct, r):
    """econ.audit (titanium) and c4.chain_repair (Voltium): every `every` rounds an idle builder reports one of my
    harvesters that no longer reaches the core (no connected conveyor beside it, Builder.delivered) with R_REOPEN
    (stamp 7 = a rebuild report); Voltium first. The core opens a closed ore again at most once per gap rounds."""
    ton = b.cfg["audit"]["on"]
    von = b.cfg["repair"]["on"]
    if not (ton or von) or b.num is None:
        return
    rc = b.cfg["repair"]
    if (r + b.num) % rc["every"] or ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"] // 2:
        return
    mem = b.mem
    cands = []
    for h in mem.harv:
        volt = mem.env[h] == 4
        if (volt and not von) or (not volt and not ton):
            continue
        if r - b.repaired.get(h, -1000) < rc["gap"] or b.delivered(h, r):
            continue
        cands.append((0 if volt else 1, b.dist_core(h), h))
    if not cands:
        return
    k, d, h = min(cands)
    b.repaired[h] = r
    b.queue.append({"typ": comms.R_REOPEN, "x": h % b.W, "y": h // b.W, "sent": 0, "k": 7})
    b.stats["repair_reports"] += 1
    b.ev("audit: reopen (%d,%d)" % (h % b.W, h // b.W))


def adjacent_stand(b, t):
    mem = b.mem
    return set(v for v, d in mem.nbrs(t) if b.standable(v) and v not in mem.mines)


def act_on(b, ct, t, key, act):
    """Walk to an orthogonal neighbour of tile t and do act(Position) there. True when the turn was used."""
    stand = adjacent_stand(b, t)
    if not stand:
        return False
    res = b.go(ct, stand, key)
    if res == "nopath":
        return False
    if res == "here":
        act(Position(t % b.W, t // b.W))
    return True


def entrance_guard(b, ct, r):
    """econ.audit: an enemy building within entrance_r of my core block is attacked until it is gone (the Lorem Ipsum
    builder put barriers on my entrance tiles, diagnosis.md 1); my conveyor on an entrance tile that is being worn
    down is healed. Builders within 10 of the core only."""
    ac = b.cfg["audit"]
    if not ac["on"] or b.eco:
        return False
    c = b.core_xy()
    if c is None:
        return False
    mem = b.mem
    W = b.W
    pos = ct.get_position()
    if b.dist_core(pos.y * W + pos.x) > 10:
        return False
    best = None
    for i in range(max(0, (c[1] - ac["entrance_r"])) * W, min(mem.N, (c[1] + 2 + ac["entrance_r"]) * W)):
        if mem.bteam[i] != 2 or mem.bkind[i] in (0, K_TUR):
            continue
        x = i % W
        y = i // W
        if cheb_core(x, y, c) > ac["entrance_r"]:
            continue
        d = abs(x - pos.x) + abs(y - pos.y)
        if best is None or d < best[0]:
            best = (d, i)
    if best is not None and ct.get_global_resources() >= 2:
        t = best[1]

        def hit(P):
            if ct.can_fire(P):
                ct.fire(P)
                b.did = True
                b.stats["entrance_hits"] += 1
        return act_on(b, ct, t, ("ent", t), hit)
    # my entrance conveyors being worn down: heal (4 per Ti against 2 per enemy hit)
    for (x, y) in comms.entrance_tiles(c[0], c[1]):
        if not (0 <= x < W and 0 <= y < b.H):
            continue
        i = y * W + x
        if mem.bteam[i] != 1 or mem.bkind[i] != K_CONV:
            continue
        P = Position(x, y)
        if not ct.is_in_vision(P):
            continue
        bid = ct.get_tile_building_id(P)
        if bid is None or ct.get_hp(bid) >= ct.get_max_hp(bid):
            continue

        def heal(Q):
            if ct.can_heal(Q):
                ct.heal(Q)
                b.did = True
                b.stats["entrance_heals"] += 1
        return act_on(b, ct, i, ("enth", i), heal)
    return False


def rush_defense(b, ct, r):
    """core.rush_defense: an enemy sentinel or gunner within `reach` of my core block (the Flotte sentinel stood 4 tiles
    out, diagnosis.md 2) is attacked by every home builder within `pull` tiles; the first one there puts a spike of
    mine beside it when titanium allows. A builder next to my hurt core heals it first."""
    rc = b.cfg["rush"]
    if not rc["on"] or b.eco:
        return False
    c = b.core_xy()
    if c is None:
        return False
    mem = b.mem
    W = b.W
    pos = ct.get_position()
    here = pos.y * W + pos.x
    th = [t for t, (et, dr) in mem.eturrets.items() if et in TURRETS and cheb_core(t % W, t // W, c) <= rc["reach"]
          and abs(t % W - pos.x) + abs(t // W - pos.y) <= rc["pull"]]
    if not th:
        b.rush_t = None
        return False
    if b.head[8]:
        for v, d in mem.nbrs(here):
            if v in set(b.footprint()):
                P = Position(v % W, v // W)
                if ct.can_heal(P):
                    ct.heal(P)
                    b.did = True
                    return True
    t = b.rush_t if b.rush_t in th else min(th, key=lambda t: (abs(t % W - pos.x) + abs(t // W - pos.y), t))
    b.rush_t = t
    tx = t % W
    ty = t // W
    if rc["spike"] and not any(et == EntityType.SPIKE and abs(g % W - tx) <= 1 and abs(g // W - ty) <= 1
                               for g, et in mem.myturrets.items()) \
            and ct.get_global_resources() >= ct.get_spike_cost():
        # a spike of mine on a free tile beside the turret that I stand next to
        for v, d in mem.nbrs(here):
            if abs(v % W - tx) <= 1 and abs(v // W - ty) <= 1 and mem.bkind[v] == 0 and mem.env[v] in (1, 3, 4) \
                    and v not in mem.mines:
                P = Position(v % W, v // W)
                if ct.can_build_spike(P):
                    ct.build_spike(P)
                    mem.set_building(v, -1, 6, 1, 0)
                    mem.myturrets[v] = EntityType.SPIKE
                    b.did = True
                    b.stats["rush_spikes"] += 1
                    b.ev("rush spike at (%d,%d) on (%d,%d)" % (P.x, P.y, tx, ty))
                    return True

    def hit(P):
        if ct.get_global_resources() >= 2 and ct.can_fire(P):
            ct.fire(P)
            b.did = True
            b.stats["rush_hits"] += 1
    return act_on(b, ct, t, ("rush", t), hit)
