"""The spike helpers and the raid (raid.dry, builder side; the spike axis items 12-13 of loop/queue.md, home_clear and forward,
were removed 2026-11-26: docs/cleanup-r1-2026-11-26.md). Rule facts (rules/register.jsonl): a spike strikes its 8
neighbours every 4 rounds for 12 (R-SPK-01) and needs no ammo (doc:1119); on each tile it hits the enemy bot there, and
the enemy building only when no enemy bot stands on that tile (R-SPK-03); one strike removes the enemy mines on all 8
tiles (R-MIN-03); no spike may stand on the 4x4 block around the enemy core (R-SPK-02); my spikes never hit my own
units. A heal gives +4 HP for 1 Ti to my entities on one orthogonal tile (R-HEAL-01)."""
from fcode import EntityType, Position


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
    """Orthogonal neighbours of g a builder can stand on, out of reach of every known enemy spike."""
    mem = b.mem
    return [v for v, d in mem.nbrs(g) if b.standable(v) and v not in mem.mines and not in_reach(b.W, v, spikes)]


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


def _raid_find(b, sp, en, pos):
    mem = b.mem
    W = b.W
    seen = set()
    best = None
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
                if not raid_rule(b, g, sp, en):
                    continue
                # order (5.2 item 2): nearest to the enemy core block, then more enemy line tiles, then nearest to me
                key = (cheb_block(gx, gy, en), -_enemy_line_n(b, g), abs(gx - pos.x) + abs(gy - pos.y), g)
                if best is None or key < best:
                    best = key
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
