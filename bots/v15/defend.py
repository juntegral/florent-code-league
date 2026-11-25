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

import answer
import comms
import dec_strike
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
    s0 = pos.y * b.W + pos.x
    dist = {s0: 0}
    dq = deque([s0])
    while dq and len(dist) < cap:
        u = dq.popleft()
        for v, d in mem.nbrs(u):
            if v not in dist and b.standable(v) and v not in mem.mines:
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
    if b.cfg["turret"]["verify"]:
        return defend_v(b, ct, r, dc, mode, pos)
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
                 any(b.standable(v) and v not in mem.mines and not world_threat.has(lr, v) for v, dd in mem.nbrs(z[0]))]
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


# ---------------------------------------------------------------- v12 turret.verify (docs/selection-argument-3.md 5.1)

def _spikes_beside(mem, t):
    W = mem.W
    return [g for g, e in mem.myturrets.items() if e == EntityType.SPIKE and answer.cheb1(W, g, t)]


def _live_spikes_beside(b, ct, t):
    """My spikes on the 8 neighbours of t that this turn can see (checked right before a spike is built: two builders
    may have opened the same target; 5.1 item 2 stops at two)."""
    W = b.W
    me = ct.get_team()
    n = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x = t % W + dx
            y = t // W + dy
            if (dx or dy) and 0 <= x < W and 0 <= y < b.H:
                P = Position(x, y)
                try:
                    if ct.is_in_vision(P):
                        bid = ct.get_tile_building_id(P)
                        if bid is not None and ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.SPIKE:
                            n += 1
                except Exception:
                    pass
    return n


