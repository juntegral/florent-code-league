"""Core turn: sense, team stance (hysteresis), spawn, ammo (docs/build-v16-2026-12-02.md 3, 4.1).

The stance is the one predicate every builder reads (alex 'cooked' form, docs/reference-alex-structure.md 0.3): a phase
(OPEN / EXPAND / SIEGE / RACE) plus a home-threat flag (DEFEND). Entry and exit thresholds differ."""
from fcode import Position

import log
from comms import Board
from const import (DEFEND, EXPAND, K_BAR, K_SPIKE, OPEN, RACE, SIEGE, STANCE_NAME, TH_BOT, TH_HARV, TH_LINE,
                   TH_SPIKE, TH_TURRET, TH_WALL, TURRETS)
from mem import Mem

HOME_D2 = 100          # a threat this close to the core (squared) is a home threat


class Core:
    def __init__(self, ct):
        self.mem = Mem(ct)
        self.board = Board()
        p = ct.get_position()
        self.mem.core = (p.x, p.y)
        self.phase = OPEN
        self.since = 0
        self.home = 0
        self.last_threat = -100
        self.spawned = 0
        self.spawn_rounds = []
        self.area = self.mem.W * self.mem.H
        self.ti_hist = []
        self.first_threat = None

    def b0(self):
        """Opening builders: the opening titanium goes into builders first (user ruling 2026-12-02 F1 #2)."""
        a = self.area
        if a < 260:
            return 3
        if a < 560:
            return 4
        return 5

    def turn(self, ct):
        r = ct.get_current_round()
        b = self.board
        b.read(ct)
        m = self.mem
        m.sense(ct, r)
        ti = ct.get_global_resources()
        # ---- home threats: what the core sees plus fresh reports near the core
        threat = 0
        for i in m.ebot:
            if m.core_d2(i, m.core) <= HOME_D2:
                threat += 1
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_BOT, x, y)
        for i, (k, rr) in m.eturret.items():
            if rr == r and m.core_d2(i, m.core) <= HOME_D2:
                threat += 2
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_SPIKE if k == K_SPIKE else TH_TURRET, x, y)
        for i, (k, rr) in m.ebuild.items():
            if rr == r and k == K_BAR and m.core_cheb(i, m.core) <= 1:
                threat += 1
                x, y = m.xy(i)
                b.put_threat(ct, r, TH_WALL, x, y)
        for (kind, x, y, a, d) in b.threats(r, 3):
            i = m.idx(x, y)
            if kind in (TH_LINE, TH_HARV):
                continue
            if m.core_d2(i, m.core) <= HOME_D2:
                threat += 1
        if threat:
            self.last_threat = r
            if self.first_threat is None:
                self.first_threat = r
        # ---- stance
        old = (self.phase, self.home)
        home = self.home
        if threat:
            home = 1
        elif r - self.last_threat > 20:
            home = 0
        phase = self.phase
        if phase == OPEN and (r >= 30 or threat):
            phase = EXPAND
        if phase == EXPAND and r >= 220 and ti >= 200 and not home:
            phase = SIEGE
        if phase == SIEGE and (ti < 40 and r - self.since > 60):
            phase = EXPAND
        if phase in (EXPAND, SIEGE) and r >= 940:
            phase = RACE
        if phase != self.phase:
            self.since = r
        self.phase, self.home = phase, home
        if (phase, home) != old:
            log.dl(ct, "STANCE", STANCE_NAME[phase] + ("+DEFEND" if home else ""), "threat=%d" % threat, "ti=%d" % ti)
        b.put_stance(ct, phase, self.since, home)
        if m.ecore is not None and b.ecore() is None:
            b.put_ecore(ct, m.ecore)
        # ---- spawn
        self.spawn(ct, r, ti, threat)
        # ---- ammo: Voltium only pays for ammunition; converting never costs a spawn
        try:
            v = ct.get_global_voltium()
            if v > 0 and ct.can_convert_ammo(v):
                ct.convert_ammo(v)
        except Exception:
            pass

    def alive(self, r):
        recent = sum(1 for s in self.spawn_rounds if r - s <= 2)
        return self.board.alive_claims(r) + recent

    def spawn(self, ct, r, ti, threat):
        if not ct.can_act():
            return
        cost = ct.get_builder_bot_cost()
        if ti < cost:
            return
        alive = self.alive(r)
        want = False
        b0 = self.b0()
        if alive < b0:
            want = True                                   # opening / replacement
        elif threat and alive < b0 + 2 and ti >= cost + 30:
            want = True                                   # defenders
        elif r >= 80 and alive < 8 and ti >= cost + 200 + 20 * alive:
            want = True                                   # unspent titanium: more hands
        if not want:
            return
        m = self.mem
        cx, cy = m.core
        tgt = m.enemy_core_guess() or (m.W // 2, m.H // 2)
        best, bd = None, 1 << 30
        for dx in range(-1, 3):
            for dy in range(-1, 3):
                if 0 <= dx <= 1 and 0 <= dy <= 1:
                    continue
                x, y = cx + dx, cy + dy
                if not m.inb(x, y):
                    continue
                q = Position(x, y)
                if not ct.can_spawn(q):
                    continue
                d = (x - tgt[0]) ** 2 + (y - tgt[1]) ** 2
                if (self.spawned % 2) == 1:
                    d = -d if self.spawned > 2 else d
                if d < bd:
                    best, bd = q, d
        if best is None:
            return
        ct.spawn_builder(best)
        self.spawned += 1
        self.spawn_rounds.append(r)
        self.spawn_rounds = self.spawn_rounds[-6:]
        self.board.put_spawn(ct, self.spawned, r)
