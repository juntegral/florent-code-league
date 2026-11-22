"""The core: ore board, assignments, worker numbers with liveness, respawn, alarm, pulse and cull control."""
import random
import sys

from fcode import EntityType, Position, ResourceType

import comms
import eco_sched
import eco_script
import dec_line
import strike
import world_home
from run_dlog import dl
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
        self.hs = world_home.HomeState(self, cfg)     # v10 home.sense (off: inert, = v4d): the facts
        self.line = dec_line.CoreLine(self, cfg)      # the line answer and the duel, core side (dec_line.core_turn)
        self.stats = self.hs.stats                    # report lines only (botcore.account)
        self.rep_streak = 0
        self.rep_born = {}        # home.replace: worker number -> round of a spawn only home.replace asked for
        self.volt_done = set()
        self.volt_blocked = set()
        self.volt_last = 0
        self.volt_last_r = 0
        self.volt_retries = 0
        self.ammo_spent = 0
        self.last_ammo = 0
        # v13 chain.avoid (docs/selection-argument-5.md 5.1 as amended in 13.2 O5-O6): the core holds every closure a
        # builder made for spike reach: ore (x, y) -> {"links": blocking spike tiles not yet seen gone, "expo": reach tiles
        # on its chain, "seen": links seen gone}. Only a report that each blocking spike is gone reopens it; volt_retry,
        # a plain R_REOPEN and the builders' memory lapse (c3.age) do not. The one Voltium ore kept open (O6) is av_exempt.
        self.avoid = bool(cfg["chain"]["avoid"])
        self.av_closed = {}
        self.av_last = {}         # worker number -> the ore of its last chain.avoid closure (for its AV_LINK reports)
        self.av_exempt = None
        self.newnum = 0           # the worker-number bits of S_NEWNUM last written (chain.avoid rewrites the slot)
        # v13 gate.clock (5.3 as amended in 13.2 O8): my HP over the last alarm_hold rounds (net loss, heals included)
        self.hp_hist = []
        # v13 add-on raid.dry (docs/selection-argument-6.md 5.1 as amended in 13.2-13.3)
        self.raid_cfg = bool(cfg["raid"]["dry"])
        self.raid_num = None      # the raider's worker number
        self.raid_dry_n = 0       # rounds in a row with no inflow, counted once a touch is known
        self.raid_block = False   # the raider died: no raider again until a closed ore reopens (13.2 O2)
        self.raid_block_at = 0
        # v14 (docs/selection-argument-7.md 5.3 as amended in 13.2 O3, O11): claim.contest, posture.split, gate.ahead
        self.contest_on = bool(cfg["claim"]["contest"])
        self.contest = None       # (x, y) of the contested ore named now (entry "contest" 1), None: none
        self.contest_lock = False # the named ore was claimed: no other ore is named this game (one a game, 6.1 / O3)
        self.contest_key = None   # what contest_pick last ran on (it runs again only when this changes)
        self.split = bool(cfg["posture"]["split"])
        self.near = None          # posture.split: 1 near, 0 far, fixed at round 0 (posture_class)
        self.ahead_on = bool(cfg["gate"]["ahead"])
        self.script = None
        self.sched = None
        self.sched_on = False
        if self.eco and cfg["eco_mode"]["script"]:
            self.script = eco_script.match(self.W, self.H, (self.cx, self.cy), ct.get_pit())
            if self.script is not None and not self.check_script(ct):
                self.script = None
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
        if e.get("contest") == 1:
            return (-1, 0)          # claim.contest: the named contested ore goes before Voltium (5.3)
        return self.key0(e)

    def key0(self, e):
        if "order" in e:
            return (0, e["order"])
        if self.cfg["volt"]["first"]:
            return (0 if e["kind"] == 1 else 1, self.dist_to_core(e["x"], e["y"]))
        return (e["kind"], self.dist_to_core(e["x"], e["y"]))

    # ---- v14 (docs/selection-argument-7.md 5.3, 13.2 O3, O11)
    def ring_gap(self, ex, ey):
        """Manhattan gap between the 4x4 rings round my core block and round the one at (ex, ey): the start-time proxy
        (walls are not known yet) of D, the 4-neighbour walk between the two core rings of the argument 7 counts."""
        return max(0, abs(ex - self.cx) - 3) + max(0, abs(ey - self.cy) - 3)

    def posture_class(self, r):
        """posture.split (13.2 O11): fixed once, in the core's first turn, from what it knows then: its own core, the map
        size and the symmetry candidates its round-0 sight left (MapMem.sense). Near when every enemy core position still
        possible lies within near_d of mine (ring gap); with none known, or the candidates disagreeing, far (the class
        that changes fewer parts)."""
        mem = self.mem
        if mem.enemy_core is not None:
            cs = [mem.enemy_core]
        else:
            cs = [mem.core_partner_xy(c, self.cx, self.cy) for c in mem.cands]
        gaps = sorted(set(self.ring_gap(x, y) for x, y in cs))
        nd = self.cfg["posture"]["near_d"]
        self.near = 1 if gaps and max(gaps) <= nd else 0
        self.stats["posture_near"] = self.near
        self.stats["posture_gap"] = gaps[-1] if gaps else -1
        dl(self.cfg, self.ct, "posture", "split", "near" if self.near else "far")
        if not self.cfg["volt"]["first"]:
            dl(self.cfg, self.ct, "ore.order", "ti_first", "ti_first")
        if self.cfg["debug"]["log"]:
            print("V3CLOG r=%d posture class=%s gaps=%s cands=%s core=(%d,%d) W=%d H=%d" % (
                r, "near" if self.near else "far", gaps, list(mem.cands), self.cx, self.cy, self.W, self.H),
                file=sys.stderr)

    def contest_pick(self, r):
        """claim.contest (5.3 as amended in 13.2 O3). The contested ores are the own-half titanium ores (Manhattan to my
        core block < to theirs) the enemy reaches before my harvester stands there with claim.first on: the enemy's
        builder, out at round 1, blocks the ore at 1 + d_e + 1 (walk to it, one action, R-BLD-01; one tile a round,
        doc:1366); mine stands at start + d_u + 1, where start comes from my builders taking the board in its v14 order
        without this switch (key0): n_open builders free from rounds 1..n_open (spawn_gap 1), an ore within 2 of one
        already taken waits for that builder (assign's rule), and a task with claim.first lasts d_u + 1 rounds next to the
        core or 3 d_u + 1 otherwise (harvester at m + 2, last conveyor at 3m + 4, m = d_u - 1: 13.2 O12 item 2, a model);
        no task starts before its ore was known. An ore counts only while going for it now still wins the race: a
        builder leaving this round stands there at r + d_u + 1 <= d_e + 1 (I8 H3: inside the window; naming an ore the
        enemy reaches first anyway changes no outcome). The enemy core is the one seen, else every position the symmetry
        candidates still allow, and an ore must pass for each of them (with one candidate this is mem.enemy_guess,
        5.3). Of the contested ores still open the one nearest to me is named (ties: the smaller d_e, then y, then x);
        one a game: once it is claimed none other is named. Walls and launchers are not modelled (Manhattan, 6.1). Off
        on economy maps, scripted maps and far maps with posture.split."""
        if self.contest_lock or self.eco or self.script is not None or r >= self.W + self.H:
            return              # (r + d_u + 1 <= d_e + 1 needs r < W + H: no ore can pass after that)
        if self.split and self.near != 1:
            return
        mem = self.mem
        if mem.enemy_core is not None:
            en = (mem.enemy_core,)
        else:
            en = tuple(sorted(set(mem.core_partner_xy(c, self.cx, self.cy) for c in mem.cands)))
        cur = self.ores.get(self.contest) if self.contest is not None else None
        if cur is not None and (cur["state"] != comms.ST_OPEN or cur.get("contest") != 1):
            if cur.get("contest") == 1:
                cur["contest"] = 0
            self.contest = None
        nopen = sum(1 for e in self.ores.values() if e["state"] == comms.ST_OPEN)
        ck = (len(self.ores), nopen, en, r if nopen else 0)
        if ck == self.contest_key:
            return
        self.contest_key = ck
        if not en:
            return

        def d_e(x, y):
            ds = [max(ex - x, 0, x - (ex + 1)) + max(ey - y, 0, y - (ey + 1)) for ex, ey in en]
            return min(ds), max(ds)

        va = self.volt_allowed()
        seq = sorted((e for e in self.ores.values() if e["kind"] == 0 or (e["x"], e["y"]) in va), key=self.key0)
        free = [k + 1 for k in range(max(1, self.n_open))]
        done = {}
        best = None
        bk = None
        for e in seq:
            p = (e["x"], e["y"])
            du = self.dist_to_core(p[0], p[1])
            adj = [q for q in done if abs(q[0] - p[0]) + abs(q[1] - p[1]) <= 2]
            if adj:
                q = max(adj, key=lambda q: done[q][1])
                w = done[q][0]
                start = max(free[w], done[q][1])
            else:
                w = min(range(len(free)), key=lambda k: free[k])
                start = free[w]
            start = max(start, e.get("seen", 0))
            fin = start + (du + 1 if du <= 1 else 3 * du + 1)
            free[w] = fin
            done[p] = (w, fin)
            de, de_hi = d_e(p[0], p[1])
            if e["kind"] == 0 and e["state"] == comms.ST_OPEN and e.get("contest", 0) != 2 and du < de and \
                    de_hi + 2 <= start + du + 1 and max(r, 1) + du + 1 <= de + 1:
                k = (du, de, p[1], p[0])
                if bk is None or k < bk:
                    best = e
                    bk = k
        if best is None:
            if self.contest is not None:
                self.ores[self.contest]["contest"] = 0
                self.contest = None
            return
        p = (best["x"], best["y"])
        if p != self.contest:
            if self.contest is not None and self.contest in self.ores:
                self.ores[self.contest]["contest"] = 0
            best["contest"] = 1
            self.contest = p
            self.stats["contest_named"] = self.stats.get("contest_named", 0) + 1
            dl(self.cfg, self.ct, "ore.contest", "contest", "contest_named", p)
            if self.cfg["debug"]["log"]:
                print("V3CLOG r=%d contest named ore=(%d,%d) du=%d de=%d enemy=%s" % (
                    r, p[0], p[1], bk[0], bk[1], list(en)), file=sys.stderr)

    def econ_ahead(self):
        """gate.ahead (13.2 O11, I7 H6): my titanium inflow measured at the core's entrances (rate) is above 2.5 a round
        (one harvester's output, R-HAR-02, doc:1219) for each enemy harvester known: the most any builder reported in its
        heartbeat, or the core's own sight, whichever is larger (a lower bound of theirs)."""
        n = len(self.mem.eharv)
        for w in self.workers.values():
            n = max(n, w.get("eh", 0))
        return self.rate > 2.5 * n, n

    def volt_allowed(self):
        """Voltium ores that may be worked: the volt.harvesters nearest to my core, less those already done."""
        vs = sorted((e for e in self.ores.values() if e["kind"] == 1 and (e["x"], e["y"]) not in self.volt_blocked
                     and (e["x"], e["y"]) not in self.av_closed),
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
        if self.contest_on:
            self.ores[(x, y)]["seen"] = self.r      # claim.contest's timing model: no task on it before it was known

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

    def release(self, num):
        for e in self.ores.values():
            if e["state"] == comms.ST_CLAIMED and e["asg"] == num:
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE

    # ---- per-round steps
    def sense(self, ct, r):
        if r == 0 or r % 10 == 0:
            if self.avoid:
                self.mem.reach_on = True
            ores, enemy = self.mem.sense(ct)
            for x, y, k in ores:
                self.add_ore(ct, x, y, k)
            if self.mem.spikes_gone:
                for sp in self.mem.spikes_gone:      # chain.avoid: the core sees a blocking spike gone itself
                    self.av_gone(sp % self.W, sp // self.W, r)
                self.mem.spikes_gone = []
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
        if self.cfg["gate"]["clock"] or self.cfg["raid"]["dry"]:
            self.hp_hist.append(hp)
            if len(self.hp_hist) > dc["alarm_hold"] + 1:
                self.hp_hist.pop(0)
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
                if self.ahead_on and (typ == comms.R_IDLE or typ == comms.R_HB):
                    w["eh"] = comms.unpack_hb_eharv(stamp)     # gate.ahead: enemy harvesters that builder knows
                if self.hs.on and (typ == comms.R_IDLE or typ == comms.R_HB):
                    w["pos"] = (x, y)           # a heartbeat carries the sender's position (builder.send_report)
            if typ == comms.R_TI:
                self.add_ore(ct, x, y, 0)
            elif typ == comms.R_VOLT:
                self.add_ore(ct, x, y, 1)
            elif typ == comms.R_SQUAD:
                self.strike.report(sender, x, y)
            elif self.avoid and typ == comms.R_BLOCKED and (stamp & 7) >= 1:
                self.av_close(x, y, sender, stamp & 7, r)
            elif self.avoid and typ == comms.R_ESPIKE:
                if stamp & 7 == comms.AV_LINK:
                    o = self.av_last.get(sender)
                    if o in self.av_closed:
                        self.av_closed[o]["links"].add((x, y))
            elif self.avoid and typ == comms.R_REOPEN and (stamp & 7) == comms.AV_GONE and not (x == 63 and y == 63):
                self.av_gone(x, y, r)
            elif self.avoid and typ == comms.R_REOPEN and (x, y) in self.av_closed:
                self.stats["av_reopen_ignored"] = self.stats.get("av_reopen_ignored", 0) + 1   # the spike still stands
            elif typ == comms.R_DONE or typ == comms.R_BLOCKED:
                if self.avoid and (x, y) in self.av_closed:
                    del self.av_closed[(x, y)]
                if typ == comms.R_DONE and (x, y) in self.ores and self.ores[(x, y)]["kind"] == 1:
                    self.volt_done.add((x, y))
                e = self.ores.get((x, y))
                if self.contest_on and typ == comms.R_DONE and e is not None and e.get("contest") == 2 and \
                        (e["state"] != comms.ST_CLAIMED or e["asg"] != sender):
                    # claim.contest: a resend of the first claimer's R_DONE (builders resend until they see the ore
                    # closed, builder.effect) after the reopen; only the builder now holding the chain task closes it
                    self.stats["contest_stale_done"] = self.stats.get("contest_stale_done", 0) + 1
                    continue
                if self.contest_on and typ == comms.R_DONE and e is not None and e.get("contest") == 1:
                    # claim.contest (13.2 O3): my harvester stands on the contested ore; reopen it once for its chain,
                    # now an ordinary entry (key0 order, the adjacent-ore wait applies again); its next R_DONE closes it
                    e["contest"] = 2
                    e["state"] = comms.ST_OPEN
                    e["asg"] = comms.ASG_NONE
                    self.contest = None
                    self.stats["contest_reopened"] = self.stats.get("contest_reopened", 0) + 1
                    if self.cfg["debug"]["log"]:
                        print("V3CLOG r=%d contest reopen ore=(%d,%d)" % (r, x, y), file=sys.stderr)
                    continue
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
            elif typ == comms.R_THREAT and self.hs.on:
                self.hs.remote_report(x, y, sender, stamp & 7, r)
            elif typ == comms.R_ETURRET:
                if (x - self.cx) ** 2 + (y - self.cy) ** 2 <= dc["alarm_r2"]:
                    self.alarm_until = r + dc["alarm_hold"]
                    self.alarm = 1
        self.expand_sym(ct)

    def clock_rho(self):
        """gate.clock (5.3 item 1 as amended in 13.2 O8): the net HP my core lost over the last alarm_hold rounds (heals
        included), per round; 0 when it did not go down."""
        h = self.hp_hist
        if len(h) < 2:
            return 0.0
        net = h[0] - h[-1]
        return net / float(len(h) - 1) if net > 0 else 0.0

    def raid_step(self, ct, r):
        """raid.dry (docs/selection-argument-6.md 5.1 as amended in 13.2 O2, O7, O12): the four conditions plus the stock
        rule; while all hold, one idle home builder is the raider (written in the S_NEWNUM slot, comms.pack_raid)."""
        if not self.raid_cfg or self.eco or not self.strike.on or not self.hs.on:
            return
        hs = self.hs
        touched = hs.spike_loss or bool(self.av_closed)
        if touched and hs.rate_now <= 0 and hs.volt_now <= 0:
            self.raid_dry_n += 1
        else:
            self.raid_dry_n = 0
        stock = ct.get_global_ammo() // 2 + ct.get_global_voltium()
        why = None
        if not touched:
            why = "touch"
        elif self.raid_dry_n < 12:
            why = "flow"                # 12: a harvester in reach of a new spike is gone after its third strike (b+1, b+5,
                                        # b+9: R-SPK-05) and no delivery is on its way (argument 6, 13.2 O6)
        elif self.strike.phase != comms.PH_PREP:
            why = "phase"
        elif stock >= self.cfg["strike"]["depart_volt"]:
            why = "stock"
        elif self.clock_rho() > 0:
            why = "hit"                 # net HP loss over alarm_hold (13.2 O12), not the hurt bit
        if why is None:
            self.stats["raid_dry_rounds"] = self.stats.get("raid_dry_rounds", 0) + 1
        if self.raid_num is not None and self.raid_num not in self.workers:
            self.stats["raid_died"] = self.stats.get("raid_died", 0) + 1
            if self.cfg["debug"]["log"]:
                print("V3CLOG r=%d raid died n=%d" % (r, self.raid_num), file=sys.stderr)
            self.raid_num = None
            self.raid_block = True
            self.raid_block_at = self.stats.get("av_reopened", 0)
        if self.raid_block and self.stats.get("av_reopened", 0) > self.raid_block_at:
            self.raid_block = False     # new information: a closed ore reopened
        if why is not None:
            if self.raid_num is not None:
                k = "raid_released_" + why
                self.stats[k] = self.stats.get(k, 0) + 1
                if self.cfg["debug"]["log"]:
                    print("V3CLOG r=%d raid release n=%d why=%s" % (r, self.raid_num, why), file=sys.stderr)
            self.raid_num = None
            return
        if self.raid_num is None and not self.raid_block:
            hold = world_home.holders(hs, self)
            idle = sorted(n for n, w in self.workers.items() if w["idle"] >= 0 and n not in self.pulsers and
                          n not in self.cull and n not in self.strike.squad and n not in hold)
            if idle:
                self.raid_num = idle[0]
                self.cull.discard(self.raid_num)
                self.stats["raid_named"] = self.stats.get("raid_named", 0) + 1
                if self.cfg["debug"]["log"]:
                    print("V3CLOG r=%d raid name n=%d dry=%d stock=%d hp=%d rho=%.2f phase=%d" % (
                        r, self.raid_num, self.raid_dry_n, stock, ct.get_hp(), self.clock_rho(), self.strike.phase),
                        file=sys.stderr)

    # ---- v13 chain.avoid closures (core side)
    def av_close(self, x, y, sender, expo, r):
        """A builder found no chain to ore (x, y) outside spike reach (builder.avoid_close). Close it and hold the closure,
        unless that leaves no Voltium ore open (O6): then the least exposed Voltium ore (fewest reach tiles on its
        chain) stays open (or is opened again) and is named exempt, so the builders plan it as v12 does (ammo comes only
        from Voltium, R-AMMO-01; the answer that is not a spike needs ammo, defend.py)."""
        e = self.ores.get((x, y))
        if e is None:
            return
        old = self.av_closed.get((x, y))
        self.av_closed[(x, y)] = {"links": old["links"] if old else set(), "expo": expo, "seen": set(), "r": r}
        self.av_last[sender] = (x, y)
        self.stats["av_closed"] = self.stats.get("av_closed", 0) + 1
        keep = None
        if e["kind"] == 1:
            avail = [v for v in self.ores.values() if v["kind"] == 1 and (v["x"], v["y"]) not in self.av_closed and
                     (v["state"] != comms.ST_CLOSED or (v["x"], v["y"]) in self.volt_done)]
            if not avail:
                cands = [o for o in self.av_closed if self.ores.get(o) is not None and self.ores[o]["kind"] == 1]
                keep = min(cands, key=lambda o: (self.av_closed[o]["expo"], self.dist_to_core(o[0], o[1]), o))
        if keep is not None:
            del self.av_closed[keep]
            self.av_exempt = keep
            k = self.ores[keep]
            k["state"] = comms.ST_OPEN
            k["asg"] = comms.ASG_NONE
            self.volt_blocked.discard(keep)
            self.stats["av_kept"] = self.stats.get("av_kept", 0) + 1
            if keep == (x, y):
                return
        self.close(x, y)
        self.ore_entr.pop((x, y), None)
        if e["kind"] == 1:
            self.volt_blocked.add((x, y))

    def av_gone(self, x, y, r):
        """Someone saw the enemy spike at (x, y) gone: every closure it blocked loses it; a closure whose blocking spikes
        were all seen gone reopens."""
        for o in list(self.av_closed):
            c = self.av_closed[o]
            if (x, y) in c["links"]:
                c["links"].discard((x, y))
                c["seen"].add((x, y))
                if not c["links"]:
                    del self.av_closed[o]
                    e = self.ores.get(o)
                    if e is not None and e["state"] == comms.ST_CLOSED:
                        e["state"] = comms.ST_OPEN
                        e["asg"] = comms.ASG_NONE
                    self.volt_blocked.discard(o)
                    self.stats["av_reopened"] = self.stats.get("av_reopened", 0) + 1
                    if self.cfg["debug"]["log"]:
                        print("V3CLOG r=%d avoid reopen ore=(%d,%d) gone=%s" % (r, o[0], o[1], sorted(c["seen"])),
                              file=sys.stderr)

    def av_exempt_check(self):
        """The exemption lasts while no other Voltium ore is open (O6)."""
        if self.av_exempt is None:
            return
        o = self.av_exempt
        other = [v for v in self.ores.values() if v["kind"] == 1 and (v["x"], v["y"]) != o and
                 (v["x"], v["y"]) not in self.av_closed and
                 (v["state"] != comms.ST_CLOSED or (v["x"], v["y"]) in self.volt_done)]
        if other or o not in self.ores:
            self.av_exempt = None

    def liveness(self, ct, r):
        dead = [n for n, w in self.workers.items() if r - w["last"] > self.dead_after]
        # the unit count is a hard upper bound on living builders (stage A builds no turrets)
        for n in dead:
            del self.workers[n]
            self.release(n)
            if n in self.pulsers:
                self.pulsers.remove(n)
            self.cull.discard(n)

    def n_alive(self, ct):
        return min(len(self.workers), max(0, ct.get_unit_count() - 1))

    def entr_dist(self, x, y):
        """Manhattan distance from (x, y) to the nearest entrance tile of my core (comms.entrance_tiles): the conveyors a
        chain from an ore there needs at the fewest (salvo.reserve's m, docs/selection-argument-2.md 5.2)."""
        return min(abs(x - ex) + abs(y - ey) for ex, ey in self.etiles)

    def ore_ok(self, ct, e, spent):
        """salvo.reserve (5.2 as amended in section 13): may this OPEN ore be claimed while the salvo is funded? Returns
        (ok, cost). A titanium ore passes the value rule with payback. A Voltium ore is never held (section 13 / review
        O8: its harvester returns no titanium, so the payback rule means nothing for it)."""
        if e["kind"] != 0:
            return True, 0
        m = self.entr_dist(e["x"], e["y"])
        # C = harvester + m conveyors at today's prices; their scale rise adds 132 (0.05 + 0.01 m) to need_ti,
        # 132 = 1.1 * 4 * 30 (strike.need_ti), +5% a harvester, +1% a conveyor (doc:1334)
        c = ct.get_harvester_cost() + m * ct.get_conveyor_cost()
        return strike.pay_ok(self, ct, c, 132.0 * (0.05 + 0.01 * m), m, True, spent), c

    def assign(self, r, ct=None):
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
        # salvo.reserve (docs/selection-argument-2.md 5.2): while the salvo is funded and not fired, a new claim passes the
        # value rule; claims already given run to the end (a half-built chain is worth something only when finished)
        rsv = ct is not None and self.cfg["salvo"]["reserve"] and strike.funded(self, ct)
        spent = 0
        for e in opens:
            if not free:
                break
            # an ore next to one another worker is on waits: the same worker can chain both (no parallel lines)
            # (claim.contest: not the named contested ore, 5.3 / O3)
            if any(abs(e["x"] - cx) + abs(e["y"] - cy) <= 2 for cx, cy in claimed) and e.get("contest") != 1:
                continue
            if rsv:
                ok, c = self.ore_ok(ct, e, spent)
                if not ok:
                    self.stats["rsv_ore_held"] = self.stats.get("rsv_ore_held", 0) + 1
                    continue
                spent += c
                self.stats["rsv_ore_ok"] = self.stats.get("rsv_ore_ok", 0) + 1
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
            if e.get("contest") == 1 and not self.contest_lock:
                self.contest_lock = True
                self.stats["contest_claimed"] = self.stats.get("contest_claimed", 0) + 1
                if self.cfg["debug"]["log"]:
                    print("V3CLOG r=%d contest claimed ore=(%d,%d) by=%d" % (r, e["x"], e["y"], best), file=sys.stderr)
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

    def target_builders(self, ct, r, pin=True):
        """How many builders the team should have now; spawning fills up to it and culling trims down to it.
        pin=False: without home.replace's pinned responders (the v11 base's target)."""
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
        # home.replace (docs/selection-argument-2.md 5.3): the responders an attacker pins add to the target, cut at n_max
        p = self.hs.pin_now if (pin and self.cfg["home"]["replace"]) else 0
        a = self.strike.away()
        if a:
            keep = self.cfg["strike"]["home_keep"]
            if self.hs.on and self.cfg["gate"]["reserve"]:
                keep = max(keep, self.hs.g_need)    # gate.reserve: the healers the hit tiles need (world_home.g_of)
            return min(self.n_max, max(self.n_open, a + keep) + p)   # da-5: two stay home
        return min(self.n_max, self.n_open + p)

    def spawn(self, ct, r):
        bc = self.cfg["bots"]
        if not bc["respawn"] and self.n_spawned >= self.n_open:
            return False
        if self.n_alive(ct) >= self.target_builders(ct, r):
            return False
        if self.cull:
            return False
        if r - self.last_spawn < bc["spawn_gap"]:
            return False
        if ct.get_global_resources() < ct.get_builder_bot_cost() + bc["reserve_ti"]:
            return False
        if self.cfg["salvo"]["reserve"] and strike.funded(self, ct) and \
                self.n_alive(ct) - self.strike.away() >= self.cfg["strike"]["home_keep"]:
            # salvo.reserve (5.2 as amended in section 13): a builder pays nothing back in titanium, so while the salvo is
            # funded it is spawned only when the PLACE gate stays covered after it, need_ti raised by its own scale rise
            # (26.4). Not held while fewer than home_keep builders are home (review O5: da-5 keeps two home)
            if ct.get_global_resources() - ct.get_builder_bot_cost() < strike.gate_ti(self, ct, strike.BUILDER_SCALE_TI):
                self.stats["rsv_spawn_held"] = self.stats.get("rsv_spawn_held", 0) + 1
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
        reach = set()
        if (self.cfg["c3"]["narrow"] or self.cfg["spawn"]["safe"]) and not self.eco:
            # v11 spawn.safe (docs/selection-argument-2.md 5.4, P16) runs this same spawn branch of c3.narrow (the walk
            # side of c3.narrow is untouched): a builder born in reach dies at the fourth strike, within 16 rounds.
            # c3.narrow: no spawn on a ring tile in reach of an enemy spike I see (R-SPK-01; it stands at Chebyshev 2
            # from my core at the nearest, R-SPK-02); with every free ring tile in reach, no spawn this round
            me = ct.get_team()
            for b in ct.get_nearby_buildings():
                if ct.get_team(b) != me and ct.get_entity_type(b) == EntityType.SPIKE:
                    q = ct.get_position(b)
                    for ax in (-1, 0, 1):
                        for ay in (-1, 0, 1):
                            reach.add((q.x + ax, q.y + ay))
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
                if (x, y) in reach:
                    continue
                d = 0 if fo is None else abs(x - fo["x"]) + abs(y - fo["y"])
                if best is None or d < bd:
                    best = p
                    bd = d
        if best is None:
            if reach:
                self.stats["safe_held"] = self.stats.get("safe_held", 0) + 1
            return False
        if reach and any(ct.can_spawn(Position(x, y)) for x, y in reach):
            self.stats["safe_moved"] = self.stats.get("safe_moved", 0) + 1     # a free ring tile in reach was passed over
        if self.cfg["home"]["replace"] and self.hs.pin_now > 0 and \
                self.n_alive(ct) >= self.target_builders(ct, r, pin=False):
            self.stats["rep_spawns"] = self.stats.get("rep_spawns", 0) + 1     # a spawn only home.replace asked for
            self.rep_born[num] = r
        new_id = ct.spawn_builder(best)
        ct.write_store(comms.S_NEWID, new_id & comms.M32)
        ct.write_store(comms.S_NEWNUM, (num & 63) | (0 << 6))
        self.newnum = num & 63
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
            if self.script is None and self.cfg["eco"]["v4_script_only"]:
                keep = self.cfg["eco"]["generic_keep_ti"]           # v3's values off the planned maps (v5b)
                slack = self.cfg["eco"]["generic_start_slack"]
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
                       and n not in self.strike.squad and n != self.raid_num), reverse=True)
        if idle:
            self.cull = set(idle[:extra])
            self.cull_since = r
            for n in self.cull:
                if r - self.rep_born.get(n, -1000) <= 20:
                    self.stats["rep_cull20"] = self.stats.get("rep_cull20", 0) + 1    # home.replace's refutation scene

    def write_all(self, ct, r):
        hurt = 1 if ct.get_hp() < ct.get_max_hp() else 0
        ct.write_store(comms.S_SQUAD, self.strike.pack() | self.hs.squad_bits())
        ct.write_store(comms.S_HEAD, comms.pack_head(self.cx, self.cy, self.mem.sym_code(), self.mode, self.alarm,
                                                     self.strike.phase,
                                                     self.n_max, hurt, 1, 1 if self.script is not None else 0)
                       | self.hs.head_bits())
        pv = comms.pack_posture(1, self.near) if (self.split and self.near is not None) else 0
        ct.write_store(comms.S_ENEMY, comms.pack_enemy(self.ex, self.ey, self.eknown, self.tx, self.ty, self.tvalid,
                                                       self.tkind) | pv)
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
        cv = 0
        if self.contest_on and self.contest is not None:
            for k, e in enumerate(sel):
                if (e["x"], e["y"]) == self.contest and e.get("contest") == 1:
                    cv = comms.pack_contest(k, 1)       # claim.contest: the board position of the contested ore
                    break
        ct.write_store(comms.S_CTRL, comms.pack_ctrl(self.pulse_on, self.pulsers, self.cull, late, tb)
                       | ((1 << 26) if self.sched_on else 0) | cv)
        lv = [comms.LOAD_RESERVED if k == self.reserved else min(14, int(self.eload[k] + 0.5)) for k in range(8)]
        ct.write_store(comms.S_LOADS, comms.pack_loads(lv))
        if self.avoid or self.raid_cfg:
            v = self.newnum
            if self.avoid:
                self.av_exempt_check()
                ex = self.av_exempt
                if ex is not None:
                    self.stats["av_exempt_rounds"] = self.stats.get("av_exempt_rounds", 0) + 1
                if self.cfg["debug"]["log"] and ex != getattr(self, "_ex_logged", None):
                    self._ex_logged = ex
                    print("V3CLOG r=%d avoid exempt %s" % (r, "ore=(%d,%d)" % ex if ex else "none"), file=sys.stderr)
                v |= comms.pack_exempt(ex[0] if ex else 0, ex[1] if ex else 0, 1 if ex else 0)
            if self.raid_cfg:
                duel = 1 if any(k in ("duel", "duel3", "corner") for xy, k, n in self.hs.alerts) else 0
                v |= comms.pack_raid(1 if self.raid_num is not None else 0, self.raid_num or 0, duel)
            ct.write_store(comms.S_NEWNUM, v)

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
                if (e["x"], e["y"]) in self.av_closed:
                    continue            # chain.avoid (13.2 O5): a closure for spike reach waits for the spike to go
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE

    def convert(self, ct):
        """All Voltium into ammo, once per turn (R-AMMO-01, doc:1713): nothing is lost by converting early."""
        v = ct.get_global_voltium()
        if v > 0 and ct.can_convert_ammo(v):
            ct.convert_ammo(v)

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
            self.newnum = k & 63
            self.workers[k] = {"id": new_id, "last": r + 2, "idle": -1, "born": r}
            self.n_spawned += 1
            self.last_spawn = r

    def turn(self, ct):
        r = ct.get_current_round()
        self.r = r
        self.ct = ct       # for run_dlog.py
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
        if self.split and self.near is None:
            self.posture_class(r)
        self.measure_rate(ct)
        self.process_reports(ct, r)
        if self.contest_on:
            self.contest_pick(r)
        el = [0.0] * 8
        for k in self.ore_entr.values():
            el[k] += 1.0
        self.eload = el
        self.liveness(ct, r)
        if self.hs.on:
            t0 = ct.get_cpu_time_elapsed()
            self.hs.update(self, ct, r)
            dec_line.core_turn(self.line, self, ct, r)
            us = ct.get_cpu_time_elapsed() - t0
            if us > self.hs.stats["max_us"]:
                self.hs.stats["max_us"] = us
        if self.cfg["home"]["replace"]:
            self.hs.pin_now = self.hs.pinned(self)     # once a round, after hs.update (read by target_builders)
            if self.hs.pin_now > 0:
                self.stats["pin_rounds"] = self.stats.get("pin_rounds", 0) + 1
                self.stats["pin_max"] = max(self.stats.get("pin_max", 0), self.hs.pin_now)
        a = ct.get_global_ammo()
        if a < self.last_ammo:
            self.ammo_spent += self.last_ammo - a
        self.convert(ct)
        self.last_ammo = ct.get_global_ammo()
        self.volt_retry(ct, r)
        self.strike.step(self, ct, r)
        self.control(ct, r)
        self.assign(r, ct)
        self.raid_step(ct, r)
        dem = False
        if self.cfg["home"]["replace"] and self.hs.pin_now > 0:
            n = self.n_alive(ct)
            dem = self.target_builders(ct, r, pin=False) <= n < self.target_builders(ct, r)
            held0 = self.stats.get("rsv_spawn_held", 0)
        if self.spawn(ct, r):
            self.assign(r, ct)
            self.rep_streak = 0
        elif dem:
            # report lines only (home.replace's behaviour scene, 7): rounds home.replace asked for a builder and none came,
            # held by the titanium rules (the value rule of 5.2 or the plain cost) or by anything else (gap, cull, ring)
            if ct.get_global_resources() < ct.get_builder_bot_cost() + self.cfg["bots"]["reserve_ti"] or \
                    self.stats.get("rsv_spawn_held", 0) > held0:
                self.stats["rep_held_value"] = self.stats.get("rep_held_value", 0) + 1
                self.rep_streak = 0
            else:
                self.rep_streak += 1
                self.stats["rep_held_other"] = self.stats.get("rep_held_other", 0) + 1
                self.stats["rep_other_max"] = max(self.stats.get("rep_other_max", 0), self.rep_streak)
        if dem:
            self.stats["rep_demand"] = self.stats.get("rep_demand", 0) + 1
        self.write_all(ct, r)
