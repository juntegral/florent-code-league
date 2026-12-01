"""nav.launcher (package 3 part C3: docs/selection-argument-12.md 3.3, 12.4, 12.10 C3-1..C3-6; docs/build-pkg3-2026-11-27.md),
the builder side: the `lau known` line after a danger rebuild, the walk verdict lines, the stand filter and the step-off at
the start of a turn. Rule facts: a Launcher picks a builder up from its 8 neighbours only, not from Chebyshev 2, and a
launcher spawned after the bot picks it up in the round the bot walks in (R-LAU-05, P45); it throws to any bot-passable tile
in r2 26 (R-LAU-02) and a builder thrown onto its team's mine dies (R-MIN-06); a launcher does not run in the round it is
built and an older bot beside it can step off before its first turn (R-LAU-06, P46). MapMem.lau_adj holds the 8 neighbours
of every known enemy launcher (empty when the switch is off or on economy maps), so every function here is a no-op then."""
from fcode import EntityType, Position, Team
import world_econ

import comms
from mapmem import DIRS, DX, DY
from run_dlog import dl, p3


def _xy(W, t):
    return (t % W, t // W)


def known_dl(b, ct):
    """After MapMem.rebuild_danger: one `lau known` line (and dot) per launcher that entered lau_adj for the first time
    (the identity check's split point, 12.10 S2)."""
    mem = b.mem
    if not mem.lau_new:
        return
    for t in mem.lau_new:
        p3(b.cfg, ct, b, "lau known", _xy(b.W, t), "")
        dl(b.cfg, ct, "nav.launcher", "known", "known", _xy(b.W, t), b)
    mem.lau_new = []


def walk_dl(b, ct, br):
    """After nav.walk_bfs in Builder.go_inner: the launcher verdict of that walk (mem.lau_last). `lau avoid` once per
    launcher (the walk left its neighbours out), `lau forced` per new (launcher, branch, round) (a mandatory branch walks
    beside it: no other walk), `lau refuse` once per (launcher, branch) (an optional branch got no walk)."""
    mem = b.mem
    lv = mem.lau_last
    if lv is None:
        return
    kind, t = lv
    lt = mem.lau_of.get(t, t)
    W = b.W
    rest = "l=(%d,%d) br=%s" % (lt % W, lt // W, br)
    if kind == "avoid":
        if lt not in b.lau_avoided:
            b.lau_avoided.add(lt)
            p3(b.cfg, ct, b, "lau avoid", _xy(W, t), rest)
            dl(b.cfg, ct, "nav.launcher", "avoid", br or "-", _xy(W, t), b)
    elif kind == "forced":
        k = (lt, br, ct.get_current_round())
        if k != b.lau_forced_last:
            b.lau_forced_last = k
            p3(b.cfg, ct, b, "lau forced", _xy(W, t), rest)
            dl(b.cfg, ct, "nav.launcher", "forced", br or "-", _xy(W, t), b)
    elif kind == "refuse":
        k = (lt, br)
        if k not in b.lau_refused:
            b.lau_refused.add(k)
            p3(b.cfg, ct, b, "lau refuse", _xy(W, t), rest)


def drop(b, ct, tiles):
    """The stand filter (Builder.narrow, C3-5): the stand tiles off every known enemy launcher's neighbours. When it
    leaves none, none is used (the job is not done from there: the caller's own nostand / nopath / bad spot). One
    `lau stand_drop` line per (first tile of the set, emptied or not) and builder."""
    la = b.mem.lau_adj
    out = set(v for v in tiles if v not in la)
    if len(out) != len(tiles):
        k = (min(tiles), not out)
        if k not in b.lau_sd:
            b.lau_sd.add(k)
            t = min(v for v in tiles if v in la)
            lt = b.mem.lau_of.get(t, t)
            p3(b.cfg, ct, b, "lau stand_drop", _xy(b.W, t), "l=(%d,%d) n=%d left=%d br=%s" % (
                lt % b.W, lt // b.W, len(tiles), len(out), b.branch_now))
            dl(b.cfg, ct, "nav.launcher", "stand_drop", "left%d" % len(out), _xy(b.W, t), b)
    return out


def stepoff(b, ct, r):
    """C3-6: at the start of my turn (after the sense and the danger rebuild, before the chain), on a launcher-adjacent
    tile I step to an orthogonal neighbour off every launcher's neighbours and off found mines, whose mine check
    (Builder.step_safe) answers "ok"; the lowest path danger first, then the DIRS order. True when I stepped (the turn
    is used: Builder.turn ends it). None found: `lau noexit` and the chain goes on. Exceptions: False."""
    mem = b.mem
    la = mem.lau_adj
    try:
        pos = ct.get_position()
        W = b.W
        i = pos.y * W + pos.x
        if i not in la:
            return False
        lt = mem.lau_of.get(i, i)
        cand = []
        for k in range(4):
            x = pos.x + DX[k]
            y = pos.y + DY[k]
            if not (0 <= x < W and 0 <= y < b.H):
                continue
            j = y * W + x
            if j in la or j in mem.mines:
                continue
            dg = mem.danger[j] if mem.danger is not None else 0
            cand.append((dg, k, j))
        cand.sort()
        why = "none"
        for dg, k, j in cand:
            if not ct.can_move(DIRS[k]):
                why = "move"
                continue
            sf = b.step_safe(ct, j)
            if sf == "ok":
                ct.move(DIRS[k])
                b.did = True
                b.path = None
                p3(b.cfg, ct, b, "lau stepoff", (pos.x, pos.y), "l=(%d,%d) to=(%d,%d)" % (lt % W, lt // W, j % W, j // W))
                dl(b.cfg, ct, "nav.launcher", "stepoff", "stepoff", (pos.x, pos.y), b)
                return True
            why = sf
            if b.did:
                break           # step_safe hit a mine (clearing): my action is spent
        p3(b.cfg, ct, b, "lau noexit", (pos.x, pos.y), "l=(%d,%d) why=%s cand=%d" % (lt % W, lt // W, why, len(cand)))
        return False
    except Exception:
        return False


# ---- v52: our own launchers (raid.ferry, lau.snatch; docs/build-v52-2026-11-29.md). Probe ferry_q (rules/probes/bots/
# ferry_q, 2026-11-29): a launcher sees its own mine (get_nearby_buildings, get_tile_building_id), can_launch(own builder ->
# own mine) is True, a launcher can self_destruct() in the turn of its throw and the scale falls by its 10 at once (131 ->
# 121), and the thrown builder plays its next turn from the landing tile (5 tiles east at r2 25). A launcher has no memory
# of who built it, so the two jobs are told apart by the launcher tile's parity: (x + y) even = a ferry launcher (the raider
# builds it on the side facing the enemy core and waits on the opposite neighbour), odd = a snatch launcher (a home builder
# builds it beside an enemy builder near my core). A builder's 4 neighbours all have the parity opposite to its own tile.
FERRY_WAIT = 2      # rounds after its first run a ferry launcher waits for its raider before it self-destructs
FERRY_GAIN = 3      # the landing tile must be at least this much nearer the enemy core block than the raider's tile


def cheb_block(x, y, c):
    """Chebyshev distance from (x, y) to the 2x2 core block whose top-left is c."""
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def face_dir(x, y, en):
    """The orthogonal step from (x, y) toward the enemy core block (top-left en): the longer axis, x on a tie."""
    dx = en[0] + 0.5 - x
    dy = en[1] + 0.5 - y
    if abs(dx) >= abs(dy):
        return (1 if dx > 0 else -1, 0)
    return (0, 1 if dy > 0 else -1)


def _danger(ct, me):
    """Tiles (x, y) a thrown bot of mine should not land on, from the enemy buildings in this launcher's vision: Chebyshev
    1 of an enemy spike (R-SPK-01) or launcher (R-LAU-05), the raw lines of enemy gunners and sentinels."""
    out = set()
    for bid in ct.get_nearby_buildings():
        try:
            if ct.get_team(bid) == me:
                continue
            et = ct.get_entity_type(bid)
            q = ct.get_position(bid)
            if et == EntityType.SPIKE or et == EntityType.LAUNCHER:
                for ax in (-1, 0, 1):
                    for ay in (-1, 0, 1):
                        out.add((q.x + ax, q.y + ay))
            elif et == EntityType.GUNNER or et == EntityType.SENTINEL:
                for t in ct.get_attackable_tiles_from(q, ct.get_direction(bid), et):
                    out.add((t.x, t.y))
        except Exception:
            continue
    return out


def _wide_pit(ct):
    try:
        return ct.get_pit() is not None and not ct.pit_crossable()
    except Exception:
        return False


def _own_mines_near(b, x, y):
    """Mines of mine (my map) within r2 26 of (x, y)."""
    W, H = b.W, b.H
    n = 0
    for yy in range(max(0, y - 5), min(H, y + 6)):
        for xx in range(max(0, x - 5), min(W, x + 6)):
            if (xx - x) ** 2 + (yy - y) ** 2 <= 26 and b.mem.own_mine(yy * W + xx):
                n += 1
    return n


def ferry_step(b, ct, r):
    """raid.ferry (v52; spec D of experiments/2026-11-29-top7-study/README.md 5 and 2.4 of experiments/2026-11-29-alex-
    imitate/README.md): the raider's first turns. While r <= raid.ferry and within 8 rounds of my naming, once per raid: on
    a tile of odd parity, more than 8 from the enemy core block, Ti >= launcher + harvester + bots.reserve_ti, I build a
    launcher on my neighbour facing the enemy core (face_dir, the same from that tile), then wait beside it; its first run
    (the next round, after my turn: R-LAU-06) throws me and it self-destructs (launcher_turn). True when the turn is used
    (the build or the wait). Lines: dl raid.ferry build / landed / timeout."""
    rd = b.rd
    fy = b.fy
    if fy is None or fy["since"] != rd.get("since"):
        fy = b.fy = {"since": rd.get("since"), "st": "new", "r": None, "P": None}
    if fy["st"] == "done":
        return False
    pos = ct.get_position()
    P = (pos.x, pos.y)
    if fy["st"] == "built":
        if P != fy["P"] and max(abs(P[0] - fy["P"][0]), abs(P[1] - fy["P"][1])) <= 1:
            fy["st"] = "done"           # another branch walked me off before the throw
            dl(b.cfg, ct, "raid.ferry", "timeout", "moved", P, b)
            return False
        if P != fy["P"]:
            fy["st"] = "done"
            b.path = None
            en = b.mem.enemy_guess(b.core_xy())
            d0 = cheb_block(fy["P"][0], fy["P"][1], en) if en else -1
            d1 = cheb_block(P[0], P[1], en) if en else -1
            b.stats["ferry_landed"] = b.stats.get("ferry_landed", 0) + 1
            dl(b.cfg, ct, "raid.ferry", "landed", "from=%d,%d d=%d>%d" % (fy["P"][0], fy["P"][1], d0, d1), P, b)
            return False
        if r <= fy["r"] + 1 + FERRY_WAIT:
            return True             # wait beside my launcher (no action, no step)
        fy["st"] = "done"
        dl(b.cfg, ct, "raid.ferry", "timeout", "wait", P, b)
        return False
    if r > b.fy_cfg or r - (fy["since"] if fy["since"] is not None else r) > 8 or b.eco:
        fy["st"] = "done"
        return False
    en = b.mem.enemy_guess(b.core_xy())
    if en is None or cheb_block(P[0], P[1], en) <= 8:
        return False
    if (P[0] + P[1]) % 2 == 0 or not ct.can_act():
        return False                # an even tile: my next orthogonal step makes it odd
    d = face_dir(P[0], P[1], en)
    if face_dir(P[0] + d[0], P[1] + d[1], en) != d:
        return False
    # v61: the neighbour facing the enemy core first, then the side neighbours that do not step away from it (dot >= 0):
    # local andoya seat A r15 (V60 + raid.ferry): the facing neighbour (7,7) could not take a launcher, the raid's 8
    # rounds ran out and no ferry was ever built (experiments/2026-11-29-v61-choke/README.md). The launcher's pick-up
    # reaches me from any neighbour (r2 2, R-LAU-05) and its throw is measured from the launcher (r2 26), so a side
    # neighbour costs at most one tile of the throw.
    ex, ey = en[0] + 0.5 - P[0], en[1] + 0.5 - P[1]
    cand = [d] + sorted((q for q in ((1, 0), (-1, 0), (0, 1), (0, -1)) if q != d and q[0] * ex + q[1] * ey >= 0),
                        key=lambda q: -(q[0] * ex + q[1] * ey))
    try:
        if ct.get_global_resources() < ct.get_launcher_cost() + ct.get_harvester_cost() + b.cfg["bots"]["reserve_ti"]:
            return False
        L = None
        for q in cand:
            lp = Position(P[0] + q[0], P[1] + q[1])
            if ct.can_build_launcher(lp):
                L = (lp.x, lp.y)
                break
        if L is None:
            return False
        if world_econ.hold(b, ct, "ferry_lau", ct.get_launcher_cost()):
            return False
        ct.build_launcher(lp)
    except Exception:
        return False
    b.did = True
    fy["st"] = "built"
    fy["r"] = r
    fy["P"] = P
    b.stats["ferry_built"] = b.stats.get("ferry_built", 0) + 1
    dl(b.cfg, ct, "raid.ferry", "build", "L=%d,%d en=%d,%d" % (L[0], L[1], en[0], en[1]), P, b)
    return True


def half_dl(b, ct, r):
    """raid.off (v52 count line): the first round of each raid in which the raider is nearer the enemy core block than
    mine (Chebyshev to the blocks). dl raid.off half (chosen: team letter, round, rounds since the name)."""
    rd = b.rd
    if rd is None or b.half_since == rd.get("since"):
        return
    c = b.core_xy()
    en = b.mem.enemy_guess(c)
    if c is None or en is None:
        return
    p = ct.get_position()
    if cheb_block(p.x, p.y, en) < cheb_block(p.x, p.y, c):
        b.half_since = rd.get("since")
        dl(b.cfg, ct, "raid.off", "half", "%s r%d since=%s" % (
            "A" if ct.get_team() == Team.A else "B", r, rd.get("since")), None, b)


def snatch_step(b, ct, r):
    """lau.snatch (v52; 2.2 of experiments/2026-11-29-alex-imitate/README.md), the home builder's side: an enemy builder I
    see within Chebyshev cheb_r of my core block, no launcher of mine within Chebyshev 2 of it, Ti >= launcher + harvester
    + bots.reserve_ti, at most one build in 10 rounds: build a launcher on my odd-parity neighbour that is Chebyshev 1 of
    it (the one with more of my mines in r2 26 first); else, when no builder of mine I see is nearer to it and it is
    within Chebyshev 5 of me, walk to an even-parity stand from which such a neighbour exists. True when the turn is used.
    Line: dl lau.snatch build."""
    c = b.core_xy()
    if c is None or not ct.can_act() or r - b.sn_r < 10 or b.sn_k >= b.sn_cfg[2]:
        return False
    cheb_r = b.sn_cfg[0]
    me = ct.get_team()
    foes = []
    mine_b = []
    lau_my = []
    try:
        seen = set()
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            if ct.get_team(u) == me:
                mine_b.append((q.x, q.y))
            elif cheb_block(q.x, q.y, c) <= cheb_r:
                seen.add((q.x, q.y))
        # lingering only: an enemy builder that stood within Chebyshev 1 of its tile in my last turn (one passing by
        # is gone before the launcher's first run, R-LAU-06)
        prev = b.sn_prev if b.sn_prev_r == r - 1 else set()
        b.sn_prev = seen
        b.sn_prev_r = r
        foes = [q for q in seen if any(max(abs(q[0] - o[0]), abs(q[1] - o[1])) <= 1 for o in prev)]
        if not foes:
            return False
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) == me and ct.get_entity_type(bid) == EntityType.LAUNCHER:
                q = ct.get_position(bid)
                lau_my.append((q.x, q.y))
    except Exception:
        return False
    foes = [q for q in foes if not any(max(abs(q[0] - l[0]), abs(q[1] - l[1])) <= 2 for l in lau_my)]
    if not foes:
        return False
    try:
        if ct.get_global_resources() < ct.get_launcher_cost() + ct.get_harvester_cost() + b.cfg["bots"]["reserve_ti"]:
            return False
    except Exception:
        return False
    pos = ct.get_position()
    W, H = b.W, b.H

    def ok_l(x, y):
        if not (0 <= x < W and 0 <= y < H) or (x + y) % 2 == 0 or cheb_block(x, y, c) == 0:
            return False
        return any(max(abs(x - q[0]), abs(y - q[1])) == 1 for q in foes)

    best = None
    for k in range(4):
        x = pos.x + DX[k]
        y = pos.y + DY[k]
        if not ok_l(x, y):
            continue
        try:
            if not ct.can_build_launcher(Position(x, y)):
                continue
        except Exception:
            continue
        nm = _own_mines_near(b, x, y)
        if best is None or nm > best[0]:
            best = (nm, x, y)
    if best is not None and not world_econ.hold(b, ct, "snatch_lau", ct.get_launcher_cost()):
        try:
            ct.build_launcher(Position(best[1], best[2]))
        except Exception:
            return False
        b.did = True
        b.sn_r = r
        b.sn_k += 1
        b.stats["snatch_built"] = b.stats.get("snatch_built", 0) + 1
        dl(b.cfg, ct, "lau.snatch", "build", "L=%d,%d mines=%d" % (best[1], best[2], best[0]), (pos.x, pos.y), b)
        return True
    # walk: only the builder of mine nearest the foe (in my sight) goes
    q0 = min(foes, key=lambda q: max(abs(q[0] - pos.x), abs(q[1] - pos.y)))
    dme = max(abs(q0[0] - pos.x), abs(q0[1] - pos.y))
    if dme > 5 or any(max(abs(q0[0] - m[0]), abs(q0[1] - m[1])) < dme for m in mine_b if m != (pos.x, pos.y)):
        return False
    goals = set()
    for sx in range(q0[0] - 2, q0[0] + 3):
        for sy in range(q0[1] - 2, q0[1] + 3):
            if not (0 <= sx < W and 0 <= sy < H) or (sx + sy) % 2 == 1 or (sx, sy) == (pos.x, pos.y):
                continue
            try:
                if not ct.is_tile_passable(Position(sx, sy)):
                    continue
                if not any(ok_l(sx + DX[k], sy + DY[k]) and ct.is_tile_empty(Position(sx + DX[k], sy + DY[k]))
                           for k in range(4)):
                    continue
            except Exception:
                continue
            goals.add(sy * W + sx)
    if goals:
        goals = b.narrow(goals)
    if not goals:
        return False
    return b.go(ct, goals, ("snatch",)) == "moved"


def _launch(ct, src, t):
    try:
        if ct.can_launch(src, t):
            ct.launch(src, t)
            return True
    except Exception:
        pass
    return False


def _snatch_throw(ct, st, cfg, me, head):
    """The snatch: an enemy builder in my 8 neighbours (R-LAU-05), the one within Chebyshev 3 of my core block first;
    thrown (a) onto a mine of mine (R-MIN-06: it dies), (b) across a pit too wide to clear (R-PIT-04: it is lost), (c)
    else to the tile farthest from my core block, at least 3 farther than it stands, not beside a building of mine. True
    when thrown. Lines: dl lau.snatch kill_mine / kill_pit / push."""
    foes = []
    for u in ct.get_nearby_units(2):
        try:
            if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                s = (500 if head is not None and cheb_block(q.x, q.y, head) <= 3 else 0) + ct.get_hp(u)
                foes.append((s, q))
        except Exception:
            continue
    if not foes:
        return False
    foes.sort(key=lambda z: -z[0])
    fp = foes[0][1]
    mines = []
    mine_b = []
    for bid in ct.get_nearby_buildings():
        try:
            if ct.get_team(bid) != me:
                continue
            q = ct.get_position(bid)
            if ct.get_entity_type(bid) == EntityType.MINE:
                mines.append(q)
            else:
                mine_b.append((q.x, q.y))
        except Exception:
            continue
    mines.sort(key=lambda q: (q.x - fp.x) ** 2 + (q.y - fp.y) ** 2)
    for q in mines:
        if _launch(ct, fp, q):
            st.sn_n += 1
            dl(cfg, ct, "lau.snatch", "kill_mine", "from=%d,%d" % (fp.x, fp.y), (q.x, q.y))
            return True
    tiles = ct.get_nearby_tiles(26)
    if _wide_pit(ct):
        for q in tiles:
            try:
                if ct.pit_separates(fp, q) and _launch(ct, fp, q):
                    st.sn_n += 1
                    dl(cfg, ct, "lau.snatch", "kill_pit", "from=%d,%d" % (fp.x, fp.y), (q.x, q.y))
                    return True
            except Exception:
                continue
    if head is None:
        return False
    d0 = cheb_block(fp.x, fp.y, head)
    best = None
    for q in tiles:
        d = cheb_block(q.x, q.y, head)
        if d < d0 + 3:
            continue
        if any(max(abs(q.x - m[0]), abs(q.y - m[1])) <= 1 for m in mine_b):
            continue
        k = (d, -((q.x - fp.x) ** 2 + (q.y - fp.y) ** 2))
        if best is not None and k <= best[0]:
            continue
        try:
            if ct.can_launch(fp, q):
                best = (k, q)
        except Exception:
            continue
    if best is not None and _launch(ct, fp, best[1]):
        st.sn_n += 1
        dl(cfg, ct, "lau.snatch", "push", "from=%d,%d d=%d>%d" % (fp.x, fp.y, d0, best[0][0]), (best[1].x, best[1].y))
        return True
    return False


def _ferry_throw(ct, cfg, me, en):
    """The ferry: the one builder of mine on my orthogonal neighbours (the raider waits on the side away from the enemy
    core; R-LAU-06 lets it act first, so it stays); thrown to the tile in r2 26 nearest the enemy core block (the store's
    enemy core when known, else straight on along launcher - raider), off the danger tiles, not across a pit too wide to
    clear (R-PIT-04), at least FERRY_GAIN nearer than the raider stands. True when thrown."""
    p = ct.get_position()
    mine = []
    for k in range(4):
        q = Position(p.x + DX[k], p.y + DY[k])
        try:
            u = ct.get_tile_builder_bot_id(q)
            if u is not None and ct.get_team(u) == me:
                mine.append(q)
        except Exception:
            continue
    if len(mine) != 1:
        return False
    src = mine[0]
    d = (p.x - src.x, p.y - src.y)
    if en is not None:
        def score(x, y):
            return cheb_block(x, y, en) * 2 + (abs(x - en[0] - 0.5) + abs(y - en[1] - 0.5)) * 0.01
    else:
        def score(x, y):
            return -((x - src.x) * d[0] + (y - src.y) * d[1]) * 2 + abs((x - src.x) * d[1] - (y - src.y) * d[0]) * 0.5
    s0 = score(src.x, src.y)
    bad = _danger(ct, me)
    wide = _wide_pit(ct)
    best = None
    for q in ct.get_nearby_tiles(26):
        if (q.x, q.y) in bad:
            continue
        s = score(q.x, q.y)
        if s > s0 - 2 * FERRY_GAIN or (best is not None and s >= best[0]):
            continue
        try:
            if wide and ct.pit_separates(src, q):
                continue
            if ct.can_launch(src, q):
                best = (s, q)
        except Exception:
            continue
    if best is None or not _launch(ct, src, best[1]):
        return False
    dl(cfg, ct, "raid.ferry", "throw", "from=%d,%d en=%s" % (src.x, src.y, "%d,%d" % en if en else "-"),
       (best[1].x, best[1].y))
    return True


def launcher_turn(ct, st, cfg):
    """v52: a launcher of mine. Odd tile (a snatch launcher, lau.snatch): throw an enemy builder beside me (_snatch_throw);
    with no enemy builder in my vision for retire rounds, self-destruct (its +10 off the scale, R-SCALE-04; dl lau.snatch
    retire). Even tile (a ferry launcher, raid.ferry): from my first run to FERRY_WAIT rounds later throw my raider
    (_ferry_throw), then self-destruct; none thrown by then: self-destruct (dl raid.ferry timeout). Exceptions end the
    turn only."""
    try:
        r = ct.get_current_round()
        if st.lau_r0 is None:
            st.lau_r0 = r
        me = ct.get_team()
        p = ct.get_position()
        hv = comms.unpack_head(ct.read_store(comms.S_HEAD))
        head = (hv[0], hv[1]) if hv[2] else None
        sn = cfg["lau"]["snatch"]
        if (p.x + p.y) % 2 == 1:
            if not sn:
                return
            if ct.can_act() and _snatch_throw(ct, st, cfg, me, head):
                st.lau_idle = 0
                return
            seen = any(ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT
                       for u in ct.get_nearby_units(8))
            st.lau_idle = 0 if seen else st.lau_idle + 1
            if st.lau_idle >= sn[1]:
                dl(cfg, ct, "lau.snatch", "retire", "n=%d" % st.sn_n, (p.x, p.y))
                ct.self_destruct()
            return
        if not cfg["raid"]["ferry"]:
            return
        if sn and ct.can_act() and _snatch_throw(ct, st, cfg, me, head):
            return
        ev = comms.unpack_enemy(ct.read_store(comms.S_ENEMY))
        en = (ev[0], ev[1]) if ev[2] else None
        if ct.can_act() and _ferry_throw(ct, cfg, me, en):
            ct.self_destruct()
            return
        if r - st.lau_r0 >= FERRY_WAIT:
            dl(cfg, ct, "raid.ferry", "timeout", "launcher", (p.x, p.y))
            ct.self_destruct()
    except Exception:
        return
