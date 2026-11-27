"""Anti-turret defence (docs/strategy-v2.md da-4 step 3): a home builder answers an enemy sentinel or gunner near my
core, or an enemy turret touching my buildings, with a gunner whose line reaches it (3 tiles straight, 2 diagonal:
R-TUR-02). A gunner's line stops at the first building or bot (R-GUN-01), so the tiles between must be empty.
Gunners fire from the shared ammo (doc:1074); with too little ammo, or no gunner tile, a spike goes beside the turret
(a spike hits the 8 tiles around it, R-SPK-01), but not beside a spike: it would hit back.

v12 diagnosis 1 (docs/selection-argument-3.md 5.5 item 1): every way out of defend() adds one to b.stats["def_<why>"]
(behaviour unchanged; the stats reach the report lines only with debug.report, and with debug.log each way out is also
an event "defx <why> (x,y)" naming the target it was about):
  unknown  this builder knows no enemy turret at all
  none     it knows some, but none it should answer (threats() empty)
  far      the builder is farther from the core than heal_radius + 6 (defend.py's own gate; not in the design's list of
           eight, added because it is a way out of the same function)
  covered  every threat counts as covered
  unpaid   no gunner (or none possible) and titanium < spike cost + 20
  spiketgt the target is an enemy spike and no gunner is used (defend never puts a spike beside a spike)
  nospot   paid, but no free tile beside the target (and no gunner tile)
  nostand  spots, but none has a standable neighbour
  unreach  standable neighbours, but none within the walking search (walk_dist, 400 tiles)
  nopath   b.go answered nopath
  going_<res>  walking to the stand tile; res is b.go's answer (moved, wait, blocked)
  cannot   arrived, but the build call was not possible this turn
  built    a gunner or spike was built"""
from fcode import EntityType, Position

import world_threat
from mapmem import K_CONV, K_CORE, K_HARV
from nav import walk_bfs
from params import D8
from run_dlog import dl


def threats(b):
    """Enemy turrets this builder should answer: sentinels/gunners within turret_r2 of my core, and any enemy turret
    touching one of my conveyors, harvesters or my core."""
    mem = b.mem
    W = b.W
    dc = b.cfg["defense"]
    c = b.core_xy()
    out = []
    for t, (et, dr) in mem.eturrets.items():
        x = t % W
        y = t // W
        near = c is not None and (x - c[0]) ** 2 + (y - c[1]) ** 2 <= dc["turret_r2"]
        touch = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx = x + dx
                ny = y + dy
                if 0 <= nx < W and 0 <= ny < b.H:
                    j = ny * W + nx
                    if mem.bteam[j] == 1 and mem.bkind[j] in (K_CONV, K_HARV, K_CORE):
                        touch = True
        if (near and et in (EntityType.SENTINEL, EntityType.GUNNER)) or touch:
            out.append((t, et))
    return out


