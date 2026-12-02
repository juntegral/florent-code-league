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

import comms
import world_threat
from mapmem import K_CONV, K_CORE, K_HARV
from nav import walk_bfs
from params import D8, SPIKE_DMG, SPIKE_RELOAD, WATCH_WALK
from run_dlog import dl


# defense.stale (v118): the most rounds an enemy spike needs to destroy a building of mine beside it from full HP, with no
# heal: ceil(max HP / SPIKE_DMG) shots, one every SPIKE_RELOAD rounds (a spike hits every enemy on the 8 tiles around it,
# R-SPK-01; fcode GameConstants HARVESTER_MAX_HP 30, CONVEYOR_MAX_HP 20): harvester 12, conveyor 8.
STALE_KILL = {K_HARV: -(-30 // SPIKE_DMG) * SPIKE_RELOAD, K_CONV: -(-20 // SPIKE_DMG) * SPIKE_RELOAD}


def _stale(b, mem, t, j, r):
    """defense.stale: my memory's building on tile j beside the enemy spike t is outlived.
    True ("kill"): the tile has not been in my vision (mem.seen) for longer than STALE_KILL rounds, counted from the later
    of its last sight and the round I first held the spike (mem.tur_first): with no heal it is gone by then.
    "core": the core has told me (S_ENEMY threat kind 3, core_dead_word) that it saw the tile empty, after my last sight
    of it (b.dead_news[j] > mem.seen[j]): a building my core watches die is gone whoever heals what."""
    if b.cfg["defense"]["stale"] in ("core", "core_far"):
        return b.dead_news.get(j, -1) > mem.seen[j]
    k = STALE_KILL.get(mem.bkind[j])
    if k is None or mem.seen[j] < 0:
        return False
    return r - max(mem.seen[j], mem.tur_first.get(t, r)) > k


def read_dead(b, en, r):
    """defense.stale "core" (Builder.read_comms): the core's kind-3 threat word names a tile where it saw my conveyor /
    harvester gone (written last round, R-STORE-03); kept per tile with that round."""
    if en[5] and en[6] == 3:
        j = en[4] * b.W + en[3]
        if 0 <= j < b.mem.N:
            b.dead_news[j] = r - 1


def core_dead_word(core, r):
    """defense.stale "core" (CoreUnit.write_all, only on a round the threat fields are free): the next tile, in turn, of
    those where my core's memory saw my conveyor or harvester disappear (mapmem.lost) and holds no building now; None
    when there is none."""
    mem = core.mem
    key = (len(mem.lost), r // 10)          # the core's memory changes only at its sense (every 10 rounds)
    if getattr(core, "dead_key", None) != key:
        core.dead_key = key
        core.dead_tiles = sorted(set(i for k, tm, i in mem.lost if tm == 1 and k in (K_CONV, K_HARV) and mem.bkind[i] == 0))
    tiles = core.dead_tiles
    if not tiles:
        return None
    k = getattr(core, "dead_k", 0)          # in turn over the free rounds (r % n would skip tiles: odd rounds are free)
    core.dead_k = k + 1
    i = tiles[k % len(tiles)]
    return i % mem.W, i // mem.W


def threats(b, ct=None):
    """Enemy turrets this builder should answer: sentinels/gunners within turret_r2 of my core, and any enemy turret
    touching one of my conveyors, harvesters or my core. defense.stale (v118): an enemy spike's touch counts only the
    buildings my memory has not outlived (_stale); a spike whose touches are all stale is left out (mark DL defense.stale
    drop, once per spike and builder)."""
    mem = b.mem
    W = b.W
    dc = b.cfg["defense"]
    c = b.core_xy()
    st = dc["stale"] and mem.seen is not None and ct is not None
    r = ct.get_current_round() if st else 0
    keep = st and dc["stale"] == "core_far"
    if keep:
        b.dead_tgts = set()
    out = []
    for t, (et, dr) in mem.eturrets.items():
        x = t % W
        y = t // W
        near = c is not None and (x - c[0]) ** 2 + (y - c[1]) ** 2 <= dc["turret_r2"]
        touch = False
        old = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx = x + dx
                ny = y + dy
                if 0 <= nx < W and 0 <= ny < b.H:
                    j = ny * W + nx
                    if mem.bteam[j] == 1 and mem.bkind[j] in (K_CONV, K_HARV, K_CORE):
                        if st and et == EntityType.SPIKE and _stale(b, mem, t, j, r):
                            old = j
                            continue
                        touch = True
        if (near and et in (EntityType.SENTINEL, EntityType.GUNNER)) or touch:
            out.append((t, et))
        elif old is not None:
            if keep:
                # "core_far": the spike stays a target (it still bars the ore of the dead building), but only an answer
                # reached inside defend's circle is taken (defend: the far_walk pick for this target)
                out.append((t, et))
                b.dead_tgts.add(t)
            lg = getattr(b, "stale_logged", None)
            if lg is None:
                lg = b.stale_logged = set()
            if t not in lg:
                lg.add(t)
                dl(b.cfg, ct, "defense.stale", "dead" if keep else "drop", "t=%d,%d age=%d" % (x, y, r - mem.seen[old]),
                   (old % W, old // W), b)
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


def _fw_on(fw, et, ct):
    """defense.far_walk's gates: True = every target; (kinds, n_sent, n_bot): only targets of those kinds ("s" spike,
    "t" sentinel / gunner) and only while the stock keeps n_sent sentinels and n_bot builder bots at today's price (the
    base's answer to a strike: v116 doc 3)."""
    if fw is True:
        return True
    kinds, ns, nb = fw
    if ("s" if et == EntityType.SPIKE else "t") not in kinds:
        return False
    return ct.get_global_resources() >= ns * ct.get_sentinel_cost() + nb * ct.get_builder_bot_cost()


def home_dist(b, pos, R):
    """defense.far_walk (v116): walk_dist from pos over the tiles inside defend's circle only (core walk distance
    Builder.dist_core <= R, the "far" gate of defend()), the same standable / mine / launcher rules, no tile cap (the
    circle bounds it)."""
    from collections import deque
    mem = b.mem
    la = mem.lau_adj
    s0 = pos.y * b.W + pos.x
    dist = {s0: 0}
    dq = deque([s0])
    while dq:
        u = dq.popleft()
        for v, d in mem.nbrs(u):
            if v not in dist and b.dist_core(v) <= R and b.standable(v) and v not in mem.mines and v not in la:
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


def _face_gunner(b, ct, pos, g, dr, spots):
    """turret.face_multi (v49, experiments/2026-11-29-alex-imitate/README.md 2.3): standing beside gunner tile g, the
    gunner spot (all of them cover the same target, gunner_spots) beside me whose raw line holds the most threat tiles
    (world_threat.threat_tiles); ties keep (g, dr). -> (tile, facing)."""
    mem = b.mem
    W = b.W
    here = pos.y * W + pos.x
    tiles = world_threat.threat_tiles(mem, ct)
    k0 = world_threat.line_k(mem, ct, g, dr, EntityType.GUNNER, tiles)
    best = (k0, g, dr)
    for g2, dr2, kind2 in spots:
        if kind2 != "g" or (g2 == g and dr2 == dr) or mem.bkind[g2] != 0 or \
                not any(v == here for v, dd in mem.nbrs(g2)):
            continue
        k = world_threat.line_k(mem, ct, g2, dr2, EntityType.GUNNER, tiles)
        if k > best[0]:
            try:
                if not ct.can_build_gunner(Position(g2 % W, g2 // W), dr2):
                    continue
            except Exception:
                continue
            best = (k, g2, dr2)
    if best[1] != g or best[2] != dr:
        b.stats["face_multi"] = b.stats.get("face_multi", 0) + 1
        dl(b.cfg, ct, "turret.face_multi", "pick", "gunner k%d>%d" % (best[0], k0), (best[1] % W, best[1] // W), b)
        return best[1], best[2]
    return g, dr


def _face_sentinels(b, ct, here, scands):
    """turret.face_multi (v49) for the counter-sentinel: the candidates beside me (step 0 builds the first that can be
    built) put in order of the threat tiles on their raw line, most first; the others keep their order (a stable sort:
    ties keep the base order)."""
    mem = b.mem
    W = b.W
    tiles = world_threat.threat_tiles(mem, ct)
    near = []
    rest = []
    for c in scands:
        if any(v == here for v, dd in mem.nbrs(c[0])):
            near.append(c)
        else:
            rest.append(c)
    if len(near) < 2:
        return scands
    ks = [world_threat.line_k(mem, ct, g, d, EntityType.SENTINEL, tiles) for g, d, t in near]
    order = sorted(range(len(near)), key=lambda j: -ks[j])
    if order[0] != 0 and ks[order[0]] > ks[0]:
        g = near[order[0]][0]
        b.stats["face_multi"] = b.stats.get("face_multi", 0) + 1
        dl(b.cfg, ct, "turret.face_multi", "pick", "sentinel k%d>%d" % (ks[order[0]], ks[0]), (g % W, g // W), b)
    return [near[j] for j in order] + rest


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
    if mode == "none" or (b.eco and not dc["rush"]):
        return False
    mem = b.mem
    if dc["rush"] and mem.eturrets:
        c = b.core_xy()
        p0 = ct.get_position()
        if b.rush is not None or c is None or b.dist_core(p0.y * b.W + p0.x) <= dc["heal_radius"] + 6:
            if rush(b, ct, r):
                return True
            if dc["heal_free"] and getattr(b, "rush_healer", None) == r:
                # defense.heal_free (v43, docs/build-v43-2026-11-29.md): the rush answer kept this even-numbered builder
                # for the heal (half and half); the base answer below would walk it off the core as well
                return False
        if b.eco:
            return False
    if dc["watch"] and b.rush is None:
        if watch(b, ct, r):
            return True
        if b.eco:
            return False
    if not mem.eturrets:
        _why(b, "unknown", None)       # this builder knows no enemy turret (diagnosis 1: "did not see it")
        return False
    c = b.core_xy()
    pos = ct.get_position()
    if c is not None and b.dist_core(pos.y * b.W + pos.x) > dc["heal_radius"] + 6:
        _why(b, "far", None)
        return False
    allth = threats(b, ct)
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
    fw = dc["far_walk"]
    if dc["stale"] == "core_far" and t in getattr(b, "dead_tgts", ()):
        fw = True           # defense.stale "core_far" (v118): a spike by dead buildings only is answered inside the circle
    if fw and spots and best is not None and _fw_on(fw, et, ct):
        # defense.far_walk (v116): a stand tile reached only by leaving the circle of the "far" gate above is never
        # reached (that gate ends the walk at the edge): pick again among the spots reachable inside the circle
        hbox = [home_dist(b, pos, dc["heal_radius"] + 6)]
        if dist_box[0] is None:
            dist_box[0] = walk_dist(b, pos, 400)
        # only a spot the base can walk to (some stand tile in its walking search) but not inside the circle: a spot
        # it cannot reach at all is left to the base's own ways out (nopath / blocked)
        if not any(v in hbox[0] for v in best[3]) and any(v in dist_box[0] for v in best[3]):
            base_g = best[0]
            best, anystand = _pick(b, pos, spots, None, lr, hbox)
            mk = "skip" if best is None else ("spot" if best[0] != base_g else None)
            if mk is not None and getattr(b, "fw_logged", None) != (t, mk):
                b.fw_logged = (t, mk)
                dl(b.cfg, ct, "defense.far", mk, "t=%d,%d" % (t % b.W, t // b.W), (base_g % b.W, base_g // b.W), b)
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
        if b.cfg["turret"]["face_multi"]:
            g, dr = _face_gunner(b, ct, pos, g, dr, spots)
            P = Position(g % b.W, g // b.W)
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


# ---------------------------------------------------------------------------------------------------------------------
# defense.rush (v34d, docs/build-v34d-2026-11-29.md): the anti-sentinel-rush answer, ahead of the base's gunner/spike pick
# ---------------------------------------------------------------------------------------------------------------------
def rush_targets(b):
    """Enemy sentinels and gunners within defense.rush_r2 of my core (corner tile), nearest to the core first."""
    c = b.core_xy()
    if c is None:
        return []
    W = b.W
    r2 = b.cfg["defense"]["rush_r2"]
    out = []
    for t, (et, dr) in b.mem.eturrets.items():
        if et != EntityType.SENTINEL and et != EntityType.GUNNER:
            continue
        d2 = (t % W - c[0]) ** 2 + (t // W - c[1]) ** 2
        if d2 <= r2:
            out.append((d2, t, et, dr))
    out.sort()
    return [(t, et, dr) for d2, t, et, dr in out]


def rush_bank(b, ct, r):
    """defense.bank (v41, docs/build-v41-2026-11-29.md): the titanium a task build (Builder.do_task: chain conveyor,
    barrier, harvester) must leave in the stock while a rush is on my side: my memory holds an enemy turret (spike,
    sentinel, gunner) within rush_r2 of my core now, or held one within the last bank rounds. The price is that of the
    answer the stock can use: a counter-sentinel while the ammo pays its shots (>= rush_ammo), else a rush spike. 0 when
    off or no such turret was seen: no change to a game without a rush."""
    dc = b.cfg["defense"]
    hold = dc["bank"]
    if not hold or not dc["rush"]:
        return 0
    c = b.core_xy()
    if c is None:
        return 0
    W = b.W
    r2 = dc["rush_r2"]
    for t, (et, dr) in b.mem.eturrets.items():
        if et in (EntityType.SPIKE, EntityType.SENTINEL, EntityType.GUNNER) and \
                (t % W - c[0]) ** 2 + (t // W - c[1]) ** 2 <= r2:
            b.bank_seen = r
            break
    if r - getattr(b, "bank_seen", -10 ** 6) > hold:
        return 0
    if ct.get_global_ammo() >= dc["rush_ammo"]:
        return ct.get_sentinel_cost()
    return ct.get_spike_cost()


def heal_budget(b, ct, P):
    """defense.heal_budget (v45, docs/build-v45-2026-11-29.md): True (hold this heal of my core at P) while rush targets
    reach my core, the rush answer's price is not in the stock and the core's HP is above dps x (rounds to pay the price
    from the passive income + walk + kill rounds). A heal is +4 HP for 1 Ti (doc:1028) against a sentinel's 9 a round
    (doc:1092): it buys time only; the answer's price, paid at 10 Ti every 4 rounds (doc:943), ends the damage. When the
    core cannot live that long the heals go on (the base)."""
    dc = b.cfg["defense"]
    try:
        cid = ct.get_tile_building_id(P)
        if cid is None or ct.get_entity_type(cid) != EntityType.CORE:
            return False
        hp = ct.get_hp(cid)
    except Exception:
        return False
    rt = rush_targets(b)
    if not rt:
        return False
    W = b.W
    fp = b.footprint()
    dps = 0
    sen = False
    for t, et, dr in rt:
        tx = t % W
        ty = t // W
        d2 = min((tx - f % W) ** 2 + (ty - f // W) ** 2 for f in fp)
        if et == EntityType.SENTINEL and d2 <= 32:
            dps += 9
            sen = True
        elif et == EntityType.GUNNER and d2 <= 13:
            dps += 7
    if not dps:
        return False
    ti = ct.get_global_resources()
    nsen = [t for t, et, dr in rt if not _my_sentinel_on(b.mem, t, dc["sen_face"])]
    if nsen and sen and ct.get_global_ammo() >= dc["rush_ammo"]:
        price = ct.get_sentinel_cost() + (0 if dc["bank"] else dc["rush_heal_keep"])
        kill = 5
    else:
        price = ct.get_spike_cost() + dc["rush_heal_keep"]
        kill = 13
    if ti >= price:
        return False
    walk = int(dc["rush_r2"] ** 0.5)
    need = dps * ((price - ti) / 2.5 + walk + kill)
    hold = hp > need
    if b.logon:
        b.ev("heal budget hp=%d need=%d dps=%d price=%d ti=%d hold=%d" % (hp, need, dps, price, ti, hold))
    if hold:
        b.stats["heal_budget_hold"] = b.stats.get("heal_budget_hold", 0) + 1
        dl(b.cfg, ct, "defense.heal_budget", "hold", "hold hp=%d need=%d" % (hp, need), (P.x, P.y), b)
    return hold


def _my_spikes_beside(mem, t):
    W = mem.W
    tx = t % W
    ty = t // W
    n = 0
    for g, et in mem.myturrets.items():
        if et == EntityType.SPIKE and abs(tx - g % W) <= 1 and abs(ty - g // W) <= 1 and g != t:
            n += 1
    return n


_DSTEP = dict((d, (dx, dy)) for dx, dy, d in D8)


def _my_sentinel_on(mem, t, face=False):
    """One of my sentinels stands on a line through t within its reach. face (defense.sen_face, v37): only its facing
    line counts when my memory holds its facing (mem.mysdir: a sentinel hits only its facing line and cannot rotate,
    R-SEN-01, doc:1147); without face, or with the facing unknown, any of its 8 lines counts (v34d)."""
    W = mem.W
    tx = t % W
    ty = t // W
    sd = mem.mysdir
    for g, et in mem.myturrets.items():
        if et != EntityType.SENTINEL:
            continue
        dx = tx - g % W
        dy = ty - g // W
        if (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and 0 < max(abs(dx), abs(dy)) <= (5 if dx == 0 or dy == 0 else 4):
            st = _DSTEP.get(sd.get(g)) if face else None
            if st is None:
                if not face or g not in sd:
                    return True
                continue
            k = max(abs(dx), abs(dy))
            if dx == st[0] * k and dy == st[1] * k:
                return True
    return False


def home_fire(cfg, ct):
    """turret.sentinel_turn: with defense.rush, a sentinel of mine within rush_r2 + 16 of my core (S_HEAD) does not hold
    fire for the squad's salvo (strike.hold_fire): it is a rush answer."""
    dc = cfg["defense"]
    if not dc["rush"]:
        return False
    h = comms.unpack_head(ct.read_store(comms.S_HEAD))
    if not h[2]:
        return False
    p = ct.get_position()
    return (p.x - h[0]) ** 2 + (p.y - h[1]) ** 2 <= dc["rush_r2"] + 16


def core_reserve(cfg, cu, ct):
    """core_unit.spawn: with defense.rush, while my core sees an enemy sentinel or gunner within rush_r2 (its S_ENEMY
    threat fields, CoreUnit.sense), a new builder must leave a counter-sentinel's price in the stock (the answer first)."""
    dc = cfg["defense"]
    if not dc["rush"] or not cu.tvalid or cu.tkind != 1:
        return 0
    if (cu.tx - cu.cx) ** 2 + (cu.ty - cu.cy) ** 2 > dc["rush_r2"]:
        return 0
    return ct.get_sentinel_cost()


def _facing_tile(b, t, dr):
    """The tile in front of turret t: by its known facing, else the step from t toward my core (a rush sentinel is
    built to face the core: its likely line)."""
    W = b.W
    if dr is not None:
        for dx, dy, d in D8:
            if d == dr:
                return (t // W + dy) * W + t % W + dx
    c = b.core_xy()
    if c is None:
        return None
    tx = t % W
    ty = t // W
    cx = min(max(tx, c[0]), c[0] + 1)
    cy = min(max(ty, c[1]), c[1] + 1)
    sx = (cx > tx) - (cx < tx)
    sy = (cy > ty) - (cy < ty)
    return (ty + sy) * W + tx + sx


def _stand(b, g, bad):
    mem = b.mem
    return list(b.narrow(set(v for v, dd in mem.nbrs(g) if b.standable(v) and v not in mem.mines
                             and v not in mem.lau_adj and not world_threat.has(bad, v))))


def _bot_held(b, ct):
    """defense.rush_free (v43, docs/build-v43-2026-11-29.md): the tiles in my vision that hold a builder bot (either
    team, ct.get_nearby_units): no spike or sentinel can be built there while it stands (local v43log vs rusht heimaey A:
    an enemy builder mending its sentinel stood on the chosen spike tile (7,11) r88-107, and two of my builders waited
    at its stand tiles with 100-190 Ti)."""
    W = b.W
    out = set()
    try:
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) == EntityType.BUILDER_BOT and u != ct.get_id():
                p = ct.get_position(u)
                out.add(p.y * W + p.x)
    except Exception:
        return set()
    return out


def _rush_open(b, ct, r, t, kind):
    if b.rush is None:
        b.rush = {"t": t, "since": r, "last": r}
        dl(b.cfg, ct, "defense.rush", "open", "open", (t % b.W, t // b.W), b)
    else:
        b.rush["t"] = t
        b.rush["last"] = r
    b.stats["rush_" + kind] = b.stats.get("rush_" + kind, 0) + 1


def rush(b, ct, r):
    """The rush answer of this turn. Returns True (turn used), or None (no rush target, or nothing this builder can do:
    the base's defend goes on)."""
    rt = rush_targets(b)
    mem = b.mem
    if rt:
        # a target known only from a report (no building record, so sensing never clears it: mapmem.sense) on a tile I
        # see now with no building: gone
        gone = []
        for t, et, dr in rt:
            if mem.bid[t] == 0:
                try:
                    if ct.is_in_vision(Position(t % b.W, t // b.W)):
                        gone.append(t)
                except Exception:
                    pass
        if gone:
            for t in gone:
                mem.eturrets.pop(t, None)
                b.core_seen.pop(t, None)
            mem.danger_dirty = True
            mem.tver += 1
            rt = [z for z in rt if z[0] not in gone]
    if b.logon:
        b.ev("rush chk rt=%s ti=%d" % ([(t % b.W, t // b.W) for t, et, dr in rt], ct.get_global_resources()))
    if not rt:
        return None
    dc = b.cfg["defense"]
    W = b.W
    H = b.H
    pos = ct.get_position()
    here = pos.y * W + pos.x
    ti = ct.get_global_resources()
    sc = ct.get_spike_cost()
    thm = world_threat.threat(mem, ct)
    bad = thm.spike_reach | thm.line_reach
    face = set()
    for t, et, dr in rt:
        f = _facing_tile(b, t, dr)
        if f is not None:
            face.add(f)
    need = [t for t, et, dr in rt if _my_spikes_beside(mem, t) < dc["rush_spikes"]]
    cands = []                  # (spike tile, number of need targets it touches)
    held = _bot_held(b, ct) if dc["rush_free"] else ()
    # my core hurt (S_HEAD hurt bit): a heal is +4 HP for 1 Ti (R-HEAL-01), so the answer leaves rush_heal_keep Ti for
    # the heals that carry the core through its walk and kill time (the base heals in Builder.emergency)
    hurt = bool(b.head[8])
    keep = dc["rush_heal_keep"] if hurt else 0
    if need and ti >= sc + keep:
        rset = set(t for t, et, dr in rt)
        seen = set()
        for t in need:
            tx = t % W
            ty = t // W
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    gx = tx + dx
                    gy = ty + dy
                    if not (dx or dy) or not (0 <= gx < W and 0 <= gy < H):
                        continue
                    g = gy * W + gx
                    if g in seen:
                        continue
                    seen.add(g)
                    if mem.env[g] in (2, 5) or mem.bkind[g] != 0 or g in mem.mines or g in face or \
                            world_threat.has(bad, g) or g in held:
                        continue
                    k = sum(1 for u in need if abs(u % W - gx) <= 1 and abs(u // W - gy) <= 1)
                    k2 = sum(1 for u in rset if abs(u % W - gx) <= 1 and abs(u // W - gy) <= 1)
                    cands.append((g, k * 10 + k2))
    # counter-sentinel spots: a sentinel's line is not stopped by walls or buildings (R-SEN-03) and reaches 5 straight /
    # 4 diagonal (R-TUR-02), so it hits a rush sentinel a wall keeps my builders from; 18 a shot (doc:1706): 3 shots
    # for 40 HP, 30 ammo; only with the ammo in stock (doc:1070) and the titanium for it
    scands = []                 # (sentinel tile, facing, target)
    nsen = [t for t, et, dr in rt if not _my_sentinel_on(mem, t, dc["sen_face"])]
    # defense.bank (v41): the banked counter-sentinel is built at its price even while the core is hurt: its 3 shots
    # (5 rounds) end the 9 a round the target deals, which the kept heal Ti (rush_heal_keep) would only offset
    skeep = 0 if dc["bank"] else keep
    if nsen and ct.get_global_ammo() >= dc["rush_ammo"] and ti >= ct.get_sentinel_cost() + skeep:
        fdir = dict((t, _facing_tile(b, t, dr)) for t, et, dr in rt)
        for t in nsen:
            tx = t % W
            ty = t // W
            f = fdir.get(t)
            for dx, dy, d in D8:
                if f is not None and f == (ty - dy) * W + tx - dx:
                    continue            # the ray in front of the target: its own line (known, or toward my core)
                reach = 5 if (dx == 0 or dy == 0) else 4
                for k in range(1, reach + 1):
                    gx = tx - k * dx
                    gy = ty - k * dy
                    if not (0 <= gx < W and 0 <= gy < H):
                        break
                    g = gy * W + gx
                    if mem.env[g] in (2, 5) or mem.bkind[g] != 0 or g in mem.mines or world_threat.has(bad, g) or \
                            g in held:
                        continue
                    scands.append((g, d, t))
    # 0) a counter-sentinel tile beside me: build now
    if scands and b.cfg["turret"]["face_multi"]:
        scands = _face_sentinels(b, ct, here, scands)
    for g, d, t in scands:
        if any(v == here for v, dd in mem.nbrs(g)):
            P = Position(g % W, g // W)
            if ct.can_build_sentinel(P, d):
                ct.build_sentinel(P, d)
                mem.set_building(g, -1, 6, 1, 0)
                mem.myturrets[g] = EntityType.SENTINEL
                mem.mysdir[g] = d
                b.did = True
                b.ev("rush sentinel at (%d,%d) on (%d,%d)" % (P.x, P.y, t % W, t // W))
                dl(b.cfg, ct, "defense.rush", "sentinel", "sentinel", (P.x, P.y), b)
                _rush_open(b, ct, r, t, "sentinel")
                return True
    # 1) a spike tile beside me: build now (the most targets touched first)
    if cands:
        best = None
        for g, k in cands:
            if any(v == here for v, dd in mem.nbrs(g)):
                if best is None or k > best[1]:
                    best = (g, k)
        if best is not None:
            P = Position(best[0] % W, best[0] // W)
            if ct.can_build_spike(P):
                ct.build_spike(P)
                mem.set_building(best[0], -1, 6, 1, 0)
                mem.myturrets[best[0]] = EntityType.SPIKE
                b.did = True
                b.ev("rush spike at (%d,%d)" % (P.x, P.y))
                dl(b.cfg, ct, "defense.rush", "spike", "spike", (P.x, P.y), b)
                _rush_open(b, ct, r, need[0], "spike")
                return True
    # while the core is hurt under alarm and I am within heal reach (Builder.emergency_due), healing it gives +4 HP for
    # 1 Ti a turn (R-HEAL-01) against an attack's 2 for 2 Ti (doc:1016) and a sentinel's 9 a round (18 / reload 2,
    # doc:1706): no attack then, and only odd-numbered builders walk to answer (the even ones heal): half and half
    heal_first = hurt and b.dist_core(here) <= dc["heal_radius"]
    sg = b.cfg["apron"]["siege"]
    if heal_first and sg and len(rt) >= sg:
        # apron.siege (v136): with sg or more enemy sentinels / gunners on my core (9 a round each) heals (+4 a builder)
        # only lose slower; every builder fights (attack beside it, else walks beside a target): dovre A server
        # 8eb799a5 g3 r230-r329, 3 healers 100% heals, 0 attacks, sentinels (4,5) (5,3) (2,5) untouched
        heal_first = False
        dl(b.cfg, ct, "core.siege", "fight", "n=%d" % len(rt), None, b)
    if heal_first and b.num is not None and b.num % 2 == 0:
        b.rush_healer = r       # defense.heal_free (v43): defend() then leaves this turn to the heal (Builder.emergency)
        return None
    # 2) a rush target beside me (orthogonal): attack it while the stock keeps a spike's price
    if not heal_first and ti >= sc + dc["rush_keep"] + 2:
        for t, et, dr in rt:
            if any(v == here for v, dd in mem.nbrs(t)):
                P = Position(t % W, t // W)
                if ct.can_fire(P):
                    ct.fire(P)
                    b.did = True
                    b.ev("rush attack (%d,%d)" % (P.x, P.y))
                    dl(b.cfg, ct, "defense.rush", "attack", "attack", (P.x, P.y), b)
                    _rush_open(b, ct, r, t, "attack")
                    return True
    # 3) walk: to a stand tile of the best spike tile, else beside a target to attack it
    goals = {}
    if cands or scands:
        # the spike tile with the shortest walk plus the time its strikes take (a tile touching one more target
        # counting as 4 steps nearer), or the counter-sentinel tile with the shortest walk plus its shots' time: a lone
        # spike kills in 4 strikes, 13 rounds (R-SPK-01, R-SPK-05), a sentinel in 3 shots, 5 rounds (reload 2, doc:1706)
        dist = walk_dist(b, pos, 400)
        best = None
        for g, k in cands:
            st = [v for v in _stand(b, g, bad) if v in dist]
            if not st:
                continue
            c = min(dist[v] for v in st) - 4 * (k // 10) + 13
            if best is None or c < best[0]:
                best = (c, g, st)
        for g, d, t in scands:
            st = [v for v in _stand(b, g, bad) if v in dist]
            if not st:
                continue
            c = min(dist[v] for v in st) + 5
            if best is None or c < best[0]:
                best = (c, g, st)
        if best is not None:
            for v in best[2]:
                goals[v] = ("s", best[1])
    if not goals and not heal_first and ti >= sc + dc["rush_keep"] + 2:
        for t, et, dr in rt:
            for v in _stand(b, t, bad):
                goals.setdefault(v, ("a", t))
    if not goals:
        return None
    key = ("rush", min(goals))
    res = b.go(ct, set(goals), key)
    if b.logon:
        b.ev("rush go res=%s goals=%d cands=%d need=%d" % (res, len(goals), len(cands), len(need)))
    if res == "nopath":
        _why(b, "rush_nopath", rt[0][0])
        return None
    if res == "here":
        # at the stand tile but the build/attack was refused this turn (cooldown, can_* False): wait a little, then let
        # the base go on
        b.rush_here = getattr(b, "rush_here", 0) + 1
        if b.rush_here > 3:
            b.rush_here = 0
            return None
        return True
    b.rush_here = 0
    _rush_open(b, ct, r, rt[0][0], "go")
    return True


def rush_commit(b, ct, r, st):
    """Builder.commit_step: the promise slot closes when its target is gone or no turn fed it for rush_idle rounds."""
    s = b.rush
    if s is None:
        return
    t = s["t"]
    if t not in b.mem.eturrets or not rush_targets(b):
        b.rush = None
        b.ev("rush close gone")
    elif r - s["last"] > b.cfg["defense"]["rush_idle"]:
        b.rush = None
        b.ev("rush close idle")


# ---------------------------------------------------------------------------------------------------------------------
# defense.watch (v37, docs/build-v37-2026-11-29.md): the approach answer, a home sentinel on the line of an enemy builder
# that comes within rush_r2 of my core, before any enemy turret stands there
# ---------------------------------------------------------------------------------------------------------------------
def _home_sentinels(b, c):
    W = b.W
    r2 = b.cfg["defense"]["rush_r2"] + 16
    return [g for g, et in b.mem.myturrets.items()
            if et == EntityType.SENTINEL and (g % W - c[0]) ** 2 + (g // W - c[1]) ** 2 <= r2]


def watch(b, ct, r):
    """True when the turn was used (built the sentinel or walked to its tile); None otherwise."""
    dc = b.cfg["defense"]
    c = b.core_xy()
    if c is None:
        return None
    mem = b.mem
    W = b.W
    H = b.H
    pos = ct.get_position()
    here = pos.y * W + pos.x
    if b.dist_core(here) > dc["heal_radius"] + 6:
        return None
    if ct.get_global_ammo() < dc["rush_ammo"]:
        return None                 # no ammo, no shot (doc:1320)
    ti = ct.get_global_resources()
    if ti < ct.get_sentinel_cost() + ct.get_harvester_cost():
        return None                 # the economy keeps a harvester's price
    if len(_home_sentinels(b, c)) >= dc["watch"]:
        return None
    r2 = dc["rush_r2"]
    me = ct.get_team()
    eb = []
    for u in ct.get_nearby_units():
        if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
            p = ct.get_position(u)
            if (p.x - c[0]) ** 2 + (p.y - c[1]) ** 2 <= r2:
                t = p.y * W + p.x
                if not _my_sentinel_on(mem, t, True):
                    eb.append(t)
    if not eb:
        return None
    thm = world_threat.threat(mem, ct)
    bad = thm.spike_reach | thm.line_reach
    cx0, cy0 = c
    scands = []
    seen = set()
    for t in eb:
        tx = t % W
        ty = t // W
        for dx, dy, d in D8:
            reach = 5 if (dx == 0 or dy == 0) else 4
            for k in range(1, reach + 1):
                gx = tx - k * dx
                gy = ty - k * dy
                if not (0 <= gx < W and 0 <= gy < H):
                    break
                # Chebyshev 2 or more from the 2x2 core block: the ring at 1 holds my entrances
                if max(cx0 - gx, 0, gx - cx0 - 1, cy0 - gy, 0, gy - cy0 - 1) < 2:
                    continue
                g = gy * W + gx
                if (g, d) in seen:
                    continue
                seen.add((g, d))
                if mem.env[g] in (2, 5) or mem.bkind[g] != 0 or g in mem.mines or world_threat.has(bad, g):
                    continue
                scands.append((g, d, t))
    if not scands:
        return None
    for g, d, t in scands:
        if any(v == here for v, dd in mem.nbrs(g)):
            P = Position(g % W, g // W)
            if ct.can_build_sentinel(P, d):
                ct.build_sentinel(P, d)
                mem.set_building(g, -1, 6, 1, 0)
                mem.myturrets[g] = EntityType.SENTINEL
                mem.mysdir[g] = d
                b.did = True
                b.stats["watch_sentinel"] = b.stats.get("watch_sentinel", 0) + 1
                b.ev("watch sentinel at (%d,%d) on (%d,%d)" % (P.x, P.y, t % W, t // W))
                dl(b.cfg, ct, "defense.watch", "sentinel", "sentinel", (P.x, P.y), b)
                return True
    dist = walk_dist(b, pos, 200)
    best = None
    for g, d, t in scands:
        st = [v for v in _stand(b, g, bad) if v in dist and dist[v] <= WATCH_WALK]
        if st:
            k = min(dist[v] for v in st)
            if best is None or k < best[0]:
                best = (k, g, st)
    if best is None:
        return None
    res = b.go(ct, set(best[2]), ("watch", best[1]))
    if res == "nopath" or res == "here":
        return None
    return True
