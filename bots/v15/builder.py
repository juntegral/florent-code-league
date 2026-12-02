"""The builder bot: board reading, ore chains with entrance loads, exploration, mines, core healing, pulse, reports."""
import random
import sys

from fcode import EntityType, Position

import comms
import dec_claim
import race_sched
import dec_strike
import defend
import eco_sched
import eco_script
import dec_line
import lau
import world_econ
import world_home
import world_threat
from run_dlog import dl, p3, p4
import mines
import spikes
import unspike
import choke
import antilau
import icpt
import sidespike
import zguard
import apron
import foetrack
import ring
import deny
import rmine
import reconnect
import landmine
import kterr
from dec_strike import Squad
from eco_mode import Loads, pulse_candidates
from mapmem import (DIRS, DX, DY, K_BARR, K_CONV, K_CORE, K_HARV, K_MINE, K_SPLIT, K_TUR, MapMem)
from nav import walk_bfs

# The state slot's vocabulary (Builder.state, written by Builder.commit_step / set_state; docs/build-stateslot-2026-11-26.md):
# the branch of Builder.turn that took the turn. Bookkeeping only: no decision reads it.
#   script     the observed build order played this round (sched_turn)     cull     the cull self-destruct
#   squad      the squad's turn (Squad.turn True)                           hold     line.hold answered (dec_line)
#   defend     defend.defend                                                emergency  core healing (Builder.emergency)
#   ld         the home alert (dec_line.builder_respond)                    pulse      Builder.pulse
#   tiebreak   Builder.tiebreak                                             site       line.relay's place (dec_line.relay_site True)
#   task       a task picked (do_task)                                      explore    Builder.explore True
#   raid       spikes.raid                                                  sweep      Builder.sweep
#   guard      nothing else, not on an economy map (Builder.guard)          idle       nothing else, economy map
#   stepoff    nav.launcher: stepped off a launcher-adjacent tile (lau.stepoff); raid is also raid.off's turn (spikes.raid_off)
STATES = ("script", "cull", "squad", "hold", "defend", "emergency", "ld", "pulse", "tiebreak", "site", "task",
          "explore", "raid", "sweep", "guard", "idle", "stepoff", "unspike", "snatch", "choke", "land", "antilau",
          "icpt", "ring", "rmine", "zguard", "sidespike", "apron")


