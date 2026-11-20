"""The spike axis, builder side (loop/queue.md items 12-13). Rule facts (rules/register.jsonl): a spike strikes its 8
neighbours every 4 rounds for 12 (R-SPK-01) and needs no ammo (doc:1119); on each tile it hits the enemy bot there, and
the enemy building only when no enemy bot stands on that tile (R-SPK-03); one strike removes the enemy mines on all 8
tiles (R-MIN-03); no spike may stand on the 4x4 block around the enemy core (R-SPK-02); my spikes never hit my own
units. A heal gives +4 HP for 1 Ti to my entities on one orthogonal tile (R-HEAL-01).

home_clear (spike.home_clear): a spike of mine beside an enemy spike or a found enemy mine that is near my core or
touches my chains. Against a spike the two trade 12 every 4 rounds; the builder stays on a tile out of the enemy spike's
reach beside my spike and heals it, so mine outlasts it (+16 HP per 4 rounds against -12).
forward (spike.forward): a spike beside enemy chain tiles, on the empty tile that touches the most of them (each takes 12
every 4 rounds while no enemy bot stands on it), paid only when the salvo's titanium stays covered (strike.need_ti)."""
from fcode import EntityType, Position

import strike
from mapmem import K_CONV, K_HARV, K_SPLIT

CHAIN = (K_CONV, K_HARV, K_SPLIT)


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


def home_clear(b, ct, r):
    """Returns True when the turn was used."""
    sc = b.cfg["spike"]
    if not sc["home_clear"] or b.eco:
        return False
    mem = b.mem
    W = b.W
    pos = ct.get_position()
    here = pos.y * W + pos.x
    st = getattr(b, "hc", None)
    spikes = enemy_spikes(mem)
    # guarding a spike I built: stay beside it and heal it while its target lives
    if st is not None and st.get("built") is not None:
        g, t = st["built"], st["t"]
        alive = (t in mem.eturrets) if st["kind"] == "spike" else (t in mem.mines)
        if not alive or g not in mem.myturrets or r - st["since"] > sc["guard_rounds"]:
            b.hc = None
            return False
        P = Position(g % W, g // W)
        if mem.dir_between(here, g) >= 0:
            bid = ct.get_tile_building_id(P)
            if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(P):
                ct.heal(P)
                b.did = True
            return True
        sd = stands(b, g, spikes)
        if not sd:
            b.hc = None
            return False
        b.go(ct, set(sd), ("hcg", g))
        return True
    if st is None:
        if r < getattr(b, "hc_next", 0):
            return False
        b.hc_next = r + 3
        c = b.core_xy()
        en = mem.enemy_guess(c)
        mine_tiles = set(i for i in mem.conv) | set(mem.harv)
        cands = []
        for kind, ts in (("spike", spikes), ("mine", list(mem.mines))):
            for t in ts:
                x = t % W
                y = t // W
                if abs(x - pos.x) + abs(y - pos.y) > sc["reach"] or my_spike_near(mem, t) is not None:
                    continue
                near = c is not None and cheb_block(x, y, c) <= sc["home_r"]
                touch = any(abs(j % W - x) <= 1 and abs(j // W - y) <= 1 for j in mine_tiles)
                if not (near or touch):
                    continue
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        gx = x + dx
                        gy = y + dy
                        if (dx or dy) and 0 <= gx < W and 0 <= gy < b.H:
                            g = gy * W + gx
                            if spot_ok(b, g, en):
                                sd = stands(b, g, spikes)
                                if sd:
                                    d = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in sd)
                                    cands.append((0 if kind == "spike" else 1, d, g, t, kind))
        if not cands:
            return False
        cands.sort()
        k, d, g, t, kind = cands[0]
        st = {"g": g, "t": t, "kind": kind, "built": None, "since": r}
        b.hc = st
    if ct.get_global_resources() < ct.get_spike_cost() + sc["reserve"]:
        return False        # not affordable now: the builder goes on with its work
    g = st["g"]
    if mem.bkind[g] != 0 or r - st["since"] > 60:
        b.hc = None
        return False
    res = build_at(b, ct, g, stands(b, g, spikes) or [], ("hc", g))
    if res == "built":
        st["built"] = g
        st["since"] = r
        b.stats["home_spikes"] += 1
        if st["kind"] == "mine":
            # the first strike removes the mine (R-MIN-03) and nothing shows it: forget it a little later (a probe
            # finds it again if it is still there)
            b.mine_forget[st["t"]] = r + 6
            b.hc = None
        b.ev("home spike at (%d,%d) on %s (%d,%d)" % (g % W, g // W, st["kind"], st["t"] % W, st["t"] // W))
    elif res == "fail":
        b.hc = None
        return False
    return True


def forward(b, ct, r):
    """An idle builder (number >= forward_nums) puts a spike beside enemy chain tiles. Returns True when used."""
    sc = b.cfg["spike"]
    if not sc["forward"] or b.eco or b.num is None or b.num < sc["forward_nums"]:
        return False
    if getattr(b, "fw_n", 0) >= sc["forward_per_builder"] or r < getattr(b, "fw_next", 0):
        return False
    cost = ct.get_spike_cost()
    if ct.get_global_resources() < cost + max(sc["reserve"], strike.need_ti(ct, b.cfg["strike"]["guns"])):
        return False        # the salvo's titanium first (strike.py need_ti)
    mem = b.mem
    W = b.W
    pos = ct.get_position()
    st = getattr(b, "fw", None)
    if st is not None and (mem.bkind[st] != 0 or r - b.fw_since > 60):
        st = None
    if st is None:
        if r < getattr(b, "fw_look", 0) or ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"] // 2:
            return False
        b.fw_look = r + 5
        c = b.core_xy()
        en = mem.enemy_guess(c)
        spikes = enemy_spikes(mem)
        score = {}
        for i in range(mem.N):
            if mem.bteam[i] != 2 or mem.bkind[i] not in CHAIN:
                continue
            w = 1 + (1 if mem.bkind[i] == K_HARV and mem.env[i] == 4 else 0)     # a Voltium harvester counts twice
            if en is not None and cheb_block(i % W, i // W, en) <= 5:
                w += 1                                                          # chains near their core feed all
            x = i % W
            y = i // W
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    gx = x + dx
                    gy = y + dy
                    if (dx or dy) and 0 <= gx < W and 0 <= gy < b.H:
                        g = gy * W + gx
                        score[g] = score.get(g, 0) + w
        best = None
        for g, s in score.items():
            if s < sc["forward_min"] or not spot_ok(b, g, en) or my_spike_near(mem, g) is not None:
                continue
            n = sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx or dy) and 0 <= g % W + dx < W and 0 <= g // W + dy < b.H
                    and mem.bteam[(g // W + dy) * W + g % W + dx] == 2 and mem.bkind[(g // W + dy) * W + g % W + dx] in CHAIN)
            if n < sc["forward_min"]:
                continue
            sd = stands(b, g, spikes)
            if not sd:
                continue
            d = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in sd)
            key = (s - d / 10.0, -g)
            if best is None or key > best[0]:
                best = (key, g)
        if best is None:
            return False
        st = best[1]
        b.fw = st
        b.fw_since = r
    res = build_at(b, ct, st, stands(b, st, enemy_spikes(mem)) or [], ("fw", st))
    if res == "built":
        b.fw_n = getattr(b, "fw_n", 0) + 1
        b.fw_next = r + sc["forward_gap"]
        b.stats["forward_spikes"] += 1
        b.ev("forward spike at (%d,%d)" % (st % W, st // W))
        b.fw = None
    elif res == "fail":
        b.fw = None
        return False
    return True