def _enemy_bot_on(b, ct, i):
    """An enemy builder this turn sees on tile i: no spike can go there (seen in the scene games: the enemy healers of a
    target stand on the very tiles beside it, and the builders answered "cannot" round after round; lofoten v4d B)."""
    P = Position(i % b.W, i // b.W)
    try:
        if ct.is_in_vision(P):
            bot = ct.get_tile_builder_bot_id(P)
            return bot is not None and ct.get_team(bot) != ct.get_team()
    except Exception:
        pass
    return False


def _healers(b, ct, t):
    """Enemy builders this turn sees on the orthogonal neighbours of t (the tiles a heal of t comes from, R-HEAL-01)."""
    me = ct.get_team()
    n = 0
    for o in answer.stand_tiles(b.W, b.H, t):
        P = Position(o % b.W, o // b.W)
        try:
            if ct.is_in_vision(P):
                bot = ct.get_tile_builder_bot_id(P)
                if bot is not None and ct.get_team(bot) != me:
                    n += 1
        except Exception:
            pass
    return n


def answer_state(b, ct, t, et, r, ammo):
    """turret.verify's cover (5.1 item 2 as amended by 13.2 G1): updates this builder's clocks for target t and says whether
    t counts as covered. b.ans[t] = {"gun": round the gun clock started (I first saw a gunner of mine lined up on t),
    "gun_hp": the target's HP when it started (the first HP I read after that), "spk"/"spk_hp": the same for one spike of
    mine beside it, "gun_failed": the gun clock ran out on it once}. A clock starts again only when the target's HP is
    below the HP recorded when that clock started, and that HP becomes the new reference (G1: wear healed back is no
    progress; the clock is the time to remove it unhealed)."""
    mem = b.mem
    st = b.ans.get(t)
    if st is None:
        st = b.ans[t] = {"gun": None, "gun_hp": None, "spk": None, "spk_hp": None, "gun_failed": False}
    nspk = len(_spikes_beside(mem, t))
    gl = any(e == EntityType.GUNNER and covered_by(mem, g, t) for g, e in mem.myturrets.items())
    hp = None
    P = Position(t % b.W, t // b.W)
    try:
        if ct.is_in_vision(P):
            bid = ct.get_tile_building_id(P)
            if bid is not None and ct.get_team(bid) != ct.get_team():
                hp = ct.get_hp(bid)
    except Exception:
        hp = None
    for on, k in ((nspk >= 1, "spk"), (gl, "gun")):
        if not on:
            st[k] = None
            st[k + "_hp"] = None
        elif st[k] is None:
            st[k] = r
            st[k + "_hp"] = hp
        elif hp is not None:
            if st[k + "_hp"] is None:
                st[k + "_hp"] = hp
            elif hp < st[k + "_hp"]:
                st[k] = r
                st[k + "_hp"] = hp
    if nspk >= answer.MAX_SPIKES:
        return True
    if nspk == 1:
        return r - st["spk"] < answer.spike_clock(et)
    if gl:
        if r - st["gun"] >= answer.gun_clock(et):
            st["gun_failed"] = True
            return False
        return ammo >= 4             # one gunner shot spends 4 ammo (doc:1070): without it the gunner covers nothing
    return False


def _choose(b, ct, mem, pos, group, keep, dist_box):
    """The spot of group to walk to: the kept one while it is a candidate, else the nearest by walking (v11's rule).
    Returns (best, any_stand)."""
    best = None
    anystand = False
    if keep is not None:
        for g, dr, kind in group:
            if g == keep[0] and kind == keep[2]:
                stand = list(b.narrow(set(v for v, dd in mem.nbrs(g) if b.standable(v) and v not in mem.mines)))
                if stand:
                    return (g, dr, kind, stand), True
    for g, dr, kind in group:
        stand = list(b.narrow(set(v for v, dd in mem.nbrs(g) if b.standable(v) and v not in mem.mines)))
        if stand:
            anystand = True
        else:
            continue
        if dist_box[0] is None:
            dist_box[0] = walk_dist(b, pos, 400)
        ds = [dist_box[0][v] for v in stand if dist_box[0].get(v) is not None]
        if not ds:
            continue
        d = min(ds)
        if best is None or d < best[0]:
            best = (d, (g, dr, kind, stand))
    return (best[1] if best is not None else None), anystand


def defend_v(b, ct, r, dc, mode, pos):
    """defend() with turret.verify on (5.1). The cover of every threat is answer_state's; the open threats are tried in
    order (the one I am already walking to first, then the nearest) and the first that has a spot I can reach is
    answered (5.1 item 5). Fixes of implementation defects named by diagnosis 1 (experiments/2026-11-21-v12-local/
    diag1.txt; 5.5 item 1's registered rule), all behind this switch:
      - the walked-to target is kept while it stays open (v11 kept only the spot, and lost it whenever the nearest
        threat changed as the builder moved: diag1 "on_going_moved" scenes walking between two targets);
      - a spot whose walk answers wait or blocked 4 turns in a row, or nopath, is marked bad for that target and the next
        spot is taken (diag1 "on_going_wait": a builder waiting behind a friend that never moves); 4 is Builder.go's own
        jam count (builder.py go: "after 4 blocked or pathless turns in a row");
      - a spot where the build failed more than 4 times is marked bad (v11 only forgot it and could pick it again);
      - gunner spots with no reachable stand fall back to spike spots (5.5: "설 자리 없음 -> 다음 칸");
      - a spike spot holding a visible enemy builder is not a spot (added after the scene games, _enemy_bot_on).
    Value rules are v11's (gunner: ammo >= ammo_reserve, max_gunners, its cost; spike: Ti >= spike cost + 20), and for a
    spike only turret.verify opens also dec_strike.spend_ok, v14 linedef._pay_ok (13.2 G3)."""
    mem = b.mem
    W = b.W
    if not hasattr(b, "ans"):
        b.ans = {}
        b.def_v = None          # (g, dr, kind, stand, target)
        b.def_bad = {}          # target -> spots marked bad
        b.def_jam = (None, 0)   # (spot, turns its walk answered wait/blocked in a row)
        b.def_vfails = 0
    for t in [t for t in b.ans if t not in mem.eturrets]:
        del b.ans[t]
        b.def_bad.pop(t, None)
    allth = threats(b)
    ammo = ct.get_global_ammo()
    ti = ct.get_global_resources()
    open_ = [(t, et) for t, et in allth if not answer_state(b, ct, t, et, r, ammo)]
    if not open_:
        _why(b, "covered" if allth else "none", None, allth)
        return False
    keep = b.def_v
    open_.sort(key=lambda z: (0 if keep is not None and z[0] == keep[4] else 1,
                              abs(z[0] % W - pos.x) + abs(z[0] // W - pos.y)))
    live = set(t for t, e in allth)
    ngun = 0
    for g, e in mem.myturrets.items():
        if e == EntityType.GUNNER and any(covered_by(mem, g, t) for t in live):
            ngun += 1
    gun_ok = mode == "gunner" and ngun < dc["max_gunners"] and ammo >= dc["ammo_reserve"] and ti >= ct.get_gunner_cost()
    spike_paid = ti >= ct.get_spike_cost() + 20
    dist_box = [None]
    first_why = None
    best = None
    for t, et in open_:
        st = b.ans[t]
        bad = b.def_bad.get(t, ())
        beside = _spikes_beside(mem, t)
        # the ladder (5.1): gunner -> spike -> the second spike; once a spike of mine stands beside it (its clock ran
        # out, or it would not be open) the next rung is the second spike, not a gunner
        use_gunner = gun_ok and not st["gun_failed"] and not beside
        if use_gunner and _healers(b, ct, t) >= answer.HEALERS_NO_GUN:
            use_gunner = False             # 7 - 4 x 2 < 0: a gunner can never remove it (5.1 item 3)
        gspots = [(g, dr, "g") for g, dr in gunner_spots(b, t, et) if g not in bad] if use_gunner else []
        sspots = []
        # 13.2 G3: a spike only turret.verify opens (a second spike, or a target v11's cover would count as answered)
        # also passes linedef's pay rule (bots/v11/linedef.py:87-96: once the stock has reached the departure gate the
        # salvo's titanium stays); a target v11 itself would answer keeps v11's rule (Ti >= spike cost + 20)
        vopen = bool(beside) or covered(mem, t)
        if et != EntityType.SPIKE and spike_paid and len(beside) < answer.MAX_SPIKES and \
                (not vopen or dec_strike.spend_ok(b, ct, ct.get_spike_cost())):
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    gx = t % W + dx
                    gy = t // W + dy
                    if (dx or dy) and 0 <= gx < W and 0 <= gy < b.H:
                        gi = gy * W + gx
                        if mem.env[gi] not in (2, 5) and mem.bkind[gi] == 0 and gi not in mem.mines and gi not in bad \
                                and not _enemy_bot_on(b, ct, gi):
                            sspots.append((gi, None, "s"))
            if beside and sspots:
                # the second spike (5.1 item 4): the spots that hold or reach most of the stand tiles the first does not
                sc = [(answer.second_score(W, b.H, t, beside[0], g), (g, dr, k)) for g, dr, k in sspots]
                top = max(v for v, z in sc)
                sspots = [z for v, z in sc if v == top]
        groups = [gspots, sspots] if gspots else [sspots]
        anystand = False
        for grp in groups:
            if not grp:
                continue
            got, st_any = _choose(b, ct, mem, pos, grp, keep if keep is not None and keep[4] == t else None, dist_box)
            anystand = anystand or st_any
            if got is not None:
                best = got + (t,)
                break
        if best is not None:
            break
        if first_why is None:
            if gspots or sspots:
                first_why = ("unreach" if anystand else "nostand", t)
            elif et == EntityType.SPIKE:
                first_why = ("spiketgt", t)
            elif not spike_paid or (vopen and len(beside) < answer.MAX_SPIKES):
                first_why = ("unpaid", t)
            else:
                first_why = ("nospot", t)
    if best is None:
        _why(b, first_why[0], first_why[1], open_)
        b.def_v = None
        return False
    if keep is None or keep[0] != best[0] or keep[4] != best[4]:
        b.def_jam = (None, 0)
        b.def_vfails = 0
    b.def_v = best
    g, dr, kind, stand, t = best
    res = b.go(ct, set(stand), ("def", g))
    if res == "nopath":
        _why(b, "nopath", t, open_)
        b.def_bad.setdefault(t, set()).add(g)
        b.def_v = None
        return False
    if res != "here":
        _why(b, "going_" + str(res), t)
        if res in ("wait", "blocked"):
            n = b.def_jam[1] + 1 if b.def_jam[0] == g else 1
            b.def_jam = (g, n)
            if n >= 4:
                b.def_bad.setdefault(t, set()).add(g)
                b.def_v = None
                b.def_jam = (None, 0)
        else:
            b.def_jam = (None, 0)
        return True
    b.def_jam = (None, 0)
    P = Position(g % W, g // W)
    b.def_vfails += 1
    if b.def_vfails > 4:
        b.def_vfails = 0
        b.def_bad.setdefault(t, set()).add(g)
        b.def_v = None
    if kind == "g":
        if ct.get_global_resources() >= ct.get_gunner_cost() and ct.can_build_gunner(P, dr):
            ct.build_gunner(P, dr)
            mem.set_building(g, -1, 6, 1, 0)
            mem.myturrets[g] = EntityType.GUNNER
            b.did = True
            b.def_vfails = 0
            b.ev("gunner at (%d,%d) on (%d,%d)" % (P.x, P.y, t % W, t // W))
            _why(b, "built", t)
        else:
            _why(b, "cannot", t)
    else:
        live_n = _live_spikes_beside(b, ct, t)
        if live_n >= answer.MAX_SPIKES or (live_n == 1 and not beside_clock_out(b, t, r)):
            _why(b, "covered", None, open_)   # someone else's spike went up meanwhile: covered after all
            b.def_v = None
            return False
        vopen = live_n >= 1 or bool(_spikes_beside(mem, t)) or covered(mem, t)
        if vopen and not dec_strike.spend_ok(b, ct, ct.get_spike_cost()):
            _why(b, "unpaid", t, open_)          # 13.2 G3, checked again at the build
            return False
        if ct.get_global_resources() >= ct.get_spike_cost() and ct.can_build_spike(P):
            ct.build_spike(P)
            mem.set_building(g, -1, 6, 1, 0)
            mem.myturrets[g] = EntityType.SPIKE
            b.did = True
            b.def_vfails = 0
            b.ev("spike at (%d,%d) on (%d,%d)%s" % (P.x, P.y, t % W, t // W, " vopen" if vopen else ""))
            _why(b, "built", t)
            if vopen:
                # 13.2 G3: spikes only turret.verify opened, and those before FIRE (report lines only)
                b.stats["ver_open_spikes"] = b.stats.get("ver_open_spikes", 0) + 1
                if b.head[6] < comms.PH_FIRE:
                    b.stats["ver_open_spikes_prefire"] = b.stats.get("ver_open_spikes_prefire", 0) + 1
        else:
            _why(b, "cannot", t)
    return True


def beside_clock_out(b, t, r):
    """One spike of mine stands beside t: has its spike clock run out in my memory (the second spike may go up)?"""
    st = b.ans.get(t)
    et = b.mem.eturrets.get(t, (EntityType.SENTINEL, None))[0]
    return st is not None and st["spk"] is not None and r - st["spk"] >= answer.spike_clock(et)