class Builder:
    def __init__(self, ct, cfg):
        self.cfg = cfg
        self.mem = MapMem(ct)
        self.W = self.mem.W
        self.H = self.mem.H
        self.start_round = ct.get_current_round()
        # the tie-break generator (random_step, chain_bfs ties): seeded by what this builder knows at birth and the opponent
        # cannot move before our play differs (architecture 6; docs/verdict-arg9.md:91): map width, height, birth tile,
        # birth round. No hash() (PYTHONHASHSEED), no unit id (R-CORE-08: the match seed and both teams' spawn order set it).
        p0 = ct.get_position()
        s = (((self.W * 64 + self.H) * 64 + p0.x) * 64 + p0.y) * 2048 + self.start_round
        self.rng = random.Random(s ^ 0x9E3779B9)
        self.num = None
        self.head = (0, 0, 0, 0, 0, 0, 0, 0, 0)
        self.enemy = (0, 0, 0, 0, 0, 0, 0)
        self.ctrl = comms.unpack_ctrl(0)
        self.sq = comms.unpack_squad(0)
        self.core_seen = {}
        self.eco_off = False
        self.sched = None
        self.sched_ok = True
        self.sched_core = 0
        self.planning_volt = False
        self.yield_n = 0
        self.squadc = Squad(self)
        self.eload_b = [0] * 8
        self.eidx = None
        self.eco = False
        # defense.rush (v34d): the rush answer's promise slot (None, or {t, since, last}); defend.rush opens it, Builder.commit_step
        # closes it (defend.rush_commit); while open, defend takes the turn ahead of line.hold
        self.rush = None
        self.idle_n = 0
        self.loads = None
        self.loads_r = -1
        self.pulse_h = None
        self.clearing = None
        self.n_mines = 0
        self.expl_blk = 0
        self.script = None
        self.script_tried = False
        self.pulse_built = {}
        self.stuck = 0
        self.guard_retry = -1
        self.sweep_t = None
        self.sweep_next = 0
        self.sweep_ore = set()
        self.board = []
        self.board_pos = set()
        self.board_closed = set()
        self.task = None
        self.finished = set()
        self.path = None
        self.path_key = None
        self.path_age = 0
        self.tmpb = {}
        self.queue = []
        self.queued = set()
        self.expl = None
        self.unreach = set()
        self.grid_pts = None
        self.guard_pts = None
        self.did = False
        self._cr = -1
        self._cs = set()
        self.logon = cfg["debug"]["log"]
        self.events = []
        # nav.known_terrain (v139, kterr.py): the map's static walls / pit preset in this builder's map memory
        if cfg["nav"].get("known_terrain") is True:
            got = kterr.preload(self.mem, ct)
            if got is not None:
                dl(cfg, ct, "nav.known_terrain", "load", "map=%s walls=%d" % got, unit=self)
        # nav.bump_wait (v139): the tile of the last bump answered by waiting and how many rounds were waited on it
        self.bw_t = -1
        self.bw_n = 0
        self.bw_id = None
        self.bw_re = -1
        self.stats = {}
        # v10 home-cut answer (dec_line.py): needs home.sense (the core's alerts)
        self.lp = dec_line.bind(cfg)
        self.ld_on = bool(world_home.sense_on(cfg))
        self.ld = None            # the alert this builder answers (dec_line.py)
        self.us_on = bool(cfg["unspike"]["on"])   # spike.unspike (v34e): my spike + heal beside a blocking enemy spike
        self.us = None            # spike.unspike: the target (unspike.py)
        self.us_bad = {}          # spike.unspike: enemy spike tile -> round its bad mark ends
        self.us_cut = {}          # unspike.trunk (v106): cut trunk tile -> (round, facing)
        self.us_relay = None      # unspike.trunk (v106): {"E", "r", "tiles"} re-lay after the trunk target went
        self.ld_rel = None        # (tile, round) of the alert last released (dec_line.builder_observe)
        self.ld_hp = {}           # building id -> hp last seen (world_home.hp_drops)
        self.ld_deliv = set()     # harvesters that delivered at the last output-period check (world_home.track_delivered)
        self.ld_refused = set()   # alert tiles I told the core I cannot answer (dec_line.release)
        self.ld_hold_bad = {}     # line.hold: harvester tile -> round before which I do not take it again (dec_line)
        self.head_raw = 0
        self.sq_raw = 0
        self.lost_now = []
        self.bo_kill = {}         # claim.backoff: tile -> round a harvester / conveyor of mine died there in enemy reach
        # line.duel3 (5.2, 13.2 O1-O2): out-of-core-vision enemy spikes beside a line of mine that was delivering are
        # reported to the core (dec_line.duel3_sense)
        self.ld_dtiles = set()    # line.duel3: tiles of my lines that delivered at the last output-period check
        self.d3_sent = set()      # line.duel3: enemy spike tiles I reported
        # line.relay (R3, dec_line.relay_*; selection-argument-9 14.7): read by dec_line's relay functions only
        self.r3_ht = {}           # harvester tile H -> {tile: direction 1..4} of its lines when it last delivered
        self.r3_path = {}         # line tile -> {H: direction} (the inverse of r3_ht)
        self.r3_lost = {}         # H -> {tile: (direction, round lost, F1)}: my lost conveyors of H's lines (the bundle)
        self.r3_used = set()      # H I fired (would fire, in shadow) R3 for: once per H and builder
        self.r3_last = {}         # H -> the last logged state (shadow log: a line when it changes)
        self.r3_tile = {}         # (H, tile) -> last logged tile state (done / other)
        self.r3_n = 0             # shadow log lines written
        self.r3_act = None        # line.relay True: the bundle in hand {h, r0, k, W, built, spent, ...} (dec_line._act_step)
        self.r3_defer = {}        # line.relay True: H -> round its base reopen was held (dec_line.reopen_check, F10)
        self.r3_cap = {}          # line.relay True: H -> the round its held reopen lapses (hold round + W, dec_line._hold_window)
        # line.relay "act" (argument 10 14.2): the owner rule over the report slots (dec_line.relay_claims) and the act's
        # bookkeeping lines (commit_step)
        self.r3_own = {}          # H -> worker number of another builder's live act on H (from its claims)
        self.r3_pend = None       # (fire, round): my odd-number fire waiting one round for my pair partner's claim
        self.r3_cl = None         # (H, round) of my last start claim
        self.r3_seen = [None, None]   # the report slot words last read (a word is read once)
        self.r3_nid = None        # S_NEWID last read (a new worker takes a number: that number's claims are void)
        self.r3_evq = []          # debug.log: `DL commit relay ...` lines of this turn (dec_line._ev)
        self.mem.r3 = self.lp.relay is not False
        # package 4 (docs/selection-argument-13.md 12.10 3, 6-8): the kind of the alert the core carried this round (S_NEWNUM
        # bits 8-11, read_comms; KA_NONE with both switches off), the relink tiles I heard (no duel spot), the last `wait`
        # line said, the reason of my last release; mem.k2: MapMem keeps harv_gone (G1)
        self.k_kind = comms.KA_NONE
        self.k_dir = 0
        self.relink_heard = set()
        self.k_wait_last = None
        self.ld_why = ""
        self.mem.k2 = bool(self.lp.relink)
        self.dead_news = {}                     # defense.stale "core" (v118): tile -> round the core said it saw it empty
        if cfg["defense"]["stale"]:
            self.mem.seen = [-1] * self.mem.N      # defense.stale (v118, defend.threats): mapmem stamps the rounds
        # claim.*, chain.*, volt.first: dec_claim (its settings, the contested ore)
        dec_claim.builder_init(self, cfg)
        # v13 add-on raid.dry / raid.keep (docs/selection-argument-6.md 5.2-5.3 as amended in 13.2): spikes.raid
        self.raid_cfg = bool(cfg["raid"]["dry"])
        self.ap_role = False      # core.apron (v136): the core spawned me as its apron builder (S_NEWNUM bit 13)
        self.ap = None
        self.ap_sd = False
        self.raider = False       # the core names me the raider (S_NEWNUM bits 21-24)
        self.raid_duel = 0        # a duel target is known at home (bit 25)
        self.raid_t = None        # the locked target tile (13.2 O9)
        self.raid_look = 0
        self.raid_done = False    # reached the enemy core with no target: back to the normal idle branch
        self.raid_g = None        # raid.keep: my raid spike I guard
        # package 3 (docs/selection-argument-12.md 12.10, 13; docs/build-pkg3-2026-11-27.md). raid.off (C1): the raider's
        # promise slot rd (None, or {n, since, spikes, pause, pnow, t, look, ever, end, bad}: spikes.raid_commit opens,
        # pauses and closes it in commit_step only), rd_named (the core names me this round: S_NEWNUM bits 21-24, read in
        # read_comms), rd_done (my raid ended: never again). raid.pass (C2): pass_* (counting lines, spikes.pass_commit).
        # nav.launcher (C3): mem.lau_on; the branch that has the turn now (branch_now: nav.walk_bfs's mandatory / optional
        # rule, C3-3) and the line dedupe sets of lau.py
        self.raid_off_on = bool(cfg["raid"]["off"])
        self.pass_on = bool(cfg["raid"]["pass"])
        self.lau_cfg = bool(cfg["nav"]["launcher"])
        # v52 raid.ferry (fy: {since, st, r, P}, lau.ferry_step) and lau.snatch (sn_r: my last snatch build round,
        # lau.snatch_step); half_since: the raid whose enemy-half line went out (lau.half_dl)
        self.fy_cfg = int(cfg["raid"]["ferry"] or 0)
        self.fy = None
        self.sn_cfg = cfg["lau"]["snatch"]
        self.ch_cfg = cfg["choke"]["mines"]   # choke.mines (v61): (r_end, tiles) or False (choke.py)
        self.ch_todo = None       # choke.mines: my side's tile indices still to mine (None until the cores are known)
        self.ch_first = {}        # choke.mines: tile index -> the round I first went for it (choke.TRY)
        self.lm_cfg = cfg["land"]["mines"]    # land.mines (v67): (r_end, tiles) or False (landmine.py)
        self.lm_list = None       # land.mines: my seat's listed tile indices (None until the cores are known)
        self.lm_seen = []         # land.mines: tiles where I saw an enemy builder in my side's band by the pit (land.watch)
        self.lm_strip = None      # land.mines: (axis, lo, hi) of that band, or None
        self.lm_first = {}        # land.mines: tile index -> the round I first went for it (landmine.TRY)
        self.lm_rest = {}         # land.mines: tile index -> the round it may be tried again (landmine.REST)
        self.lm_kind = {}         # land.mines (v71): tile index -> "b" barrier / "s" spike (else a mine)
        self.lm_force = False     # land.first (v71): the race builder land.n left its order for the list (race_sched)
        self.lm_cnt = {}          # land.mines (v102): tile index -> mines I laid there this game (seat option "cap")
        self.lm_capped = set()    # land.mines (v102): tiles that reached the cap (DL mark once)
        self.lm_n = cfg["land"]["n"]  # land.mines (v72): the land builder's number for my seat (a seat's own "n" option)
        self.rm_cfg = cfg["mines"]["react"]  # mines.react (v99): (rad, keep, cap, walk) or False (rmine.py)
        self.rm_prev = {}         # mines.react: enemy builder id -> tile near my core in my last turn, and that turn's round
        self.rm_prev_r = -9
        self.rm_n = {}            # mines.react: enemy builder id -> mines I laid for it
        self.rm_laid = {}         # mines.react: my laid tile -> (round, enemy builder id), for the kill / gone marks
        self.ic_cfg = cfg["land"]["intercept"]  # land.intercept (v91): (r2, keep, cap, walk) or False (icpt.py)
        self.ic_prev = set()      # land.intercept: enemy builder tiles near my core in my last turn, and that turn's round
        self.ic_prev_r = -1
        foetrack.init(self, cfg)  # track.share (P1): the intruder board (b.trk), empty and unused when off
        self.ic_r = -99           # land.intercept: my last spike's round, my spike count, (foe tile, round I went for it)
        self.ic_k = 0
        self.ic_go = None
        self.ss_cfg = cfg["side"]["spike"]  # side.spike (v130): (r2, keep, wait, clock[, core]) or False (sidespike.py)
        self.rc_cfg = cfg["reconnect"]["on"]   # reconnect.on (v135): (D, left, free) or False (reconnect.py)
        self.rc_now = None                     # reconnect: the ore of the promoted task while do_task runs (R* exemption)
        self.rc_last = None                    # reconnect: (ore, take round) of the last promoted task, for the done mark
        self.fin_done = {}                     # reconnect.retake: ore -> round of my R_DONE on it
        self.ss = None            # side.spike: the target {"B", "S", "G", "since", "gr", "bad", "hit"} or None
        self.ss_bad = {}          # side.spike: enemy spike tile -> round until which I do not take it again
        self.ss_prev = set()      # side.spike: enemy builder tiles I saw in my last pair check, and that check's round
        self.ss_prev_r = -1
        self.zg_cfg = cfg["guard"]["zone"]  # guard.zone (v110): (r2, h, keep, cap, n[, z]) or False (zguard.py)
        self.zg_hop = bool(cfg["guard"].get("hop"))  # guard.hop (v131): dE counts one launcher hop (mgraph.hop1)
        self.zg_prev = set()      # guard.zone: intruder tiles in my last turn, and that turn's round
        self.zg_prev_r = -1
        self.zg_still = set()     # guard.zone (v117): intruders on the same tile as in my last turn
        self.zg_crit = None      # guard.zone: critical tiles (cached 5 rounds) and the round they were computed
        self.zg_crit_r = -99
        self.zg_k = 0             # guard.zone: my spikes + mines, the round of the last, mines per intruder tile, last mark
        self.zg_r = -99
        self.zg_mines = {}
        self.zg_mark = None
        self.zg_ctx = None        # guard.zone: this turn's view (zguard._ctx) and its round
        self.zg_ctx_r = -1
        self.zg_asg = None        # guard.zone: my (intruder, its threatened tiles) as a guard this turn, and its round
        self.zg_asg_r = -2
        self.rg_cfg = cfg["land"]["ring"]  # land.ring (v94): (r_end, (core, tiles[, opts]), ...) or False (ring.py)
        self.dn_cfg = cfg["land"]["deny"]  # land.deny (v107): (r_end, (core, tiles[, opts]), ...) or False (deny.py)
        self.dn_list = None       # land.deny: my seat's [(tile index, kind, give_up, gate)] (None until my core is known)
        self.dn_first = {}        # land.deny: tile index -> my land.deny turns on it (deny.TRY)
        self.rg_list = None       # land.ring: my seat's [(tile index, kind)] (None until my core is known)
        self.rg_n = 0             # land.ring: the seat's ring builder number, the stock a build must leave
        self.rg_keep = 0
        self.rg_first = {}        # land.ring: tile index -> the round I first went for it (ring.TRY)
        self.rg_rest = {}         # land.ring: tile index -> the round it may be tried again (ring.REST)
        self.al_cfg = cfg["antilau"]["tiles"]  # antilau.tiles (v79): per-seat sentinel tile on the enemy launcher's line
        self.al = None            # antilau: (tile, Direction, line, options), False (seat not listed) or None (core unknown)
        self.al_seen = False      # antilau: the "seen" mark printed
        self.al_firstd = {}       # antilau: tile -> the round I first went for it (antilau.TRY)
        self.al_restd = {}        # antilau: tile -> the round it may be tried again (antilau.REST)
        self.al_done = set()      # antilau: "more" sentinel tiles I built (once each)
        self.al_until = 1000      # antilau: the seat's "until" option
        self.al_more = (0, 0)     # antilau: the seat's ("more_from", "more_keep") options
        self.al_on = False        # antilau.mode (v79): my settings switched
        self.al_line = None       # antilau.mode: my seat's sentinel line (tile set), None until my core is known
        self.sn_r = -99
        self.sn_k = 0             # snatch launchers I built (cap: lau.snatch[2])
        self.sn_prev = set()      # enemy builder tiles near my core in my last turn, and that turn's round
        self.sn_prev_r = -1
        self.half_since = None
        self.rd = None
        self.rd_named = False
        self.rd_done = False
        # v33 raid.pick "spawn" / raid.sd (argument 12 16.3): the spawned raider self-destructs at its raid's end (rd_sd: the
        # why, set in spikes.raid_commit, done at the end of that turn) or at the start of its turn r >= raid.sd
        self.rd_spawn = cfg["raid"]["pick"] == "spawn"
        self.rd_sdr = int(cfg["raid"]["sd"] or 0)
        self.rd_sd = None
        self.rd_roam_dl = False   # the first heartbeat with HB_ROAM went out (`raid roam` line, once)
        self.pass_n = 0
        self.pass_r = -1
        self.pass_reach = 0
        self.pass_entered = False
        self.pass_skip_done = False
        self.pass_none_done = False
        self.branch_now = None
        self.lau_avoided = set()
        self.lau_refused = set()
        self.lau_forced_last = None
        self.lau_sd = set()
        # v14 (docs/selection-argument-7.md 5.2-5.3 as amended in 13.2 O3, O11): posture.split / gate.ahead
        self.split = bool(cfg["posture"]["split"])
        self.ahead_on = dec_strike.reads_eharv(cfg)    # gate.ahead: my heartbeat carries the enemy harvesters
        self.hb_ti = dec_strike.hb_ti(cfg)              # fold (alone): ... the titanium ones only (send_report)
        self.near = None          # posture.split: 1 near, 0 far (the core's round-0 class), None until the core wrote it
        # state slot (docs/build-stateslot-2026-11-26.md): the branch of Builder.turn that took my last finished turn
        # (STATES) and the round it last changed. Bookkeeping only: no decision reads it (written by commit_step).
        self.state = None
        self.state_since = -1
        self.td_sq = None         # debug.log only: the task I held when I joined the squad (its task_drop line went out)

    def adopt(self, ct, a):
        """race.adopt (v63, race_sched.py): this builder was a race builder whose order ended. It keeps its spawn index
        as its worker number (the fallback core took the same number, CoreUnit.adopt) and reports the ores of the
        harvesters it built, so the core's board holds them and a line still missing is laid (dec_claim.plan)."""
        k = a.get("k")
        if k is not None and k < race_sched.adopt_cap(ct, self.cfg):
            self.num = k
        for x, y, kind in a.get("harv", ()):
            self.queue_report(comms.R_VOLT if kind else comms.R_TI, x, y)
        if self.cfg["debug"]["mark"]:
            print("race-adopt %s b%s r%d num=%s harv=%d" % (a.get("name"), k, ct.get_current_round(), self.num,
                                                           len(a.get("harv", ()))))

    def ev(self, msg):
        if self.logon:
            self.events.append(msg)

    def reset_soft(self):
        """Called after an exception: drop the volatile plan, keep the map."""
        if self.logon and self.task is not None:
            self.task_drop_dl(self.task, "exception")
        self.task = None
        self.path = None
        self.path_key = None
        self.expl = None

    # ------------------------------------------------------------ comms
    def core_xy(self):
        if self.head[2]:
            return (self.head[0], self.head[1])
        return self.mem.my_core

    def footprint(self):
        c = self.core_xy()
        if c is None:
            return []
        W = self.W
        out = []
        for dx in (0, 1):
            for dy in (0, 1):
                x = c[0] + dx
                y = c[1] + dy
                if x < W and y < self.H:
                    out.append(y * W + x)
        return out

    def dist_core(self, i):
        c = self.core_xy()
        if c is None:
            return 999
        x = i % self.W
        y = i // self.W
        dx = max(c[0] - x, 0, x - (c[0] + 1))
        dy = max(c[1] - y, 0, y - (c[1] + 1))
        return dx + dy

    def read_comms(self, ct):
        self.head_raw = ct.read_store(comms.S_HEAD)
        self.head = comms.unpack_head(self.head_raw)
        ew = ct.read_store(comms.S_ENEMY)
        self.enemy = comms.unpack_enemy(ew)
        self.tl_bit = comms.unpack_tl(ew)       # tl.plan (v69): the core's anti-turretless plan is on
        raw = ct.read_store(comms.S_CTRL)
        self.ctrl = comms.unpack_ctrl(raw)
        self.lamw = comms.unpack_lam(raw)       # econ.lambda (v48): lambda's level, the threat bit
        world_econ.watch_early(self, ct)        # lam.rush_seen (v53): the early-sighting latch
        self.sched_core = (raw >> 26) & 1
        self.sq_raw = ct.read_store(comms.S_SQUAD)
        self.sq = comms.unpack_squad(self.sq_raw)
        en = self.enemy
        r0 = ct.get_current_round()
        foetrack.read_core(self, r0, en)        # track.share (P1): the core's kind-2 tile onto the board
        if self.mem.seen is not None:
            defend.read_dead(self, en, r0)      # defense.stale "core" (v118): the core's kind-3 dead tile
        if en[5] and en[6] == 1:
            # the core sees an enemy sentinel or gunner here (kind unknown to me: treated as a sentinel, no line)
            ti = en[4] * self.W + en[3]
            if 0 <= ti < self.mem.N:
                if ti not in self.mem.eturrets:
                    self.mem.eturrets[ti] = (EntityType.SENTINEL, None)
                    self.mem.danger_dirty = True
                    self.mem.tver += 1
                self.core_seen[ti] = r0
        # turrets known only from the core expire when the core stops reporting them
        for ti in [t for t, rr in self.core_seen.items() if r0 - rr > 30]:
            del self.core_seen[ti]
            if ti in self.mem.eturrets and self.mem.bkind[ti] == 0:
                del self.mem.eturrets[ti]
                self.mem.danger_dirty = True
                self.mem.tver += 1
        self.eload_b = comms.unpack_loads(ct.read_store(comms.S_LOADS))
        if self.eidx is None and self.head[2]:
            self.eidx = {}
            for k, (x, y) in enumerate(comms.entrance_tiles(self.head[0], self.head[1])):
                if 0 <= x < self.W and 0 <= y < self.H:
                    self.eidx[y * self.W + x] = k
        if self.head[2]:
            self.eco = self.head[7] == comms.MODE_ECO
            if self.head[9] and not self.script_tried:
                self.script_tried = True
                self.script = eco_script.match(self.W, self.H, (self.head[0], self.head[1]), ct.get_pit())
                if self.script is not None:
                    self.sched = eco_sched.match(self.script["name"], self.W, self.H, (self.head[0], self.head[1]))
        if self.head[2] and self.mem.my_core is None:
            self.mem.my_core = (self.head[0], self.head[1])
        if self.head[3] in (1, 2, 3) and self.mem.cands != [self.head[3]]:
            self.mem.cands = [self.head[3]]
        if self.enemy[2] and self.mem.enemy_core is None:
            self.mem.set_enemy_core(self.enemy[0], self.enemy[1])
        board = []
        bpos = set()
        bclosed = set()
        per = comms.board_per_slot(self.W, self.H)
        for s in range(comms.S_BOARD, comms.S_BOARD + comms.N_BOARD_SLOTS):
            v = ct.read_store(s)
            for half in range(per):
                e = (v >> ((32 // per) * half)) & ((1 << (32 // per)) - 1)
                if e:
                    x, y, kind, state, asg = comms.unpack_entry(e, self.W, self.H)
                    if state:
                        board.append((x, y, kind, state, asg))
                        bpos.add((x, y))
                        if state == comms.ST_CLOSED:
                            bclosed.add((x, y))
        self.board = board
        self.board_pos = bpos
        self.board_closed = bclosed
        if self.num is None and ct.read_store(comms.S_NEWID) == (ct.get_id() & comms.M32):
            self.num = ct.read_store(comms.S_NEWNUM) & 63
            if self.cfg["apron"]["core"] and ct.read_store(comms.S_NEWNUM) & apron.APRON_BIT:
                self.ap_role = True     # core.apron (v136): I am the core's apron builder
        if self.raid_cfg:
            on, rn, du = comms.unpack_raid(ct.read_store(comms.S_NEWNUM))
            self.raider = bool(on and self.num is not None and rn == self.num and self.head[2])
            self.raid_duel = du
            if not self.raider:
                self.raid_t = None
                self.raid_done = False
                self.raid_g = None
        if self.lp.kon:
            # package 4 (12.10 3): the kind of the home alert the core carries this round (the alert read with head_raw / sq_raw)
            self.k_kind, self.k_dir = comms.unpack_kalert(ct.read_store(comms.S_NEWNUM))
        if self.al_cfg and not self.al_on and ct.read_store(comms.S_NEWNUM) & antilau.AL_BIT:
            self.al_on = True       # antilau.mode (v79): the core switched the team
            antilau.apply_mode(self.cfg, ct, "bit", None, self)
        if self.raid_off_on:
            # raid.off (C1-5): the core names me the raider (the promise slot opens in commit_step, spikes.raid_commit)
            on, rn, du = comms.unpack_raid(ct.read_store(comms.S_NEWNUM))
            self.rd_named = bool(on and self.num is not None and rn == self.num and self.head[2])
        if self.split:
            dec, nr = comms.unpack_posture(ct.read_store(comms.S_ENEMY))
            self.near = nr if dec else None
        dec_claim.builder_read(self, ct, raw)
        if self.lp.relay == "act":
            dec_line.relay_claims(self, ct, r0)     # line.relay "act": the owners of acts (argument 10 14.2 item 1)

    def queue_report(self, typ, x, y, sent=0):
        key = (typ, x, y)
        if key in self.queued:
            return
        self.queued.add(key)
        self.queue.append({"typ": typ, "x": x, "y": y, "sent": sent})

    def effect(self, it):
        typ = it["typ"]
        if typ == comms.R_TI or typ == comms.R_VOLT:
            return (it["x"], it["y"]) in self.board_pos
        if typ == comms.R_DONE or typ == comms.R_BLOCKED:
            return (it["x"], it["y"]) in self.board_closed
        if it.get("tl"):
            return bool(getattr(self, "tl_bit", 0))    # tl.plan (v69): until the core's plan bit is on
        if typ == comms.R_ENEMY_CORE:
            return self.enemy[2] == 1
        if typ == comms.R_SYM:
            return self.head[3] == it["x"]
        return it["sent"] >= it.get("n", 1)

    def send_report(self, ct, r):
        """Reports go out in turn (one writer per slot and round); with nothing queued the turn carries a heartbeat
        (busy or idle) so the core knows which numbers live."""
        if self.num is None:
            return
        keep = [it for it in self.queue if it["sent"] < 3 and not self.effect(it)]
        self.queue = keep
        P = max(1, (max(1, self.head[4]) + 1) // 2)
        if r % P != (self.num // 2) % P:
            return
        if keep:
            urgent = [q for q in keep if q.get("r3c") == dec_line.R3_CLAIM_START] or \
                [q for q in keep if q.get("r3c") is not None] or \
                [q for q in keep if q["typ"] == comms.R_SQUAD and q["sent"] == 0]     # line.relay "act": a claim first
            it = urgent[0] if urgent else min(keep, key=lambda q: q["sent"])
            k = it.get("k")
            st = r if k is None else (k | ((r & 63) << 3))
            if it.get("r3c") is not None:
                st = (r & 511) ^ it["r3c"]  # line.relay "act": a claim (dec_line.R3_CLAIM_START / END, relay_claims)
            elif it.get("st") is not None:
                st = it["st"]               # line.relay True: the hold flag and W (dec_line.R3_HOLD_FLAG)
            elif it["typ"] == comms.R_REOPEN and self.lp.relay is True:
                st = r & 255                # line.relay True: bit 8 is the hold flag, so no other reopen sets it
            ct.write_store(comms.S_REP[self.num & 1], comms.pack_report(it["x"], it["y"], it["typ"], self.num, st))
            it["sent"] += 1
            return
        pos = ct.get_position()
        typ = comms.R_IDLE if self.idle_n >= self.cfg["bots"]["idle_rounds"] or self.lean_idle(r) else comms.R_HB
        snd = self.num
        if self.ahead_on:
            mem = self.mem
            # fold (selection-argument-9 8 W6): titanium only, the ore kind from my map memory (env 3), not the board
            if self.hb_ti:
                snd, st = dec_strike.fold_heartbeat(self, r, sum(1 for i in mem.eharv if mem.env[i] == 3))
            else:
                st = comms.pack_hb_stamp(r, len(mem.eharv))
        else:
            st = r
        if self.raid_off_on and typ == comms.R_HB and self.rd is None and not self.rd_done and \
                self.state in ("explore", "guard", "sweep"):
            snd |= comms.HB_ROAM        # raid.off (14.1): I am a raider candidate (explore / guard / sweep)
            if not self.rd_roam_dl:
                self.rd_roam_dl = True
                p3(self.cfg, ct, self, "raid roam", None, "st=%s" % self.state)
        ct.write_store(comms.S_REP[self.num & 1], comms.pack_report(pos.x, pos.y, typ, snd, st))

    def enqueue_sensed(self, ores, enemy):
        volt_ok = self.cfg["econ"]["voltium"] != "ignore"
        for x, y, kind in ores:
            if (x, y) in self.board_pos:
                continue
            if kind == 1 and not volt_ok:
                continue
            self.queue_report(comms.R_VOLT if kind else comms.R_TI, x, y)
        if enemy is not None and not self.enemy[2]:
            self.queue_report(comms.R_ENEMY_CORE, enemy[0], enemy[1])
        c = self.mem.cands
        if len(c) == 1 and self.head[3] != c[0]:
            self.queue_report(comms.R_SYM, c[0], 0)

    # ------------------------------------------------------------ movement
    def step_safe(self, ct, i):
        """Mine check of the adjacent tile i before stepping on it (da-3). Returns "ok", "wait", "clearing" or "avoid"."""
        if self.eco or not self.cfg["mines"]["detect"]:
            return "ok"
        mem = self.mem
        P = Position(i % self.W, i // self.W)
        m = mines.probe(ct, mem, P, i)
        if m is None:
            return "wait"
        if not m:
            if i in mem.mines:
                mem.mines.discard(i)
            return "ok"
        if i not in mem.mines:
            mem.mines.add(i)
            self.n_mines += 1
            self.queue_report(comms.R_MINE, P.x, P.y)
            self.ev("mine at (%d,%d)" % (P.x, P.y))
        if self.cfg["mines"]["clear"] and mines.hit(ct, P):
            self.did = True
            self.clearing = i
            return "clearing"
        return "avoid"

    def go_simple(self, ct, goals):
        W = self.W
        pos = ct.get_position()
        gx = gy = None
        bd = 10 ** 9
        for g in goals:
            d = abs(g % W - pos.x) + abs(g // W - pos.y)
            if d < bd:
                bd = d
                gx = g % W
                gy = g // W
        if gx is None or bd == 0:
            return "here"
        d0 = pos.cardinal_direction_to(Position(gx, gy))
        order = [d0] + [d for d in DIRS if d != d0]
        for d in order:
            k = DIRS.index(d) if d in DIRS else -1
            if k < 0:
                continue
            nx = pos.x + DX[k]
            ny = pos.y + DY[k]
            if d != d0 and abs(nx - gx) + abs(ny - gy) >= bd:
                continue
            if not ct.can_move(d):
                continue
            j = ny * W + nx
            if j in self.mem.mines or j in self.mem.lau_adj:
                continue        # (lau_adj: nav.launcher C3-4, empty when off)
            sf = self.step_safe(ct, j)
            if sf == "ok":
                ct.move(d)
                self.did = True
                return "moved"
            if sf != "avoid":
                return "wait"
        return "blocked"

    def go(self, ct, goals, key):
        """go_inner, plus a way out of jams: after 4 blocked or pathless turns in a row (two builders facing each other
        in a corridor), take one random safe step."""
        res = self.go_inner(ct, goals, key)
        if res == "blocked" or res == "nopath":
            self.stuck += 1
            if self.stuck >= 4 and not self.did:
                if self.random_step(ct):
                    self.stuck = 0
                    self.path = None
                    return "moved"
        elif res == "moved" or res == "here":
            self.stuck = 0
        return res

    def step_off_blocked(self, ct):
        mem = self.mem
        pos = ct.get_position()
        W = self.W
        for k in range(4):
            j = (pos.y + DY[k]) * W + pos.x + DX[k]
            if 0 <= pos.x + DX[k] < W and 0 <= pos.y + DY[k] < self.H and j not in mem.blocked and j not in mem.mines \
                    and j not in mem.lau_adj and ct.can_move(DIRS[k]) and self.step_safe(ct, j) == "ok":
                ct.move(DIRS[k])
                self.did = True
                return True
        return False

    def random_step(self, ct):
        pos = ct.get_position()
        W = self.W
        order = list(range(4))
        self.rng.shuffle(order)
        for k in order:
            d = DIRS[k]
            if not ct.can_move(d):
                continue
            j = (pos.y + DY[k]) * W + pos.x + DX[k]
            if j in self.mem.mines or j in self.mem.lau_adj:
                continue        # (lau_adj: nav.launcher C3-4, empty when off)
            if self.step_safe(ct, j) == "ok":
                ct.move(d)
                self.did = True
                return True
        return False

    def go_inner(self, ct, goals, key):
        """Walk toward the nearest tile of goals. Returns here / moved / wait / blocked / nopath."""
        mem = self.mem
        W = self.W
        r = ct.get_current_round()
        pos = ct.get_position()
        i = pos.y * W + pos.x
        if i in goals:
            return "here"
        path = self.path
        wl = self.logon and key and key[0] == "rally"      # diagnosis 1 (docs/selection-argument-2.md 5.5): log only
        if self.bw_re >= 0 and r >= self.bw_re:
            self.bw_re = -1         # nav.bump_wait: the enemy-bump tile is free again in the walk: walk again now
            path = None
        if self.path_key != key or not path or self.path_age >= 8 or mem.dir_between(i, path[0]) < 0:
            if wl:
                why = "key" if self.path_key != key else "none" if not path else "age" if self.path_age >= 8 else "off"
            if ct.get_cpu_time_elapsed() > self.cfg["cpu"]["soft_us"]:
                if wl:
                    self.ev("walk simple why=%s" % why)
                return self.go_simple(ct, goals)
            tmp = set()
            if self.tmpb:
                self.tmpb = {k: v for k, v in self.tmpb.items() if v > r}
                tmp = set(self.tmpb)
            hard = self.cfg["cpu"]["hard_us"]
            if hard:
                mem.walk_clock = ct.get_cpu_time_elapsed
                mem.walk_limit = hard
                mem.walk_cut = False
                path = walk_bfs(mem, i, goals, tmp, self.branch_now)
                cut = mem.walk_cut
                mem.walk_clock = None
                mem.walk_cut = False
                if cut:
                    # cpu.hard_us (v65): the walk stopped past the limit (a slow turn); the simple step, as past soft_us
                    # above, and a new walk next turn (path None)
                    self.path = None
                    self.stats["walk_cut"] = self.stats.get("walk_cut", 0) + 1
                    if self.logon:
                        self.ev("walk cut us=%d" % ct.get_cpu_time_elapsed())
                    return self.go_simple(ct, goals)
            else:
                path = walk_bfs(mem, i, goals, tmp, self.branch_now)
            if mem.lau_adj:
                lau.walk_dl(self, ct, self.branch_now)     # nav.launcher: the walk's verdict (avoid / forced / refuse)
            self.path_key = key
            self.path_age = 0
            if wl:
                self.walk_log(why, path)
            if path is None:
                self.path = None
                return "nopath"
            self.path = path
        nxt = path[0]
        d = mem.dir_between(i, nxt)
        if (not self.eco or self.v4eco("stale")) and \
                (mem.env[nxt] in (2, 5) or (mem.bkind[nxt] and mem.bkind[nxt] not in (K_CONV, K_SPLIT)
                                            and not mem.own_mine(nxt))):
            if wl:
                self.ev("walk stale (%d,%d) env=%d bk=%d" % (nxt % W, nxt // W, mem.env[nxt], mem.bkind[nxt]))
            self.path = None      # the path ran into a tile found blocked since it was made
            return "blocked"
        if ct.can_move(DIRS[d]):
            sf = self.step_safe(ct, nxt)
            if sf == "wait" or sf == "clearing":
                if wl:
                    self.ev("walk mine-%s" % sf)
                return "wait"
            if sf == "avoid":
                if wl:
                    self.ev("walk mine-avoid")
                self.path = None
                return "blocked"
            ct.move(DIRS[d])
            path.pop(0)
            self.path_age += 1
            self.did = True
            self.bw_n = 0
            return "moved"
        if ct.get_move_cooldown() > 0 or not ct.can_act():
            return "wait"
        P = Position(nxt % W, nxt // W)
        try:
            bot = ct.get_tile_builder_bot_id(P)
        except Exception:
            bot = None
        if bot is not None and ct.get_team(bot) == ct.get_team() and \
                nxt < i and \
                (not self.eco or (self.v4eco("yield") and self.yield_n < 2)):
            self.yield_n += 1
            if wl:
                self.ev("walk yield (%d,%d)" % (nxt % W, nxt // W))
            # two of mine face each other: the one on the higher tile index y * W + x waits (both see both tiles, no id);
            # the other one goes round
            return "wait"
        self.yield_n = 0        # (not for ever: the other one may be idle and never move)
        bwo = bot is not None and self.cfg["nav"].get("bump_wait")
        if bwo and self.bump_wait(ct, i, nxt, goals, path, bot, r):
            return "wait"
        if wl:
            self.ev("walk bump (%d,%d) bot=%s" % (nxt % W, nxt // W, "mine" if bot is not None and
                                                   ct.get_team(bot) == ct.get_team() else "enemy" if bot is not None
                                                   else "none"))
        if bwo and ct.get_team(bot) != ct.get_team():
            # nav.bump_wait: an enemy builder moves on - its tile is left out of the next walk only, and the walk after
            # that is made again (bw_re) instead of keeping the way round for 8 steps
            self.tmpb[nxt] = r + 2
            self.bw_re = r + 2
        else:
            self.tmpb[nxt] = r + 3
        self.path = None
        return "blocked"

    def bump_wait(self, ct, i, nxt, goals, path, bot, r):
        """nav.bump_wait (v139, docs/build-v139-nav-fixes-2026-12-02.md): a builder bot (mine or the enemy's) stands on the
        next tile of my path. The base blocks that tile for 3 rounds and walks again (go_inner's bump below), and the way
        round is then kept for 8 steps (dovre B d85551c5 g6: 7 steps, the corridor mine r48; the raider's 8-step way
        east round (13,5)). Here the way round without that tile is measured first: when it is longer than my path by
        more than the rounds I may still wait (budget = the switch's value W, counted per tile, reset by a step), wait
        this round (True). A blocker that is still the same bot after one wait is not moving on (it stands, builds, or
        wants my tile: head-on in a corridor): no second wait for it. Otherwise, or past cpu.soft_us, the base's bump
        (False; go_inner then blocks an enemy's tile for one walk only and walks again after it, bw_re).
        Marks `DL nav.bump_wait wait|detour` (the blocker's team, the waits, the extra steps of the way round)."""
        cfg = self.cfg
        bw = int(cfg["nav"]["bump_wait"])
        n = self.bw_n if self.bw_t == nxt else 0
        if n >= bw or (n and bot == self.bw_id) or ct.get_cpu_time_elapsed() > cfg["cpu"]["soft_us"]:
            return False
        mem = self.mem
        tmp = set(k for k, v in self.tmpb.items() if v > r)
        tmp.add(nxt)
        hard = cfg["cpu"]["hard_us"]
        if hard:
            mem.walk_clock = ct.get_cpu_time_elapsed
            mem.walk_limit = hard
            mem.walk_cut = False
        la = mem.lau_last
        alt = walk_bfs(mem, i, goals, tmp, self.branch_now)
        cut = mem.walk_cut
        mem.walk_clock = None
        mem.walk_cut = False
        mem.lau_last = la
        if cut:
            return False
        W = self.W
        team = "mine" if ct.get_team(bot) == ct.get_team() else "enemy"
        extra = None if alt is None else len(alt) - len(path)
        if alt is not None and extra <= bw - n:
            dl(cfg, ct, "nav.bump_wait", "detour", "%s extra=%d" % (team, extra), (nxt % W, nxt // W), self)
            return False
        self.bw_t = nxt
        self.bw_n = n + 1
        self.bw_id = bot
        dl(cfg, ct, "nav.bump_wait", "wait", "%s n=%d extra=%s" % (team, n + 1, "none" if extra is None else extra),
           (nxt % W, nxt // W), self)
        if self.logon:
            self.ev("walk bump-wait (%d,%d) bot=%s n=%d extra=%s" % (nxt % W, nxt // W, team, n + 1, extra))
        return True

    def walk_log(self, why, path):
        """Diagnosis 1 (docs/selection-argument-2.md 5.5, debug.log only): a recomputed walk to the rally ring. unk = tiles
        of the path my map does not know (walk_bfs counts them passable, nav.py); mir = of those, the ones whose partner
        under a settled symmetry (mapmem.sym_code) is a known wall or void, i.e. what walk.mirror would have known."""
        mem = self.mem
        W = self.W
        if path is None:
            self.ev("walk path why=%s none" % why)
            return
        code = mem.sym_code()
        unk = mir = 0
        for v in path:
            if mem.env[v] == 0:
                unk += 1
                if code:
                    px, py = mem.partner_xy(code, v % W, v // W)
                    if 0 <= px < W and 0 <= py < self.H and mem.env[py * W + px] in (2, 5):
                        mir += 1
        g = path[-1] if path else -1
        self.ev("walk path why=%s len=%d unk=%d mir=%d sym=%d cands=%d goal=(%d,%d)" % (
            why, len(path), unk, mir, code, len(mem.cands), g % W if g >= 0 else -1, g // W if g >= 0 else -1))

    def v4eco(self, name):
        """v4a's economy-map changes (experiments/2026-11-20-v4a-local) were measured on oresund and inari only, the two
        maps with a plan (eco_script); on any other economy map they cost titanium against v3
        (experiments/2026-11-20-v5-diag). v5b: on by default only where a plan matched (eco.v4_script_only)."""
        ec = self.cfg["eco"]
        return self.eco and ec[name] and (self.script is not None or not ec["v4_script_only"])

    def standable(self, v):
        mem = self.mem
        e = mem.env[v]
        if e == 2 or e == 5:
            return False
        k = mem.bkind[v]
        # my own mine: R-MIN-05 (argument 11 12.3); only chain.ring "mine" lays one, so with it off this is the base's test
        return k == 0 or k == K_CONV or k == K_SPLIT or (k == K_MINE and mem.bteam[v] == 1)

    def stand_ok(self, v):
        """standable, and (c3.narrow) not in reach of a known enemy spike, and (nav.launcher) not beside a known enemy
        launcher."""
        return self.standable(v) and v not in self.mem.blocked and v not in self.mem.lau_adj

    def narrow(self, tiles):
        """c3.narrow: of these goal tiles keep those out of known enemy spike reach; when none is, keep them all (so no
        ore or chain tile is ever given up for it). nav.launcher (argument 12 12.10 C3-5; mem.lau_adj empty when off):
        then drop the tiles beside a known enemy launcher, all of them if need be (lau.drop)."""
        bl = self.mem.blocked
        if bl:
            out = set(v for v in tiles if v not in bl)
            tiles = out if out else tiles
        if self.mem.lau_adj and tiles:
            return lau.drop(self, self.ct, tiles)
        return tiles

    # ------------------------------------------------------------ chains
    def connected(self, r):
        if self._cr == r:
            return self._cs
        ok = self._connected_walk()
        self._cr = r
        self._cs = ok
        return ok

    def connected_peek(self, r):
        """connected(r) without filling the round's cache (line.relay shadow: a read that must not move when the cache
        is first filled in this turn, since memory changes within a turn after a build)."""
        if self._cr == r:
            return self._cs
        return self._connected_walk()

    def delivered_on(self, O, conn):
        """delivered(O, r) on a given connected set."""
        mem = self.mem
        for v, d in mem.nbrs(O):
            if mem.bkind[v] == K_CORE and mem.bteam[v] == 1:
                return True
            if v in conn:
                qd = mem.bdir[v] - 1
                if qd >= 0 and mem.step(v, qd) != O:
                    return True
        return False

    def _connected_walk(self):
        mem = self.mem
        ok = set()
        bad = set()
        for s in mem.conv:
            if s in ok or s in bad:
                continue
            chain = []
            seen = set()
            j = s
            res = False
            while True:
                if j in ok:
                    res = True
                    break
                if j in bad or j in seen or len(chain) > 64:
                    break
                seen.add(j)
                chain.append(j)
                d = mem.bdir[j] - 1
                if d < 0:
                    break
                nx = mem.step(j, d)
                if nx < 0:
                    break
                if mem.bkind[nx] == K_CORE and mem.bteam[nx] == 1:
                    res = True
                    break
                if mem.bkind[nx] == K_CONV and mem.bteam[nx] == 1:
                    j = nx
                    continue
                break
            if res:
                ok.update(chain)
            else:
                bad.update(chain)
        return ok

    def reuse_drop(self, t, tile):
        """regrow.reuse (v46): tile is not to be laid over in task t (found live): out of its reuse, into its noreuse."""
        t.setdefault("noreuse", set()).add(tile)
        t["reuse"].discard(tile)
        self.stats["regrow_noreuse"] = self.stats.get("regrow_noreuse", 0) + 1

    def reuse_ok(self, ct, t, tile, r):
        """regrow.reuse (v46): my conveyor on `tile` (a job tile of task t's plan) may be destroyed for the new line: it is
        still not connected to my core in my memory, and the break of its old line (the first tile its chain runs into that
        is not my conveyor or my core) is in my vision now, so my memory of the break is fresh. Otherwise the tile is taken
        out of this task's reuse (t["noreuse"]) and the task replans (do_task's tile test)."""
        mem = self.mem
        if mem.bkind[tile] == K_TUR:
            # my spike (not a gunner / sentinel), and no enemy building within Chebyshev 2 now (I stand beside it)
            try:
                bid = ct.get_tile_building_id(Position(tile % self.W, tile // self.W))
                ok = bid is not None and ct.get_entity_type(bid) == EntityType.SPIKE and \
                    not dec_claim._enemy_near(mem, self.W, tile, 2)
            except Exception:
                ok = False
            if not ok:
                self.reuse_drop(t, tile)
                return False
            self.stats["regrow_unspike"] = self.stats.get("regrow_unspike", 0) + 1
            if self.logon:
                self.ev("regrow clear spike (%d,%d) ore=(%d,%d)" % (tile % self.W, tile // self.W, t["x"], t["y"]))
            return True
        ok = tile not in self.connected(r)
        if ok:
            d = mem.bdir[tile] - 1
            j = mem.step(tile, d) if d >= 0 else -1
            seen = set()
            while j >= 0 and j not in seen and mem.bkind[j] == K_CONV and mem.bteam[j] == 1 and len(seen) < 64:
                seen.add(j)
                d = mem.bdir[j] - 1
                j = mem.step(j, d) if d >= 0 else -1
            if j >= 0 and not (mem.bkind[j] == K_CORE and mem.bteam[j] == 1):
                try:
                    ok = ct.is_in_vision(Position(j % self.W, j // self.W))
                except Exception:
                    ok = False
        if not ok:
            self.reuse_drop(t, tile)
            return False
        self.stats["regrow_relay"] = self.stats.get("regrow_relay", 0) + 1
        if self.logon:
            self.ev("regrow relay (%d,%d) ore=(%d,%d)" % (tile % self.W, tile // self.W, t["x"], t["y"]))
        return True

    def delivered(self, O, r):
        mem = self.mem
        conn = self.connected(r)
        for v, d in mem.nbrs(O):
            if mem.bkind[v] == K_CORE and mem.bteam[v] == 1:
                return True
            if v in conn:
                qd = mem.bdir[v] - 1
                if qd >= 0 and mem.step(v, qd) != O:
                    return True
        return False

    def get_loads(self, r):
        if self.loads_r != r or self.loads is None:
            self.loads = Loads(self.mem)
            self.loads_r = r
        return self.loads

    def entrance_of(self, q, r):
        lo = self.get_loads(r)
        e = lo.entr.get(q, -1)
        if e < 0:
            lo.follow(q)
            e = lo.entr.get(q, -1)
        return e

    def line_load(self, q, r):
        """Harvesters on the entrance that conveyor q leads to: the larger of this unit's own count and the core's
        count of planned chains (slot S_LOADS). None when q does not reach the core; 99 for the reserved pulse line."""
        lo = self.get_loads(r)
        e = self.entrance_of(q, r)
        if e < 0:
            return None
        ld = lo.load.get(e, 0.0)
        k = self.eidx.get(e) if self.eidx else None
        if k is not None:
            b = self.eload_b[k]
            if b == comms.LOAD_RESERVED:
                return 99.0
            ld = max(ld, float(b))
        return ld

    def line_ok(self, q, r):
        """Can one more harvester feed the line through conveyor q (its entrance carries < line_cap harvesters)?
        A Voltium chain may join a full line: a share of a line's stacks still brings ammo, the only ammo there is."""
        ld = self.line_load(q, r)
        if ld is None:
            return False
        if self.planning_volt:
            return ld < 90
        return ld + 1.0 <= self.cfg["econ"]["line_cap"] + 1e-6

    def report_join(self, q, r, fresh, O):
        """Tell the core which entrance the chain of ore O feeds (one line per ore: a replan replaces it)."""
        e = q if fresh else self.entrance_of(q, r)
        k = self.eidx.get(e) if (self.eidx and e >= 0) else None
        if k is None:
            return
        ox = O % self.W
        oy = O // self.W
        self.queue = [it for it in self.queue if not (it["typ"] in (comms.R_JOIN, comms.R_JOINF) and it["x"] == ox
                                                       and it["y"] == oy)]
        self.queue.append({"typ": comms.R_JOINF if fresh else comms.R_JOIN, "x": ox, "y": oy, "sent": 0, "k": k})

    def sources(self, conn, r):
        mem = self.mem
        out = []
        fp = self.footprint()
        fps = set(fp)
        for f in fp:
            for v, d in mem.nbrs(f):
                if v not in fps:
                    k = self.eidx.get(v) if self.eidx else None
                    if k is not None and self.eload_b[k] >= self.cfg["econ"]["line_cap"]:
                        continue
                    out.append((v, (d + 2) % 4))
        for q in conn:
            if not self.line_ok(q, r):
                continue
            qd = mem.bdir[q] - 1
            for v, d in mem.nbrs(q):
                if d != qd:
                    out.append((v, (d + 2) % 4))
        return out

    def posture_on(self):
        """posture.split: claim.first and claim.contest act on near maps only (the core's round-0 class); without the
        split they act everywhere. Never on economy maps."""
        if self.eco:
            return False
        return not self.split or self.near == 1

    def finish(self, t, typ, why=""):
        """why: the path that ends the task, for the debug.log task_drop line only (nothing else reads it)."""
        self.ev("finish typ=%d ore=(%d,%d)" % (typ, t["x"], t["y"]))
        if self.logon:
            self.task_drop_dl(t, "finish_%s%s" % ("done" if typ == comms.R_DONE else "blocked" if typ == comms.R_BLOCKED
                                                  else str(typ), (":" + why) if why else ""))
        self.queue_report(typ, t["x"], t["y"])
        self.finished.add(t["O"])
        if typ == comms.R_DONE and self.cfg["reconnect"]["retake"]:
            self.fin_done[t["O"]] = self.ct.get_current_round()   # reconnect.retake (v135): when my R_DONE went out
        dec_claim.builder_finished(self, t, typ)
        self.task = None
        self.path = None

    def replan(self, t, why=""):
        self.ev("replan #%d ore=(%d,%d) %s" % (t["replans"] + 1, t["x"], t["y"], why))
        if self.script is not None and not t.get("noscript"):
            # report lines only (13.2 O11): a planned economy map whose scripted chain is dropped for chain_bfs
            self.stats["script_to_bfs"] = self.stats.get("script_to_bfs", 0) + 1
        t["jobs"] = None
        t["noscript"] = True
        t["replans"] += 1
        self.path = None
        # unknown tiles are planned as open, so a far chain meets walls one by one: a Voltium chain (the only ammo) gets
        # more tries
        if t["replans"] > (15 if self.mem.env[t["O"]] == 4 else 5):
            self.finish(t, comms.R_BLOCKED, "replan_" + (why.split(" ", 1)[0] if why else "none"))

    def job_done(self, j):
        mem = self.mem
        if j[0] == "b":
            return mem.bkind[j[1]] != 0          # chain.ring: any building on the tile covers it (R-BLD-04)
        if j[0] == "m":
            return dec_claim.mine_covered(mem, j[1])     # chain.ring "mine": any building covers it, or a wall
        if j[0] == "c":
            i = j[1]
            return mem.bkind[i] == K_CONV and mem.bteam[i] == 1 and mem.bdir[i] == j[2] + 1
        return mem.bkind[j[1]] == K_HARV and mem.bteam[j[1]] == 1

    def do_task(self, ct, t, r):
        mem = self.mem
        O = t["O"]
        if mem.bteam[O] == 2 and mem.bkind[O] != 0:
            self.finish(t, comms.R_BLOCKED, "enemy_bld")
            return
        if mem.env[O] not in (0, 3, 4):
            self.finish(t, comms.R_BLOCKED, "env")
            return
        if mem.bkind[O] != 0 and not (mem.bkind[O] == K_HARV and mem.bteam[O] == 1) and not mem.own_mine(O):
            # (my own mine on the ore is destroyed and the harvester built in the same round: argument 11 12.3, R-MIN-09)
            self.finish(t, comms.R_BLOCKED, "other_bld")
            return
        if t["jobs"] is None:
            if ct.get_cpu_time_elapsed() > self.cfg["cpu"]["soft_us"]:
                return
            dec_claim.plan(self, ct, t, r)
            if self.task is None or t["jobs"] is None:
                return
        if t.get("ring_later"):
            dec_claim.ring_seen(self, ct, t, O)     # chain.ring: the plan's ring step, now that I see the ore
        jobs = t["jobs"]
        while jobs and self.job_done(jobs[0]):
            jobs.pop(0)
        if not jobs:
            has_h = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
            if has_h and (t["claim_only"] or self.delivered(O, r)):
                self.finish(t, comms.R_DONE, "claim_only" if t["claim_only"] else "delivered")
            else:
                self.replan(t, "emptyjobs")
            return
        if self.v4eco("conv_first") and len(jobs) > 1:
            # economy map: a conveyor of this chain that is already in reach goes first (a chain works once it is all
            # there, whatever the order), so fewer steps are walked; the harvester stays last
            pos0 = ct.get_position()
            here = pos0.y * self.W + pos0.x
            near = set(u for u, dd in mem.nbrs(here))
            for k in range(len(jobs)):
                jk = jobs[k]
                if jk[0] == "c" and jk[1] in near and not self.job_done(jk) and mem.bkind[jk[1]] == 0:
                    if k:
                        jobs.insert(0, jobs.pop(k))
                    break
        if jobs[0][0] == "m":
            self.do_mine(ct, t, O, r)                # chain.ring "mine": the ring's mines (M1)
            return
        if jobs[0][0] == "b":
            pos0 = ct.get_position()
            dec_claim.ring_pick(self, t, O, pos0.y * self.W + pos0.x)    # chain.ring: the nearest ring tile first
        job = jobs[0]
        tile = job[1]
        k = mem.bkind[tile]
        e = mem.env[tile]
        if job[0] == "b" and (e not in (0, 1) or tile in mem.mines or
                              dec_claim.ring_cuts(mem, tile, set(j[1] for j in jobs if j[0] == "b") | {O})):
            dec_claim.ring_dropped(t, tile)
            jobs.pop(0)                          # chain.ring: a ring tile that cannot take a barrier is left (no replan)
            return
        own = k != 0 and mem.own_mine(tile)      # chain.ring "mine": my mine yields to my conveyor or harvester (R-MIN-09)
        reuse = False
        if not own and job[0] == "c" and k in (K_CONV, K_TUR) and mem.bteam[tile] == 1 and tile in t.get("reuse", ()):
            # regrow.reuse (v46): my dead conveyor or idle spike yields to the new line (the last tests beside it)
            own = reuse = k == K_TUR or tile not in self.connected(r)
            if not own:
                self.reuse_drop(t, tile)
        if e == 2 or e == 5 or (k != 0 and not own) or (job[0] == "c" and e in (3, 4)) or \
                (job[0] == "h" and e in (1, 2, 5)):
            self.replan(t, "tile k=%d e=%d job=%s" % (k, e, job[0]))
            return
        if self.cp.backoff and job[0] in ("h", "c") and dec_claim.backoff_gate(self, ct, t, O, job, r):
            return                               # claim.backoff (v33r): the task ended or replanned
        stand = self.narrow(set(v for v, d in mem.nbrs(tile) if self.standable(v)))
        if job[0] == "b":
            stand = set(v for v in stand if dec_claim.ring_stand_ok(self, O, v))   # chain.ring: never shut in
        if self.v4eco("stand") and len(jobs) > 1 and stand:
            # economy map: stand where most of this chain's other unbuilt tiles are also in reach (one spot, more builds)
            pos0 = ct.get_position()
            here = pos0.y * self.W + pos0.x
            if here not in stand:
                rest = set(j[1] for j in jobs[1:] if j[0] == "c" and mem.bkind[j[1]] == 0)
                sc = {v: sum(1 for u, dd in mem.nbrs(v) if u in rest) for v in stand}
                best = max(sc.values())
                if best > 0:
                    stand = set(v for v in stand if sc[v] == best)
        if not stand and job[0] == "b":
            dec_claim.ring_dropped(t, tile)
            jobs.pop(0)
            return
        if not stand:
            self.replan(t, "nostand")
            return
        if job[0] != "b" and t.get("ring_tiles"):
            pos0 = ct.get_position()
            here0 = pos0.y * self.W + pos0.x
            if here0 not in stand and dec_claim.ring_early(self, ct, t, O, here0, stand):
                return                           # chain.ring: a ring tile beside me before I walk on (dec_claim)
        if t.get("mring") is not None:
            pos0 = ct.get_position()
            here0 = pos0.y * self.W + pos0.x
            if here0 not in stand and dec_claim.mine_early(self, ct, t, O, here0, stand):
                return                           # chain.ring "mine": a ring mine beside me before I walk on (dec_claim)
        res = self.go(ct, stand, ("stand", tile))
        if res == "nopath" and job[0] == "b":
            pos0 = ct.get_position()
            if dec_claim.ring_wait(self, pos0.y * self.W + pos0.x, stand):
                return                           # chain.ring: blocked for a few rounds only (dec_claim.ring_wait)
            dec_claim.ring_dropped(t, tile)
            jobs.pop(0)
            return
        if res == "nopath":
            self.replan(t, "nopath")
            return
        if res != "here":
            return
        if job[0] == "c":
            cost = ct.get_conveyor_cost()
        elif job[0] == "b":
            cost = ct.get_barrier_cost()
        else:
            cost = ct.get_harvester_cost()
        if ct.get_global_resources() < cost:
            return
        bank = defend.rush_bank(self, ct, r)
        if self.cfg["lam"]["tier"]:
            # econ.tier (v48): one reserve R* (world_econ.reserve) instead of the bank; a relink keeps none when calm
            rl = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
            bank = world_econ.b_reserve(self, ct, r, bank, rl)
            if bank and world_econ.b_rush_volt(self, ct, O):
                # lam.rush_volt (v53): the Voltium line that arms the counter-sentinel keeps no R*
                if getattr(self, "rv_logged", None) != O:
                    self.rv_logged = O
                    dl(self.cfg, ct, "econ.lambda", "rvolt", "build R*=%d ti=%d" % (bank, ct.get_global_resources()),
                       (O % self.W, O // self.W), self)
                self.stats["rush_volt_build"] = self.stats.get("rush_volt_build", 0) + 1
                bank = 0
            if rl:
                self.stats["lam_relink"] = self.stats.get("lam_relink", 0) + 1
        if bank and self.rc_now is not None and reconnect.free(self, O):
            bank = 0                             # reconnect.on free (v135): the promoted reconnect keeps no R*
            self.stats["rc_free"] = self.stats.get("rc_free", 0) + 1
        if bank and ct.get_global_resources() < cost + bank:
            if self.logon:
                self.ev("bank hold %d+%d ti=%d" % (cost, bank, ct.get_global_resources()))
            self.stats["bank_hold"] = self.stats.get("bank_hold", 0) + 1
            if self.cfg["lam"]["tier"] and self.stats["bank_hold"] % 20 == 1:
                dl(self.cfg, ct, "econ.lambda", "tier", "hold %d+%d ti=%d" % (cost, bank, ct.get_global_resources()),
                   None, self)
            return      # defense.bank (v41) / econ.tier (v48): the rush answer's price stays in the stock
        P = Position(tile % self.W, tile // self.W)
        if reuse and not self.reuse_ok(ct, t, tile, r):
            self.replan(t, "noreuse")
            return
        if own:
            # chain.ring "mine" (argument 11 12.3): my mine on this conveyor / harvester tile is destroyed (no Ti, no
            # cooldown, R-DES-01) and the build made in the same round (R-MIN-09). Not when the build cannot follow now:
            # I cannot act, or a bot stands on a harvester tile (only a conveyor can go under a bot, R-BLD-02)
            if not ct.can_act() or (job[0] == "h" and ct.get_tile_builder_bot_id(P) is not None) or not ct.can_destroy(P):
                return
            ct.destroy(P)
            mem.clear_building(tile)
            dec_claim.p2_dl(self, ct, "mine_yield", (P.x, P.y), "job=%s ore=%d,%d" % (job[0], t["x"], t["y"]))
            if self.lp.cover:
                p4(self.cfg, ct, self, "cover yield", (P.x, P.y), "why=task job=%s ore=%d,%d" % (job[0], t["x"], t["y"]))
        if job[0] == "c":
            ok = ct.can_build_conveyor(P, DIRS[job[2]])
        elif job[0] == "b":
            ok = ct.can_build_barrier(P)
        else:
            ok = ct.can_build_harvester(P)
        if not ok and not self.eco and self.cfg["mines"]["detect"] and mines.probe(ct, mem, P, tile):
            if tile not in mem.mines:
                mem.mines.add(tile)
                self.n_mines += 1
                self.queue_report(comms.R_MINE, P.x, P.y)
            if self.cfg["mines"]["clear"] and mines.hit(ct, P):
                self.did = True
            return
        if ok:
            mem.mines.discard(tile)
            if job[0] == "c":
                ct.build_conveyor(P, DIRS[job[2]])
                mem.set_building(tile, -1, K_CONV, 1, job[2] + 1)
            elif job[0] == "b":
                ct.build_barrier(P)
                mem.set_building(tile, -1, K_BARR, 1, 0)
                self.stats["ring_barriers"] = self.stats.get("ring_barriers", 0) + 1
            else:
                ct.build_harvester(P)
                mem.set_building(tile, -1, K_HARV, 1, 0)
            self.did = True
            t["fails"] = 0
            if job[0] != "b":
                t.setdefault("placed", set()).add(tile)     # line.duel3 reads the tiles my task has placed
        else:
            t["fails"] += 1
            if t["fails"] >= 3 and job[0] == "b":
                t["fails"] = 0
                dec_claim.ring_dropped(t, tile)
                jobs.pop(0)
            elif t["fails"] >= 3:
                t["fails"] = 0
                self.replan(t, "buildfail %s ti=%s botat=%s bld=%s env=%s" % (job, ct.get_global_resources(), ct.get_tile_builder_bot_id(P), ct.get_tile_building_id(P), ct.get_tile_env(P)))

    def do_mine(self, ct, t, O, r):
        """chain.ring "mine" (M1, argument 11 3.1, 4 (다), 8 item 4; 12, 13): the head job of task t is a ring mine. The
        harvester must stand on my map (else the ring ends `h_lost`; m2), no known enemy spike in the ring (`spiked`). The
        nearest ring tile first (dec_claim.mine_pick); walk to a stand (any standable neighbour: my mines too; none ->
        `nostand`; no walk, unless only my builders block it for a few rounds -> `nostand`); at the stand the Ti gate
        (balance after the mine >= harvester price, else `ti`) and the build. A tile that refuses the mine 3 times with
        nobody on it ends the ring `fail` (one free tile is still a spike spot: all or none, argument 11 1 item 3). An
        enemy mine found there covers the tile. Every such round is a job round (13.5)."""
        mem = self.mem
        mr = t["mring"]
        if not (mem.bkind[O] == K_HARV and mem.bteam[O] == 1):
            dec_claim.mring_end(self, t, mr, "h_lost")
            return
        if world_threat.has(world_threat.threat(mem, ct).spike_reach, O):
            dec_claim.mring_end(self, t, mr, "spiked")
            return
        pos0 = ct.get_position()
        here = pos0.y * self.W + pos0.x
        dec_claim.mine_pick(self, t, here)
        jobs = t["jobs"]
        tile = jobs[0][1]
        stand = self.narrow(set(v for v, d in mem.nbrs(tile) if self.standable(v) and v not in mem.mines))
        if not stand:
            dec_claim.mring_end(self, t, mr, "nostand")
            return
        res = self.go(ct, stand, ("stand", tile))
        if res == "nopath":
            if dec_claim.ring_wait(self, here, stand):
                dec_claim.mine_job_round(self, ct, mr, "wait")
                return
            dec_claim.mring_end(self, t, mr, "nostand")
            return
        if res != "here":
            dec_claim.mine_job_round(self, ct, mr, "walk")
            return
        dec_claim.mine_job_round(self, ct, mr, "build")
        if not ct.can_act():
            return
        if not dec_claim.mine_gate(ct):
            dec_claim.mring_end(self, t, mr, "ti")
            return
        if dec_claim.mine_lay(self, ct, t, mr, tile, False):
            t["fails"] = 0
            return
        P = Position(tile % self.W, tile // self.W)
        if ct.get_tile_builder_bot_id(P) is not None:
            return                               # a bot stands there: only a conveyor goes under a bot (R-BLD-02)
        if not self.eco and self.cfg["mines"]["detect"] and mines.probe(ct, mem, P, tile):
            if tile not in mem.mines:
                mem.mines.add(tile)              # an enemy mine covers the tile (no attack: the ring needs no clearing)
                self.n_mines += 1
                self.queue_report(comms.R_MINE, P.x, P.y)
            return
        t["fails"] += 1
        if t["fails"] >= 3:
            t["fails"] = 0
            dec_claim.mring_end(self, t, mr, "fail")

    # ------------------------------------------------------------ idle behaviour
    def compute_grid(self):
        g = self.cfg["explore"]["grid"]
        W = self.W
        pts = []
        for y in range(g // 2, self.H, g):
            for x in range(g // 2, W, g):
                pts.append(y * W + x)
        if not pts:
            pts = [(self.H // 2) * W + W // 2]
        c = self.core_xy()
        if c is not None:
            pts.sort(key=lambda p: (abs(p % W - c[0]) + abs(p // W - c[1]), p))
        self.grid_pts = pts

    def explore(self, ct):
        if self.grid_pts is None:
            self.compute_grid()
            if self.eco and self.cfg["race"]["pit_explore"]:
                self.grid_pts = self.race_grid(ct)
        mem = self.mem
        env = mem.env
        W = self.W
        pos = ct.get_position()
        nw = max(1, self.head[4])
        me = self.num if self.num is not None else 0
        t = self.expl
        if t is not None and (env[t] != 0 or t in self.unreach):
            t = None
        if t is None:
            best = None
            bd = 0
            for ps in (0, 1):
                for k, p in enumerate(self.grid_pts):
                    if env[p] != 0 or p in self.unreach:
                        continue
                    if ps == 0 and k % nw != me % nw:
                        continue
                    d = abs(p % W - pos.x) + abs(p // W - pos.y)
                    if best is None or d < bd:
                        best = p
                        bd = d
                if best is not None:
                    break
            t = best
            self.expl = t
            self.expl_blk = 0
        if t is None:
            return False
        if self.pass_on and spikes.passing(self, ct, ct.get_current_round(), "explore"):
            return True         # raid.pass (C2): a spike beside me in the enemy half instead of this step
        res = self.go(ct, {t}, ("x", t))
        if res == "blocked":
            self.expl_blk += 1
        if res == "nopath" or self.expl_blk >= 6:
            self.expl_blk = 0
            self.unreach.add(t)
            self.expl = None
        return True

    def race_grid(self, ct):
        """race.pit_explore (v55): the exploration points on my side of the pit (none in the void, none across it)."""
        c = self.core_xy()
        try:
            pit = ct.get_pit()
        except Exception:
            pit = None
        if c is None or pit is None:
            return self.grid_pts
        W = self.W
        out = []
        for p in self.grid_pts:
            x, y = p % W, p // W
            v = x if pit[0] == "x" else y
            if pit[1] <= v < pit[1] + pit[2]:
                continue
            try:
                if ct.pit_separates(Position(x, y), Position(c[0], c[1])):
                    continue
            except Exception:
                pass
            out.append(p)
        return out or self.grid_pts

    def guard(self, ct, r):
        mem = self.mem
        if self.guard_pts is None:
            c = self.core_xy()
            pts = []
            if c is not None:
                for y in range(self.H):
                    for x in range(self.W):
                        dx = max(c[0] - x, 0, x - (c[0] + 1))
                        dy = max(c[1] - y, 0, y - (c[1] + 1))
                        if dx + dy == 3:
                            pts.append(y * self.W + x)
            self.guard_pts = pts
        if r < self.guard_retry:
            return
        goals = self.narrow(set(p for p in self.guard_pts if mem.env[p] == 1 and mem.bkind[p] == 0 and p not in mem.mines))
        if not goals:
            return
        if self.pass_on:
            pos = ct.get_position()
            if pos.y * self.W + pos.x not in goals and spikes.passing(self, ct, r, "guard"):
                return          # raid.pass (C2): a spike beside me in the enemy half instead of this step
        res = self.go(ct, goals, ("guard",))
        if res == "nopath":
            self.guard_retry = r + 20

    def emergency_due(self, ct):
        """The gate of emergency(): the core is under alarm and hurt and I am within heal_radius of it (no action)."""
        dcfg = self.cfg["defense"]
        if not (self.head[5] and self.head[8] and dcfg["heal"]):
            return False
        if self.core_xy() is None:
            return False
        pos = ct.get_position()
        return self.dist_core(pos.y * self.W + pos.x) <= dcfg["heal_radius"]

    def heal_hold(self, ct, P):
        """defense.heal_hold (v35b): no heal while my core keeps >= heal_hold HP, a rush target (an enemy sentinel or
        gunner within rush_r2 of my core, defend.rush_targets) is known and the stock is below the rush answer's price
        (spike + rush_heal_keep, defend.rush): the heals would spend each Ti as it comes (+4 HP for 1 Ti, R-HEAL-01) and
        the price that kills the shooter is never reached (local v34d vs rusht tjorn: 453 Ti of heals, Ti 11-20 from
        r90, the rush answer never paid)."""
        dc = self.cfg["defense"]
        if self.cfg["lam"]["on"]:
            try:
                cid = ct.get_tile_building_id(P)
                rho = world_econ.RHO_HEAL if cid is None or 2 * ct.get_hp(cid) < ct.get_max_hp(cid) else \
                    world_econ.RHO_HEAL_TIME
            except Exception:
                rho = world_econ.RHO_HEAL
            if world_econ.b_gated(self, "heal", rho):
                self.stats["lam_heal_hold"] = self.stats.get("lam_heal_hold", 0) + 1
                if self.stats["lam_heal_hold"] % 20 == 1:
                    dl(self.cfg, ct, "econ.lambda", "heal", "hold lvl=%d" % self.lamw[0], None, self)
                return True     # econ.lambda (v48): a heal that only buys time (core HP above half) waits
        if dc["heal_budget"] and dc["rush"]:
            return defend.heal_budget(self, ct, P)
        hh = dc["heal_hold"]
        if not hh or not dc["rush"]:
            return False
        if ct.get_global_resources() >= ct.get_spike_cost() + dc["rush_heal_keep"] + 1:
            return False
        try:
            cid = ct.get_tile_building_id(P)
            if cid is None or ct.get_hp(cid) < hh:
                return False
        except Exception:
            return False
        return bool(defend.rush_targets(self))

    def emergency(self, ct):
        """Core healing (da-4 step 2): while the core is under alarm and hurt, builders within heal_radius go to the
        tiles beside the core and heal it (4 HP for 1 Ti, docs/florent-docs.md "Heal")."""
        if not self.emergency_due(ct):
            return False
        pos = ct.get_position()
        W = self.W
        i = pos.y * W + pos.x
        fp = set(self.footprint())
        mem = self.mem
        here_ok = i not in mem.blocked or not any(v not in fp and v not in mem.blocked and self.standable(v)
                                                     for f in fp for v, d in mem.nbrs(f))
        for v, d in mem.nbrs(i):
            if v in fp and here_ok:
                P = Position(v % W, v // W)
                if ct.can_heal(P):
                    if self.heal_hold(ct, P):
                        return True     # defense.heal_hold (v35b): beside the core, the Ti saved for the rush answer
                    ct.heal(P)
                    self.did = True
                    return True
        for v, d in mem.nbrs(i):
            if v in fp and here_ok:
                return True  # beside the core with nothing to heal: stay (c3.narrow: not in spike reach if avoidable)
        ring = set()
        for f in fp:
            for v, d in mem.nbrs(f):
                if v not in fp and self.standable(v) and v not in mem.mines:
                    ring.add(v)
        ring = self.narrow(ring)
        if not ring:
            return False
        if self.cfg["defense"]["heal_free"]:
            ring = self.ring_free(ct, ring)
        res = self.go(ct, ring, ("ring",))
        return res != "nopath"

    def ring_free(self, ct, ring):
        """defense.heal_free (v43, docs/build-v43-2026-11-29.md): of the core's ring tiles keep those without another
        builder of mine (it heals there already); the tiles it holds are left out of this turn's walk (tmpb), and a kept
        path that ends or passes on one is dropped, so the walk goes round it instead of waiting behind it (go_inner's
        yield never ends while that builder stays). When every ring tile is held, the ring is kept as it was."""
        W = self.W
        me = ct.get_id()
        team = ct.get_team()
        occ = set()
        for v in ring:
            try:
                bot = ct.get_tile_builder_bot_id(Position(v % W, v // W))
            except Exception:
                bot = None
            if bot is not None and bot != me and ct.get_team(bot) == team:
                occ.add(v)
        if not occ:
            return ring
        free = ring - occ
        if not free:
            return ring
        r = ct.get_current_round()
        for v in occ:
            self.tmpb[v] = max(self.tmpb.get(v, 0), r + 1)
        if self.path and any(v in occ for v in self.path):
            self.path = None
        if self.logon:
            self.ev("heal free occ=%s" % sorted((v % W, v // W) for v in occ))
        return free

    def heal_adjacent(self, ct):
        pos = ct.get_position()
        for d in range(4):
            x = pos.x + DX[d]
            y = pos.y + DY[d]
            if 0 <= x < self.W and 0 <= y < self.H:
                P = Position(x, y)
                if ct.can_heal(P):
                    if self.heal_hold(ct, P):
                        continue        # defense.heal_hold (v35b): the core's top-up waits for the rush answer's Ti
                    ct.heal(P)
                    self.did = True
                    return

    # ------------------------------------------------------------ pulse, tiebreak, cull
    def pulse(self, ct, r, rank, on):
        """Destroy and rebuild one harvester every round (da-7 step 3, da-8). Returns True when the turn was used."""
        mem = self.mem
        W = self.W
        h = self.pulse_h
        if h is not None and not (mem.bkind[h] == 0 or (mem.bkind[h] == K_HARV and mem.bteam[h] == 1)):
            h = None
        if h is None and self.script is not None and rank == 0 and self.script["order"]:
            # a known economy map: the pulse harvester is the plan's first ore, alone on its entrance
            o = self.script["order"][0]
            h = o[1] * W + o[0]
            self.pulse_h = h
            self.pulse_len = len(self.script["chains"][o]["conv"])
        if h is None:
            if ct.get_cpu_time_elapsed() > self.cfg["cpu"]["soft_us"]:
                return False
            cands = pulse_candidates(mem, self.get_loads(r), self.cfg["econ"]["line_cap"], self.eidx, self.eload_b,
                                     comms.LOAD_RESERVED)
            cands = [c for c in cands if c[0] <= self.cfg["econ"]["line_cap"] - 1.5]   # some gain left
            if len(cands) <= rank:
                return self.seek_line(ct, r)
            k = min(rank, len(cands) - 1)
            h = cands[k][2]
            self.pulse_h = h
            self.pulse_len = cands[k][1]
            self.ev("pulse target (%d,%d) score=%.2f len=%d" % (h % W, h // W, cands[k][0], cands[k][1]))
        stand = self.narrow(set(v for v, d in mem.nbrs(h) if self.standable(v)))
        if not stand:
            self.pulse_h = None
            return False
        res = self.go(ct, stand, ("pulse", h))
        if res == "nopath":
            self.ev("pulse nopath to (%d,%d) stand=%s" % (h % W, h // W, [(v % W, v // W) for v in stand]))
            self.pulse_h = None
            return False
        if res != "here":
            return True
        if r + self.pulse_len + 1 > 999:
            # a rebuild now could not reach the core before the end: on an economy map spend what is left on
            # harvesters on free ore (second tiebreak, R-TIE-02); the pulser is the only builder left there, so this is
            # the one place it happens (combat maps keep v3's behaviour)
            if self.v4eco("end_tb"):
                self.tiebreak(ct)
            return True
        if not on:
            return True
        P = Position(h % W, h // W)
        b = self.pulse_built.get(h)
        if mem.bkind[h] == K_HARV and b is not None and r > b and (r - b) % 4 == 0:
            return True     # its own output round: the stack comes without a rebuild (rules replication, pulse)
        if mem.bkind[h] == K_HARV:
            if ct.get_global_resources() >= ct.get_harvester_cost() and ct.can_destroy(P):
                ct.destroy(P)
                mem.clear_building(h)
        if mem.bkind[h] == 0 and ct.can_build_harvester(P):
            ct.build_harvester(P)
            mem.set_building(h, -1, K_HARV, 1, 0)
            self.pulse_built[h] = r
            self.did = True
        return True

    def seek_line(self, ct, r):
        """No pulse target known: walk up the least loaded entrance line (the reserved one first) so that its
        harvester comes into view."""
        if not self.eidx:
            return False
        mem = self.mem
        lo = self.get_loads(r)
        best = None
        for e, k in self.eidx.items():
            b = self.eload_b[k]
            if b == 0:
                continue
            key = (0 if b == comms.LOAD_RESERVED else 1, b, k)
            if best is None or key < best[0]:
                best = (key, e)
        if best is None:
            return False
        e = best[1]
        far = None
        for j in mem.conv:
            if lo.entr.get(j, -1) == e or (j not in lo.entr and lo.follow(j) == e):
                if far is None or lo.length.get(j, 0) > lo.length.get(far, 0):
                    far = j
        goal = far if far is not None else e
        res = self.go(ct, {goal}, ("seek", goal))
        return res != "nopath"

    def tiebreak(self, ct):
        """Last rounds (late.tiebreak_harvesters_at): harvesters on free ore raise the second tiebreak (docs "Win condition")."""
        mem = self.mem
        W = self.W
        pos = ct.get_position()
        i = pos.y * W + pos.x
        cost = ct.get_harvester_cost()
        if ct.get_global_resources() < cost:
            return False
        for v, d in mem.nbrs(i):
            if mem.env[v] in (3, 4) and mem.bkind[v] == 0:
                P = Position(v % W, v // W)
                if ct.can_build_harvester(P):
                    ct.build_harvester(P)
                    mem.set_building(v, -1, K_HARV, 1, 0)
                    self.did = True
                    return True
        if ct.get_cpu_time_elapsed() > self.cfg["cpu"]["soft_us"] // 2:
            return False
        goals = set()
        for j in range(mem.N):
            if mem.env[j] in (3, 4) and mem.bkind[j] == 0 and abs(j % W - pos.x) + abs(j // W - pos.y) <= 8:
                for v, d in mem.nbrs(j):
                    if self.standable(v):
                        goals.add(v)
        goals = self.narrow(goals)
        if not goals:
            return False
        res = self.go(ct, goals, ("tb",))
        return res in ("moved", "wait", "here")

    def sweep(self, ct, r):
        """Idle builder: attack an enemy conveyor or splitter beside one of my harvesters (it takes part of the output),
        or an enemy harvester on ore of my half (2 damage for 2 Ti a hit, docs/florent-docs.md "Attack")."""
        sc = self.cfg["sweep"]
        if self.eco or not sc["on"] or ct.get_global_resources() < sc["min_ti"]:
            return False
        mem = self.mem
        W = self.W
        pos = ct.get_position()
        t = self.sweep_t
        if t is not None and not (mem.bteam[t] == 2 and mem.bkind[t] in (K_CONV, K_SPLIT, K_HARV)):
            if t in self.sweep_ore:
                self.queue_report(comms.R_REOPEN, t % W, t // W)
            t = None
        if t is None:
            if r < self.sweep_next or ct.get_cpu_time_elapsed() > self.cfg["cpu"]["soft_us"] // 2:
                return False
            self.sweep_next = r + 10
            core = self.core_xy()
            en = mem.enemy_guess(core)
            best = None
            bd = 0
            for i in range(mem.N):
                if mem.bteam[i] != 2:
                    continue
                k = mem.bkind[i]
                ok = False
                if k == K_CONV or k == K_SPLIT:
                    for v, d in mem.nbrs(i):
                        if v in mem.harv:
                            ok = True
                            break
                elif k == K_HARV and core is not None and en is not None:
                    x = i % W
                    y = i // W
                    if abs(x - core[0]) + abs(y - core[1]) < abs(x - en[0]) + abs(y - en[1]):
                        ok = True
                if not ok:
                    continue
                d = abs(i % W - pos.x) + abs(i // W - pos.y)
                if best is None or d < bd:
                    best = i
                    bd = d
            if best is None:
                return False
            t = best
            self.sweep_t = t
            if mem.bkind[t] == K_HARV:
                self.sweep_ore.add(t)
        stand = self.narrow(set(v for v, d in mem.nbrs(t) if self.standable(v) and v not in mem.mines))
        if not stand:
            self.sweep_t = None
            return False
        if self.pass_on and pos.y * W + pos.x not in stand and spikes.passing(self, ct, r, "sweep"):
            return True         # raid.pass (C2): a spike beside me in the enemy half instead of this step
        res = self.go(ct, stand, ("sweep", t))
        if res == "nopath":
            self.sweep_t = None
            return False
        if res == "here":
            P = Position(t % W, t // W)
            if ct.can_fire(P) and not world_econ.hold(self, ct, "sweep", 2):
                ct.fire(P)
                self.did = True
        return True

    def report_turrets(self, ct):
        c = self.core_xy()
        tl = self.cfg["tl"]["plan"]
        for x, y, et in self.mem.new_eturrets:
            if et == EntityType.LAUNCHER and self.al_cfg and self.cfg["antilau"]["mode"]:
                if self.al_line is None:
                    self.al_line = antilau.line_of(self.cfg, ct, c)
                if self.al_line and y * self.W + x in self.al_line:
                    if ("al", x, y) not in self.queued:   # antilau.mode (v79): the core switches the team on this report
                        self.queued.add(("al", x, y))
                        self.queue.append({"typ": comms.R_ETURRET, "x": x, "y": y, "sent": 0, "st": antilau.AL_STAMP})
                    if not self.al_on:
                        self.al_on = True
                        antilau.apply_mode(self.cfg, ct, "seen", (x, y), self)
                continue
            if c is not None and (x - c[0]) ** 2 + (y - c[1]) ** 2 > 100:
                if tl and (et == EntityType.SENTINEL or et == EntityType.GUNNER):
                    self.queue_report(comms.R_ETURRET, x, y)     # tl.plan (v69): any enemy sentinel / gunner closes it
                continue
            if et == EntityType.SENTINEL or et == EntityType.GUNNER:
                self.queue_report(comms.R_ETURRET, x, y)
            elif et == EntityType.SPIKE:
                self.queue_report(comms.R_ESPIKE, x, y)

    # ------------------------------------------------------------ turn
    def sched_turn(self, ct, r):
        """Play this round of the observed build order (eco_sched.py). False: an action failed, use the plan logic."""
        k = self.num
        dr = self.sched["deaths"][k] if k < len(self.sched["deaths"]) else None
        if dr is not None and r == dr:
            ct.self_destruct()
            return True
        W = self.W
        for a in self.sched["acts"].get(k, {}).get(r, []):
            op = a[0]
            if op == "m":
                pos = ct.get_position()
                if (pos.x, pos.y) == (a[1], a[2]):
                    continue
                d = pos.cardinal_direction_to(Position(a[1], a[2]))
                if abs(pos.x - a[1]) + abs(pos.y - a[2]) != 1 or not ct.can_move(d):
                    return False
                ct.move(d)
            elif op == "b":
                P = Position(a[2], a[3])
                if a[1] == "conveyor":
                    if not ct.can_build_conveyor(P, a[4]):
                        return False
                    ct.build_conveyor(P, a[4])
                    self.mem.set_building(a[3] * W + a[2], -1, K_CONV, 1, DIRS.index(a[4]) + 1)
                elif a[1] == "harvester":
                    if not ct.can_build_harvester(P):
                        return False
                    ct.build_harvester(P)
                    self.mem.set_building(a[3] * W + a[2], -1, K_HARV, 1, 0)
                else:
                    return False
            elif op == "d":
                P = Position(a[1], a[2])
                if not ct.can_destroy(P):
                    return False
                ct.destroy(P)
                self.mem.clear_building(a[2] * W + a[1])
            elif op == "p":
                P = Position(a[1], a[2])
                if ct.get_tile_building_id(P) is not None:
                    if not ct.can_destroy(P) or ct.get_global_resources() < ct.get_harvester_cost() - 2:
                        return False
                    ct.destroy(P)
                if not ct.can_build_harvester(P):
                    return False
                ct.build_harvester(P)
        return True

    def turn(self, ct):
        r = ct.get_current_round()
        self.ct = ct       # for run_dlog.py
        self.did = False
        self.read_comms(ct)
        if self.ap_sd:
            self.flush_log(ct, r)
            ct.self_destruct()          # core.apron opts "sd" (v136): my apron work is done, no enemy builder in sight
            return
        bo = bool(self.cfg["c3"]["narrow"] and self.head[2] and not self.eco)
        if bo != self.mem.blocked_on:
            self.mem.blocked_on = bo
            self.mem.blocked_age = self.cfg["c3"]["age"]
            self.mem.danger_dirty = True
        lo = bool(self.lau_cfg and self.head[2] and not self.eco)
        if lo != self.mem.lau_on:
            self.mem.lau_on = lo        # nav.launcher (C3-1): the launcher tiles enter the danger map at its next rebuild
            self.mem.danger_dirty = True
        if self.rd_spawn and self.rd_sdr and r >= self.rd_sdr and (self.rd is not None or self.rd_named):
            rd = self.rd or {"n": self.num, "since": r, "spikes": 0}
            p3(self.cfg, ct, self, "raid end", None, "why=close n=%s since=%d spikes=%d sd=1" % (rd["n"], rd["since"], rd["spikes"]))
            self.rd = None
            self.rd_done = True
            self.flush_log(ct, r)
            ct.self_destruct()          # raid.sd (16.3): at the start of my turn, even while placing a spike
            return
        if self.sched is not None and self.sched_ok and self.sched_core and self.num is not None:
            if self.sched_turn(ct, r):
                self.set_state("script", r)
                self.send_report(ct, r)
                return
            # the order broke: tell the core (R_REOPEN at 63,63) and play this and later rounds by the plan logic
            self.sched_ok = False
            self.queue.insert(0, {"typ": comms.R_REOPEN, "x": 63, "y": 63, "sent": 0})
            self.ev("schedule dropped at r=%d" % r)
        ores, enemy = self.mem.sense(ct)
        self.enqueue_sensed(ores, enemy)
        if self.mem.new_eturrets:
            self.report_turrets(ct)
        if self.mem.blocked_on and self.mem.blocked and r - self.mem.blocked_r >= 10:
            old = self.mem.blocked
            self.mem.rebuild_blocked(r)          # reach of spikes not seen for a while lapses
            if self.mem.blocked != old:
                self.path = None
        if self.mem.danger_dirty:
            dc = self.cfg["defense"]
            self.mem.rebuild_danger(ct, dc["spike_cost"], dc["turret_line_cost"])
            self.path = None
            if self.mem.lau_new:
                lau.known_dl(self, ct)          # nav.launcher: `lau known` for a launcher new in the danger map
        world_threat.check(self, ct)      # debug.threat_check only (diagnosis); returns at once when off
        self.lost_now = self.mem.lost
        if self.cp.backoff and self.mem.lost:
            world_threat.backoff_note(self, ct, r)     # claim.backoff (v33r): my buildings lost inside a known enemy reach
        if self.cp.rekill and not self.eco:
            # claim.rekill "open" (M2, argument 11 3.2): my killed titanium tiles, then the reopen by this turn's sensing
            if self.mem.lost:
                dec_claim.rekill_lost(self, self.mem.lost)
            dec_claim.rekill_step(self, ct, r)
        if self.us_on and self.mem.lost:
            unspike.note_lost(self, r)           # unspike.trunk (v106): my cut trunk tiles (no-op with trunk 0)
        if self.mem.lost:
            if self.logon:
                self.ev("lost %s" % [(x[0], x[1], x[2] % self.W, x[2] // self.W) for x in self.mem.lost])
            self.mem.lost = []
        if self.mem.lost3:
            dec_line.relay_note(self, ct, r)     # line.relay: my lost conveyors -> the bundles of their harvesters
        if self.mem.lau_adj and lau.stepoff(self, ct, r):
            # nav.launcher (C3-6): I started my turn beside a known enemy launcher and stepped off: the turn is used
            # (R-ACT-01); the older bot moves before a younger launcher's turn (R-LAU-06, P46)
            self.commit_step(ct, r, "stepoff", "stepoff")
            self.send_report(ct, r)
            self.flush_log(ct, r)
            if self.rd_sd is not None:
                ct.self_destruct()      # raid.pick "spawn": my raid ended this turn (spikes.raid_commit)
            return
        ctl = self.ctrl
        if self.num is not None and self.num in ctl["cull"] and \
                (self.idle_n >= self.cfg["bots"]["idle_rounds"] or self.lean_idle(r)) and self.task is None:
            self.ev("cull")
            self.set_state("cull", r)
            self.flush_log(ct, r)
            ct.self_destruct()
            return
        busy = True
        phase = self.head[6]
        in_squad = self.num is not None and (self.sq["mask"] >> self.num) & 1 and phase >= comms.PH_GO
        if self.ld_on and not in_squad and not self.eco and self.rd is None:
            dec_line.builder_observe(self, ct, r)    # (raid.off: the raider answers no home alert, C1-6)
        if in_squad and self.mem.eturrets:
            self.stats["def_squad"] = self.stats.get("def_squad", 0) + 1     # v12 diagnosis 1: defend not consulted
            if self.cfg["debug"]["defx"]:
                self.ev("defx squad - th=")
        if in_squad and dec_line.holding(self):
            # stays here, before the decision (not in commit_step): the release is due before the squad's turn and its
            # R_THREAT_UNHOLD report goes into the queue ahead of whatever the turn queues (docs/build-stateslot-2026-11-26.md)
            dec_line.hold_drop(self, r, "hold squad")      # line.hold: the core put me in the squad (verdict-arg8 2 ④)
        if in_squad and self.logon and self.task is not None and self.td_sq is not self.task:
            self.td_sq = self.task
            self.task_drop_dl(self.task, "squad_join")    # the task stays set, but the squad takes my turns
        br = "squad" if in_squad else None        # line.relay: the branch that took this turn (relay_eval, log only)
        st = "squad"                              # the state slot: the branch that took this turn (STATES)
        # branch_now: the branch asking for a walk (nav.walk_bfs's forced-walk rule, nav.launcher C3-3); no decision of
        # the base reads it
        self.branch_now = "squad"
        if in_squad and self.squadc.turn(ct, r, phase, self.sq):
            pass
        elif not in_squad and self.rush is not None and self._br("defend") and defend.defend(self, ct, r):
            st = br = "defend"   # defense.rush (v34d): the open promise slot of the rush answer goes ahead of line.hold
        elif not in_squad and dec_line.holding(self) and not self.eco and not self.emergency_due(ct) and \
                self._br("hold") and dec_line.builder_respond(self, ct, r):
            st = br = "hold"  # line.hold, build fix 2026-11-25 (verdict-arg8 2 ③): the hold's reach check counted every turn
                        # of mine, so the hold goes before defend (it took the holder's turns in
                        # 121 held turns, experiments/2026-11-25-build-c1b1/hold_turns_before.txt); the core's heal
                        # still comes first (emergency_due)
        elif not in_squad and self.rush is None and self._br("defend") and defend.defend(self, ct, r):
            st = br = "defend"   # killing the turret that shoots the core comes before healing it (defend acts only when affordable)
        elif self.ap_role and not in_squad and not self.eco and self._br("apron") and apron.step(self, ct, r):
            st = br = "apron"    # core.apron (v136): the apron builder fills the empty tiles in front of my core first
        elif self._br("emergency") and self.emergency(ct):
            st = br = "emergency"
            if self.mem.eturrets and not in_squad:
                # v12 diagnosis 1: defend let the turn go and the core heal took it (P11: "healed the core instead")
                self.stats["def_then_heal"] = self.stats.get("def_then_heal", 0) + 1
                if self.cfg["debug"]["defx"]:
                    self.ev("defx then_heal - th=")
        elif self.rc_cfg and not in_squad and not self.eco and self.rd is None and self._br("reconnect") and \
                reconnect.step(self, ct, r):
            st = br = "task"     # reconnect.on (v135): my task re-lays an abandoned harvester's line, after core healing
        elif self.rm_cfg and not in_squad and not self.eco and self.rd is None and self._br("rmine") and \
                rmine.step(self, ct, r):
            st = br = "rmine"    # mines.react (v99): a mine on the next tile of an enemy builder near my core, after core healing
        elif self.ic_cfg and not in_squad and not self.eco and self.rd is None and self._br("icpt") and \
                icpt.step(self, ct, r):
            st = br = "icpt"     # land.intercept (v91): a spike beside a lingering enemy builder near my core, after core healing
        elif self.ss_cfg and not in_squad and not self.eco and self.rd is None and self._br("sidespike") and \
                sidespike.step(self, ct, r):
            st = br = "sidespike"  # side.spike (v130): my spike beside a posted enemy builder and its spike, after the intercept
        elif self.zg_cfg and not in_squad and not self.eco and self.rd is None and self._br("zguard") and \
                zguard.act(self, ct, r):
            st = br = "zguard"   # guard.zone (v110): a spike / mine on an intruder near my harvesters / line
        elif getattr(self, "lm_post_on", False) and not in_squad and not self.eco and self.rd is None and \
                self._br("land") and landmine.post_first(self, ct, r):
            st = br = "land"     # land.mines seat option "post" (v100): the landing tile again before the antilau sentinel
        elif self.rg_cfg and not in_squad and not self.eco and self.rd is None and self._br("ring") and \
                ring.step(self, ct, r):
            st = br = "ring"     # land.ring (v94): spikes on my core's corner tiles + approach mines, after the intercept
        elif self.al_cfg and not in_squad and not self.eco and self.rd is None and self._br("antilau") and \
                antilau.step(self, ct, r):
            st = br = "antilau"  # antilau.tiles (v79): a sentinel on the enemy wall launcher's line, after core healing
        elif self.dn_cfg and not in_squad and not self.eco and self.rd is None and self._br("deny") and \
                deny.step(self, ct, r):
            st, br = "land", "deny"  # land.deny (v107): a barrier / spike on the enemy's fixed expansion, after core healing
        elif self.ch_cfg and not in_squad and not self.eco and self.rd is None and self._br("choke") and \
                choke.step(self, ct, r):
            st = br = "choke"    # choke.mines (v61): mines on the map's narrowest crossing, after core healing
        elif (self.lm_cfg or getattr(self, "lm_post_on", False)) and not in_squad and not self.eco and self.rd is None \
                and self._br("land") and \
                landmine.step(self, ct, r):
            st = br = "land"     # land.mines (v67): mines on the enemy's landing tiles, after core healing
        elif self.sn_cfg and not in_squad and not self.eco and self.rd is None and self._br("snatch") and \
                lau.snatch_step(self, ct, r):
            st = br = "snatch"   # lau.snatch (v52): a launcher beside an enemy builder near my core, after core healing
        elif self.us_on and not in_squad and not self.eco and self.rd is None and self._br("unspike") and \
                unspike.step(self, ct, r):
            st = br = "unspike"  # spike.unspike (v34e): remove the enemy spike that blocks my job or sits by my core
        elif self.ld_on and not in_squad and not self.eco and self._br("ld") and dec_line.builder_respond(self, ct, r):
            st = br = "ld"   # v10: answer the home alert (heal / rebuild / duel / ring), after core healing
        elif self.fy_cfg and self.rd is not None and not in_squad and not self.eco and self._br("raid") and \
                lau.ferry_step(self, ct, r):
            st = br = "raid"     # raid.ferry (v52): the raider builds its launcher and waits to be thrown, before its raid turn
        elif self.rd is not None and not in_squad and not self.eco and self._br("raid") and spikes.raid_off(self, ct, r):
            st = br = "raid"     # raid.off (C1-6): the raider's turn, after defend, emergency and ld, before pulse
        elif self.zg_cfg and not in_squad and not self.eco and self.rd is None and self._br("zguard") and \
                zguard.place(self, ct, r):
            st = br = "zguard"   # guard.zone (v110): keep the distance edge over an intruder, after the home alerts
        else:
            used = False
            if self.num is not None and self.num in ctl["pulsers"]:
                self.branch_now = "pulse"
                used = self.pulse(ct, r, ctl["pulsers"].index(self.num), ctl["pulse_on"])
                if used:
                    st = "pulse"
            else:
                self.pulse_h = None
            if not used and ctl["tiebreak"]:
                self.branch_now = "tiebreak"
                used = self.tiebreak(ct)
                if used:
                    st = "tiebreak"
            if used:
                br = "pulse"
            if not used and self.r3_lost:
                br = "site"
                self.branch_now = "site"
                # line.relay: R3's place, before my task (14.7 item 7); True when the acting R3 took the turn
                used = dec_line.relay_site(self, ct, r)
                if used:
                    st = "site"
            if not used:
                t = dec_claim.pick_task(self)
                if t is not None:
                    st = "task"
                    self.branch_now = "task"
                    self.do_task(ct, t, r)
                elif self.script is not None or not self._br("explore") or not self.explore(ct):
                    busy = False
                    st = "idle"
                    if self.raider and not self.eco and self._br("raid") and spikes.raid(self, ct, r):
                        busy = True             # raid.dry: only on this branch (no task, nothing to explore: 13.2 O12)
                        st = "raid"
                    elif self._br("sweep") and self.sweep(ct, r):
                        busy = True
                        st = "sweep"
                    elif not self.eco:
                        self.branch_now = "guard"
                        self.guard(ct, r)
                        st = "guard"
                else:
                    st = "explore"
        self.idle_n = 0 if busy else self.idle_n + 1
        if not busy and not self.did and self.mem.blocked:
            pos = ct.get_position()
            if pos.y * self.W + pos.x in self.mem.blocked:
                self.step_off_blocked(ct)        # c3.narrow: an idle builder does not wait in spike reach
        if not busy and not self.did and self.v4eco("step_off"):
            # an idle builder must not stand on ore: a harvester cannot be built under a bot (only a conveyor can,
            # R-BLD-02), so another builder's task would wait on it
            pos = ct.get_position()
            if self.mem.env[pos.y * self.W + pos.x] in (3, 4):
                self.random_step(ct)
        if self.logon and (r % 50 == 0 or (self.eco and r < 40)):
            self.ev("state idle_n=%d task=%s expl=%s pulse=%s ctl=%s" % (self.idle_n, self.task is not None, self.expl,
                                                                       self.pulse_h, ctl))
        if not self.did:
            self.heal_adjacent(ct)
        self.branch_now = None
        if self.rd is not None and self.raid_off_on:
            lau.half_dl(self, ct, r)     # v52 count line: the raider's first round in the enemy half (dl raid.off half)
        self.commit_step(ct, r, br, st)
        self.send_report(ct, r)
        self.flush_log(ct, r)
        if self.rd_sd is not None:
            ct.self_destruct()          # raid.pick "spawn": my raid ended this turn (spikes.raid_commit)

    def _br(self, name):
        """Name the branch that asks for walks next (branch_now, nav.launcher C3-3); always True (for the chain's and)."""
        self.branch_now = name
        return True

    def lean_idle(self, r):
        """bots.lean (v36): my turns went to explore / guard / sweep for lean_roam rounds, off an economy map, with no
        task, no home alert and no raid: I count as idle (R_IDLE heartbeat, the cull may take me)."""
        bc = self.cfg["bots"]
        return bool(bc["lean"]) and not self.eco and self.state in ("explore", "guard", "sweep") and \
            r - self.state_since >= bc["lean_roam"] and self.task is None and self.ld is None and self.rd is None

    def set_state(self, st, r):
        """The state slot (bookkeeping only, nothing reads it for a decision): st one of STATES, state_since the round it
        last changed."""
        if st != self.state:
            self.state = st
            self.state_since = r

    def commit_step(self, ct, r, br, st):
        """The one place of the releases after this turn's decision (docs/build-stateslot-2026-11-26.md), in the order
        Builder.turn had them: (1) the state slot; (2) raid.dry: a home task or alert ends the raid; (3) line.relay True:
        another branch took the turn from the bundle in hand; (4) line.relay: the not-free turn of a lost bundle.
        br is the relay branch label of turn (None for task, explore and the idle branches: "other" here, as before)."""
        self.set_state(st, r)
        if self.logon and r % 10 == 0:
            print("DLST r=%d n=%s st=%s idle_n=%d" % (r, self.num, st, self.idle_n), file=sys.stderr)   # debug.log only (v36 builder census)
        if self.raider and (self.task is not None or self.ld is not None) and \
                (self.raid_t is not None or self.raid_g is not None):
            # raid.dry (5.2 item 6, 13.2 O2): a home task or alert comes first; the raid stops this round
            self.stats["raid_task_stop"] = self.stats.get("raid_task_stop", 0) + 1
            self.ev("raid stop task=%s ld=%s" % (self.task is not None, self.ld is not None))
            self.raid_t = None
            self.raid_g = None
        if self.r3_act is not None:
            if self.lp.relay == "act":
                # line.relay "act" (argument 10 14.2 item 4): another branch took the turn: the act pauses, not ends
                if br != "site":
                    dec_line.relay_pause(self, ct, r, br or "other")
                else:
                    dec_line.relay_resume(self, ct, r)
            elif br != "site":
                dec_line.relay_interrupt(self, ct, r, br or "other")   # line.relay True: another branch took the turn
        if self.r3_lost and br != "site":
            dec_line.relay_eval(self, ct, r, br or "other")   # line.relay: not free this turn (log only)
        if self.mring is not None:
            dec_claim.mring_check(self, ct, r, st)  # chain.ring "mine": the ring's end conditions, pause, start/end lines
        if self.r3_evq:
            for ln in self.r3_evq:          # debug.log only (dec_line._ev): the act's start / pause / resume / end
                print(ln, file=sys.stderr)
            self.r3_evq = []
        if self.raid_off_on:
            spikes.raid_commit(self, ct, r, st)     # raid.off (C1-5): the raider's slot opens, pauses and closes here only
        if self.rush is not None:
            defend.rush_commit(self, ct, r, st)     # defense.rush (v34d): the promise slot's end conditions
        if self.pass_on:
            spikes.pass_commit(self, ct, r, st)     # raid.pass (C2-3): the skip / enter / none counting lines
        if self.lp.kon and self.logon:
            dec_line.k_wait(self, ct, r, st)       # package 4 (12.10 6): `DL pkg4 cover|relink wait` (debug.log only)
        if self.logon and st in ("ld", "hold", "defend", "emergency"):
            # package 3, argument 12 13.1 (C1's harm filter (나2)): every builder's home-answer turns, in every log copy
            p3(self.cfg, ct, self, "turn", None, "br=%s u=%s" % (st, "?" if self.num is None else self.num))

    def task_drop_dl(self, t, why):
        """debug.log only (callers check self.logon): one stderr line when my task (claim of ore O) ends or is dropped,
            DL task_drop <why> r<round> b<num>@<birth> u<id> <x>,<y> st=<state>@<since> h=<0|1> conn=<0|1|-> placed=<0|1>
               jobs=<n|-> left=<n|-> co=<0|1> rp=<replans> sq=<0|1> bd=<board state:assignee|->
        h: a harvester of mine stands on O (my map); conn: its line reaches my core (Builder.delivered_on over
        connected_peek, which leaves the round's cache alone); placed: this task built the harvester; jobs: the job list's
        length; left: its conveyor and harvester jobs not yet done on my map; co: claim only; sq: the line of this task
        went out at squad join already; bd: O's entry on the board I read this round. The state slot is the one of my
        last finished turn (commit_step writes it at the end of the turn). Reads only, no draw, no report."""
        try:
            ct = self.ct
            r = ct.get_current_round()
            mem = self.mem
            O = t["O"]
            h = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
            conn = "-"
            if h:
                conn = "1" if self.delivered_on(O, self.connected_peek(r)) else "0"
            jobs = t.get("jobs")
            left = "-" if jobs is None else str(sum(1 for j in jobs if j[0] in ("c", "h") and not self.job_done(j)))
            bd = "-"
            for x, y, kind, state, asg in self.board:
                if x == t["x"] and y == t["y"]:
                    bd = "%d:%d" % (state, asg)
            print("DL task_drop %s r%d b%s@%d u%d %d,%d st=%s@%d h=%d conn=%s placed=%d jobs=%s left=%s co=%d rp=%d sq=%d bd=%s"
                  % (why, r, "?" if self.num is None else self.num, self.start_round, ct.get_id(), t["x"], t["y"],
                     self.state, self.state_since, h, conn, O in t.get("placed", ()), "-" if jobs is None else len(jobs),
                     left, bool(t.get("claim_only")), t.get("replans", 0), self.td_sq is t and why != "squad_join", bd),
                  file=sys.stderr)
        except Exception:
            pass

    def flush_log(self, ct, r):
        if self.logon and self.events:
            p = ct.get_position()
            print("V3LOG r=%d id=%d num=%s pos=(%d,%d) %s" % (r, ct.get_id(), self.num, p.x, p.y, "; ".join(self.events)),
                  file=sys.stderr)
            self.events = []
