"""Anti-turret defence (docs/strategy-v2.md da-4 step 3): a home builder answers an enemy sentinel or gunner near my
core, or an enemy turret touching my buildings, with a gunner whose line reaches it (3 tiles straight, 2 diagonal:
R-TUR-02). A gunner's line stops at the first building or bot (R-GUN-01), so the tiles between must be empty.
Gunners fire from the shared ammo (doc:1074); with too little ammo, or no gunner tile, a spike goes beside the turret
(a spike hits the 8 tiles around it, R-SPK-01), but not beside a spike: it would hit back."""
from fcode import EntityType, Position

from mapmem import K_CONV, K_CORE, K_HARV
from squad import D8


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


def defend(b, ct, r):
    """Returns True when the turn was used."""
    dc = b.cfg["defense"]
    mode = dc["anti_turret"]
    if mode == "none" or b.eco:
        return False
    mem = b.mem
    if not mem.eturrets:
        return False
    c = b.core_xy()
    pos = ct.get_position()
    if c is not None and b.dist_core(pos.y * b.W + pos.x) > dc["heal_radius"] + 6:
        return False
    allth = threats(b)
    th = [(t, et) for (t, et) in allth if not covered(mem, t)]
    if not th:
        return False
    th.sort(key=lambda z: abs(z[0] % b.W - pos.x) + abs(z[0] // b.W - pos.y))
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
    if mem.blocked:
        # C3 b: no gunner or spike of mine on a tile in reach of a known enemy spike (a building there is hit when no
        # bot stands on it, R-SPK-03) or launcher
        spots = [z for z in spots if z[0] not in mem.blocked]
    if b.logon and r % 20 == 0:
        b.ev("defend th=%s ngun=%d ammo=%d ti=%d spots=%d" % ([(z[0] % b.W, z[0] // b.W) for z in th], ngun, ammo, ti, len(spots)))
    if not spots:
        return False
    # keep the spot chosen earlier while it is still a candidate (no switching back and forth)
    keep = getattr(b, "def_target", None)
    best = None
    if keep is not None:
        for g, dr, kind in spots:
            if g == keep[0] and kind == keep[2]:
                stand = [v for v, dd in mem.nbrs(g) if b.stand_ok(v) and v not in mem.mines]
                if stand:
                    best = (g, dr, kind, stand)
    if best is None:
        dist = walk_dist(b, pos, 400)
        bd = 0
        for g, dr, kind in spots:
            stand = [v for v, dd in mem.nbrs(g) if b.stand_ok(v) and v not in mem.mines]
            ds = [dist[v] for v in stand if dist.get(v) is not None]
            if not ds:
                continue
            d = min(ds)
            if best is None or d < bd:
                best = (g, dr, kind, stand)
                bd = d
    if best is None:
        b.def_target = None
        return False
    b.def_target = best
    g, dr, kind, stand = best
    res = b.go(ct, set(stand), ("def", g))
    if b.logon and r % 5 == 0:
        b.ev("defend go %s to (%d,%d) kind=%s res=%s" % ((t % b.W, t // b.W), g % b.W, g // b.W, kind, res))
    if res == "nopath":
        b.def_target = None
        return False
    if res != "here":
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
    else:
        if ct.get_global_resources() >= ct.get_spike_cost() and ct.can_build_spike(P):
            ct.build_spike(P)
            mem.set_building(g, -1, 6, 1, 0)
            mem.myturrets[g] = EntityType.SPIKE
            b.did = True
            b.ev("spike at (%d,%d) on (%d,%d)" % (P.x, P.y, t % b.W, t // b.W))
    return True
