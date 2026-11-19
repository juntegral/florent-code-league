"""The core: ore board, assignments, spawning."""
import random

from fcode import EntityType, Position

import comms
from mapmem import KINDMAP, MapMem


class CoreUnit:
    def __init__(self, ct, cfg):
        self.cfg = cfg
        self.rng = random.Random(ct.get_id() * 7919 + 13)
        self.mem = MapMem(ct)
        pos = ct.get_position()
        self.cx = pos.x
        self.cy = pos.y
        self.mem.my_core = (self.cx, self.cy)
        self.W = self.mem.W
        self.H = self.mem.H
        self.pit = ct.get_pit() is not None
        self.ores = {}            # (x, y) -> entry dict, every ore the core knows
        self.skipped = set()
        self.n_spawned = 0
        self.last_spawn = -1000
        self.penalty = {}         # worker number -> round until which it gets no task
        self.last_rep = {12: -1, 13: -1}
        self.last_hp = ct.get_hp()
        self.threat_until = -1
        self.ex = 0
        self.ey = 0
        self.eknown = 0
        self.tx = 0
        self.ty = 0
        self.tvalid = 0
        self.threat = 0
        self.sym_done = None      # symmetry code used for the last enemy-side expansion
        area = self.W * self.H
        by = cfg["bots"]["by_area"]
        self.target_n = cfg["bots"]["n"]
        if by:
            for thr, n in by:
                if area <= thr:
                    self.target_n = n
                    break
            else:
                self.target_n = by[-1][1]

    # ---- geometry
    def dist_to_core(self, x, y):
        dx = max(self.cx - x, 0, x - (self.cx + 1))
        dy = max(self.cy - y, 0, y - (self.cy + 1))
        return dx + dy

    def key(self, e):
        return (e["kind"], self.dist_to_core(e["x"], e["y"]))

    # ---- board bookkeeping
    def add_ore(self, ct, x, y, kind):
        if (x, y) in self.ores or (x, y) in self.skipped:
            return
        if x < 0 or y < 0 or x >= self.W or y >= self.H:
            return
        if kind == 1 and self.cfg["econ"]["voltium"] == "ignore":
            self.skipped.add((x, y))
            return
        if self.pit and ct.pit_separates(Position(x, y), Position(self.cx, self.cy)):
            self.skipped.add((x, y))
            return
        self.ores[(x, y)] = {"x": x, "y": y, "kind": kind, "state": comms.ST_OPEN, "asg": 7, "since": 0}

    def expand_sym(self, ct):
        if not self.cfg["econ"]["claim_enemy_side"]:
            return
        code = self.mem.sym_code()
        if code == 0:
            return
        for (x, y), e in list(self.ores.items()):
            px, py = self.mem.partner_xy(code, x, y)
            self.add_ore(ct, px, py, e["kind"])

    def close(self, x, y):
        e = self.ores.get((x, y))
        if e is not None:
            e["state"] = comms.ST_CLOSED
            e["asg"] = 7

    # ---- per-round steps
    def sense(self, ct, r):
        if r == 0:
            ores, enemy = self.mem.sense(ct)
            for x, y, k in ores:
                self.add_ore(ct, x, y, k)
            # ore tiles that already carry a building at round 0 are not free, nothing to add
            if self.mem.enemy_core is not None:
                self.eknown = 1
                self.ex, self.ey = self.mem.enemy_core
        hp = ct.get_hp()
        if hp < self.last_hp:
            self.threat_until = r + 10
        self.last_hp = hp
        near = False
        tx = ty = 0
        if hp < ct.get_max_hp() or r < self.threat_until:
            me = ct.get_team()
            for b in ct.get_nearby_entities(self.cfg["defense"]["threat_r2"]):
                if ct.get_team(b) == me:
                    continue
                et = ct.get_entity_type(b)
                if KINDMAP.get(et, 0) == 6 or et == EntityType.BUILDER_BOT:
                    p = ct.get_position(b)
                    near = True
                    tx, ty = p.x, p.y
                    break
        self.threat = 1 if (r < self.threat_until or near) else 0
        self.tvalid = 1 if near else 0
        self.tx, self.ty = tx, ty

    def process_reports(self, ct):
        for s in comms.S_REP:
            v = ct.read_store(s)
            if v == self.last_rep[s] or (v >> 31) & 1 == 0:
                continue
            self.last_rep[s] = v
            x, y, typ, sender, stamp, _ = comms.unpack_report(v)
            if typ == comms.R_TI:
                self.add_ore(ct, x, y, 0)
            elif typ == comms.R_VOLT:
                self.add_ore(ct, x, y, 1)
            elif typ == comms.R_DONE or typ == comms.R_BLOCKED:
                self.close(x, y)
            elif typ == comms.R_ENEMY_CORE:
                if self.eknown == 0:
                    self.eknown = 1
                    self.ex, self.ey = x, y
                    self.mem.set_enemy_core(x, y)
            elif typ == comms.R_SYM:
                if x in (1, 2, 3) and len(self.mem.cands) != 1:
                    self.mem.cands = [x]
        self.expand_sym(ct)

    def assign(self, r):
        timeout = self.cfg["econ"]["assign_timeout"]
        busy = set()
        for e in self.ores.values():
            if e["state"] == comms.ST_CLAIMED:
                if r - e["since"] > timeout:
                    self.penalty[e["asg"]] = r + 100
                    e["state"] = comms.ST_OPEN
                    e["asg"] = 7
                else:
                    busy.add(e["asg"])
        free = [w for w in range(min(self.n_spawned, 7)) if w not in busy and self.penalty.get(w, -1) <= r]
        if not free:
            return
        opens = [e for e in self.ores.values() if e["state"] == comms.ST_OPEN]
        opens.sort(key=self.key)
        for e in opens:
            if not free:
                break
            e["state"] = comms.ST_CLAIMED
            e["asg"] = free.pop(0)
            e["since"] = r

    def first_open(self):
        opens = [e for e in self.ores.values() if e["state"] == comms.ST_OPEN]
        if not opens:
            return None
        return min(opens, key=self.key)

    def spawn(self, ct, r):
        if self.n_spawned >= self.target_n:
            return False
        if r - self.last_spawn < self.cfg["bots"]["spawn_gap"]:
            return False
        if ct.get_global_resources() < ct.get_builder_bot_cost() + self.cfg["bots"]["reserve_ti"]:
            return False
        fo = self.first_open()
        best = None
        bd = 0
        for dx in range(-1, 3):
            for dy in range(-1, 3):
                if 0 <= dx <= 1 and 0 <= dy <= 1:
                    continue
                x = self.cx + dx
                y = self.cy + dy
                if x < 0 or y < 0 or x >= self.W or y >= self.H:
                    continue
                p = Position(x, y)
                if not ct.can_spawn(p):
                    continue
                d = 0 if fo is None else abs(x - fo["x"]) + abs(y - fo["y"])
                if best is None or d < bd:
                    best = p
                    bd = d
        if best is None:
            return False
        new_id = ct.spawn_builder(best)
        ct.write_store(comms.S_NEWID, new_id & comms.M32)
        ct.write_store(comms.S_NEWNUM, (self.n_spawned & 63) | (0 << 6))
        self.n_spawned += 1
        self.last_spawn = r
        return True

    def write_all(self, ct):
        ct.write_store(comms.S_HEAD, comms.pack_head(self.cx, self.cy, 1, self.mem.sym_code(), self.n_spawned, self.threat, 0))
        ct.write_store(comms.S_ENEMY, comms.pack_enemy(self.ex, self.ey, self.eknown, self.tx, self.ty, self.tvalid))
        claimed = [e for e in self.ores.values() if e["state"] == comms.ST_CLAIMED]
        opens = sorted([e for e in self.ores.values() if e["state"] == comms.ST_OPEN], key=self.key)
        closed = [e for e in self.ores.values() if e["state"] == comms.ST_CLOSED]
        per = comms.board_per_slot(self.W, self.H)
        sel = (claimed + opens + closed)[:comms.board_capacity(self.W, self.H)]
        vals = [0] * (comms.N_BOARD // 2)
        for k, e in enumerate(sel):
            ent = comms.pack_entry(e["x"], e["y"], e["kind"], e["state"], e["asg"], self.W, self.H)
            vals[k // per] |= ent << ((32 // per) * (k % per))
        for s in range(len(vals)):
            ct.write_store(comms.S_BOARD + s, vals[s] & comms.M32)

    def turn(self, ct):
        r = ct.get_current_round()
        self.sense(ct, r)
        self.process_reports(ct)
        self.assign(r)
        if self.spawn(ct, r):
            self.assign(r)
        self.write_all(ct)
