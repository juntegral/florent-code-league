"""home.guard (v128, docs/build-v128-dovre-a-fable-2026-12-02.md): the core spawns a home guard when an enemy builder
lingers beside it late and no builder of mine is home.

Why: dovre seat A vs Fable Maximus (server v87-v92, 5 games, our core lost r330-r338 while we led on Ti 2,450-2,510 vs
1,930-1,990): Fable's r80 builder crosses the map and stands near my core from r190 ((8,5) r190, (3,5) r200, (7,2) r210,
(5,5) r220), builds barriers (4,3) r197 and (2,4) r199 and the sentinel (4,5) r223 that hits my core from r224, then
sentinels (5,3) r237 / r260 / r286-294, (4,5) r274, (2,5) r311. None of my builders is within Chebyshev 5 of my core
block from r190 to r224 (all four out on lines and ores); the core's own respawn answers only after the first hit
(r225-226). land.intercept (v91) needs a builder of mine that sees the intruder, so it cannot act in that window.

What: from round r_from, the core (vision r^2 36) watches enemy builders within Chebyshev `cheb` of my 2x2 core block.
One that stays within Chebyshev 1 of a tile seen there in the core's previous turn for `stand` turns in a row is an
intruder. When there is an intruder, no builder of mine stands within Chebyshev cheb + 1 of the core block, a worker
number is free, the stock keeps `keep` after the builder's price, fewer than `cap` guards were spawned and `gap` rounds
passed since the last: the core spawns one builder on the free ring tile nearest the intruder (not in reach of an enemy
spike). The guard is an ordinary worker; seat A's land.intercept (r_from 150 in the same MAPCFG cell) makes it spike
beside the lingering intruder the next turns (icpt.py goes before the work branches).
Setting: home.guard = (r_from, cheb, stand, keep, cap, gap[, my core tile: that seat only]) or False.
Marks: DL home.guard see (the first intruder) / spawn (a guard) / full (no free worker number) / hold (a builder of mine
is home); replay: my builder born on a ring tile r >= r_from while my core is at full HP, then my spikes beside the
intruder."""
from fcode import EntityType, Position

import antilau
import comms
import dec_claim
from run_dlog import dl


def init(core, cfg):
    core.hg_cfg = cfg["home"]["guard"]
    core.hg_prev = set()        # intruder tiles seen last core turn
    core.hg_prev_r = -9
    core.hg_run = 0             # consecutive core turns with a lingering intruder
    core.hg_n = 0               # guards spawned
    core.hg_last = -999         # round of the last guard spawn
    core.hg_seen = False
    core.hg_held = False


def _dist(core, x, y):
    """Chebyshev distance from (x, y) to my 2x2 core block."""
    dx = max(core.cx - x, x - core.cx - 1, 0)
    dy = max(core.cy - y, y - core.cy - 1, 0)
    return max(dx, dy)


def core_step(core, ct, r):
    """True when a guard was spawned this turn."""
    cfg = core.hg_cfg
    if not cfg or core.eco:
        return False
    if len(cfg) > 6 and cfg[6] is not None and tuple(cfg[6]) != (core.cx, core.cy):
        return False
    r_from, cheb, stand, keep, cap, gap = cfg[:6]
    if r < r_from:
        return False
    me = ct.get_team()
    foes = set()
    home = 0
    try:
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            d = _dist(core, q.x, q.y)
            if ct.get_team(u) == me:
                if d <= cheb + 1:
                    home += 1
            elif d <= cheb:
                foes.add((q.x, q.y))
    except Exception:
        return False
    prev = core.hg_prev if core.hg_prev_r == r - 1 else set()
    core.hg_prev, core.hg_prev_r = foes, r
    ling = sorted(q for q in foes if any(max(abs(q[0] - o[0]), abs(q[1] - o[1])) <= 1 for o in prev))
    core.hg_run = core.hg_run + 1 if ling else 0
    if not ling or core.hg_run < stand:
        return False
    if not core.hg_seen:
        core.hg_seen = True
        dl(core.cfg, ct, "home.guard", "see", "foe=%d,%d run=%d home=%d" % (ling[0][0], ling[0][1], core.hg_run, home),
           ling[0])
    if home:
        if not core.hg_held:
            core.hg_held = True
            dl(core.cfg, ct, "home.guard", "hold", "home=%d" % home, ling[0])
        return False
    if core.hg_n >= cap or r - core.hg_last < gap:
        return False
    try:
        if ct.get_global_resources() < ct.get_builder_bot_cost() + keep:
            return False
    except Exception:
        return False
    free = [n for n in range(core.n_max) if n not in core.workers]
    if not free:
        dl(core.cfg, ct, "home.guard", "full", "n_max=%d" % core.n_max, ling[0])
        core.hg_last = r
        return False
    num = free[0]
    reach = set()
    try:
        for b in ct.get_nearby_buildings():
            if ct.get_team(b) != me and ct.get_entity_type(b) == EntityType.SPIKE:
                q = ct.get_position(b)
                for ax in (-1, 0, 1):
                    for ay in (-1, 0, 1):
                        reach.add((q.x + ax, q.y + ay))
    except Exception:
        return False
    best = None
    bd = 0
    for dx in range(-1, 3):
        for dy in range(-1, 3):
            if 0 <= dx <= 1 and 0 <= dy <= 1:
                continue
            x, y = core.cx + dx, core.cy + dy
            if x < 0 or y < 0 or x >= core.W or y >= core.H or (x, y) in reach:
                continue
            p = Position(x, y)
            if not ct.can_spawn(p):
                continue
            d = min(abs(x - q[0]) + abs(y - q[1]) for q in ling)
            if best is None or d < bd:
                best, bd = p, d
    if best is None:
        return False
    new_id = ct.spawn_builder(best)
    ct.write_store(comms.S_NEWID, new_id & comms.M32)
    ct.write_store(comms.S_NEWNUM, (num & 63) | dec_claim.core_ring_bits(core) | (antilau.AL_BIT if core.al_on else 0))
    core.newnum = num & 63
    core.workers[num] = {"id": new_id, "last": r + 2, "idle": -1, "born": r}
    dec_claim.core_worker_new(core, num, r)
    core.n_spawned += 1
    core.last_spawn = r
    core.hg_n += 1
    core.hg_last = r
    dl(core.cfg, ct, "home.guard", "spawn", "n=%d at=%d,%d foe=%d,%d ti=%d k=%d" % (
        num, best.x, best.y, ling[0][0], ling[0][1], ct.get_global_resources(), core.hg_n), (best.x, best.y))
    return True
