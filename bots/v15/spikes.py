"""The spike helpers and the raid (raid.dry, builder side; the spike axis items 12-13 of loop/queue.md, home_clear and forward,
were removed 2026-11-26: docs/cleanup-r1-2026-11-26.md). Rule facts (rules/register.jsonl): a spike strikes its 8
neighbours every 4 rounds for 12 (R-SPK-01) and needs no ammo (doc:1119); on each tile it hits the enemy bot there, and
the enemy building only when no enemy bot stands on that tile (R-SPK-03); one strike removes the enemy mines on all 8
tiles (R-MIN-03); no spike may stand on the 4x4 block around the enemy core (R-SPK-02); my spikes never hit my own
units. A heal gives +4 HP for 1 Ti to my entities on one orthogonal tile (R-HEAL-01)."""
import comms
from fcode import EntityType, Position
from mapmem import K_HARV
from run_dlog import dl, p3


from params import CHAIN  # noqa: E402 (params.py world_rules)


def cheb_block(x, y, c):
    """Chebyshev distance from (x, y) to the 2x2 core block whose top-left is c."""
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def enemy_spikes(mem):
    return [t for t, (et, dr) in mem.eturrets.items() if et == EntityType.SPIKE]


def in_reach(W, i, spikes):
    x = i % W
    y = i // W
    for t in spikes:
        if abs(t % W - x) <= 1 and abs(t // W - y) <= 1:
            return True
    return False


def my_spike_near(mem, t):
    W = mem.W
    for g, et in mem.myturrets.items():
        if et == EntityType.SPIKE and abs(g % W - t % W) <= 1 and abs(g // W - t // W) <= 1:
            return g
    return None


def spot_ok(b, g, en):
    """Can a spike of mine go on tile g? Empty (as far as I know), not a found mine, not on the enemy core's 4x4 block."""
    mem = b.mem
    if mem.env[g] in (2, 5) or mem.bkind[g] != 0 or g in mem.mines:
        return False
    if en is not None and cheb_block(g % b.W, g // b.W, en) <= 1:
        return False        # R-SPK-02
    return True


def stands(b, g, spikes):
    """Orthogonal neighbours of g a builder can stand on, out of reach of every known enemy spike (and, nav.launcher, not
    beside a known enemy launcher: mem.lau_adj, empty when off; argument 12 12.10 C1-8, C3-5)."""
    mem = b.mem
    la = mem.lau_adj
    return [v for v, d in mem.nbrs(g) if b.standable(v) and v not in mem.mines and not in_reach(b.W, v, spikes)
            and v not in la]


def build_at(b, ct, g, stand, key):
    """Walk to a stand tile of g and build a spike there. Returns 'built', 'going', 'fail'."""
    res = b.go(ct, set(stand), key)
    if res == "nopath":
        return "fail"
    if res != "here":
        return "going"
    P = Position(g % b.W, g // b.W)
    if ct.get_global_resources() >= ct.get_spike_cost() and ct.can_build_spike(P):
        ct.build_spike(P)
        b.mem.set_building(g, -1, 6, 1, 0)
        b.mem.myturrets[g] = EntityType.SPIKE
        b.did = True
        return "built"
    return "fail"


# ---- v13 add-on raid.dry / raid.keep (docs/selection-argument-6.md 5.2-5.3 as amended in 13.2 O3, O9)
def _enemy_line_n(b, g):
    mem = b.mem
    W = b.W
    n = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x = g % W + dx
            y = g // W + dy
            if (dx or dy) and 0 <= x < W and 0 <= y < b.H:
                j = y * W + x
                if mem.bteam[j] == 2 and mem.bkind[j] in CHAIN:
                    n += 1
    return n


def raid_rule(b, g, sp, en):
    """A raid spot (5.2 item 1): empty and not on the enemy core's 4x4 block (spot_ok, R-SPK-02), at least 2 known enemy
    line tiles on its 8 neighbours (one builder heals 16 in 4 rounds, a spike hits each tile for 12: argument 6 10),
    out of the reach of every known enemy spike, a stand tile out of reach (stands), no spike of mine beside it."""
    return (spot_ok(b, g, en) and _enemy_line_n(b, g) >= 2 and not in_reach(b.W, g, sp) and bool(stands(b, g, sp))
            and my_spike_near(b.mem, g) is None)


def _harv_n(b, g):
    """Enemy harvesters on g's 8 neighbours (my map; the count of _kind)."""
    mem = b.mem
    W = b.W
    n = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x = g % W + dx
            y = g // W + dy
            if (dx or dy) and 0 <= x < W and 0 <= y < b.H:
                j = y * W + x
                if mem.bteam[j] == 2 and mem.bkind[j] == K_HARV:
                    n += 1
    return n


def _raid_find(b, sp, en, pos, bad=None):
    """bad: tiles left out (raid.off: targets whose stand had no walk or that refused the build), None for raid.dry.
    raid.order "ring" (v33, argument 12 15.2): enemy harvesters beside the tile first, then enemy chain tiles beside it, then
    nearest me; b.raid_ringn = the ring candidates (raid_rule kept, a harvester beside) of this look."""
    mem = b.mem
    W = b.W
    seen = set()
    best = None
    ring = bad is not None and b.cfg["raid"]["order"] == "ring"
    ringn = 0
    for i in range(mem.N):
        if mem.bteam[i] != 2 or mem.bkind[i] not in CHAIN:
            continue
        x = i % W
        y = i // W
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                gx = x + dx
                gy = y + dy
                if not ((dx or dy) and 0 <= gx < W and 0 <= gy < b.H):
                    continue
                g = gy * W + gx
                if g in seen:
                    continue
                seen.add(g)
                if bad is not None and g in bad:
                    continue
                if not raid_rule(b, g, sp, en):
                    continue
                if ring:
                    hn = _harv_n(b, g)
                    if hn:
                        ringn += 1
                    key = (-hn, -_enemy_line_n(b, g), abs(gx - pos.x) + abs(gy - pos.y), g)
                else:
                    # order (5.2 item 2): nearest to the enemy core block, then more enemy line tiles, then nearest to me
                    key = (cheb_block(gx, gy, en), -_enemy_line_n(b, g), abs(gx - pos.x) + abs(gy - pos.y), g)
                if best is None or key < best:
                    best = key
    b.raid_ringn = ringn
    return None if best is None else best[3]


def raid(b, ct, r):
    """raid.dry, builder side. Returns True when the turn was used. Runs only while the core names me the raider and only on
    the idle branch (no task, nothing to explore). The target is the first rule-keeping spot found, kept until it loses
    the rule (13.2 O9); with none known I walk toward the enemy core; there with none: the raid ends (back to normal).
    Titanium (13.2 O3): Ti >= spike + harvester, and + one more spike while a duel target is known at home."""
    mem = b.mem
    W = b.W
    c = b.core_xy()
    en = mem.enemy_guess(c)
    if b.raid_done or en is None or c is None:
        return False
    st = b.stats
    sp = enemy_spikes(mem)
    pos = ct.get_position()
    here = pos.y * W + pos.x
    if b.cfg["raid"]["keep"] and b.raid_g is not None:
        g = b.raid_g
        if g not in mem.myturrets:
            b.raid_g = None
            st["raid_keep_left_gone"] = st.get("raid_keep_left_gone", 0) + 1
        else:
            hits = sum(1 for s in sp if abs(s % W - g % W) <= 1 and abs(s // W - g // W) <= 1)
            near = _enemy_line_n(b, g) > 0 or hits > 0
            if hits >= 2:
                b.raid_g = None
                st["raid_keep_left_ne2"] = st.get("raid_keep_left_ne2", 0) + 1      # healing loses (argument 3 P18)
            elif not near:
                b.raid_g = None
                st["raid_keep_left_empty"] = st.get("raid_keep_left_empty", 0) + 1
            else:
                st["raid_keep_rounds"] = st.get("raid_keep_rounds", 0) + 1
                if mem.dir_between(here, g) >= 0 and not in_reach(W, here, sp):
                    P = Position(g % W, g // W)
                    bid = ct.get_tile_building_id(P)
                    if bid is not None and ct.get_hp(bid) <= ct.get_max_hp(bid) - 4 and ct.can_heal(P):
                        ct.heal(P)          # +4 a heal (R-HEAL-01)
                        b.did = True
                    return True
                sd = stands(b, g, sp)
                if not sd or b.go(ct, set(sd), ("rk", g)) == "nopath":
                    b.raid_g = None
                    st["raid_keep_left_nostand"] = st.get("raid_keep_left_nostand", 0) + 1
                return True
    t = b.raid_t
    if t is not None and not raid_rule(b, t, sp, en):
        st["raid_relock"] = st.get("raid_relock", 0) + 1
        t = b.raid_t = None
    near_core = cheb_block(pos.x, pos.y, en) <= 3
    if t is None and (r >= b.raid_look or near_core):
        if ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"] // 2:
            return True
        b.raid_look = r + 5         # the look gap of spike.forward (5.4)
        t = b.raid_t = _raid_find(b, sp, en, pos)
        if t is not None:
            b.ev("raid target (%d,%d) d=%d lines=%d" % (t % W, t // W, cheb_block(t % W, t // W, en),
                                                       _enemy_line_n(b, t)))
    if t is None:
        if near_core:
            b.raid_done = True
            st["raid_end_nocand"] = st.get("raid_end_nocand", 0) + 1
            b.ev("raid end: at the enemy core with no target")
            return False
        goals = set()
        for dx in range(-3, 5):
            for dy in range(-3, 5):
                x = en[0] + dx
                y = en[1] + dy
                if 0 <= x < W and 0 <= y < b.H and cheb_block(x, y, en) == 3:
                    goals.add(y * W + x)
        res = b.go(ct, goals, ("rw", en))
        if res == "nopath":
            b.raid_done = True
            st["raid_end_nopath"] = st.get("raid_end_nopath", 0) + 1
            return False
        return True
    sd = stands(b, t, sp)
    res = b.go(ct, set(sd), ("rt", t))
    if res == "nopath":
        b.raid_t = None
        return True
    if res != "here":
        return True
    if not ct.can_act():
        return True
    need = ct.get_spike_cost() + ct.get_harvester_cost() + (ct.get_spike_cost() if b.raid_duel else 0)
    if ct.get_global_resources() < need:
        st["raid_ref_pay"] = st.get("raid_ref_pay", 0) + 1
        return True             # standing out of reach (a stand tile), not building
    P = Position(t % W, t // W)
    if not ct.can_build_spike(P):
        b.raid_t = None
        return True
    ti0 = ct.get_global_resources()
    hv = ct.get_harvester_cost()
    ct.build_spike(P)
    mem.set_building(t, -1, 6, 1, 0)
    mem.myturrets[t] = EntityType.SPIKE
    b.did = True
    st["raid_spikes"] = st.get("raid_spikes", 0) + 1
    if b.logon:
        b.ev("raid spike (%d,%d) lines=%d d=%d ti0=%d ti=%d need=%d harv=%d duel=%d" % (
            t % W, t // W, _enemy_line_n(b, t), cheb_block(t % W, t // W, en), ti0, ct.get_global_resources(), need, hv,
            b.raid_duel))
    b.raid_t = None
    if b.cfg["raid"]["keep"]:
        b.raid_g = t
    return True


# ---- package 3 (docs/selection-argument-12.md 3.1, 3.2, 12.10 C1-5..C1-8, C2, 13.1, 13.3; docs/build-pkg3-2026-11-27.md)
def _kind(b, t):
    """`ring` when an enemy harvester stands on one of t's 8 neighbours (my map), else `cut` (argument 12 3.4)."""
    mem = b.mem
    W = b.W
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x = t % W + dx
            y = t // W + dy
            if (dx or dy) and 0 <= x < W and 0 <= y < b.H:
                j = y * W + x
                if mem.bteam[j] == 2 and mem.bkind[j] == K_HARV:
                    return "ring"
    return "cut"


def _ring3(b, en):
    goals = set()
    for dx in range(-3, 5):
        for dy in range(-3, 5):
            x = en[0] + dx
            y = en[1] + dy
            if 0 <= x < b.W and 0 <= y < b.H and cheb_block(x, y, en) == 3:
                goals.add(y * b.W + x)
    return goals


def raid_off(b, ct, r):
    """raid.off (C1), the raider's turn (Builder.turn, after defend, emergency and ld, before pulse; only while b.rd is
    open). True when the turn was used; False hands the turn down the chain (rd["end"] set when the raid ends: nocand,
    nopath). Sets rd["pnow"] to the pause of this turn (ti: waiting on a stand for spike + harvester; cpu: the look was put
    off) for commit_step. The target is found on my own map only (_raid_find, the order of argument 12 2: nearest the
    enemy core block, then more enemy line tiles, then nearest me), looked for when I have none and my sense added an
    enemy chain tile (mem.echain_ver), or 5 rounds passed, or I am within Chebyshev 3 of the enemy core; kept until it
    loses raid_rule or its stand has no walk (raid_relock). With none known I walk to the enemy core's Chebyshev-3 ring;
    there with none: nocand; no walk to the ring: nopath. No guard, no heal of my spike (12.9). Exceptions end the turn's
    raid branch (False), not the unit."""
    rd = b.rd
    rd["pnow"] = None
    try:
        return _raid_off(b, ct, r, rd)
    except Exception:
        return False


def _raid_off(b, ct, r, rd):
    mem = b.mem
    W = b.W
    c = b.core_xy()
    en = mem.enemy_guess(c)
    if en is None or c is None:
        rd["pnow"] = "noenemy"
        return False
    st = b.stats
    sp = enemy_spikes(mem)
    pos = ct.get_position()
    t = rd["t"]
    if t is not None and not raid_rule(b, t, sp, en):
        st["raid_relock"] = st.get("raid_relock", 0) + 1
        t = rd["t"] = None
    near_core = cheb_block(pos.x, pos.y, en) <= 3
    if t is None and (mem.echain_ver != rd["ever"] or r >= rd["look"] or near_core):
        if ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"] // 2:
            rd["pnow"] = "cpu"
            return True
        rd["look"] = r + 5
        rd["ever"] = mem.echain_ver
        t = rd["t"] = _raid_find(b, sp, en, pos, rd["bad"])
        if t is not None:
            p3(b.cfg, ct, b, "raid target", (t % W, t // W), "d=%d lines=%d kind=%s ringn=%d" % (
                cheb_block(t % W, t // W, en), _enemy_line_n(b, t), _kind(b, t), getattr(b, "raid_ringn", -1)))
    if t is None:
        if near_core:
            rd["end"] = "nocand"
            return False
        res = b.go(ct, _ring3(b, en), ("rw", en))
        if res == "nopath":
            rd["end"] = "nopath"
            return False
        return True
    sd = stands(b, t, sp)
    res = b.go(ct, set(sd), ("rt", t))
    if res == "nopath":
        st["raid_relock"] = st.get("raid_relock", 0) + 1
        rd["bad"].add(t)        # its stands have no walk now: not this target again in this raid
        rd["t"] = None
        rd["look"] = r          # look again next turn (the target lost its walk)
        return True
    if res != "here":
        return True
    if not ct.can_act():
        return True
    sc = ct.get_spike_cost()
    hv = ct.get_harvester_cost()
    if ct.get_global_resources() < sc + hv + b.cfg["raid"]["eco_keep"]:
        rd["pnow"] = "ti"
        return True             # standing on a stand tile (out of reach), not building: the harvester is not starved
    P = Position(t % W, t // W)
    if not ct.can_build_spike(P):
        if ct.get_tile_builder_bot_id(P) is None:
            rd["bad"].add(t)    # the engine refuses it with no bot on it (an enemy mine I cannot see, R-MIN-07)
        rd["t"] = None
        rd["look"] = r
        return True
    ti0 = ct.get_global_resources()
    kind = _kind(b, t)
    lines = _enemy_line_n(b, t)
    ct.build_spike(P)
    mem.set_building(t, -1, 6, 1, 0)
    mem.myturrets[t] = EntityType.SPIKE
    b.did = True
    rd["spikes"] += 1
    rd["t"] = None
    st["raid_spikes"] = st.get("raid_spikes", 0) + 1
    p3(b.cfg, ct, b, "raid spike", (P.x, P.y), "kind=%s lines=%d d=%d ti0=%d ti=%d hv=%d n=%d" % (
        kind, lines, cheb_block(P.x, P.y, en), ti0, ct.get_global_resources(), hv, rd["spikes"]))
    dl(b.cfg, ct, "raid.off", "spike", kind, (P.x, P.y), b)
    return True


def raid_commit(b, ct, r, st):
    """raid.off, the raider's promise slot b.rd (argument 12 4 (다), 12.10 C1-5): opened, paused and closed here only
    (Builder.commit_step, the end of every turn). Opens on the first turn end after the core named me (b.rd_named, read
    in read_comms), once a game (b.rd_done): a home alert or hold I held is let go, a task I held is dropped (the core
    gives the raider none). Closes when the core takes the name back (hit or dead: the core's `raid end` line) or my
    raid ended (nocand, nopath: `raid end` here and an R_SQUAD x = 3 report, y = 1 nocand / 2 nopath, to the core).
    Pause: the branch that took the turn when it was not the raid, or the raid's own pause (ti, cpu, noenemy); one
    `raid pause` line whenever it changes."""
    rd = b.rd
    if rd is None:
        if b.rd_named and not b.rd_done and not b.eco and b.num is not None:
            import dec_line
            if dec_line.holding(b):
                dec_line.hold_drop(b, r, "raid")
            elif b.ld is not None:
                dec_line.release(b, r, "raid", refuse=b.ld.get("src") == "core")
            if b.task is not None:
                if b.logon:
                    b.task_drop_dl(b.task, "raid_open")
                b.task = None
                b.path = None
            pos = ct.get_position()
            b.rd = {"n": b.num, "since": r, "spikes": 0, "pause": None, "pnow": None, "t": None, "look": r,
                    "ever": -1, "end": None, "bad": set()}
            p3(b.cfg, ct, b, "raid start", (pos.x, pos.y), "n=%d ti=%d" % (b.num, ct.get_global_resources()))
        return
    if rd["end"] is not None:
        why = rd["end"]
        it = {"typ": comms.R_SQUAD, "x": 3, "y": 1 if why == "nocand" else 2, "sent": 0}
        if b.rd_spawn:
            b.queue.insert(0, it)       # raid.pick "spawn": first, I self-destruct at the end of this turn
            b.rd_sd = why
        else:
            b.queue.append(it)
        p3(b.cfg, ct, b, "raid end", None, "why=%s n=%d since=%d spikes=%d%s" % (why, rd["n"], rd["since"], rd["spikes"],
                                                                               " sd=1" if b.rd_spawn else ""))
        b.rd = None
        b.rd_done = True
        b.path = None
        return
    if not b.rd_named:
        if b.rd_spawn:
            b.rd_sd = "close" if (b.rd_sdr and r >= b.rd_sdr) else "hit"   # the core took the name back (hit or close)
        p3(b.cfg, ct, b, "raid stop", None, "why=unnamed n=%d since=%d spikes=%d%s" % (
            rd["n"], rd["since"], rd["spikes"], (" sd=1 sdwhy=" + b.rd_sd) if b.rd_spawn else ""))
        b.rd = None
        b.rd_done = True
        b.path = None
        return
    p = rd["pnow"] if st == "raid" else st
    if p != rd["pause"]:
        rd["pause"] = p
        p3(b.cfg, ct, b, "raid pause", None, "why=%s" % (p or "none"))


def _enemy_half(b, here, c, en):
    """Nearer (Manhattan to the 2x2 block) the enemy core than mine (argument 12 3.2)."""
    x = here % b.W
    y = here // b.W
    de = max(en[0] - x, 0, x - (en[0] + 1)) + max(en[1] - y, 0, y - (en[1] + 1))
    dm = max(c[0] - x, 0, x - (c[0] + 1)) + max(c[1] - y, 0, y - (c[1] + 1))
    return de < dm


def _pass_spot(b, ct, need_salvo):
    """C2's spot from where I stand: (tile, need, salvo) of the best orthogonal neighbour keeping raid_rule (the order of
    _raid_find) when I am in the enemy half and Ti >= spike + harvester (+ the salvo's titanium); None otherwise.
    b.pass_reach counts my rounds in the enemy half (for the `pass none` line). No state change besides that count."""
    mem = b.mem
    c = b.core_xy()
    en = mem.enemy_guess(c)
    if en is None or c is None:
        return None
    pos = ct.get_position()
    here = pos.y * b.W + pos.x
    if not _enemy_half(b, here, c, en):
        return None
    if b.pass_r != ct.get_current_round():
        b.pass_r = ct.get_current_round()
        b.pass_reach += 1
    if ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"] // 2:
        return None
    sp = enemy_spikes(mem)
    best = None
    for v, d in mem.nbrs(here):
        if raid_rule(b, v, sp, en):
            key = (cheb_block(v % b.W, v // b.W, en), -_enemy_line_n(b, v), v)
            if best is None or key < best:
                best = key
    if best is None:
        return None
    salvo = 0
    if need_salvo:
        from dec_strike import salvo_need_ti
        salvo = int(salvo_need_ti(b.cfg, ct))
    need = ct.get_spike_cost() + ct.get_harvester_cost() + salvo + b.cfg["raid"]["eco_keep"]
    if ct.get_global_resources() < need:
        return None
    return best[2], need, salvo


def _in_squad_go(b):
    return b.num is not None and (b.sq["mask"] >> b.num) & 1 and b.head[6] >= comms.PH_GO


def passing(b, ct, r, st):
    """raid.pass (C2, argument 12 3.2, 12.10 C2): on an explore, guard or sweep step or the squad's rally wait (st), a
    builder that is not the raider places a spike on an orthogonal neighbour keeping raid_rule, from where it stands in
    the enemy half, when Ti >= spike + harvester (+ the salvo's titanium for a squad member in GO or later). True when it
    placed (the turn is used). Exceptions: False (the step goes on)."""
    if not b.pass_on or b.eco or b.rd is not None or b.rd_named:
        return False
    pf = b.cfg["push"]["from"]
    if pf and b.cfg["push"]["raid_stop"] and r >= pf:      # push.raid_stop (v35t): no raid.pass spike in the push
        return False
    try:
        if not ct.can_act():
            return False
        sq = bool(_in_squad_go(b))
        spot = _pass_spot(b, ct, sq)
        if spot is None:
            return False
        t, need, salvo = spot
        P = Position(t % b.W, t // b.W)
        if not ct.can_build_spike(P):
            return False
        mem = b.mem
        en = mem.enemy_guess(b.core_xy())
        ti0 = ct.get_global_resources()
        hv = ct.get_harvester_cost()
        kind = _kind(b, t)
        lines = _enemy_line_n(b, t)
        ct.build_spike(P)
        mem.set_building(t, -1, 6, 1, 0)
        mem.myturrets[t] = EntityType.SPIKE
        b.did = True
        b.pass_n += 1
        b.stats["pass_spikes"] = b.stats.get("pass_spikes", 0) + 1
        p3(b.cfg, ct, b, "pass spike", (P.x, P.y), "st=%s kind=%s lines=%d d=%d ti0=%d ti=%d hv=%d salvo=%d sq=%d" % (
            st, kind, lines, cheb_block(P.x, P.y, en), ti0, ct.get_global_resources(), hv, salvo, 1 if sq else 0))
        dl(b.cfg, ct, "raid.pass", "spike", st, (P.x, P.y), b)
        return True
    except Exception:
        return False


def pass_commit(b, ct, r, st):
    """raid.pass, the counting lines at the end of a turn (Builder.commit_step; debug.log only, no state a decision
    reads): once a game `pass skip st=task|defend|ld` (a raid tile beside me with the Ti gate open in the enemy half, on a
    turn a mandatory branch took: 13 / 12.8), once `pass enter` (my first round in the enemy half) and, at r150, `pass
    none reach=<my rounds in the enemy half>` when I printed no pass spike."""
    if not b.pass_on or b.eco or not b.logon:
        return
    try:
        if st in ("task", "defend", "ld") and not b.pass_skip_done and b.rd is None and not b.rd_named:
            spot = _pass_spot(b, ct, bool(_in_squad_go(b)))
            if spot is not None:
                b.pass_skip_done = True
                t = spot[0]
                p3(b.cfg, ct, b, "pass skip", (t % b.W, t // b.W), "st=%s need=%d" % (st, spot[1]))
        elif b.rd is None and not b.rd_named and b.pass_r != r:
            c = b.core_xy()
            en = b.mem.enemy_guess(c)
            if c is not None and en is not None:
                pos = ct.get_position()
                if _enemy_half(b, pos.y * b.W + pos.x, c, en):
                    b.pass_r = r
                    b.pass_reach += 1
        if b.pass_reach and not b.pass_entered:
            b.pass_entered = True
            p3(b.cfg, ct, b, "pass enter", None, "")
        if r >= 150 and not b.pass_none_done:
            b.pass_none_done = True
            if b.pass_n == 0:
                p3(b.cfg, ct, b, "pass none", None, "reach=%d" % b.pass_reach)
    except Exception:
        pass
