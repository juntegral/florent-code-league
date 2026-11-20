"""The core: ore board, assignments, worker numbers with liveness, respawn, alarm, pulse and cull control."""
import random
import sys

from fcode import EntityType, Position, ResourceType

import comms
import eco_sched
import eco_script
import strike
from mapmem import K_CONV, K_HARV, KINDMAP, MapMem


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
        self.eco = self.pit and not ct.pit_crossable()
        self.mode = comms.MODE_ECO if self.eco else comms.MODE_WAR
        bc = cfg["bots"]
        self.n_open = bc["eco_n_open"] if self.eco else bc["n_open"]
        self.n_max = min(7, max(self.n_open, bc["eco_n_max"] if self.eco else bc["n_max"]))
        self.ores = {}            # (x, y) -> entry dict, every ore the core knows
        self.skipped = set()
        self.n_spawned = 0
        self.last_spawn = -1000
        self.penalty = {}         # worker number -> round until which it gets no task
        self.last_rep = {12: -1, 13: -1}
        self.last_hp = ct.get_hp()
        self.alarm_until = -1
        self.threat_until = -1
        self.ex = 0
        self.ey = 0
        self.eknown = 0
        self.tx = 0
        self.ty = 0
        self.tvalid = 0
        self.tkind = 0
        self.alarm = 0
        self.workers = {}         # number -> {"id", "last", "idle", "born"}
        self.pulsers = []
        self.pulse_on = 0
        self.cull = set()         # worker numbers told to self-destruct
        self.pulse_run = 0        # pulsers in the current unbroken run (0: no run)
        self.cull_since = -1
        self.rate = 0.0           # estimated titanium per round arriving at the core through its entrances
        self.entr = []            # (building id) of my conveyors on core-side tiles that point into the core
        self.adj_harv = 0
        self.fp = set()
        for dx in (0, 1):
            for dy in (0, 1):
                self.fp.add((self.cx + dx) + (self.cy + dy) * self.W)
        self.etiles = comms.entrance_tiles(self.cx, self.cy)
        self.eload = [0.0] * 8
        self.ejoin = [-1000] * 8
        self.ore_entr = {}        # ore (x, y) -> entrance number its planned chain feeds
        self.reserved = -1
        self.last_ore = {}        # worker number -> (x, y) of the ore it was last given
        P = max(1, (max(1, self.n_max) + 1) // 2)
        self.dead_after = 4 * P + 6
        self.r = 0
        self.strike = strike.StrikeCtl(cfg, self.eco)
        self.volt_done = set()
        self.volt_blocked = set()
        self.volt_last = 0
        self.volt_last_r = 0
        self.volt_retries = 0
        self.ammo_spent = 0
        self.last_ammo = 0
        self.script = None
        self.sched = None
        self.sched_on = False
        if self.eco and cfg["eco_mode"]["script"]:
            self.script = eco_script.match(self.W, self.H, (self.cx, self.cy), ct.get_pit())
            if self.script is not None and not self.check_script(ct):
                self.script = None
        # C3 (docs/strategy-v4.md 2, C3 c/d), combat maps only
        self.c3 = cfg["c3"]["on"] and not self.eco
        self.espikes = {}         # (x, y) -> round an enemy spike was last seen there (my vision or R_ESPIKE)
        self.spk_dirty = False
        self.near_block = set()   # tiles in reach of an enemy spike or launcher I see (spawn tiles leave them out)
        self.near_spk = set()
        self.own_prev = {}        # builder id -> (tile, hp) of my builders I saw last round
        self.hold_until = -1
        self.young = []           # rounds of spike deaths of builders at most c3.young rounds old
        self.stats = {"spk_deaths": 0, "spk_deaths_hit": 0, "holds": 0, "young": 0, "spawn_tile_skips": 0,
                      "no_spawn_tile": 0, "closed_now": 0, "closed_max": 0, "closed_ever": [], "ore_rounds": 0,
                      "ores": 0, "espikes_max": 0}
        self.script_set = set()
        if self.script is not None:
            for k, o in enumerate(self.script["order"]):
                self.ores[o] = {"x": o[0], "y": o[1], "kind": 0, "state": comms.ST_OPEN, "asg": comms.ASG_NONE,
                                "since": 0, "order": k}
            for k, o in enumerate(self.script["extras"]):
                self.ores[o] = {"x": o[0], "y": o[1], "kind": 0, "state": comms.ST_OPEN, "asg": comms.ASG_NONE,
                                "since": 0, "order": 1000 + k, "extra": True}
            self.script_set = set(self.ores)
            # an observed build order for this map, if there is one (eco_sched.py); dropped on the first failure
            self.sched = eco_sched.match(self.script["name"], self.W, self.H, (self.cx, self.cy))
            self.sched_on = self.sched is not None
            if self.cfg["eco_mode"]["pulse"] and self.script["order"]:
                # the plan's first chain has its own entrance (eco_plan.py --exclusive-first): the pulse line
                self.reserved = self.script["chains"][self.script["order"][0]]["entr"]

    # ---- geometry
    def dist_to_core(self, x, y):
        dx = max(self.cx - x, 0, x - (self.cx + 1))
        dy = max(self.cy - y, 0, y - (self.cy + 1))
        return dx + dy

    def check_script(self, ct):
        """Every planned ore and conveyor tile the core can see must have the planned terrain."""
        from fcode import Environment
        for o in self.script["order"]:
            p = Position(o[0], o[1])
            if ct.is_in_vision(p) and ct.get_tile_env(p) != Environment.ORE_TITANIUM:
                return False
        for o, ch in self.script["chains"].items():
            for x, y, d in ch["conv"]:
                p = Position(x, y)
                if ct.is_in_vision(p) and ct.get_tile_env(p) != Environment.EMPTY:
                    return False
        return True

    def key(self, e):
        if "order" in e:
            return (0, e["order"])
        if self.cfg["volt"]["first"]:
            return (0 if e["kind"] == 1 else 1, self.dist_to_core(e["x"], e["y"]))
        return (e["kind"], self.dist_to_core(e["x"], e["y"]))

    def volt_allowed(self):
        """Voltium ores that may be worked: the volt.harvesters nearest to my core, less those already done."""
        vs = sorted((e for e in self.ores.values() if e["kind"] == 1 and (e["x"], e["y"]) not in self.volt_blocked
                     and not e.get("spk")),
                    key=lambda e: self.dist_to_core(e["x"], e["y"]))
        n = self.cfg["volt"]["harvesters"]
        out = set()
        for e in vs:
            if len(out) >= n:
                break
            out.add((e["x"], e["y"]))
        return out

    # ---- board bookkeeping
    def add_ore(self, ct, x, y, kind):
        if (x, y) in self.ores or (x, y) in self.skipped:
            return
        if self.script is not None:
            return
        if x < 0 or y < 0 or x >= self.W or y >= self.H:
            return
        if kind == 1 and (self.cfg["econ"]["voltium"] == "ignore" or self.eco):
            self.skipped.add((x, y))
            return
        if self.pit and ct.pit_separates(Position(x, y), Position(self.cx, self.cy)):
            self.skipped.add((x, y))
            return
        self.ores[(x, y)] = {"x": x, "y": y, "kind": kind, "state": comms.ST_OPEN, "asg": comms.ASG_NONE, "since": 0}

    def expand_sym(self, ct):
        if not self.cfg["econ"]["claim_enemy_side"] or self.eco:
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
            e["asg"] = comms.ASG_NONE
            e.pop("spk", None)

    def release(self, num):
        for e in self.ores.values():
            if e["state"] == comms.ST_CLAIMED and e["asg"] == num:
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE

    # ---- per-round steps
    def sense(self, ct, r):
        if r == 0 or r % 10 == 0:
            ores, enemy = self.mem.sense(ct)
            for x, y, k in ores:
                self.add_ore(ct, x, y, k)
            if self.mem.enemy_core is not None and not self.eknown:
                self.eknown = 1
                self.ex, self.ey = self.mem.enemy_core
            self.find_entrances(ct)
        dc = self.cfg["defense"]
        hp = ct.get_hp()
        if hp < self.last_hp:
            self.threat_until = r + 10
            self.alarm_until = r + dc["alarm_hold"]
        self.last_hp = hp
        near = False
        tx = ty = 0
        tk = 0
        # economy maps are watched too: a sentinel can shoot across a wide pit (docs/rules-audit.md, g8)
        if hp < ct.get_max_hp() or r < self.threat_until or r % 2 == 0:
            me = ct.get_team()
            tur = []
            for b in ct.get_nearby_units():
                if ct.get_team(b) == me:
                    continue
                et = ct.get_entity_type(b)
                if et == EntityType.SENTINEL or et == EntityType.GUNNER:
                    self.alarm_until = r + dc["alarm_hold"]
                    p = ct.get_position(b)
                    tur.append((p.x, p.y))
                    continue
                if KINDMAP.get(et, 0) == 6 or et == EntityType.BUILDER_BOT:
                    p = ct.get_position(b)
                    if (hp < ct.get_max_hp() or r < self.threat_until) and \
                            p.distance_squared(Position(self.cx, self.cy)) <= dc["threat_r2"] + 2:
                        near = True
                        tx, ty = p.x, p.y
                        tk = 2
            if tur:
                # one enemy turret a round, in turn, so builders that cannot see it learn of it (S_ENEMY threat fields)
                tur.sort()
                tx, ty = tur[(r // 2) % len(tur)]
                near = True
                tk = 1
        self.alarm = 1 if (r < self.alarm_until or (near and tk == 2)) else 0
        self.tvalid = 1 if near else 0
        self.tx, self.ty = tx, ty
        self.tkind = tk

    def find_entrances(self, ct):
        """My conveyors on core-side tiles that point into the core, and harvesters next to the core."""
        mem = self.mem
        ent = []
        nh = 0
        for f in self.fp:
            for v, d in mem.nbrs(f):
                if v in self.fp:
                    continue
                if mem.bteam[v] == 1 and mem.bkind[v] == K_CONV:
                    od = mem.bdir[v] - 1
                    if od >= 0 and mem.step(v, od) in self.fp and mem.bid[v] > 0:
                        ent.append(mem.bid[v])
                elif mem.bteam[v] == 1 and mem.bkind[v] == K_HARV:
                    nh += 1
        self.entr = list(set(ent))
        self.adj_harv = nh
        for k, (x, y) in enumerate(self.etiles):
            if 0 <= x < self.W and 0 <= y < self.H:
                i = y * self.W + x
                if not (mem.bteam[i] == 1 and mem.bkind[i] == K_CONV) and self.r - self.ejoin[k] > 40:
                    for o in [o for o, kk in self.ore_entr.items() if kk == k]:
                        del self.ore_entr[o]
                    if self.reserved == k and self.script is None:
                        self.reserved = -1
        if self.reserved >= 0 and self.script is None:
            nti = sum(1 for e in self.ores.values() if e["kind"] == 0)
            if nti > 4 * 7:
                self.reserved = -1

    def measure_rate(self, ct):
        n = 0
        for b in self.entr:
            try:
                if ct.get_stored_resource(b) == ResourceType.TITANIUM:
                    n += 1
            except Exception:
                pass
        self.rate = 0.95 * self.rate + 0.05 * (10.0 * n + 2.5 * self.adj_harv)

    def process_reports(self, ct, r):
        dc = self.cfg["defense"]
        for s in comms.S_REP:
            v = ct.read_store(s)
            if v == self.last_rep[s] or (v >> 31) & 1 == 0:
                continue
            self.last_rep[s] = v
            x, y, typ, sender, stamp, _ = comms.unpack_report(v)
            w = self.workers.get(sender)
            if w is not None:
                w["last"] = r
                if typ == comms.R_IDLE:
                    if w["idle"] < 0:
                        w["idle"] = r
                elif typ == comms.R_HB:
                    w["idle"] = -1
            if typ == comms.R_TI:
                self.add_ore(ct, x, y, 0)
            elif typ == comms.R_VOLT:
                self.add_ore(ct, x, y, 1)
            elif typ == comms.R_SQUAD:
                self.strike.report(sender, x, y)
            elif typ == comms.R_DONE or typ == comms.R_BLOCKED:
                if typ == comms.R_DONE and (x, y) in self.ores and self.ores[(x, y)]["kind"] == 1:
                    self.volt_done.add((x, y))
                self.close(x, y)
                if typ == comms.R_BLOCKED:
                    self.ore_entr.pop((x, y), None)
                    if (x, y) in self.ores and self.ores[(x, y)]["kind"] == 1:
                        self.volt_blocked.add((x, y))
            elif typ == comms.R_REOPEN and x == 63 and y == 63:
                self.sched_on = False       # a builder could not make a scheduled action: back to the plan logic
            elif typ == comms.R_REOPEN:
                e = self.ores.get((x, y))
                if e is not None and e["state"] == comms.ST_CLOSED:
                    e["state"] = comms.ST_OPEN
                    e["asg"] = comms.ASG_NONE
                elif e is None:
                    self.add_ore(ct, x, y, 0)
            elif typ == comms.R_ENEMY_CORE:
                if self.eknown == 0:
                    self.eknown = 1
                    self.ex, self.ey = x, y
                    self.mem.set_enemy_core(x, y)
            elif typ == comms.R_SYM:
                if x in (1, 2, 3) and len(self.mem.cands) != 1:
                    self.mem.cands = [x]
            elif typ == comms.R_JOIN or typ == comms.R_JOINF:
                k = stamp & 7
                self.ore_entr[(x, y)] = k
                self.ejoin[k] = r
                if typ == comms.R_JOINF and self.reserved < 0 and self.eco and self.cfg["eco_mode"]["pulse"] \
                        and self.script is None:
                    self.reserved = k
            elif typ == comms.R_ESPIKE and self.c3:
                k = stamp & 7
                if k == 1:
                    if self.espikes.pop((x, y), None) is not None:
                        self.spk_dirty = True
                else:
                    if (x, y) not in self.espikes:
                        self.spk_dirty = True
                    self.espikes[(x, y)] = r
                    if k == 2 and w is not None:
                        w["spk_hit"] = r
            elif typ == comms.R_ETURRET:
                if (x - self.cx) ** 2 + (y - self.cy) ** 2 <= dc["alarm_r2"]:
                    self.alarm_until = r + dc["alarm_hold"]
                    self.alarm = 1
        self.expand_sym(ct)

    def liveness(self, ct, r):
        dead = [n for n, w in self.workers.items() if r - w["last"] > self.dead_after]
        # the unit count is a hard upper bound on living builders (stage A builds no turrets)
        for n in dead:
            w = self.workers[n]
            if self.c3 and not w.get("spk_dead") and w.get("spk_hit") is not None and \
                    r - w["spk_hit"] <= self.dead_after + 10:
                # a builder that reported a spike hit and then went silent: counted as a spike death (C3 d)
                self.stats["spk_deaths_hit"] += 1
                if w["spk_hit"] - w["born"] <= self.cfg["c3"]["young"]:
                    self.young.append(w["spk_hit"])
                    self.stats["young"] += 1
            del self.workers[n]
            self.release(n)
            if n in self.pulsers:
                self.pulsers.remove(n)
            self.cull.discard(n)

    def n_alive(self, ct):
        return min(len(self.workers), max(0, ct.get_unit_count() - 1))

    def assign(self, r):
        if self.script is not None and self.script.get("owners"):
            return      # each builder takes its own ores of the plan (builder.pick_task); the board only records them
        timeout = self.cfg["econ"]["assign_timeout"]
        busy = set()
        for e in self.ores.values():
            if e["state"] == comms.ST_CLAIMED:
                if r - e["since"] > timeout or e["asg"] not in self.workers:
                    if e["asg"] in self.workers:
                        self.penalty[e["asg"]] = r + 100
                    e["state"] = comms.ST_OPEN
                    e["asg"] = comms.ASG_NONE
                else:
                    busy.add(e["asg"])
        free = sorted(w for w in self.workers if w not in busy and w not in self.pulsers and w not in self.cull
                      and w not in self.strike.squad
                      and self.penalty.get(w, -1) <= r)
        if not free:
            return
        opens = [e for e in self.ores.values() if e["state"] == comms.ST_OPEN]
        if any(e["kind"] == 1 for e in opens):
            va = self.volt_allowed()
            opens = [e for e in opens if e["kind"] == 0 or (e["x"], e["y"]) in va]
        if self.script is not None:
            chain_left = any(e["state"] != comms.ST_CLOSED for e in self.ores.values() if not e.get("extra"))
            if chain_left or self.rate < 72.0:
                opens = [e for e in opens if not e.get("extra")]
        opens.sort(key=self.key)
        claimed = [(e["x"], e["y"]) for e in self.ores.values() if e["state"] == comms.ST_CLAIMED]
        for e in opens:
            if not free:
                break
            # an ore next to one another worker is on waits: the same worker can chain both (no parallel lines)
            if any(abs(e["x"] - cx) + abs(e["y"] - cy) <= 2 for cx, cy in claimed):
                continue
            best = None
            bd = 0
            for w in free:
                lo = self.last_ore.get(w)
                d = 1000 + w if lo is None else abs(lo[0] - e["x"]) + abs(lo[1] - e["y"])
                if best is None or d < bd:
                    best = w
                    bd = d
            free.remove(best)
            e["state"] = comms.ST_CLAIMED
            e["asg"] = best
            e["since"] = r
            self.last_ore[best] = (e["x"], e["y"])
            claimed.append((e["x"], e["y"]))
            self.workers[best]["idle"] = -1

    def first_open(self):
        opens = [e for e in self.ores.values() if e["state"] == comms.ST_OPEN]
        if not opens:
            return None
        return min(opens, key=self.key)

    def work_left(self):
        n = 0
        extras_ok = self.rate >= 72.0
        for e in self.ores.values():
            if e.get("extra") and not extras_ok:
                continue
            if e["state"] == comms.ST_OPEN or e["state"] == comms.ST_CLAIMED:
                n += 1
        return n

    def target_builders(self, ct, r):
        """How many builders the team should have now; spawning fills up to it and culling trims down to it."""
        if self.alarm and self.cfg["defense"]["heal"] and ct.get_hp() < ct.get_max_hp() and \
                ct.get_global_resources() >= 2 * ct.get_builder_bot_cost() + 40:
            return self.n_max       # more healers only when the stock also pays for the heals (1 Ti each, R-HEAL-01)
        if self.eco:
            left = self.work_left()
            if left == 0 and (r >= 40 or self.script is not None):
                return max(1, len(self.pulsers))
            t = self.n_open
            if left >= self.cfg["bots"]["eco_more_from"] and ct.get_global_resources() >= 150:
                t = self.n_max
            return t
        a = self.strike.away()
        if a:
            return min(self.n_max, max(self.n_open, a + self.cfg["strike"]["home_keep"]))   # da-5: two stay home
        return self.n_open

    def spawn(self, ct, r):
        bc = self.cfg["bots"]
        if not bc["respawn"] and self.n_spawned >= self.n_open:
            return False
        if self.n_alive(ct) >= self.target_builders(ct, r):
            return False
        if self.cull:
            return False
        gap = bc["spawn_gap"]
        if self.c3:
            c3 = self.cfg["c3"]
            if r < self.hold_until:
                return False        # C3 d: a spike that reaches the ring killed a builder
            if sum(1 for d in self.young if r - d <= c3["slow_window"]) >= 2:
                gap = max(gap, c3["slow_gap"])  # C3 d: two young builders died to spikes: one spawn per slow_gap rounds
        if r - self.last_spawn < gap:
            return False
        if ct.get_global_resources() < ct.get_builder_bot_cost() + bc["reserve_ti"]:
            return False
        free = [n for n in range(self.n_max) if n not in self.workers]
        if not free:
            return False
        num = free[0]
        fo = self.first_open()
        sc = self.script
        if sc is not None and sc.get("owners"):
            # spawn beside the side of the core that faces this builder's first ore of the plan
            for k, o in enumerate(sc["order"]):
                if sc["owners"][k] == num:
                    fo = {"x": o[0], "y": o[1]}
                    break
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
                if self.c3 and y * self.W + x in self.near_block:
                    self.stats["spawn_tile_skips"] += 1
                    continue        # C3 d: never spawn in reach of an enemy spike or launcher
                d = 0 if fo is None else abs(x - fo["x"]) + abs(y - fo["y"])
                if best is None or d < bd:
                    best = p
                    bd = d
        if best is None:
            if self.c3 and self.near_block:
                self.stats["no_spawn_tile"] += 1
            return False
        new_id = ct.spawn_builder(best)
        ct.write_store(comms.S_NEWID, new_id & comms.M32)
        ct.write_store(comms.S_NEWNUM, (num & 63) | (0 << 6))
        self.workers[num] = {"id": new_id, "last": r + 2, "idle": -1, "born": r}
        self.n_spawned += 1
        self.last_spawn = r
        return True

    # ---- pulse (destroy and rebuild a harvester every round) and culling
    def control(self, ct, r):
        ec = self.cfg["eco_mode"]
        lc = self.cfg["late"]
        k = 0
        keep = 0
        slack = 0
        if self.eco and ec["pulse"] and not self.alarm:
            k = ec["pulsers"]
            keep = ec["keep_ti"]
            slack = ec["start_slack"]
            if self.work_left() > 0:
                k = 0       # build-out first: a harvester pays more than a pulse
        elif not self.eco and r >= lc["pulse_from"] and not self.alarm:
            k = lc["pulsers"]
            keep = lc["pulse_keep_ti"]
        if self.rate >= 72.0:
            k = 0       # the entrances are full: a pulse adds nothing
        T = ct.get_global_resources()
        C = ct.get_harvester_cost()
        # A pulse gains most in an unbroken run: a rebuild every round turns the harvester's 2.5 per round into 10, while
        # scattered rebuilds lose its own outputs. So start a run when the stock carries j pulsers every round to the end
        # (T + R * (income + 7.5 j - j C) >= keep, income measured before the run), then keep pulsing while the stock
        # covers a pulse (docs/strategy-v2.md da-7 step 3; rules replication: pulse only from surplus).
        R = max(0, 994 - r)
        inc = 2.5 + self.rate
        try:
            sc = float(ct.get_scale_percent())
            if sc > 10:
                sc = sc / 100.0
            Cp = int(20 * (sc - 0.05))      # the rebuild is priced after the demolition removed its 5% (doc "Cost scaling")
            if Cp <= 0 or Cp > C:
                Cp = C
        except Exception:
            Cp = C
        kk = 0
        if self.pulse_run > 0 and k > 0:
            kk = min(k, self.pulse_run)
            while kk > 0 and T < kk * C + keep:
                kk -= 1
        else:
            for j in range(1, k + 1):
                if T >= j * C + keep and T + R * (inc + 7.5 * j - j * Cp) >= keep - slack:
                    kk = j
        self.pulse_run = kk
        on = kk > 0
        if self.eco and k > 0 and kk == 0:
            kk = k          # the pulser waits at its harvester for the run to start
        cur = [n for n in self.pulsers if n in self.workers]
        if len(cur) > kk:
            cur = cur[:kk]
        if len(cur) < kk:
            cands = sorted((n for n in self.workers if n not in cur and n not in self.cull and n not in self.strike.squad),
                           key=lambda n: (0 if self.workers[n]["idle"] >= 0 else 1, n))
            for n in cands:
                if len(cur) >= kk:
                    break
                cur.append(n)
                self.release(n)
        self.pulsers = cur
        self.pulse_on = 1 if (cur and on) else 0
        if self.cfg["debug"]["log"] and self.c3 and r % 20 == 0:
            print("V3C3 r=%d espikes=%s spk_ores=%s near=%s" % (r, sorted(self.espikes), sorted(
                o for o, e in self.ores.items() if e.get("spk")), sorted(self.near_spk)), file=sys.stderr)
        if self.cfg["debug"]["log"] and (r % 50 == 0 or (r < 200 and r % 10 == 0)):
            print("V3CORE nv=%d va=%s ph=%d sq=%s arr=%s built=%d ammo=%d volt=%d r=%d k=%d kk=%d T=%d C=%d rate=%.1f left=%d pulsers=%s workers=%s eload=%s res=%d" % (
                sum(1 for e in self.ores.values() if e["kind"] == 1), sorted(self.volt_allowed()),
                self.strike.phase, sorted(self.strike.squad), sorted(self.strike.arrived), self.strike.total_built(),
                ct.get_global_ammo(), ct.get_global_voltium(), r, k, kk, T, C, self.rate, self.work_left(), self.pulsers, sorted(self.workers), [round(x, 1) for x in self.eload],
                self.reserved), file=sys.stderr)
        # culling: idle builders beyond what is still needed, all at once (each builder adds 20% to every cost)
        if not self.cfg["bots"]["cull_idle"]:
            self.cull = set()
            return
        self.cull = set(n for n in self.cull if n in self.workers)
        if self.cull and r - self.cull_since <= 30:
            return
        self.cull = set()
        need = self.target_builders(ct, r)
        extra = self.n_alive(ct) - need
        if extra <= 0:
            return
        idle = sorted((n for n, w in self.workers.items() if w["idle"] >= 0 and n not in self.pulsers
                       and n not in self.strike.squad), reverse=True)
        if idle:
            self.cull = set(idle[:extra])
            self.cull_since = r

    def write_all(self, ct, r):
        hurt = 1 if ct.get_hp() < ct.get_max_hp() else 0
        ct.write_store(comms.S_SQUAD, self.strike.pack())
        ct.write_store(comms.S_HEAD, comms.pack_head(self.cx, self.cy, self.mem.sym_code(), self.mode, self.alarm,
                                                     self.strike.phase,
                                                     self.n_max, hurt, 1, 1 if self.script is not None else 0))
        ct.write_store(comms.S_ENEMY, comms.pack_enemy(self.ex, self.ey, self.eknown, self.tx, self.ty, self.tvalid,
                                                       self.tkind))
        claimed = [e for e in self.ores.values() if e["state"] == comms.ST_CLAIMED]
        opens = sorted([e for e in self.ores.values() if e["state"] == comms.ST_OPEN], key=self.key)
        closed = [e for e in self.ores.values() if e["state"] == comms.ST_CLOSED]
        per = comms.board_per_slot(self.W, self.H)
        sel = (claimed + opens + closed)[:comms.board_capacity(self.W, self.H)]
        vals = [0] * comms.N_BOARD_SLOTS
        for k, e in enumerate(sel):
            ent = comms.pack_entry(e["x"], e["y"], e["kind"], e["state"], e["asg"], self.W, self.H)
            vals[k // per] |= ent << ((32 // per) * (k % per))
        for s in range(len(vals)):
            ct.write_store(comms.S_BOARD + s, vals[s] & comms.M32)
        tb = 1 if r >= self.cfg["late"]["tiebreak_harvesters_at"] else 0
        late = 1 if (not self.eco and r >= self.cfg["late"]["pulse_from"]) else 0
        ct.write_store(comms.S_CTRL, comms.pack_ctrl(self.pulse_on, self.pulsers, self.cull, late, tb)
                       | ((1 << 26) if self.sched_on else 0))
        lv = [comms.LOAD_RESERVED if k == self.reserved else min(14, int(self.eload[k] + 0.5)) for k in range(8)]
        ct.write_store(comms.S_LOADS, comms.pack_loads(lv))

    def volt_retry(self, ct, r):
        """No ammo coming in although Voltium was worked: chains get cut and blocked ores stay closed. Every 60 rounds
        without any new Voltium (up to 3 times), the Voltium ores are opened again (econ "volt", da-5)."""
        stock = 2 * ct.get_global_voltium() + ct.get_global_ammo() + self.ammo_spent
        if stock > self.volt_last:
            self.volt_last = stock
            self.volt_last_r = r
        if self.eco or not self.strike.on or r < 100 or r - self.volt_last_r < 60 or self.volt_retries >= 3:
            return
        self.volt_retries += 1
        self.volt_last_r = r
        self.volt_blocked = set()
        self.volt_done = set()
        for e in self.ores.values():
            if e["kind"] == 1 and e["state"] == comms.ST_CLOSED:
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE

    def convert(self, ct):
        """All Voltium into ammo, once per turn (R-AMMO-01, doc:1713): nothing is lost by converting early."""
        v = ct.get_global_voltium()
        if v > 0 and ct.can_convert_ammo(v):
            ct.convert_ammo(v)

    # ---- C3: enemy spikes and launchers, spike deaths, ores in spike reach
    def c3_scan(self, ct, r):
        """Every round on combat maps: enemy spikes and launchers in my vision (spawn tiles; known spikes), and my
        builders in vision, whose disappearance in reach of a spike with HP <= 12 (one strike, R-SPK-01) is a spike
        death (C3 d)."""
        W = self.W
        H = self.H
        me = ct.get_team()
        spk = set()
        lau = set()
        for b in ct.get_nearby_buildings():
            if ct.get_team(b) == me:
                continue
            et = ct.get_entity_type(b)
            if et == EntityType.SPIKE:
                p = ct.get_position(b)
                spk.add(p.y * W + p.x)
            elif et == EntityType.LAUNCHER:
                p = ct.get_position(b)
                lau.add(p.y * W + p.x)
        own = {}
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                p = ct.get_position(u)
                own[u] = (p.y * W + p.x, ct.get_hp(u))
        reach = set()
        for i in spk | self.near_spk:
            x = i % W
            y = i // W
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= x + dx < W and 0 <= y + dy < H:
                        reach.add((y + dy) * W + x + dx)
        byid = {w["id"]: n for n, w in self.workers.items()}
        for u, (i, hp) in self.own_prev.items():
            if u in own or i not in reach or hp > 12:
                continue
            x = i % W
            y = i // W
            if (x - self.cx) ** 2 + (y - self.cy) ** 2 > 24:
                continue        # it may have walked out of my vision
            n = byid.get(u)
            if n is None or n in self.cull:
                continue
            w = self.workers[n]
            if w.get("spk_dead"):
                continue
            w["spk_dead"] = True
            self.stats["spk_deaths"] += 1
            # a spike whose strike reaches a tile next to my core: an enemy spike is never on my core's 4x4 block
            # (R-SPK-02), so such a spike stands at Chebyshev 2 from the core
            near_ring = False
            for si in spk | self.near_spk:
                if abs(si % W - x) <= 1 and abs(si // W - y) <= 1:
                    sx = si % W
                    sy = si // W
                    if max(max(self.cx - sx, 0, sx - (self.cx + 1)), max(self.cy - sy, 0, sy - (self.cy + 1))) <= 2:
                        near_ring = True
            if near_ring:
                self.hold_until = r + self.cfg["c3"]["spawn_hold"]
                self.stats["holds"] += 1
            if r - w["born"] <= self.cfg["c3"]["young"]:
                self.young.append(r)
                self.stats["young"] += 1
        self.own_prev = own
        self.near_spk = spk
        bl = set()
        for i in spk | (lau if self.cfg["c3"]["launcher"] else set()):
            x = i % W
            y = i // W
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H:
                        bl.add((y + dy) * W + x + dx)
        self.near_block = bl
        # known spikes: mine seen now; those in my vision but gone are dropped; stale reports expire
        for i in spk:
            k = (i % W, i // W)
            if k not in self.espikes:
                self.spk_dirty = True
            self.espikes[k] = r
        exp = self.cfg["c3"]["spike_expire"]
        for k in list(self.espikes):
            i = k[1] * W + k[0]
            if i in spk:
                continue
            if r - self.espikes[k] > exp or ct.is_in_vision(Position(k[0], k[1])):
                del self.espikes[k]
                self.spk_dirty = True
        if (self.spk_dirty or r % 10 == 0) and self.cfg["c3"]["close_ores"]:
            self.close_in_reach()
        n = sum(1 for e in self.ores.values() if e.get("spk"))
        st = self.stats
        st["closed_now"] = n
        st["closed_max"] = max(st["closed_max"], n)
        st["ore_rounds"] += n
        st["ores"] = len(self.ores)
        st["espikes_max"] = max(st["espikes_max"], len(self.espikes))

    def close_in_reach(self):
        """C3 c: an ore in reach of a known enemy spike is closed while the spike lives (a harvester there is hit,
        R-SPK-03), and opened again when no known spike reaches it."""
        self.spk_dirty = False
        reach = set()
        for (x, y) in self.espikes:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx or dy:
                        reach.add((x + dx, y + dy))
        for o, e in self.ores.items():
            if o in reach:
                if e["state"] == comms.ST_OPEN or e["state"] == comms.ST_CLAIMED:
                    e["state"] = comms.ST_CLOSED
                    e["asg"] = comms.ASG_NONE
                    e["spk"] = True
                    if len(self.stats["closed_ever"]) < 60 and list(o) not in self.stats["closed_ever"]:
                        self.stats["closed_ever"].append(list(o))
            elif e.get("spk"):
                del e["spk"]
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE

    def sched_spawn(self, ct, r):
        for k, (sr, x, y) in enumerate(self.sched["spawns"]):
            if sr != r:
                continue
            p = Position(x, y)
            if k in self.workers or not ct.can_spawn(p):
                self.sched_on = False
                return
            new_id = ct.spawn_builder(p)
            ct.write_store(comms.S_NEWID, new_id & comms.M32)
            ct.write_store(comms.S_NEWNUM, k & 63)
            self.workers[k] = {"id": new_id, "last": r + 2, "idle": -1, "born": r}
            self.n_spawned += 1
            self.last_spawn = r

    def turn(self, ct):
        r = ct.get_current_round()
        self.r = r
        if self.sched_on:
            self.process_reports(ct, r)
            if self.sched_on:
                self.sched_spawn(ct, r)
            if self.sched_on:
                for n in [n for n, w in self.workers.items() if self.sched["deaths"][n] is not None
                          and r > self.sched["deaths"][n]]:
                    del self.workers[n]     # scheduled self-destruct
                self.write_all(ct, r)
                return
        self.sense(ct, r)
        self.measure_rate(ct)
        self.process_reports(ct, r)
        if self.c3:
            self.c3_scan(ct, r)
        el = [0.0] * 8
        for k in self.ore_entr.values():
            el[k] += 1.0
        self.eload = el
        self.liveness(ct, r)
        a = ct.get_global_ammo()
        if a < self.last_ammo:
            self.ammo_spent += self.last_ammo - a
        self.convert(ct)
        self.last_ammo = ct.get_global_ammo()
        self.volt_retry(ct, r)
        self.strike.step(self, ct, r)
        self.control(ct, r)
        self.assign(r)
        if self.spawn(ct, r):
            self.assign(r)
        self.write_all(ct, r)
