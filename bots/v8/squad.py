"""The sentinel salvo, builder side (docs/strategy-v2.md da-6): walk to the rally ring, then build sentinels 3-5 tiles
(Chebyshev) from the enemy core block, out of reach of spikes beside the core (a spike reaches its 8 neighbours only,
R-SPK-01, so a home spike on the core's ring reaches 2 tiles from the block), each facing a core tile on its line
(5 tiles straight, 4 diagonal: R-TUR-02). Sentinels hold fire until the core's S_SQUAD fire bit (turret.py)."""
from fcode import Direction, EntityType, Position

import comms
from mapmem import K_CONV, K_SPLIT

D8 = ((0, -1, Direction.NORTH), (1, -1, Direction.NORTHEAST), (1, 0, Direction.EAST), (1, 1, Direction.SOUTHEAST),
      (0, 1, Direction.SOUTH), (-1, 1, Direction.SOUTHWEST), (-1, 0, Direction.WEST), (-1, -1, Direction.NORTHWEST))


def cheb_block(x, y, ex, ey):
    """Chebyshev distance from (x, y) to the 2x2 block whose top-left is (ex, ey)."""
    dx = max(ex - x, 0, x - (ex + 1))
    dy = max(ey - y, 0, y - (ey + 1))
    return max(dx, dy)


