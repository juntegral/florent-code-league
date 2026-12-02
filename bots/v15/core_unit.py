"""The core: ore board, assignments, worker numbers with liveness, respawn, alarm, pulse and cull control."""
import sys

from fcode import EntityType, Position, ResourceType

import comms
import antilau
import race_sched
import dec_claim
import eco_sched
import eco_script
import dec_line
import dec_strike
import defend
import landmine
import foetrack
import hguard
import apron
import world_econ
import world_home
from run_dlog import dl, p3
from mapmem import K_CONV, K_HARV, KINDMAP, MapMem


class CoreUnit:
    def __init__(self, ct, cfg):
        self.cfg = cfg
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
        self.hit_until = 0        # push (v35t): the round until which the last HP loss of my core holds the push pulse
        self.push_n = {"reopen": 0, "runs": 0, "raid_stop": 0}
        self.workers = {}         # number -> {"id", "last", "idle", "born"}
        self.pulsers = []
        self.pulse_on = 0
        self.cull = set()         # worker numbers told to self-destruct
        self.sg_hp = []           # bots.siege (v137): my core's HP of the last 4 rounds
        self.sg_n = 0             # bots.siege: siege healers spawned this game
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
        self.strike = dec_strike.StrikeCtl(cfg, self.eco)
        # v10 home.sense (off: inert, = v4d): the facts; gate.reserve2 (dec_strike) asks it to keep every reporter
        self.hs = world_home.HomeState(self, cfg, keep_reporters=self.strike.keeps_reporters())
        self.line = dec_line.CoreLine(self, cfg)      # the line answer and the duel, core side (dec_line.core_turn)
        self.stats = self.hs.stats                    # report lines only (botcore.account)
        self.volt_done = set()
        self.lam = world_econ.LamState(cfg)    # econ.lambda (v48): lambda, R*, Voltium just in time
        self.lam_on = self.lam.on
        self.rg_blocked = {}      # regrow.reopen (v46): ore (x, y) -> R_BLOCKED ends so far
        self.rg_next = {}         # regrow.reopen (v46): ore (x, y) -> first round of its next try after a block
        self.medic_until = 0      # medic.on (v51): the extra builders are wanted until this round
        self.rw_last = [-1] * 8   # rewatch.on (v51): entrance k -> the last round its conveyor held titanium
        self.rw_fired = [-1] * 8  # rewatch.on (v51): entrance k -> the round its ores were last reopened
        self.rw_hist = [[] for _ in range(8)]   # rewatch.drop (v51): entrance k -> rounds (last 40) it held titanium
        self.volt_blocked = set()
        self.volt_last = 0
        self.volt_last_r = 0
        self.volt_retries = 0
        self.ammo_spent = 0
        self.last_ammo = 0
        # claim.*, chain.*, volt.first and the assignment: dec_claim (its settings, the contested ore)
        dec_claim.core_init(self, cfg)
        self.newnum = 0           # the worker-number bits of S_NEWNUM last written
        hguard.init(self, cfg)    # home.guard (v128): a guard spawn when an enemy builder lingers by my core late
        apron.init(self, cfg)     # core.apron (v136): my barriers / spikes on the empty tiles in front of my core
        self.al_on = False        # antilau.mode (v79): switched (S_NEWNUM bit 12 from then on)
        self.al_line = None       # antilau.mode: my seat's sentinel line (tile set)
        # v13 gate.clock (5.3 as amended in 13.2 O8): my HP over the last alarm_hold rounds (net loss, heals included)
        self.hp_hist = []
        # v13 add-on raid.dry (docs/selection-argument-6.md 5.1 as amended in 13.2-13.3)
        self.raid_cfg = bool(cfg["raid"]["dry"])
        self.raid_num = None      # the raider's worker number
        # land.first (v71): the land builder (land.n) keeps its list and is never named the raider; None when off
        _ln, _lf = race_sched.land_opt(ct, cfg)     # v72: a seat's own options (landmine.seat_opts)
        self.land_first = _ln if _lf else None
        self.raid_dry_n = 0       # rounds in a row with no inflow, counted once a touch is known
        self.raid_block = False   # the raider died: no raider again (13.2 O2; the unblock by a reopened closed ore went with chain.avoid)
        # package 3 C1 raid.off (docs/selection-argument-12.md 3.1, 12.10 C1-1..C1-4): raid_num / raid_block are shared with
        # raid.dry (never both on: params.as_cfg); raid_ever: a raider was named once (S_NEWNUM carries the raid word from
        # then on, C1-3); the `raid wait` line went out (once a game, 13.3) and the per-condition round counts
        self.raid_off = bool(cfg["raid"]["off"])
        self.raid_ever = False
        self.raid_r_name = None
        self.raid_wait_done = False
        self.raid_wait_n = {"noidle": 0, "hit": 0, "noenemy": 0, "base": 0, "nonum": 0, "noti": 0, "late": 0, "early": 0, "gap": 0, "home": 0}
        # v33 raid.pick "spawn" (argument 12 15.1, 16.3): the core spawns the raider; raid_sp its number while it is in
        # workers (n_eco leaves it out); raid.sd: the round it self-destructs (the core drops it from workers then)
        self.raid_pick = cfg["raid"]["pick"]
        self.raid_sd = int(cfg["raid"]["sd"] or 0)
        self.raid_after = cfg["raid"]["spawn_after"]       # v33b: False or (n live Ti lines into the core, round)
        self.raid_sp = None
        # v33x raid.again (roam only): re-name a raider after an end while r < raid_again; raid_k re-names so far,
        # raid_past the living workers that raided (their rd_done), raid_next the first round a re-name may come
        self.raid_again = int(cfg["raid"]["again"] or 0) if self.raid_pick == "roam" else 0
        # v47 siege.keep (n, r0, r1, cap): a raider that dies is spawned (raid.pick "spawn") or named (roam) again, 20
        # rounds after, while r < r1, and my core losing HP does not take the name back inside the window (spikes._siege_off)
        self.siege_keep = cfg["siege"]["keep"]
        # v49 strike.finish: the siege runs inside the v44 raid (spikes._siege_now), so the raider's naming keeps v44's
        # rules (raid.again, no 20-round gap after a death): rusht fano B, v44 named again at r83, the siege rules not
        self.siege_name = bool(self.siege_keep) and not cfg["strike"]["finish"]
        if self.siege_name:
            self.raid_again = max(self.raid_again, int(self.siege_keep[2]))
        self.raid_k = 0
        self.raid_past = set()
        self.raid_next = 0
        # v69 tl.plan (r0, ammo, cap, keep, vgoal): the anti-turretless plan (tl_step); tl_seen sticky at the first enemy
        # sentinel / gunner known (my sight or an R_ETURRET report), tl_on the plan this round, tl_volt Voltium first
        self.tl = cfg["tl"]["plan"]
        self.tl_seen = False
        self.tl_conf = False        # a raider saw the enemy core with no enemy sentinel / gunner ever known (its R_ENEMY_CORE, stamp TL_STAMP)
        self.tl_on = False
        self.tl_volt = False
        # v14 (docs/selection-argument-7.md 5.3 as amended in 13.2 O3, O11): posture.split, gate.ahead (claim.contest:
        # dec_claim.core_init)
        self.split = bool(cfg["posture"]["split"])
        self.near = None          # posture.split: 1 near, 0 far, fixed at round 0 (posture_class)
        self.ahead_on = dec_strike.reads_eharv(cfg)    # gate.ahead: the heartbeats carry enemy harvesters
        # strike.depart = fold (selection-argument-9 8 W6, E3 (가′)): my installed titanium harvesters as this core knows
        # them: ore tile index -> round its R_DONE closed it (a titanium ore by its kind), until it is reopened or my core
        # sees the tile with no harvester of mine (ti_installed)
        self.ti_on = dec_strike.counts_ti(cfg)
        self.ti_hb = dec_strike.hb_ti(cfg)       # the heartbeats' enemy count is titanium only
        self.ti_done = {}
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

    def adopt(self, ct, a):
        """race.adopt (v63, race_sched.py): this core takes over from a race core whose order ended. The race builders
        become my workers (number = spawn index, at most n_max; liveness drops the dead ones), the board learns the free
        ores in sight now and the ores under my harvesters in sight (a harvester the order built may still need its
        line), and the entrances are read now instead of at the next tenth round."""
        r = ct.get_current_round()
        ids = a.get("ids", ())
        born = a.get("born", ())
        # v66 (docs/build-v66-gotland-dovre-2026-11-30.md): with race.sched_hold the race builders keep their orders (and
        # send no reports) up to the hold round; before, liveness dropped them after dead_after rounds, the core spawned
        # new workers on the same numbers and the race builders took those numbers again when they adopted (two builders
        # on one number). The race builders count as alive until the hold round.
        hold = self.cfg["race"]["sched_hold"]
        last = max(r, hold) + 2 if hold and r <= hold else r + 2
        for k, bid in enumerate(ids):
            if k >= self.n_max:
                break
            self.workers[k] = {"id": bid, "last": last, "idle": -1, "born": born[k] if k < len(born) else r}
            dec_claim.core_worker_new(self, k, r)
            if hold and r <= hold:
                self.penalty[k] = hold + 1      # v66: no ore is given to a builder that is still playing its order
        self.n_spawned = len(ids)
        if born:
            self.last_spawn = max(born)
        ores, enemy = self.mem.sense(ct)
        for x, y, k in ores:
            self.add_ore(ct, x, y, k)
        nh = 0
        for i in sorted(self.mem.harv):
            e = self.mem.env[i]
            if e in (3, 4):
                self.add_ore(ct, i % self.W, i // self.W, 0 if e == 3 else 1)
                nh += 1
        if self.mem.enemy_core is not None and not self.eknown:
            self.eknown = 1
            self.ex, self.ey = self.mem.enemy_core
        self.find_entrances(ct)
        if self.cfg["debug"]["mark"]:
            print("race-adopt %s core r%d workers=%d harv=%d ores=%d" % (a.get("name"), r, len(self.workers), nh,
                                                                       len(self.ores)))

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
        dec_claim.core_order_mark(self)
        if self.cfg["debug"]["log"]:
            print("V3CLOG r=%d posture class=%s gaps=%s cands=%s core=(%d,%d) W=%d H=%d" % (
                r, "near" if self.near else "far", gaps, list(mem.cands), self.cx, self.cy, self.W, self.H),
                file=sys.stderr)

    def econ_ahead(self):
        """gate.ahead (13.2 O11, I7 H6): my titanium inflow measured at the core's entrances (rate) is above 2.5 a round
        (one harvester's output, R-HAR-02, doc:1219) for each enemy harvester known: the most any builder reported in its
        heartbeat, or the core's own sight, whichever is larger (a lower bound of theirs)."""
        n = len(self.mem.eharv)
        for w in self.workers.values():
            n = max(n, w.get("eh", 0))
        return self.rate > 2.5 * n, n

    def ti_installed(self, ct, r):
        """strike.depart = fold (selection-argument-9 6.4, 8 W6: (가′) installed against installed, titanium only, the
        same measure on both sides): (mine, theirs).
        mine: my titanium ores closed by an R_DONE (a harvester on it, built last of its chain with econ.build_order
        "out", dec_claim.plan), less those my core's map memory shows without a harvester of mine in my core's vision on
        a sensing round (CoreUnit.sense, every 10 rounds) after the R_DONE came: a harvester known and not known to be
        lost. A reopen (R_REOPEN) does not take it off: line.rebuild reopens an ore whose harvester stands and whose line
        was cut (dec_line.reopen_check), so it is still installed.
        theirs: the enemy harvesters on titanium ore known (MapMem.eharv: seen, and not seen gone since), my core's own
        and, when the heartbeats carry the titanium count (dec_strike.hb_ti), the most any builder reported (a lower
        bound of theirs, as econ_ahead's). The ore kind is the map memory's (env 3 titanium, 4 Voltium): the board kind
        bit is 0 on maps of up to 2048 tiles (comms.pack_entry), so the board is not read for it."""
        mem = self.mem
        if r % 10 == 0 and self.ti_done:
            for i in [i for i, ra in self.ti_done.items() if ra < r
                      and not (mem.bkind[i] == K_HARV and mem.bteam[i] == 1) and self.sees(ct, i)]:
                del self.ti_done[i]
        n = sum(1 for i in mem.eharv if mem.env[i] == 3)
        if self.ti_hb:
            for w in self.workers.values():
                n = max(n, w.get("eh", 0))
        pend = 0
        if self.ti_hb:
            # a pending harvester counts unless its ore is in ti_done already (presend10: an R_REOPEN leaves ti_done set,
            # the ore is claimed again and the new builder's heartbeat says pend while the standing harvester is counted)
            held = dict((e["asg"], e["y"] * self.W + e["x"]) for e in self.ores.values() if e["state"] == comms.ST_CLAIMED)
            pend = sum(1 for n, w in self.workers.items() if w.get("pend") and held.get(n) not in self.ti_done)
        return len(self.ti_done) + pend, n

    def sees(self, ct, i):
        """Tile i is in my core's vision now (the engine's answer; the core does not move, so this round's vision is the
        one its map memory was refreshed with at the start of this sensing turn)."""
        try:
            return ct.is_in_vision(Position(i % self.W, i // self.W))
        except Exception:
            return False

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
        dec_claim.core_ore_added(self, self.ores[(x, y)])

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
        self.line.r3_hold.pop((x, y), None)
        e = self.ores.get((x, y))
        if e is not None:
            e["state"] = comms.ST_CLOSED
            e["asg"] = comms.ASG_NONE

    def release(self, num):
        for e in self.ores.values():
            if e["state"] == comms.ST_CLAIMED and e["asg"] == num:
                dec_claim.ring_claim_left(self, e)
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
            self.hit_until = r + dc["alarm_hold"]
        self.last_hp = hp
        if self.strike.wants_hp_hist() or self.cfg["raid"]["dry"] or self.raid_off:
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
                    self.tl_seen = True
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
        foetrack.core_pick(self, ct, r)      # track.share (P1): the intruder to share this round (no-op when off)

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
            roam = 0
            if self.raid_off and typ == comms.R_HB:
                roam = sender & comms.HB_ROAM       # raid.off (14.1): the heartbeat of an explore / guard / sweep turn
                sender &= ~comms.HB_ROAM
            hbx = sender & (comms.HB_EXT | comms.HB_PEND) if self.ti_hb else 0     # fold alone: the heartbeat's extras
            if self.ti_hb:
                sender &= 7
            w = self.workers.get(sender)
            if w is not None:
                w["last"] = r
                if typ == comms.R_IDLE:
                    if w["idle"] < 0:
                        w["idle"] = r
                elif typ == comms.R_HB:
                    w["idle"] = -1
                if self.raid_off and (typ == comms.R_IDLE or typ == comms.R_HB):
                    w["roam"] = bool(roam)          # raid.off (14.1): a raider candidate though busy
                if self.ahead_on and (typ == comms.R_IDLE or typ == comms.R_HB):
                    if self.ti_hb:
                        # fold alone: no HB_EXT = no enemy titanium harvester known to that builder
                        w["eh"] = comms.unpack_hb_eharv(stamp) if hbx & comms.HB_EXT else 0
                        w["pend"] = bool(hbx & comms.HB_PEND)
                    else:
                        w["eh"] = comms.unpack_hb_eharv(stamp)     # gate.ahead: enemy harvesters that builder knows
                if self.hs.on and (typ == comms.R_IDLE or typ == comms.R_HB):
                    w["pos"] = (x, y)           # a heartbeat carries the sender's position (builder.send_report)
            if typ == comms.R_TI:
                self.add_ore(ct, x, y, 0)
            elif typ == comms.R_VOLT:
                self.add_ore(ct, x, y, 1)
            elif typ == comms.R_SQUAD and x == 3 and self.raid_off:
                self.raid_off_end(ct, r, sender, y)     # raid.off (C1-4): the raider's own end (nocand / nopath)
            elif typ == comms.R_SQUAD:
                self.strike.report(sender, x, y)
            elif typ == comms.R_DONE or typ == comms.R_BLOCKED:
                if typ == comms.R_DONE and (x, y) in self.ores and self.ores[(x, y)]["kind"] == 1:
                    self.volt_done.add((x, y))
                if w is not None:
                    w["pend"] = False       # fold: its R_DONE is out, the closed ore counts (ti_done)
                if self.lam_on:
                    self.lam.on_end(self, typ, x, y, r)     # econ.lambda (v48): a cut ore's end (laid again or not)
                if dec_claim.core_done(self, typ, x, y, sender, r):
                    continue        # claim.contest used it up (dec_claim)
                dec_claim.core_ended(self, x, y, sender, typ, r)        # claim.ghost "core": who ended this ore
                self.close(x, y)
                if self.ti_on and typ == comms.R_DONE and 0 <= x < self.W and 0 <= y < self.H:
                    e = self.ores.get((x, y))
                    i = y * self.W + x
                    if (e["kind"] == 0) if e is not None else self.mem.env[i] == 3:
                        self.ti_done[i] = r     # fold: a titanium harvester of mine (ti_installed)
                if typ == comms.R_BLOCKED:
                    self.ore_entr.pop((x, y), None)
                    self.rg_blocked[(x, y)] = self.rg_blocked.get((x, y), 0) + 1      # regrow.reopen's back-off (v46)
                    if (x, y) in self.ores and self.ores[(x, y)]["kind"] == 1:
                        self.volt_blocked.add((x, y))
            elif typ == comms.R_REOPEN and x == 63 and y == 63:
                self.sched_on = False       # a builder could not make a scheduled action: back to the plan logic
            elif typ == comms.R_REOPEN and self.line.p.relay is True and \
                    dec_line.core_reopen_hold(self.line, self, x, y, sender, stamp, r):
                pass                        # line.relay True: a builder's hold of its reopen (or its cancel), kept here
            elif typ == comms.R_REOPEN and self.line.p.relay == "act" and dec_line.core_claim_msg(stamp, r):
                pass                        # line.relay "act": a builder's claim on its act (dec_line.relay_claims), no reopen
            elif typ == comms.R_REOPEN:
                # fold's ti_done keeps the ore: a plain R_REOPEN of my ore is line.rebuild's (dec_line.reopen_check: the
                # harvester still stands, its line was cut), not a lost harvester (experiments/2026-11-25-build-c1n-e3
                # folddiag.txt: removing it here counted installed-and-connected, a delivery measure again)
                e = self.ores.get((x, y))
                if e is not None and e["state"] == comms.ST_CLOSED:
                    e["state"] = comms.ST_OPEN
                    e["asg"] = comms.ASG_NONE
                    if self.lam_on and (x, y) in self.lam.done:
                        self.lam.on_cut(self, e, r)     # econ.lambda (v48): my delivered ore's line was cut
                elif e is None:
                    self.add_ore(ct, x, y, 0)
            elif typ == comms.R_ENEMY_CORE:
                if self.tl and stamp == comms.TL_STAMP:
                    self.tl_conf = True     # tl.plan (v69): the raider's finish gate read "tl" at the enemy core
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
                if self.cfg["antilau"]["mode"] and not self.al_on and stamp == antilau.AL_STAMP:
                    if self.al_line is None:
                        self.al_line = antilau.line_of(self.cfg, ct, (self.cx, self.cy)) or set()
                    if y * ct.get_map_width() + x in self.al_line:
                        self.al_on = True       # antilau.mode (v79): the enemy launcher on my line is known
                        antilau.apply_mode(self.cfg, ct, "core", (x, y))
                self.tl_seen = True
                if (x - self.cx) ** 2 + (y - self.cy) ** 2 <= dc["alarm_r2"]:
                    self.alarm_until = r + dc["alarm_hold"]
                    self.alarm = 1
        self.expand_sym(ct)

    def tl_step(self, ct, r):
        """tl.plan (v69, params.py): on from round r0 once a raider saw the enemy core turretless (tl_conf) while no enemy
        sentinel or gunner was ever known, not on an economy map; Voltium first on the board (tl_volt) while on and
        ammo + 2 V < vgoal. `DL tl.plan on|off|volt` at changes."""
        if not self.tl or self.eco:
            return
        on = r >= self.tl[0] and self.tl_conf and not self.tl_seen
        av = ct.get_global_ammo() + 2 * ct.get_global_voltium()
        if on != self.tl_on:
            self.stats["tl_" + ("on" if on else "off")] = r
            dl(self.cfg, ct, "tl.plan", "on" if on else "off", "r%d ammo%d ti%d" % (r, av, ct.get_global_resources()),
               (self.cx, self.cy))
        self.tl_on = on
        v = on and av < self.tl[4]
        if v != self.tl_volt:
            dl(self.cfg, ct, "tl.plan", "volt", "%d ammo%d" % (v, av), (self.cx, self.cy))
        self.tl_volt = v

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
        touched = hs.spike_loss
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
        elif dec_strike.depart_stock_ok(self.cfg, ct, stock, self):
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

    def raid_off_step(self, ct, r):
        """raid.off (C1, docs/selection-argument-12.md 3.1 (ㄱ), 12.6, 12.10 C1-1, 13.3): once the four conditions hold
        together (not an economy map, an enemy core known or guessed, my core not losing HP over alarm_hold, an idle
        worker), the lowest such worker is the raider, one a game. Idle: an R_IDLE heartbeat or (14.1) a busy heartbeat with
        HB_ROAM (its turn was explore, guard or sweep; R_IDLE ones first, then the smallest number), not pulsing, not
        culled, not in the squad, not a home holder, and not the owner of a board claim (assign's busy: a ghost owner is
        not idle, 12.6). Ends here: the raider left the workers (dead) or my core is losing HP (hit: the name goes back, the builder
        returns to the base's work); either way, and after the raider's own end (raid_off_end), no raider again.
        `DL pkg3 raid wait` once a game at the first round some condition fails (all failing ones, 13.3), and every 100
        rounds until a name the failing rounds per condition (`raid waitsum`)."""
        if not self.raid_off or self.eco:
            return
        if self.push_on(r) and self.cfg["push"]["raid_stop"]:
            if self.raid_num is not None:
                # push.raid_stop (v35t): the name goes back; the builder returns to the base's work (spikes.raid_commit)
                self.push_n["raid_stop"] += 1
                p3(self.cfg, ct, None, "push raid_stop", (self.cx, self.cy), "n=%d since=%d" % (self.raid_num, self.raid_r_name))
                dl(self.cfg, ct, "push", "raid_stop", "n%d" % self.raid_num, (self.cx, self.cy))
                self.raid_sd_drop(ct, r)
                self.raid_num = None
            self.raid_block = True
            return
        if self.raid_num is None and self.lam.gated("raid", world_econ.RHO_SIEGE):
            return      # econ.lambda (v48): no raider named while titanium buys more than a siege spike (rho 12)
        spawn = self.raid_pick == "spawn"
        if self.raid_sp is not None and self.raid_sp not in self.workers:
            self.raid_sp = None
        if self.raid_num is not None:
            if self.raid_num not in self.workers:
                p3(self.cfg, ct, None, "raid end", (self.cx, self.cy), "why=dead n=%d since=%d" % (self.raid_num, self.raid_r_name))
                self.raid_ended(r, 20 if self.siege_name else 0)
            elif self.clock_rho() > 0 and not (self.siege_keep and self.siege_keep[1] <= r < self.siege_keep[2]
                                               and not self.cfg["strike"]["finish"]):
                # v49 strike.finish: my core losing HP ends the raid inside the siege window too (v44's rule; v49 fano A
                # vs rusht: the raider stayed at the enemy core while a rush sentinel shot my core r104-603)
                p3(self.cfg, ct, None, "raid end", (self.cx, self.cy), "why=hit n=%d since=%d hp=%d rho=%.2f" % (
                    self.raid_num, self.raid_r_name, ct.get_hp(), self.clock_rho()))
                self.raid_sd_drop(ct, r)
                self.raid_ended(r, 0)
            elif spawn and self.raid_sd and r >= self.raid_sd:
                p3(self.cfg, ct, None, "raid end", (self.cx, self.cy), "why=close n=%d since=%d" % (self.raid_num, self.raid_r_name))
                self.raid_sd_drop(ct, r)
                self.raid_num = None
                self.raid_block = True
            return
        if self.raid_block:
            return
        if spawn:
            if self.raid_ever and self.siege_keep:
                if r >= self.raid_again:
                    self.raid_block = True
                    return
                if r < self.raid_next:
                    return
            try:
                self.raid_spawn_step(ct, r)
            except Exception:
                pass            # the base's turn goes on (16.9 B8: the spawn step catches its own exceptions)
            return
        fail = []
        en = self.mem.enemy_guess((self.cx, self.cy))
        if en is None:
            fail.append("noenemy")
        if self.clock_rho() > 0:
            fail.append("hit")
        busy = set(e["asg"] for e in self.ores.values() if e["state"] == comms.ST_CLAIMED)
        hold = world_home.holders(self.hs, self) if self.hs.on else set()
        # 14.1: an idle worker (R_IDLE) or one whose last heartbeat came from an explore / guard / sweep turn (HB_ROAM);
        # idle first, then the smallest number
        idle = sorted((0 if w["idle"] >= 0 else 1, n) for n, w in self.workers.items()
                      if (w["idle"] >= 0 or w.get("roam")) and n not in self.pulsers and
                      n not in self.cull and n not in self.strike.squad and n not in hold and n not in busy and
                      n not in self.raid_past and not (n == self.land_first))
        if not idle:
            fail.append("noidle")
        if self.raid_ever:
            # raid.again (v33x): a re-name only before raid_again, after the gap, and with >= 2 other workers at home
            if r >= self.raid_again:
                self.raid_block = True
                return
            if r < self.raid_next:
                fail.append("gap")
            elif idle and sum(1 for m in self.workers if m != idle[0][1] and m not in self.pulsers and
                              m not in self.strike.squad) < 2:
                fail.append("home")
        if fail:
            for k in fail:
                self.raid_wait_n[k] += 1
            if not self.raid_wait_done:
                self.raid_wait_done = True
                p3(self.cfg, ct, None, "raid wait", (self.cx, self.cy), "why=%s workers=%d" % (",".join(fail), len(self.workers)))
            if r % 100 == 99:
                p3(self.cfg, ct, None, "raid waitsum", (self.cx, self.cy), " ".join(
                    "%s=%d" % (k, self.raid_wait_n[k]) for k in ("noidle", "hit", "noenemy")))
            return
        roam = idle[0][0]
        n = idle[0][1]
        again = 0
        if self.raid_ever:
            self.raid_k += 1
            again = self.raid_k
        self.raid_num = n
        self.raid_ever = True
        self.raid_r_name = r
        self.cull.discard(n)
        self.stats["raid_named"] = self.stats.get("raid_named", 0) + 1
        claimed = sum(1 for e in self.ores.values() if e["state"] == comms.ST_CLAIMED and e["asg"] == n)
        p3(self.cfg, ct, None, "raid name", (self.cx, self.cy), "n=%d r=%d ti=%d claimed=%d idle_since=%d roam=%d en=%d,%d again=%d" % (
            n, r, ct.get_global_resources(), claimed, self.workers[n]["idle"], roam, en[0], en[1], again))
        dl(self.cfg, ct, "raid.off", "name", "n%d" % n, (self.cx, self.cy))

    def raid_sd_drop(self, ct, r):
        """raid.pick "spawn": the raider self-destructs this round (its own side, spikes.raid_commit / Builder.turn), so it
        leaves workers now (the sched_spawn deaths form): n_alive and the numbers do not wait for liveness."""
        n = self.raid_sp
        if self.raid_pick != "spawn" or n is None:
            return
        if n in self.workers:
            del self.workers[n]
            self.release(n)
            self.cull.discard(n)
        self.raid_sp = None
        p3(self.cfg, ct, None, "raid sd", (self.cx, self.cy), "n=%d r=%d" % (n, r))

    def n_eco(self, ct):
        """The economy builders: n_alive without the spawned raider (raid.pick "spawn"; = n_alive otherwise). The unit
        count bound still holds (a dead raider not yet out of workers is not subtracted twice)."""
        if self.raid_sp is None or self.raid_sp not in self.workers:
            return self.n_alive(ct)
        return min(len(self.workers) - 1, max(0, ct.get_unit_count() - 1))

    def raid_spawn_step(self, ct, r):
        """raid.pick "spawn" (argument 12 15.1, 16.9 B2): the first round the C1 conditions hold (not an economy map: the
        caller; an enemy core known or guessed; my core not losing HP) and the economy builders are at target_builders, a
        free number < n_max, Ti >= builder + harvester + reserve_ti and the spawn gap passed: one builder is spawned and
        named the raider the same round (the S_NEWNUM slot carries its number and the raid word). One a game."""
        fail = []
        en = self.mem.enemy_guess((self.cx, self.cy))
        if en is None:
            fail.append("noenemy")
        if self.clock_rho() > 0:
            fail.append("hit")
        if en is not None and self.raid_sd and r + max(abs(en[0] - self.cx), abs(en[1] - self.cy)) >= self.raid_sd:
            fail.append("late")         # it could not reach the enemy core before its raid.sd round
        if self.raid_after and r < self.raid_after[1] and self.hs.n_live_in < self.raid_after[0]:
            fail.append("early")        # raid.spawn_after (v33b): the opening economy first
        tb = self.target_builders(ct, r)
        ne = self.n_eco(ct)
        if ne < tb or self.cull or self.n_spawned < self.n_open:
            fail.append("base")
        if not [n for n in range(self.n_max) if n not in self.workers]:
            fail.append("nonum")
        bc = self.cfg["bots"]
        ti0 = ct.get_global_resources()
        if ti0 < ct.get_builder_bot_cost() + ct.get_harvester_cost() + bc["reserve_ti"] or \
                r - self.last_spawn < bc["spawn_gap"]:
            fail.append("noti")
        if fail:
            for k in fail:
                self.raid_wait_n[k] += 1
            if not self.raid_wait_done:
                self.raid_wait_done = True
                p3(self.cfg, ct, None, "raid wait", (self.cx, self.cy), "why=%s workers=%d" % (",".join(fail), len(self.workers)))
            if r % 100 == 99:
                p3(self.cfg, ct, None, "raid waitsum", (self.cx, self.cy), " ".join(
                    "%s=%d" % (k, v) for k, v in sorted(self.raid_wait_n.items())))
            return
        sc = ct.get_scale_percent() if self.cfg["debug"]["log"] else 0
        num = self.spawn(ct, r, raid=en)
        if num is None:
            return
        self.raid_num = num
        self.raid_sp = num
        self.raid_ever = True
        self.raid_r_name = r
        self.stats["raid_named"] = self.stats.get("raid_named", 0) + 1
        p3(self.cfg, ct, None, "raid spawn", (self.cx, self.cy), "n=%d r=%d ti0=%d ti=%d s=%s target=%d n_eco=%d nalive=%d live_in=%d" % (
            num, r, ti0, ct.get_global_resources(), sc, tb, ne, self.n_alive(ct), self.hs.n_live_in))
        p3(self.cfg, ct, None, "raid name", (self.cx, self.cy), "n=%d r=%d pick=spawn en=%d,%d" % (num, r, en[0], en[1]))
        dl(self.cfg, ct, "raid.off", "name", "n%d" % num, (self.cx, self.cy))

    def raid_off_end(self, ct, r, sender, y):
        """raid.off (C1-4): the raider's R_SQUAD x = 3 report (y = 1 nocand, 2 nopath; spikes.raid_commit): its raid
        ended on its side; no raider again."""
        if self.raid_num is not None and sender == self.raid_num:
            p3(self.cfg, ct, None, "raid closed", (self.cx, self.cy), "why=%s n=%d since=%d" % (
                "nocand" if y == 1 else "nopath" if y == 2 else "y%d" % y, sender, self.raid_r_name))
            self.raid_sd_drop(ct, r)
            self.raid_ended(r, 40)

    def raid_ended(self, r, gap):
        """The raider's end (dead, hit, nocand / nopath): no raider again (v31), or with raid.again (v33x) a re-name may
        come from round r + gap while r < raid_again (the ended raider, if alive, is never named again: its rd_done)."""
        n = self.raid_num
        self.raid_num = None
        if self.raid_again and r < self.raid_again:
            if n is not None and n in self.workers:
                self.raid_past.add(n)
            self.raid_next = max(self.raid_next, r + gap)
        else:
            self.raid_block = True

    # ---- workers
    def liveness(self, ct, r):
        dead = [n for n, w in self.workers.items() if r - w["last"] > self.dead_after]
        # the unit count is a hard upper bound on living builders (stage A builds no turrets)
        for n in dead:
            del self.workers[n]
            self.raid_past.discard(n)
            self.release(n)
            if n in self.pulsers:
                self.pulsers.remove(n)
            self.cull.discard(n)

    def n_alive(self, ct):
        return min(len(self.workers), max(0, ct.get_unit_count() - 1))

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
            keep = self.strike.home_keep(self)      # strike.home_keep (dec_strike)
            return min(self.n_max, max(self.n_open, a + keep))   # da-5: two stay home
        base = min(self.n_max, self.n_open)
        base = min(self.n_max, base + self.medic_extra(ct, r))     # medic.on (v51): hands for a starved economy
        bc = self.cfg["bots"]
        if not bc["lean"] or r < bc["lean_from"] or self.alarm or self.clock_rho() > 0 or \
                ct.get_hp() < ct.get_max_hp() or defend.core_reserve(self.cfg, self, ct):
            return base
        # bots.lean (v36): the builders with work, plus one for queued work no idle builder takes
        ne = self.n_eco(ct)
        idle = sum(1 for n, w in self.workers.items() if w["idle"] >= 0 and n != self.raid_num and n != self.raid_sp)
        extras_ok = self.rate >= 72.0
        opn = sum(1 for e in self.ores.values() if e["state"] == comms.ST_OPEN and (extras_ok or not e.get("extra")))
        t = ne - idle + (1 if opn > idle else 0)
        if t < ne and not self.lean_worth(ct, r):
            t = ne          # the saving does not pay a later respawn yet: no cull
        return max(bc["lean"], min(base, t))

    def rewatch_step(self, ct, r):
        """rewatch.on (v51, docs/build-v51-2026-11-29.md): the core watches its 8 entrance tiles. An entrance whose
        conveyor held titanium and then held none for rewatch.quiet rounds (its conveyor gone or starved) had its line
        cut somewhere, seen by a builder or not: every closed titanium ore whose chain joined there (ore_entr, R_JOIN)
        goes back on the board as open and as a cut line (lam.on_cut: dec_claim.key0 puts it first, rho 54), once per
        delivery. A standing delivering harvester ends at once as delivered (regrow's form). Not on an economy map."""
        rc = self.cfg["rewatch"]
        if not rc["on"] or self.eco:
            return
        mem = self.mem
        for k, (x, y) in enumerate(self.etiles):
            if 0 <= x < self.W and 0 <= y < self.H:
                i = y * self.W + x
                if mem.bteam[i] == 1 and mem.bkind[i] == K_CONV and mem.bid[i] > 0:
                    try:
                        if ct.get_stored_resource(mem.bid[i]) == ResourceType.TITANIUM:
                            self.rw_last[k] = r
                            self.rw_hist[k].append(r)
                    except Exception:
                        pass
            h = self.rw_hist[k]
            while h and h[0] <= r - 40:
                h.pop(0)
        for k, last in enumerate(self.rw_last):
            why = None
            if last >= 0 and r - last >= rc["quiet"] and self.rw_fired[k] < last:
                why = "quiet"
            elif rc["drop"] and r >= 40 and r - self.rw_fired[k] >= 40:
                # a merged line: the entrance still carries the other chains' stacks, but one harvester's worth (a stack
                # every 4 rounds, 5 in 20) or more is gone from the last 20 rounds against the 20 before
                now = sum(1 for t in self.rw_hist[k] if t > r - 20)
                if len(self.rw_hist[k]) - now - now >= rc["drop"]:
                    why = "drop"
            if why is None:
                continue
            self.rw_fired[k] = r
            n = 0
            for o, e in list(self.ores.items()):
                kk = self.ore_entr.get(o)
                if e["kind"] != 0 or e["state"] != comms.ST_CLOSED:
                    continue
                if kk != k and not (kk is None and rc["unmapped"] and self.lam_on and o in self.lam.done):
                    continue        # rewatch.unmapped: a delivered ore whose entrance the core never heard of, too
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE
                if self.lam_on:
                    self.lam.on_cut(self, e, r)
                n += 1
            self.stats["rewatch_fire"] = self.stats.get("rewatch_fire", 0) + 1
            self.stats["rewatch_reopen"] = self.stats.get("rewatch_reopen", 0) + n
            dl(self.cfg, ct, "rewatch", "reopen", "k=%d n=%d %s quiet=%d" % (k, n, why, r - last), self.etiles[k])
            if self.cfg["debug"]["log"]:
                print("V3CLOG r=%d rewatch reopen k=%d n=%d why=%s quiet=%d ti=%d" % (
                    r, k, n, why, r - last, ct.get_global_resources()), file=sys.stderr)

    def medic_extra(self, ct, r):
        """medic.on (v51, docs/build-v51-2026-11-29.md): extra builders while the titanium inflow at the entrances (rate /
        2.5 = delivering harvesters) is below regrow's target 1 + r / 40 less 0.5 and the stock pays a builder plus
        medic.ti: the cut lines wait for a free builder while the stock grows (v50 local: 4 builders, 1100 Ti, inflow 0.2
        harvesters r150-r200). Once on, it stays on medic.hold rounds (no cull and respawn churn). Not on an economy map."""
        md = self.cfg["medic"]
        if not md["on"] or self.eco or r < md["from"]:
            return 0
        if r < self.medic_until:
            return md["n"]
        target = min(self.cfg["regrow"]["cap"], 1 + r // 40)
        have = self.rate / 2.5
        if ct.get_global_resources() < ct.get_builder_bot_cost() + md["ti"]:
            return 0
        if md["on"] == "cut":
            # a cut line (lam.on_cut: rewatch or a builder's R_REOPEN) waits on the board untaken for medic.wait rounds
            wait = sum(1 for e in self.ores.values() if e["kind"] == 0 and e["state"] == comms.ST_OPEN and
                       e["asg"] == comms.ASG_NONE and "cut" in e and r - e["cut"] >= md["wait"])
            if not wait:
                return 0
        elif have >= target - 0.5:
            return 0
        self.medic_until = r + md["hold"]
        self.stats["medic_on"] = self.stats.get("medic_on", 0) + 1
        dl(self.cfg, ct, "medic", "on", "have=%.1f target=%d ti=%d" % (have, target, ct.get_global_resources()),
           (self.cx, self.cy))
        if self.cfg["debug"]["log"]:
            print("V3CLOG r=%d medic on have=%.1f target=%d ti=%d n=%d" % (
                r, have, target, ct.get_global_resources(), self.n_eco(ct)), file=sys.stderr)
        return md["n"]

    def lean_worth(self, ct, r):
        """bots.lean (v36): a builder's +20 on the scale (R-SCALE-06) costs 0.2 x base spending a round; with the income
        spent, base spending = income / scale. Cull when that saving to the game's end (round 1000) beats a later respawn
        (30 x scale)."""
        try:
            sc = float(ct.get_scale_percent())
            if sc > 10:
                sc = sc / 100.0
        except Exception:
            return True
        if sc <= 0.2:
            return False
        H = max(0, 1000 - r)
        return 0.2 * (2.5 + self.rate) / sc * H > 30.0 * (sc - 0.2)

    def spawn(self, ct, r, raid=None):
        """raid: None (the base's spawn: True / False), or the enemy core (x, y) for raid.pick "spawn" (its caller checked
        the conditions; the builder is born on the ring side facing it; returns its number or None)."""
        bc = self.cfg["bots"]
        fail = False if raid is None else None
        if raid is not None and world_econ.hold(self, ct, "raid_spawn", ct.get_builder_bot_cost()):
            return None
        if raid is None:
            if not bc["respawn"] and self.n_spawned >= self.n_open:
                return False
            if self.n_eco(ct) >= self.target_builders(ct, r):
                return False
            if self.cull:
                return False
            if r - self.last_spawn < bc["spawn_gap"]:
                return False
            keep = bc["reserve_ti"] + defend.core_reserve(self.cfg, self, ct)
            if self.lam_on and self.cfg["lam"]["tier"]:
                keep = max(bc["reserve_ti"], self.lam.rstar)    # econ.tier (v48): R* replaces the spawn keeps
                ha = self.cfg["lam"]["hold_all"]
                if ha and (ha is True or "respawn" in ha) and self.n_eco(ct) >= 2 and \
                        ct.get_global_resources() - ct.get_builder_bot_cost() < self.lam.spk_rstar:
                    # lam.hold_all + lam.size (v85): a respawn above two builders also keeps the class-1 R*
                    world_econ.hold(self, ct, "respawn", ct.get_builder_bot_cost())
                    return False
            if ct.get_global_resources() < ct.get_builder_bot_cost() + keep:
                return False
        free = [n for n in range(self.n_max) if n not in self.workers]
        if not free:
            return fail
        num = free[0]
        fo = dec_claim.first_open(self) if raid is None else {"x": raid[0], "y": raid[1]}
        sc = self.script
        if raid is None and sc is not None and sc.get("owners"):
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
        if raid is None:
            xy = landmine.spawn_tile(self.cfg, self.cx, self.cy, num)    # v100: land.mines seat option "spawn"
            if xy is not None and ct.can_spawn(Position(xy[0], xy[1])) and tuple(xy) not in reach:
                best = Position(xy[0], xy[1])
        if best is None:
            if reach:
                self.stats["safe_held"] = self.stats.get("safe_held", 0) + 1
            return fail
        if reach and any(ct.can_spawn(Position(x, y)) for x, y in reach):
            self.stats["safe_moved"] = self.stats.get("safe_moved", 0) + 1     # a free ring tile in reach was passed over
        new_id = ct.spawn_builder(best)
        ct.write_store(comms.S_NEWID, new_id & comms.M32)
        ct.write_store(comms.S_NEWNUM, (num & 63) | (0 << 6) | dec_claim.core_ring_bits(self)
                       | (antilau.AL_BIT if self.al_on else 0))
        self.newnum = num & 63
        self.workers[num] = {"id": new_id, "last": r + 2, "idle": -1, "born": r}
        dec_claim.core_worker_new(self, num, r)
        self.n_spawned += 1
        self.last_spawn = r
        return True if raid is None else num

    def siege_step(self, ct, r):
        """bots.siege (v137, params.py): one healer without a worker number on a free orthogonal ring tile while my core
        loses HP net, the stock pays two builders + 40 and the healers on the ring are fewer than the damage needs."""
        hp = ct.get_hp()
        h = self.sg_hp          # this round's HP is h[-1] (turn appends it), h[0] the HP 3 rounds before
        if self.eco or self.sg_n >= self.cfg["bots"]["siege"] or len(h) < 4:
            return
        rc = self.cfg["race"]
        if rc["sched"] and not (rc["adopt"] or rc["keep"]):
            return      # a builder born without S_NEWID would take a race index there (race_sched.make_unit)
        if hp >= ct.get_max_hp() or hp >= h[0]:
            return
        cost = ct.get_builder_bot_cost()
        ti = ct.get_global_resources()
        # the answer first: the base spawn's keep (reserve_ti + defend.core_reserve = a counter-sentinel's price while
        # my core sees an enemy sentinel / gunner within rush_r2; econ.tier's R* when larger) stays in the stock
        # (local CUTT dovre B s1 without it: the healer at r333 took the price of the second rush spike (24,23), CUTT
        # put a sentinel on that tile at r360 and it shot my core 250 rounds)
        keep = self.cfg["bots"]["reserve_ti"] + defend.core_reserve(self.cfg, self, ct)
        if self.lam_on and self.cfg["lam"]["tier"]:
            keep = max(keep, self.lam.rstar)
        if ti < 2 * cost + 40 + keep:
            return
        cx, cy = self.cx, self.cy
        ortho = [(cx - 1, cy), (cx - 1, cy + 1), (cx + 2, cy), (cx + 2, cy + 1),
                 (cx, cy - 1), (cx + 1, cy - 1), (cx, cy + 2), (cx + 1, cy + 2)]
        me = ct.get_team()
        mine = set()
        reach = set()
        for u in ct.get_nearby_units():
            if ct.get_team(u) == me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                mine.add((q.x, q.y))
        for b in ct.get_nearby_buildings():
            if ct.get_team(b) != me and ct.get_entity_type(b) == EntityType.SPIKE:
                q = ct.get_position(b)
                for ax in (-1, 0, 1):
                    for ay in (-1, 0, 1):
                        reach.add((q.x + ax, q.y + ay))
        healers = sum(1 for t in ortho if t in mine)
        dmg = (h[0] - hp) / 3.0 + 4.0 * healers
        need = int(-(-dmg // 4.0))
        if healers >= need:
            return
        for x, y in ortho:
            if (x, y) in reach or not (0 <= x < self.W and 0 <= y < self.H):
                continue
            p = Position(x, y)
            if not ct.can_spawn(p):
                continue
            ct.spawn_builder(p)
            self.sg_n += 1
            self.stats["siege_spawn"] = self.stats.get("siege_spawn", 0) + 1
            txt = "n=%d ti=%d cost=%d hp=%d drop3=%d healers=%d need=%d" % (self.sg_n, ti, cost, hp, h[0] - hp,
                                                                            healers, need)
            dl(self.cfg, ct, "bots.siege", "spawn", txt, (x, y))
            if self.cfg["debug"]["mark"]:
                # the core's DL lines stop at DL_CAP_UNIT per unit; this mark is the switch's own and is never capped
                print("siege-spawn r%d at=%d,%d %s" % (r, x, y, txt))
            return

    # ---- pulse (destroy and rebuild a harvester every round) and culling
    def push_on(self, r):
        """push.from (v35t): the late titanium push is on (off an economy map, from push.from)."""
        f = self.cfg["push"]["from"]
        return bool(f) and not self.eco and r >= f

    def push_step(self, ct, r):
        """push.reopen (v35t): every push.reopen rounds in the push, with the stock >= push.reopen_ti, every closed titanium
        ore is open again (the R_REOPEN form, process_reports), so an idle builder retries its harvester and chain."""
        pc = self.cfg["push"]
        if not pc["reopen"] or not self.push_on(r) or (r - pc["from"]) % pc["reopen"] != 0:
            return
        if ct.get_global_resources() < pc["reopen_ti"]:
            return
        n = 0
        for e in self.ores.values():
            if e["kind"] == 0 and e["state"] == comms.ST_CLOSED:
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE
                n += 1
        if n:
            self.push_n["reopen"] += n
            p3(self.cfg, ct, None, "push reopen", (self.cx, self.cy), "r=%d n=%d ti=%d" % (r, n, ct.get_global_resources()))
            dl(self.cfg, ct, "push", "reopen", "n=%d" % n, (self.cx, self.cy))

    def regrow_step(self, ct, r):
        """regrow.reopen (v46, docs/build-v46-2026-11-29.md): every regrow.reopen rounds, while my titanium inflow at the
        entrances (rate / 2.5 = delivering harvesters, R-HAR-02) is below the target 1 + r / 40 (at most regrow.cap) and the
        stock is >= regrow.reopen_ti, every closed titanium ore is open again (push_step's form): a delivering harvester
        ends at once as delivered, a cut one is planned again (regrow.reuse lays over its dead conveyors), a blocked ore is
        tried again. Not on an economy map (its script plans the lines)."""
        g = self.cfg["regrow"]
        if not g["on"] or not g["reopen"] or self.eco or r < g["reopen"] or r % g["reopen"] != 0:
            return
        target = min(g["cap"], 1 + r // 40)
        have = self.rate / 2.5
        if have >= target - 0.5 or ct.get_global_resources() < g["reopen_ti"]:
            return
        if any(e["kind"] == 0 and e["state"] != comms.ST_CLOSED for e in self.ores.values()):
            return          # titanium work is on the board (open or taken): no reopen on top of it
        n = 0
        bl = self.rg_blocked
        for (x, y), e in self.ores.items():
            if e["kind"] == 0 and e["state"] == comms.ST_CLOSED:
                k = bl.get((x, y), 0)
                if k and r < self.rg_next.get((x, y), 0):
                    continue    # an ore that ended R_BLOCKED k times waits 20 * 2^k rounds before the next try
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE
                if k:
                    self.rg_next[(x, y)] = r + g["reopen"] * (2 ** min(k, 4))
                n += 1
        self.stats["regrow_reopen"] = self.stats.get("regrow_reopen", 0) + n
        if n:
            dl(self.cfg, ct, "regrow", "reopen", "n=%d have=%.1f target=%d ti=%d" % (n, have, target,
                                                                                ct.get_global_resources()), (self.cx, self.cy))
            if self.cfg["debug"]["log"]:
                print("V3CLOG r=%d regrow reopen n=%d have=%.1f target=%d ti=%d" % (
                    r, n, have, target, ct.get_global_resources()), file=sys.stderr)

    def control(self, ct, r):
        ec = self.cfg["eco_mode"]
        lc = self.cfg["late"]
        pc = self.cfg["push"]
        k = 0
        keep = 0
        slack = 0
        push = False
        if self.push_on(r) and r >= pc["pulse_from"] and r >= self.hit_until:
            # push (v35t): no HP loss for alarm_hold rounds, not "no alarm" (a visible enemy turret keeps the alarm on)
            k = pc["pulsers"]
            keep = pc["keep_ti"]
            push = True
        elif self.eco and ec["pulse"] and not self.alarm:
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
        if k and not self.eco and self.lam.gated("pulse", world_econ.RHO_PULSE):
            k = 0       # econ.lambda (v48): a pulse (rho 0.14) waits while titanium buys more elsewhere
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
        elif push:
            # push: a stock unspent at round 1000 is worth 0 to the first tiebreak, so a run starts whenever the stock pays
            for j in range(1, k + 1):
                if T >= j * C + keep:
                    kk = j
            if kk > 0:
                self.push_n["runs"] += 1
                dl(self.cfg, ct, "push", "run", "kk=%d ti=%d" % (kk, T), (self.cx, self.cy))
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
        # push.busy (v55): with the stock well over keep, a worker with a task may pulse too (idle ones still first)
        busy = push and kk > 0 and bool(pc["busy"]) and r >= pc["busy"][1] and T >= keep + pc["busy"][0] + kk * C
        if len(cur) < kk:
            cands = sorted((n for n in self.workers if n not in cur and n not in self.cull and n not in self.strike.squad
                            and not (self.raid_off and n == self.raid_num)          # raid.off: the raider does not pulse
                            and not (busy and n in (self.raid_num, self.raid_sp))   # push.busy: no raider either
                            and not (push and not busy and self.workers[n]["idle"] < 0)),   # push: idle workers only
                           key=lambda n: (0 if self.workers[n]["idle"] >= 0 else 1, n))
            if busy and any(self.workers[n]["idle"] < 0 for n in cands[:kk - len(cur)]):
                dl(self.cfg, ct, "push", "busy", "kk=%d ti=%d cands=%s" % (kk, T, cands[:kk - len(cur)]), (self.cx, self.cy))
            for n in cands:
                if len(cur) >= kk:
                    break
                cur.append(n)
                self.release(n)
        self.pulsers = cur
        self.pulse_on = 1 if (cur and on) else 0
        if self.cfg["debug"]["log"] and (r % 50 == 0 or (r < 200 and r % 10 == 0)):
            print("V3CORE nv=%d va=%s ph=%d sq=%s arr=%s built=%d ammo=%d volt=%d r=%d k=%d kk=%d T=%d C=%d rate=%.1f left=%d pulsers=%s workers=%s eload=%s res=%d" % (
                sum(1 for e in self.ores.values() if e["kind"] == 1), sorted(dec_claim.volt_allowed(self)),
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
        extra = self.n_eco(ct) - need
        if self.cfg["debug"]["log"] and r % 25 == 0 and self.cfg["bots"]["lean"]:
            print("V3CLOG r=%d lean need=%d ne=%d alarm=%d rho=%.2f hp=%d/%d res=%d idle=%s roam=%s" % (
                r, need, self.n_eco(ct), self.alarm, self.clock_rho(), ct.get_hp(), ct.get_max_hp(),
                defend.core_reserve(self.cfg, self, ct), sorted(n for n, w in self.workers.items() if w["idle"] >= 0),
                sorted(n for n, w in self.workers.items() if w.get("roam"))), file=sys.stderr)
        if extra <= 0:
            return
        idle = sorted((n for n, w in self.workers.items() if w["idle"] >= 0 and n not in self.pulsers
                       and n not in self.strike.squad and n != self.raid_num and n != self.raid_sp), reverse=True)
        if self.cfg["bots"]["lean"] and self.hs.on:
            hold = world_home.holders(self.hs, self)      # bots.lean: a home-alert holder stays
            busy = set(e["asg"] for e in self.ores.values() if e["state"] == comms.ST_CLAIMED)
            idle = [n for n in idle if n not in hold and n not in busy]
        if idle:
            self.cull = set(idle[:extra])
            self.cull_since = r
            if self.cfg["debug"]["log"]:
                print("V3CLOG r=%d cull %s need=%d ne=%d" % (r, sorted(self.cull), need, self.n_eco(ct)), file=sys.stderr)

    def write_all(self, ct, r):
        hurt = 1 if ct.get_hp() < ct.get_max_hp() else 0
        ct.write_store(comms.S_SQUAD, self.strike.pack() | self.hs.squad_bits())
        ct.write_store(comms.S_HEAD, comms.pack_head(self.cx, self.cy, self.mem.sym_code(), self.mode, self.alarm,
                                                     self.strike.phase,
                                                     self.n_max, hurt, 1, 1 if self.script is not None else 0)
                       | self.hs.head_bits())
        pv = comms.pack_posture(1, self.near) if (self.split and self.near is not None) else 0
        tx, ty, tv, tk = foetrack.core_word(self, r, self.tx, self.ty, self.tvalid, self.tkind)   # track.share (P1)
        if not tv and self.cfg["defense"]["stale"] in ("core", "core_far"):
            dw = defend.core_dead_word(self, r)     # defense.stale "core" (v118): a free threat word names a dead tile
            if dw is not None:
                tx, ty, tv, tk = dw[0], dw[1], 1, 3
        ct.write_store(comms.S_ENEMY, comms.pack_enemy(self.ex, self.ey, self.eknown, tx, ty, tv, tk) | pv |
                       comms.pack_tl(self.tl_on))
        claimed = [e for e in self.ores.values() if e["state"] == comms.ST_CLAIMED]
        opens = sorted([e for e in self.ores.values() if e["state"] == comms.ST_OPEN],
                       key=lambda e: dec_claim.key(self, e))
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
        cv = dec_claim.core_ctrl_bits(self, sel)
        ct.write_store(comms.S_CTRL, comms.pack_ctrl(self.pulse_on, self.pulsers, self.cull, late, tb)
                       | ((1 << 26) if self.sched_on else 0) | cv | self.lam.bits())
        lv = [comms.LOAD_RESERVED if k == self.reserved else min(14, int(self.eload[k] + 0.5)) for k in range(8)]
        ct.write_store(comms.S_LOADS, comms.pack_loads(lv))
        rb = dec_claim.core_ring_bits(self)
        ro = self.raid_off and self.raid_ever       # raid.off (C1-3): the raid word from the first name on (base before)
        ke = self.hs.k_ever                         # package 4 (argument 13 12.10 0, 3): the K kind bits from the first K alert
        if self.al_on:
            rb |= antilau.AL_BIT        # antilau.mode (v79): the switch, in every S_NEWNUM word from now on
        if self.raid_cfg or rb or ro or ke:
            v = self.newnum | rb
            if self.raid_cfg:
                duel = 1 if any(k in ("duel", "duel3", "corner") for xy, k, n in self.hs.alerts) else 0
                v |= comms.pack_raid(1 if self.raid_num is not None else 0, self.raid_num or 0, duel)
            elif ro:
                v |= comms.pack_raid(1 if self.raid_num is not None else 0, self.raid_num or 0, 0)
            if ke:
                v |= self.hs.kind_bits()
            ct.write_store(comms.S_NEWNUM, v)

    def volt_retry(self, ct, r):
        """No ammo coming in although Voltium was worked: chains get cut and blocked ores stay closed. Every 60 rounds
        without any new Voltium (up to 3 times), the Voltium ores are opened again (econ "volt", da-5)."""
        stock = 2 * ct.get_global_voltium() + ct.get_global_ammo() + self.ammo_spent
        if stock > self.volt_last:
            self.volt_last = stock
            self.volt_last_r = r
        start, gap, nmax = self.cfg["volt"]["retry"]     # volt.retry (v39): base (100, 60, 3), the v14 rule
        if self.eco or not self.strike.on or r < start or r - self.volt_last_r < gap or self.volt_retries >= nmax:
            return
        if self.lam_on and self.cfg["lam"]["volt"]:
            return                  # lam.volt (v48): LamState.volt_step opens Voltium
        keep = self.cfg["volt"]["keep"]
        if keep and ct.get_global_ammo() + 2 * ct.get_global_voltium() >= keep:
            return                  # volt.keep (v39): one home turret's ammo is in stock, no retry
        if keep and not self.volt_blocked and not any(e["kind"] == 1 and e["state"] == comms.ST_CLOSED
                                                      for e in self.ores.values()):
            return                  # volt.keep (v39): nothing closed or blocked to open, no retry used up
        self.volt_retries += 1
        self.volt_last_r = r
        if keep:
            dl(self.cfg, ct, "volt.retry", "open", "n=%d ammo=%d blocked=%d" % (
                self.volt_retries, ct.get_global_ammo(), len(self.volt_blocked)), (self.cx, self.cy))
            p3(self.cfg, ct, None, "volt retry", (self.cx, self.cy), "n=%d ammo=%d blocked=%s done=%s" % (
                self.volt_retries, ct.get_global_ammo(), sorted(self.volt_blocked), sorted(self.volt_done)))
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
            ct.write_store(comms.S_NEWNUM, (k & 63) | dec_claim.core_ring_bits(self)
                               | (antilau.AL_BIT if self.al_on else 0))
            self.newnum = k & 63
            self.workers[k] = {"id": new_id, "last": r + 2, "idle": -1, "born": r}
            dec_claim.core_worker_new(self, k, r)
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
        self.rewatch_step(ct, r)
        self.process_reports(ct, r)
        self.tl_step(ct, r)
        dec_line.core_relay_tick(self.line, self, r)        # line.relay True: a held reopen whose builder died or whose W ran out
        dec_claim.core_contest_step(self, r)
        el = [0.0] * 8
        for k in self.ore_entr.values():
            el[k] += 1.0
        self.eload = el
        self.liveness(ct, r)
        if self.lam_on:
            self.lam.step(self, ct, r)      # econ.lambda (v48): lambda and R* of this round, before the spending steps
        if self.hs.on:
            t0 = ct.get_cpu_time_elapsed()
            self.hs.update(self, ct, r)
            dec_line.core_turn(self.line, self, ct, r)
            us = ct.get_cpu_time_elapsed() - t0
            if us > self.hs.stats["max_us"]:
                self.hs.stats["max_us"] = us
        a = ct.get_global_ammo()
        if a < self.last_ammo:
            self.ammo_spent += self.last_ammo - a
        self.convert(ct)
        self.last_ammo = ct.get_global_ammo()
        self.volt_retry(ct, r)
        self.strike.step(self, ct, r)
        self.control(ct, r)
        self.push_step(ct, r)
        self.regrow_step(ct, r)
        if self.lam_on:
            self.lam.volt_step(self, ct, r)     # lam.volt (v48): Voltium ores held closed until due
        dec_claim.assign(self, r, ct)
        self.raid_step(ct, r)
        self.raid_off_step(ct, r)       # raid.off (C1-1): after assign, so a worker given an ore this round is not idle
        if self.cfg["bots"]["siege"]:
            self.sg_hp.append(ct.get_hp())      # bots.siege (v137): every round, whichever spawn takes the turn
            if len(self.sg_hp) > 4:
                self.sg_hp.pop(0)
        if self.hg_cfg and hguard.core_step(self, ct, r):
            dec_claim.assign(self, r, ct)      # home.guard (v128): a guard spawned this turn, no other spawn
        elif self.ap_cfg and apron.core_step(self, ct, r):
            dec_claim.assign(self, r, ct)      # core.apron (v136): the apron builder spawned this turn, no other spawn
        elif self.spawn(ct, r):
            dec_claim.assign(self, r, ct)
        elif self.cfg["bots"]["siege"]:
            self.siege_step(ct, r)
        self.write_all(ct, r)