def covered(mem, t):
    """Is one of my gunners already lined up on tile t?"""
    W = mem.W
    tx = t % W
    ty = t // W
    for g, et in mem.myturrets.items():
        if et == EntityType.SPIKE and abs(tx - g % W) <= 1 and abs(ty - g // W) <= 1:
            return True
        if et != EntityType.GUNNER:
            continue
        dx = tx - g % W
        dy = ty - g // W
        if (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and max(abs(dx), abs(dy)) <= (3 if dx == 0 or dy == 0 else 2):
            return True
    return False


def covered_by(mem, g, t):
    W = mem.W
    dx = t % W - g % W
    dy = t // W - g // W
    return (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and max(abs(dx), abs(dy)) <= (3 if dx == 0 or dy == 0 else 2)


def gunner_spots(b, t, et):
    mem = b.mem
    W = b.W
    tx = t % W
    ty = t // W
    out = []
    for dx, dy, dr in D8:
        reach = 3 if (dx == 0 or dy == 0) else 2
        kmin = 2 if et == EntityType.SPIKE else 1
        for k in range(kmin, reach + 1):
            gx = tx - k * dx
            gy = ty - k * dy
            if not (0 <= gx < W and 0 <= gy < b.H):
                break
            gi = gy * W + gx
            clear = True
            for m in range(1, k):
                j = (gy + m * dy) * W + gx + m * dx
                if mem.bkind[j] != 0 or mem.env[j] == 2:
                    clear = False
                    break
            if not clear:
                break
            if mem.env[gi] in (2, 5) or mem.bkind[gi] != 0 or gi in mem.mines:
                continue
            if mem.danger is not None and mem.danger[gi] >= b.cfg["defense"]["spike_cost"]:
                continue
            out.append((gi, dr))
    return out


def core_sentinel(b, ct, th):
    """defense.sentinel_first (hypotheses 2026-11-25 A4 + C5): the enemy sentinel among the threats th whose firing line
    (world_threat lines: the engine's raw pattern, R-TUR-02; not stopped by walls or buildings, R-SEN-03) covers a tile
    of my core, nearest first (th's order); None when none does or its facing is unknown."""
    thm = world_threat.threat(b.mem, ct)
    fp = b.footprint()
    for t, et in th:
        if et != EntityType.SENTINEL:
            continue
        m = thm.lines.get(t)
        if m and any(world_threat.has(m, i) for i in fp):
            return t, thm
    return None


def walk_dist(b, pos, cap):
    """Breadth-first walking distances from pos over tiles a builder can stand on (at most cap tiles)."""
    from collections import deque
    mem = b.mem
    la = mem.lau_adj                # nav.launcher (argument 12 12.10 C3-5): not beside a known enemy launcher (empty: off)
    s0 = pos.y * b.W + pos.x
    dist = {s0: 0}
    dq = deque([s0])
    while dq and len(dist) < cap:
        u = dq.popleft()
        for v, d in mem.nbrs(u):
            if v not in dist and b.standable(v) and v not in mem.mines and v not in la:
                dist[v] = dist[u] + 1
                dq.append(v)
    return dist


def _spots(b, ct, t, et, use_gunner, ti):
    """The candidate spots (gunner tiles lined up on t, else spike tiles beside it when the stock pays) of target t:
    [(tile, gunner direction or None, "g" | "s")]."""
    mem = b.mem
    spots = []
    if use_gunner:
        spots = [(g, dr, "g") for g, dr in gunner_spots(b, t, et)]
    # only when the stock pays for it: a builder waiting here would starve the economy that pays for it
    if not spots and et != EntityType.SPIKE and ti >= ct.get_spike_cost() + 20:
        W = b.W
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                gx = t % W + dx
                gy = t // W + dy
                if (dx or dy) and 0 <= gx < W and 0 <= gy < b.H:
                    gi = gy * W + gx
                    if mem.env[gi] not in (2, 5) and mem.bkind[gi] == 0 and gi not in mem.mines:
                        spots.append((gi, None, "s"))
    return spots


def _pick(b, pos, spots, keep, lr, dist_box):
    """The spot to walk to: the kept one (keep = b.def_target) while it is a candidate with a stand tile, else the nearest
    by walking. lr: the enemy firing tiles the stand tiles must avoid (defense.sentinel_first's C5), or None. dist_box
    holds the walking distances, computed at most once a turn. Returns (best (g, dr, kind, stand) or None, any_stand).
    No state changes: the switch's decision log also calls it for the base's pick."""
    mem = b.mem
    best = None
    if keep is not None:
        for g, dr, kind in spots:
            if g == keep[0] and kind == keep[2]:
                stand = list(b.narrow(set(v for v, dd in mem.nbrs(g) if b.standable(v) and v not in mem.mines)))
                if lr is not None:
                    stand = [v for v in stand if not world_threat.has(lr, v)]
                if stand:
                    best = (g, dr, kind, stand)
    anystand = best is not None
    if best is None:
        if dist_box[0] is None:
            dist_box[0] = walk_dist(b, pos, 400)
        dist = dist_box[0]
        bd = 0
        for g, dr, kind in spots:
            stand = list(b.narrow(set(v for v, dd in mem.nbrs(g) if b.standable(v) and v not in mem.mines)))
            if lr is not None:
                stand = [v for v in stand if not world_threat.has(lr, v)]   # C5: the builder off the lines
            if stand:
                anystand = True
            ds = [dist[v] for v in stand if dist.get(v) is not None]
            if not ds:
                continue
            d = min(ds)
            if best is None or d < bd:
                best = (g, dr, kind, stand)
                bd = d
    return best, anystand


def _walk_differs(b, ct, pos, g, mine, base):
    """Same spot g, stand tiles mine (the switch's, a subset of base): does this turn's walk differ? Builder.go_inner
    (builder.py) answers "here" on a goal tile; else it keeps its path while the key ("def", g) is the same, the path is
    non-empty, younger than 8 steps and starts next to the builder (the goals are not read then: the same step); else it
    plans walk_bfs(mem, here, goals, tmpb) again. Past the CPU soft budget it walks the simple way, not worked out here:
    counted as differing (the log errs towards marking a turn). No state changes."""
    mem = b.mem
    i = pos.y * b.W + pos.x
    if (i in mine) != (i in base):
        return True
    if i in mine:
        return False
    path = b.path
    if b.path_key == ("def", g) and path and b.path_age < 8 and mem.dir_between(i, path[0]) >= 0:
        return False
    if ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"]:
        return True
    r = ct.get_current_round()
    tmp = set(k for k, v in b.tmpb.items() if v > r) if b.tmpb else set()
    return walk_bfs(mem, i, set(mine), tmp) != walk_bfs(mem, i, set(base), tmp)


def _sf_changed(b, pos, t, best, t0, use_gunner, ti, ct, keep, dist_box):
    """defense.sentinel_first's decision log (A4 build fix, docs/build-a4-2026-11-25.md): what the switch changed in this
    turn's choice against what the base (the switch off: nearest threat t0, every spot and stand tile) would pick from the
    same state. Returns None when the choices are the same (or neither side has a spot to walk to), else "focus" (another
    target), "spot" (same target, another gunner/spike tile or kind, or only one side has one) or "stand" (same spot,
    another set of stand tiles and this turn's walk differs: _walk_differs)."""
    bt, bet = t0
    bsp = _spots(b, ct, bt, bet, use_gunner, ti)
    bbest = _pick(b, pos, bsp, keep, None, dist_box)[0] if bsp else None
    if best is None and bbest is None:
        return None                 # neither answers a threat this turn
    if bt != t:
        return "focus"
    if best is None or bbest is None:
        return "spot"
    if best[0] != bbest[0] or best[2] != bbest[2]:
        return "spot"
    if set(best[3]) != set(bbest[3]) and _walk_differs(b, ct, pos, best[0], best[3], bbest[3]):
        return "stand"
    return None


def _why(b, k, t, th=None):
    """Diagnosis 1 counter (see the module docstring). No decision reads it. th: the threat tiles of this turn (logged)."""
    s = b.stats
    s["def_" + k] = s.get("def_" + k, 0) + 1
    if b.logon and b.cfg["debug"]["defx"]:
        W = b.W
        b.ev("defx %s %s th=%s" % (k, "(%d,%d)" % (t % W, t // W) if t is not None else "-",
                                   ",".join("%d:%d" % (z[0] % W, z[0] // W) for z in (th or ()))))


def defend(b, ct, r):
    """Returns True when the turn was used."""
    dc = b.cfg["defense"]
    mode = dc["anti_turret"]
    if mode == "none" or b.eco:
        return False
    mem = b.mem
    if not mem.eturrets:
        _why(b, "unknown", None)       # this builder knows no enemy turret (diagnosis 1: "did not see it")
        return False
    c = b.core_xy()
    pos = ct.get_position()
    if c is not None and b.dist_core(pos.y * b.W + pos.x) > dc["heal_radius"] + 6:
        _why(b, "far", None)
        return False
    allth = threats(b)
    th = [(t, et) for (t, et) in allth if not covered(mem, t)]
    if not th:
        _why(b, "covered" if allth else "none", None, allth)
        return False
    th.sort(key=lambda z: abs(z[0] % b.W - pos.x) + abs(z[0] // b.W - pos.y))
    sf = None
    t0 = th[0]
    if dc["sentinel_first"]:
        # defense.sentinel_first (A4 + C5): the sentinel that shoots my core is answered first (focus: every home builder
        # picks the same target, I4 H5), and the answer stands off its line
        sf = core_sentinel(b, ct, th)
        if sf is not None and th[0][0] != sf[0]:
            th = [z for z in th if z[0] == sf[0]] + [z for z in th if z[0] != sf[0]]
    t, et = th[0]
    # gunners count against max_gunners only while they are lined up on a live threat (da-4 "retire_gunner")
    live = set(t for t, e in allth)
    ngun = 0
    for g, e in mem.myturrets.items():
        if e == EntityType.GUNNER and any(covered_by(mem, g, t) for t in live):
            ngun += 1
    ammo = ct.get_global_ammo()
    ti = ct.get_global_resources()
    use_gunner = mode == "gunner" and ngun < dc["max_gunners"] and ammo >= dc["ammo_reserve"] \
        and ti >= ct.get_gunner_cost()
    spots = _spots(b, ct, t, et, use_gunner, ti)
    lr = None
    if sf is not None and t == sf[0]:
        # C5: a sentinel shot damages only the tile it targets and its line goes through walls and buildings (R-SEN-01,
        # R-SEN-03), so a gunner or spike off every known enemy firing line (world_threat line_reach) is not shot from
        # there; a spot on a line, or with no stand tile off the lines, is left out
        lr = sf[1].line_reach
        spots = [z for z in spots if not world_threat.has(lr, z[0]) and
                 any(b.standable(v) and v not in mem.mines and not world_threat.has(lr, v) and v not in mem.lau_adj
                     for v, dd in mem.nbrs(z[0]))]
    # keep the spot chosen earlier while it is still a candidate (no switching back and forth)
    keep = getattr(b, "def_target", None)
    dist_box = [None]
    best, anystand = _pick(b, pos, spots, keep, lr, dist_box) if spots else (None, False)
    sf_chg = None
    if sf is not None:
        # the decision log only when the switch changed the choice (target, spot or stand tiles) against the base's pick
        # from the same state (docs/decisions.md 2026-11-25: the old line also marked turns it left unchanged)
        sf_chg = _sf_changed(b, pos, t, best, t0, use_gunner, ti, ct, keep, dist_box)
        if sf_chg is None:
            b.sf_logged = None
        else:
            cur = (t, best[0] if best is not None else None, sf_chg)
            if getattr(b, "sf_logged", None) != cur:
                b.sf_logged = cur
                dl(b.cfg, ct, "turret.answer", "offline", sf_chg, (t % b.W, t // b.W), b)
    if b.logon and r % 20 == 0:
        b.ev("defend th=%s ngun=%d ammo=%d ti=%d spots=%d" % ([(z[0] % b.W, z[0] // b.W) for z in th], ngun, ammo, ti, len(spots)))
    if not spots:
        if et == EntityType.SPIKE:
            _why(b, "spiketgt", t, th)
        elif ti < ct.get_spike_cost() + 20:
            _why(b, "unpaid", t, th)
        else:
            _why(b, "nospot", t, th)
        return False
    if best is None:
        _why(b, "unreach" if anystand else "nostand", t, th)
        b.def_target = None
        return False
    b.def_target = best
    g, dr, kind, stand = best
    res = b.go(ct, set(stand), ("def", g))
    if b.logon and r % 5 == 0:
        b.ev("defend go %s to (%d,%d) kind=%s res=%s" % ((t % b.W, t // b.W), g % b.W, g // b.W, kind, res))
    if res == "nopath":
        _why(b, "nopath", t, th)
        b.def_target = None
        return False
    if res != "here":
        _why(b, "going_" + str(res), t)     # going_moved / going_wait / going_blocked
        return True
    P = Position(g % b.W, g // b.W)
    b.def_fails = getattr(b, "def_fails", 0) + 1
    if b.def_fails > 4:
        b.def_fails = 0
        b.def_target = None
    if kind == "g":
        if ct.get_global_resources() >= ct.get_gunner_cost() and ct.can_build_gunner(P, dr):
            ct.build_gunner(P, dr)
            mem.set_building(g, -1, 6, 1, 0)
            mem.myturrets[g] = EntityType.GUNNER
            b.did = True
            b.ev("gunner at (%d,%d) on (%d,%d)" % (P.x, P.y, t % b.W, t // b.W))
            _why(b, "built", t)
            if sf_chg in ("focus", "spot"):
                dl(b.cfg, ct, "turret.answer", "offline", "gunner", (P.x, P.y), b)     # the base would not build this
        else:
            _why(b, "cannot", t)
    else:
        if ct.get_global_resources() >= ct.get_spike_cost() and ct.can_build_spike(P):
            ct.build_spike(P)
            mem.set_building(g, -1, 6, 1, 0)
            mem.myturrets[g] = EntityType.SPIKE
            b.did = True
            b.ev("spike at (%d,%d) on (%d,%d)" % (P.x, P.y, t % b.W, t // b.W))
            _why(b, "built", t)
            if sf_chg in ("focus", "spot"):
                dl(b.cfg, ct, "turret.answer", "offline", "spike", (P.x, P.y), b)     # the base would not build this
        else:
            _why(b, "cannot", t)
    return True