def spike_near(mem, i):
    W = mem.W
    x = i % W
    y = i // W
    for (t, (et, dr)) in mem.eturrets.items():
        if et == EntityType.SPIKE and abs(t % W - x) <= 1 and abs(t // W - y) <= 1:
            return True
    return False


class Squad:
    def __init__(self, b):
        self.b = b
        self.arrived_sent = False
        self.built = 0
        self.spots = None
        self.spots_key = None
        self.spots_r = -100
        self.target = None
        self.fails = 0
        self.bad = set()

    def enemy(self):
        b = self.b
        mem = b.mem
        if mem.enemy_core is not None:
            return mem.enemy_core
        return mem.enemy_guess(b.core_xy())

    def rally_goals(self, e):
        b = self.b
        mem = b.mem
        W = b.W
        rd = b.cfg["strike"]["rally_dist"]
        goals = set()
        for y in range(max(0, e[1] - rd), min(b.H, e[1] + 2 + rd)):
            for x in range(max(0, e[0] - rd), min(W, e[0] + 2 + rd)):
                c = cheb_block(x, y, e[0], e[1])
                if rd - 1 <= c <= rd:
                    i = y * W + x
                    if b.standable(i) and i not in mem.mines and (mem.danger is None or mem.danger[i] == 0):
                        goals.add(i)
        return b.narrow(goals)

    def compute_spots(self, e):
        b = self.b
        mem = b.mem
        W = b.W
        H = b.H
        sc = b.cfg["strike"]
        lo = sc["ring_min"]
        hi = sc["ring_max"]
        core = set((e[0] + a, e[1] + c) for a in (0, 1) for c in (0, 1))
        out = []
        for y in range(max(0, e[1] - hi), min(H, e[1] + 2 + hi)):
            for x in range(max(0, e[0] - hi), min(W, e[0] + 2 + hi)):
                d = cheb_block(x, y, e[0], e[1])
                if d < lo or d > hi:
                    continue
                i = y * W + x
                if mem.env[i] in (2, 5) or mem.bkind[i] != 0 or i in mem.mines or i in self.bad:
                    continue
                if sc["avoid_spike"] and spike_near(mem, i):
                    continue
                face = None
                for dx, dy, dr in D8:
                    reach = 5 if (dx == 0 or dy == 0) else 4
                    for k in range(1, reach + 1):
                        if (x + k * dx, y + k * dy) in core:
                            face = dr
                            break
                    if face is not None:
                        break
                if face is None:
                    continue
                stand = [v for v, dd in mem.nbrs(i) if b.standable(v) and v not in mem.mines]
                if not stand:
                    continue
                out.append((i, face, d))
        return out

    def turn(self, ct, r, phase, sq):
        """Returns True when the turn was used."""
        b = self.b
        mem = b.mem
        e = self.enemy()
        if e is None:
            return False
        pos = ct.get_position()
        me = pos.y * b.W + pos.x
        if phase == comms.PH_GO:
            lc = b.cfg["lean"]
            if lc["on"] and lc["sym_fill"] and r >= getattr(self, "fill_next", 0):
                # strike.lean: walls on my side stand on theirs too (the squad otherwise plans through unknown walls,
                # experiments/2026-11-20-v8-local/squad_diag.md)
                self.fill_next = r + lc["fill_every"]
                if mem.fill_sym():
                    b.path = None
            goals = self.rally_goals(e)
            if me in goals or cheb_block(pos.x, pos.y, e[0], e[1]) <= b.cfg["strike"]["rally_dist"]:
                if not self.arrived_sent:
                    self.arrived_sent = True
                    b.queue.append({"typ": comms.R_SQUAD, "x": 1, "y": 0, "sent": 0})
                return True
            if not goals:
                if b.logon:
                    b.ev("squad GO: no rally goals")
                return False
            res = b.go(ct, goals, ("rally", e))
            if b.logon and r % 5 == 0:
                b.ev("squad GO: pos (%d,%d) cheb %d goals %d res %s" % (pos.x, pos.y, cheb_block(pos.x, pos.y, e[0], e[1]),
                                                                    len(goals), res))
            return res != "nopath"
        # placing and firing: build my share of sentinels, then more if the salvo is short and titanium allows
        sc = b.cfg["strike"]
        share = (sc["guns"] + max(1, bin(sq["mask"]).count("1")) - 1) // max(1, bin(sq["mask"]).count("1"))
        want = self.built < share or (sc["reinforce"] and sq["built"] < sc["guns"] and self.built < share + 2)
        if not want:
            return self.guard(ct, e)
        if self.spots is None or self.spots_key != e or r - self.spots_r >= 10:
            if ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"] // 2:
                return True
            self.spots = self.compute_spots(e)
            self.spots_key = e
            self.spots_r = r
            self.target = None
        if self.target is not None:
            i, face, d = self.target
            if mem.bkind[i] != 0 or i in mem.mines:
                self.target = None
        if self.target is None:
            best = None
            bd = 0
            for (i, face, d) in self.spots:
                if mem.bkind[i] != 0:
                    continue
                dist = abs(i % b.W - pos.x) + abs(i // b.W - pos.y) - d    # near me, then far from the core
                if best is None or dist < bd:
                    best = (i, face, d)
                    bd = dist
            self.target = best
            self.fails = 0
        if self.target is None:
            return self.guard(ct, e)
        i, face, d = self.target
        stand = b.narrow(set(v for v, dd in mem.nbrs(i) if b.standable(v) and v not in mem.mines))
        if not stand:
            self.bad.add(i)
            self.target = None
            return True
        res = b.go(ct, stand, ("spot", i))
        if res == "nopath":
            self.bad.add(i)
            self.target = None
            return True
        if res != "here":
            return True
        P = Position(i % b.W, i // b.W)
        if ct.get_global_resources() < ct.get_sentinel_cost():
            return True
        if ct.can_build_sentinel(P, face):
            ct.build_sentinel(P, face)
            mem.set_building(i, -1, 6, 1, 0)
            mem.myturrets[i] = EntityType.SENTINEL
            self.built += 1
            b.did = True
            b.queue.append({"typ": comms.R_SQUAD, "x": 2, "y": self.built, "sent": 0})
            b.ev("sentinel at (%d,%d) facing %s" % (P.x, P.y, face))
            self.target = None
        else:
            self.fails += 1
            if self.fails >= 3:
                self.bad.add(i)
                self.target = None
        return True

    def guard(self, ct, e):
        """Stay beside my sentinels; heal_adjacent (builder turn) mends them."""
        b = self.b
        mem = b.mem
        mine = [t for t, et in mem.myturrets.items() if et == EntityType.SENTINEL
                and cheb_block(t % b.W, t // b.W, e[0], e[1]) <= b.cfg["strike"]["ring_max"] + 1]
        if not mine:
            return False
        goals = set()
        for t in mine:
            for v, dd in mem.nbrs(t):
                if b.standable(v) and v not in mem.mines:
                    goals.add(v)
        goals = b.narrow(goals)
        pos = ct.get_position()
        me = pos.y * b.W + pos.x
        if me in goals or not goals:
            return True
        b.go(ct, goals, ("sguard",))
        return True
