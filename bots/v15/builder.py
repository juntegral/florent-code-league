"""The builder bot: board reading, ore chains with entrance loads, exploration, mines, core healing, pulse, reports."""
import random
import sys

from fcode import EntityType, Position

import comms
import defend
import eco_sched
import eco_script
import dec_line
import world_home
from run_dlog import dl
import mines
import spikes
from squad import Squad
from eco_mode import Loads, pulse_candidates
from mapmem import (DIRS, DX, DY, K_BARR, K_CONV, K_CORE, K_HARV, K_SPLIT, MapMem)
from nav import chain_bfs, walk_bfs


class Builder:
    def __init__(self, ct, cfg):
        self.cfg = cfg
        self.rng = random.Random(ct.get_id() & 0xFFFFFFFF)
        self.mem = MapMem(ct)
        self.W = self.mem.W
        self.H = self.mem.H
        self.start_round = ct.get_current_round()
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
        self.hc = None            # spike.home_clear state
        self.mine_forget = {}     # mine tile -> round after which a spike of mine has removed it
        self.stats = {"home_spikes": 0, "forward_spikes": 0}
        # v10 home-cut answer (dec_line.py): needs home.sense (the core's alerts) and one of the builder methods
        self.lp = dec_line.bind(cfg)
        self.ld_on = bool(world_home.sense_on(cfg) and dec_line.builder_on(self.lp))
        self.ld = None            # the alert this builder answers (dec_line.py)
        self.ld_rel = None        # (tile, round) of the alert last released (dec_line.builder_observe)
        self.ld_hp = {}           # building id -> hp last seen (world_home.hp_drops)
        self.ld_deliv = set()     # harvesters that delivered at the last output-period check (world_home.track_delivered)
        self.ld_refused = set()   # alert tiles I told the core I cannot answer (dec_line.release)
        self.head_raw = 0
        self.sq_raw = 0
        self.lost_now = []
        # v13 chain.avoid (docs/selection-argument-5.md 5.1 as amended in 13.2 O5-O6): the plan leaves out the reach of the
        # enemy spikes I know; the core holds the closures (core_unit.py) and names the one Voltium ore kept open
        # (avoid_exempt, read from the S_NEWNUM slot); line.duel3 (5.2, 13.2 O1-O2): out-of-core-vision enemy spikes
        # beside a line of mine that was delivering are reported to the core (linedef.duel3_sense)
        self.avoid_on = bool(cfg["chain"]["avoid"])
        self.avoid_exempt = None
        self.ld_dtiles = set()    # line.duel3: tiles of my lines that delivered at the last output-period check
        self.d3_sent = set()      # line.duel3: enemy spike tiles I reported
        self.av_fin = {}          # chain.avoid: ore tile I closed -> True once the board showed it closed
        # v13 add-on raid.dry / raid.keep (docs/selection-argument-6.md 5.2-5.3 as amended in 13.2): spikes.raid
        self.raid_cfg = bool(cfg["raid"]["dry"])
        self.raider = False       # the core names me the raider (S_NEWNUM bits 21-24)
        self.raid_duel = 0        # a duel target is known at home (bit 25)
        self.raid_t = None        # the locked target tile (13.2 O9)
        self.raid_look = 0
        self.raid_done = False    # reached the enemy core with no target: back to the normal idle branch
        self.raid_g = None        # raid.keep: my raid spike I guard
        # v14 (docs/selection-argument-7.md 5.2-5.3 as amended in 13.2 O3, O11): claim.first / claim.contest / posture.split
        # / gate.ahead (config.py)
        self.claim_first = bool(cfg["claim"]["first"])
        self.contest_on = bool(cfg["claim"]["contest"])
        self.split = bool(cfg["posture"]["split"])
        self.ahead_on = bool(cfg["gate"]["ahead"])
        self.near = None          # posture.split: 1 near, 0 far (the core's round-0 class), None until the core wrote it
        self.contest_k = None     # claim.contest: board position of the contested ore this round (None: none)
        self.co_fin = set()       # claim.contest: ore tiles I finished as harvester-only contested claims

    def ev(self, msg):
        if self.logon:
            self.events.append(msg)

    def reset_soft(self):
        """Called after an exception: drop the volatile plan, keep the map."""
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
        self.enemy = comms.unpack_enemy(ct.read_store(comms.S_ENEMY))
        raw = ct.read_store(comms.S_CTRL)
        self.ctrl = comms.unpack_ctrl(raw)
        self.sched_core = (raw >> 26) & 1
        self.sq_raw = ct.read_store(comms.S_SQUAD)
        self.sq = comms.unpack_squad(self.sq_raw)
        en = self.enemy
        r0 = ct.get_current_round()
        if en[5] and en[6] == 1:
            # the core sees an enemy sentinel or gunner here (kind unknown to me: treated as a sentinel, no line)
            ti = en[4] * self.W + en[3]
            if 0 <= ti < self.mem.N:
                if ti not in self.mem.eturrets:
                    self.mem.eturrets[ti] = (EntityType.SENTINEL, None)
                    self.mem.danger_dirty = True
                self.core_seen[ti] = r0
        # turrets known only from the core expire when the core stops reporting them
        for ti in [t for t, rr in self.core_seen.items() if r0 - rr > 30]:
            del self.core_seen[ti]
            if ti in self.mem.eturrets and self.mem.bkind[ti] == 0:
                del self.mem.eturrets[ti]
                self.mem.danger_dirty = True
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
        for O in self.av_fin:
            if (O % self.W, O // self.W) in bclosed:
                self.av_fin[O] = True
        if self.num is None and ct.read_store(comms.S_NEWID) == (ct.get_id() & comms.M32):
            self.num = ct.read_store(comms.S_NEWNUM) & 63
        if self.raid_cfg:
            on, rn, du = comms.unpack_raid(ct.read_store(comms.S_NEWNUM))
            self.raider = bool(on and self.num is not None and rn == self.num and self.head[2])
            self.raid_duel = du
            if not self.raider:
                self.raid_t = None
                self.raid_done = False
                self.raid_g = None
        if self.split:
            dec, nr = comms.unpack_posture(ct.read_store(comms.S_ENEMY))
            self.near = nr if dec else None
        if self.contest_on:
            k, kv = comms.unpack_contest(raw)
            self.contest_k = k if kv else None
        if self.avoid_on:
            ex, ey, exv = comms.unpack_exempt(ct.read_store(comms.S_NEWNUM))
            self.avoid_exempt = ey * self.W + ex if exv and 0 <= ex < self.W and 0 <= ey < self.H else None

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
        if typ == comms.R_ENEMY_CORE:
            return self.enemy[2] == 1
        if typ == comms.R_SYM:
            return self.head[3] == it["x"]
        return it["sent"] >= 1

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
            urgent = [q for q in keep if q["typ"] == comms.R_SQUAD and q["sent"] == 0]
            it = urgent[0] if urgent else min(keep, key=lambda q: q["sent"])
            k = it.get("k")
            if k is None and self.avoid_on and it["typ"] in (comms.R_BLOCKED, comms.R_REOPEN, comms.R_ESPIKE):
                k = 0       # chain.avoid: the core reads the status bits of these three (comms.AV_*), so plain ones say 0
            st = r if k is None else (k | ((r & 63) << 3))
            ct.write_store(comms.S_REP[self.num & 1], comms.pack_report(it["x"], it["y"], it["typ"], self.num, st))
            it["sent"] += 1
            return
        pos = ct.get_position()
        typ = comms.R_IDLE if self.idle_n >= self.cfg["bots"]["idle_rounds"] else comms.R_HB
        st = comms.pack_hb_stamp(r, len(self.mem.eharv)) if self.ahead_on else r
        ct.write_store(comms.S_REP[self.num & 1], comms.pack_report(pos.x, pos.y, typ, self.num, st))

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
            if j in self.mem.mines:
                continue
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
                    and ct.can_move(DIRS[k]) and self.step_safe(ct, j) == "ok":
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
            if j in self.mem.mines:
                continue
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
            path = walk_bfs(mem, i, goals, tmp)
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
                (mem.env[nxt] in (2, 5) or (mem.bkind[nxt] and mem.bkind[nxt] not in (K_CONV, K_SPLIT))):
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
            return "moved"
        if ct.get_move_cooldown() > 0 or not ct.can_act():
            return "wait"
        P = Position(nxt % W, nxt // W)
        try:
            bot = ct.get_tile_builder_bot_id(P)
        except Exception:
            bot = None
        if bot is not None and ct.get_team(bot) == ct.get_team() and bot < ct.get_id() and \
                (not self.eco or (self.v4eco("yield") and self.yield_n < 2)):
            self.yield_n += 1
            if wl:
                self.ev("walk yield (%d,%d)" % (nxt % W, nxt // W))
            return "wait"       # two of mine face each other: the higher id waits, the lower one goes round
        self.yield_n = 0        # (not for ever: the other one may be idle and never move)
        if wl:
            self.ev("walk bump (%d,%d) bot=%s" % (nxt % W, nxt // W, "mine" if bot is not None and
                                                   ct.get_team(bot) == ct.get_team() else "enemy" if bot is not None
                                                   else "none"))
        self.tmpb[nxt] = r + 3
        self.path = None
        return "blocked"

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
        return k == 0 or k == K_CONV or k == K_SPLIT

    def stand_ok(self, v):
        """standable, and (c3.narrow) not in reach of a known enemy spike."""
        return self.standable(v) and v not in self.mem.blocked

    def narrow(self, tiles):
        """c3.narrow: of these goal tiles keep those out of known enemy spike reach; when none is, keep them all (so no
        ore or chain tile is ever given up for it)."""
        bl = self.mem.blocked
        if not bl:
            return tiles
        out = set(v for v in tiles if v not in bl)
        return out if out else tiles

    # ------------------------------------------------------------ chains
    def connected(self, r):
        if self._cr == r:
            return self._cs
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
        self._cr = r
        self._cs = ok
        return ok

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

    def finish(self, t, typ):
        self.ev("finish typ=%d ore=(%d,%d)" % (typ, t["x"], t["y"]))
        self.queue_report(typ, t["x"], t["y"])
        self.finished.add(t["O"])
        if t.get("contest") and typ == comms.R_DONE:
            self.co_fin.add(t["O"])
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
            self.finish(t, comms.R_BLOCKED)

    def avoid_active(self, O, r):
        """chain.avoid on for ore O this round: the switch, a known core, O not the Voltium ore the core keeps open (O6),
        and at least one live enemy spike known (otherwise the plan is v12's)."""
        if not self.avoid_on or not self.head[2] or O == self.avoid_exempt:
            return False
        if self.mem.reach_r != r:
            self.mem.rebuild_reach(r, self.cfg["c3"]["age"])
        return bool(self.mem.reach)

    def avoid_close(self, t, O, path, r, why):
        """chain.avoid (5.1 item 3, 13.2 O5-O6): no chain to ore O outside spike reach. The core closes O (R_BLOCKED with
        the exposure in the status bits: reach tiles on the would-be chain and the ore) and links it to the spikes that
        block it (R_ESPIKE status AV_LINK, one per spike); it reopens O only when each of them was seen gone."""
        mem = self.mem
        reach = mem.reach
        tiles = set([O])
        if path:
            tiles.update(i for i, d in path)
        hit = [i for i in tiles if i in reach]
        W = self.W
        links = sorted(set(s for s in mem.live_spikes(r, self.cfg["c3"]["age"]) for h in hit
                           if abs(s % W - h % W) <= 1 and abs(s // W - h // W) <= 1 and s != h))
        expo = max(1, min(len(hit), comms.AV_EXPO_MAX))
        self.queue = [it for it in self.queue if not (it["typ"] == comms.R_BLOCKED and it["x"] == t["x"]
                                                       and it["y"] == t["y"])]
        self.queue.append({"typ": comms.R_BLOCKED, "x": t["x"], "y": t["y"], "sent": 0, "k": expo})
        for sp in links:
            self.queue.append({"typ": comms.R_ESPIKE, "x": sp % W, "y": sp // W, "sent": 0, "k": comms.AV_LINK})
        self.finished.add(O)
        self.av_fin[O] = False
        self.task = None
        self.path = None
        self.stats["avoid_closed"] = self.stats.get("avoid_closed", 0) + 1
        self.ev("avoid close ore=(%d,%d) %s expo=%d links=%s" % (t["x"], t["y"], why, expo,
                                                                 [(sp % W, sp // W) for sp in links]))

    def plan(self, ct, t, r):
        mem = self.mem
        O = t["O"]
        ec = self.cfg["econ"]
        has_h = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
        self.planning_volt = mem.env[O] == 4
        if self.script is not None and not t.get("noscript"):
            o = (O % self.W, O // self.W)
            ch = self.script["chains"].get(o)
            if ch is not None:
                t["jobs"] = [("c", y * self.W + x, d) for x, y, d in ch["conv"]] + ([] if has_h else [("h", O)])
                t["claim_only"] = True     # the downstream line may still be under construction by another builder
                if not t.get("joined"):
                    t["joined"] = True
                    self.queue.append({"typ": comms.R_JOINF if ch["fresh"] else comms.R_JOIN, "x": o[0], "y": o[1],
                                       "sent": 0, "k": ch["entr"]})
                return
            if o in self.script["extras"]:
                t["claim_only"] = True
                t["jobs"] = [] if has_h else [("h", O)]
                return
        if t.get("contest"):
            # v14 claim.contest (13.2 O3): the contested ore is a harvester-only task; its chain comes when the core reopens
            # it after my harvester stands. Not where an enemy conveyor touches the ore (R-HAR-04: it would take the stacks)
            if self.enemy_conv_beside(O):
                t["contest"] = False
                self.stats["contest_leak"] = self.stats.get("contest_leak", 0) + 1
            else:
                t["claim_only"] = True
                t["jobs"] = [] if has_h else [("h", O)]
                self.stats["contest_tasks"] = self.stats.get("contest_tasks", 0) + 1
                if self.logon:
                    self.ev("contest plan ore=(%d,%d) has_h=%d" % (t["x"], t["y"], 1 if has_h else 0))
                return
        conn = self.connected(r)
        for v, d in mem.nbrs(O):
            direct = False
            if mem.bkind[v] == K_CORE and mem.bteam[v] == 1:
                direct = True
            elif v in conn:
                qd = mem.bdir[v] - 1
                if qd >= 0 and mem.step(v, qd) != O and self.line_ok(v, r):
                    direct = True
            if direct:
                if not has_h and self.avoid_active(O, r) and O in mem.reach:
                    self.stats["avoid_refused"] = self.stats.get("avoid_refused", 0) + 1
                    self.avoid_close(t, O, None, r, "ore in reach (direct)")
                    return
                t["avoidable"] = True
                t["jobs"] = [] if has_h else [("h", O)]
                if not has_h and v in conn:
                    self.report_join(v, r, False, O)
                return
        goals = set(v for v, d in mem.nbrs(O) if mem.env[v] in (0, 1) and mem.bkind[v] == 0)
        sources = self.sources(conn, r)
        path = None
        if goals and sources:
            path = chain_bfs(mem, sources, goals, self.rng, self.cfg["rng"]["ties"])
        lim = ec["max_chain"]
        if mem.env[O] == 4:
            lim = min(lim, self.cfg["volt"]["max_chain"])
        core = self.core_xy()
        en = mem.enemy_guess(core)
        if not self.eco and core is not None and en is not None:
            ox = O % self.W
            oy = O // self.W
            if abs(ox - core[0]) + abs(oy - core[1]) > abs(ox - en[0]) + abs(oy - en[1]):
                lim = ec["max_chain_far"]
        if self.avoid_active(O, r):
            # v13 chain.avoid (5.1 items 2-3): the chain may not touch the reach of a known live enemy spike (a conveyor
            # there dies in 2 strikes, a harvester in 3: P9). When the v12 path touches it, look for one round it (other
            # entrances included: the sources are every entrance and joinable line); none within the limit: close the ore
            reach = mem.reach
            hit = O in reach or (path is not None and any(i in reach for i, d in path))
            if hit:
                self.stats["avoid_refused"] = self.stats.get("avoid_refused", 0) + 1
                p2 = None
                if O not in reach:
                    g2 = set(g for g in goals if g not in reach)
                    s2 = [sd for sd in sources if sd[0] not in reach]
                    if g2 and s2:
                        p2 = chain_bfs(mem, s2, g2, self.rng, self.cfg["rng"]["ties"], avoid=reach)
                if p2 is not None and len(p2) <= lim:
                    self.stats["avoid_rerouted"] = self.stats.get("avoid_rerouted", 0) + 1
                    self.ev("avoid reroute ore=(%d,%d) len %s -> %d" % (t["x"], t["y"], len(path) if path else None,
                                                                         len(p2)))
                    path = p2
                elif O in reach or (path is not None and len(path) <= lim):
                    self.avoid_close(t, O, path, r, "ore in reach" if O in reach else "no way round")
                    return
                # otherwise the v12 path is over the limit anyway: the v12 branch below (claim only or blocked); a
                # claim-only harvester stands outside reach here (O not in reach)
        t["avoidable"] = True
        if path is None or len(path) > lim:
            # a harvester without a chain only counts for the second tiebreak (R-TIE-02) and denies the ore; a
            # Voltium one gives no ammo, and titanium is short before the salvo, so only claim when rich
            if ec["far_ore"] == "claim_only" and mem.env[O] != 4 and ct.get_global_resources() >= ec["claim_only_min_ti"]:
                t["claim_only"] = True
                t["jobs"] = [] if has_h else [("h", O)]
            else:
                self.finish(t, comms.R_BLOCKED)
            return
        conv = [("c", i, d) for (i, d) in reversed(path)]  # receiver end first
        pm, pd = path[-1]
        nxt = mem.step(pm, pd)
        if nxt >= 0 and mem.bkind[nxt] == K_CORE:
            self.report_join(pm, r, True, O)
        elif nxt >= 0:
            self.report_join(nxt, r, False, O)
        mode = ec["build_order"]
        if mode == "claim_if_contested":
            core = self.core_xy()
            en = mem.enemy_guess(core)
            ox = O % self.W
            oy = O // self.W
            mode = "out"
            if en is not None and core is not None:
                dour = self.dist_core(O)
                dx = max(en[0] - ox, 0, ox - (en[0] + 1))
                dy = max(en[1] - oy, 0, oy - (en[1] + 1))
                if dx + dy <= dour:
                    mode = "claim_first"
        if self.claim_first and mode == "out" and self.posture_on():
            # v14 claim.first (5.2): the harvester first, then the chain from the ore back (R-HAR-03: a harvester with no
            # receiver loses nothing); an enemy conveyor beside the ore keeps "out" (R-HAR-04)
            if self.enemy_conv_beside(O):
                self.stats["first_leak"] = self.stats.get("first_leak", 0) + 1
            else:
                mode = "claim_first"
                self.stats["first_plans"] = self.stats.get("first_plans", 0) + 1
                dl(self.cfg, self.ct, "chain.plan", "claim_first", "claim", (O % self.W, O // self.W), self)
        hj = [] if has_h else [("h", O)]
        if mode == "claim_first":
            t["jobs"] = hj + list(reversed(conv))
        else:
            t["jobs"] = conv + hj
        if self.logon:
            self.ev("plan ore=(%d,%d) mode=%s jobs=%s" % (t["x"], t["y"], mode, [(j[0], j[1] % self.W, j[1] // self.W) for j in t["jobs"]]))

    def enemy_conv_beside(self, O):
        mem = self.mem
        return any(mem.bteam[v] == 2 and mem.bkind[v] == K_CONV for v, d in mem.nbrs(O))

    def job_done(self, j):
        mem = self.mem
        if j[0] == "c":
            i = j[1]
            return mem.bkind[i] == K_CONV and mem.bteam[i] == 1 and mem.bdir[i] == j[2] + 1
        return mem.bkind[j[1]] == K_HARV and mem.bteam[j[1]] == 1

    def pick_task(self):
        if self.num is None:
            self.task = None
            return None
        sc = self.script
        if sc is not None and sc.get("owners") and not self.eco_off:
            # a known economy map with owners: my next ore of the plan, at once (no round trip through the core)
            mem = self.mem
            for k, o in enumerate(sc["order"]):
                if sc["owners"][k] != self.num:
                    continue
                i = o[1] * self.W + o[0]
                if i in self.finished:
                    continue
                t = self.task
                if mem.bkind[i] == K_HARV and mem.bteam[i] == 1 and (t is None or t["O"] != i or not t["jobs"]):
                    self.finished.add(i)
                    self.queue_report(comms.R_DONE, o[0], o[1])
                    continue
                if t is not None and t["O"] == i:
                    return t
                self.path = None
                self.task = {"O": i, "x": o[0], "y": o[1], "jobs": None, "fails": 0, "replans": 0, "claim_only": False}
                return self.task
            self.task = None
            return None
        for k, (x, y, kind, state, asg) in enumerate(self.board):
            if state == comms.ST_CLAIMED and asg == self.num:
                i = y * self.W + x
                if self.contest_on and i in self.finished and i in self.co_fin and self.contest_k != k:
                    # claim.contest (13.2 O3): the core reopened the contested ore I claimed and gave it to me again: now
                    # its chain (an ordinary task; its second R_DONE must go out, so the first is forgotten). While the
                    # core still names this entry as the contested one it has not read my R_DONE yet: wait
                    self.finished.discard(i)
                    self.co_fin.discard(i)
                    self.queued.discard((comms.R_DONE, x, y))
                    self.queue = [it for it in self.queue if not (it["typ"] == comms.R_DONE and it["x"] == x
                                                                   and it["y"] == y)]
                    self.stats["contest_rechain"] = self.stats.get("contest_rechain", 0) + 1
                if i in self.finished and i in self.av_fin and (self.av_fin[i] or i == self.avoid_exempt):
                    # chain.avoid: an ore I closed, seen closed on the board, is claimed for me again: the core reopened
                    # it (its blocking spikes were seen gone, or it is the Voltium ore kept open)
                    self.finished.discard(i)
                    del self.av_fin[i]
                if i in self.finished:
                    continue
                t = self.task
                if t is not None and t["O"] == i:
                    return t
                self.path = None
                self.task = {"O": i, "x": x, "y": y, "jobs": None, "fails": 0, "replans": 0, "claim_only": False}
                if self.contest_on and self.contest_k == k and self.posture_on() and i not in self.co_fin:
                    self.task["contest"] = True
                return self.task
        self.task = None
        return None

    def do_task(self, ct, t, r):
        mem = self.mem
        O = t["O"]
        if mem.bteam[O] == 2 and mem.bkind[O] != 0:
            self.finish(t, comms.R_BLOCKED)
            return
        if mem.env[O] not in (0, 3, 4):
            self.finish(t, comms.R_BLOCKED)
            return
        if mem.bkind[O] != 0 and not (mem.bkind[O] == K_HARV and mem.bteam[O] == 1):
            self.finish(t, comms.R_BLOCKED)
            return
        if t["jobs"] is None:
            if ct.get_cpu_time_elapsed() > self.cfg["cpu"]["soft_us"]:
                return
            self.plan(ct, t, r)
            if self.task is None or t["jobs"] is None:
                return
        jobs = t["jobs"]
        while jobs and self.job_done(jobs[0]):
            jobs.pop(0)
        if not jobs:
            has_h = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
            if has_h and (t["claim_only"] or self.delivered(O, r)):
                self.finish(t, comms.R_DONE)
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
        job = jobs[0]
        tile = job[1]
        if t.get("avoidable") and self.avoid_active(O, r) and tile in mem.reach:
            # chain.avoid (5.1 item 5): a spike went up beside the next tile of my chain: plan again (not counted as a
            # failed replan; the new plan goes round it or closes the ore)
            self.stats["avoid_replan"] = self.stats.get("avoid_replan", 0) + 1
            self.ev("avoid replan ore=(%d,%d) tile=(%d,%d)" % (t["x"], t["y"], tile % self.W, tile // self.W))
            t["jobs"] = None
            self.path = None
            return
        k = mem.bkind[tile]
        e = mem.env[tile]
        if e == 2 or e == 5 or k != 0 or (job[0] == "c" and e in (3, 4)) or (job[0] == "h" and e in (1, 2, 5)):
            self.replan(t, "tile k=%d e=%d job=%s" % (k, e, job[0]))
            return
        stand = self.narrow(set(v for v, d in mem.nbrs(tile) if self.standable(v)))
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
        if not stand:
            self.replan(t, "nostand")
            return
        res = self.go(ct, stand, ("stand", tile))
        if res == "nopath":
            self.replan(t, "nopath")
            return
        if res != "here":
            return
        if job[0] == "c":
            cost = ct.get_conveyor_cost()
        else:
            cost = ct.get_harvester_cost()
        if ct.get_global_resources() < cost:
            return
        P = Position(tile % self.W, tile // self.W)
        if job[0] == "c":
            ok = ct.can_build_conveyor(P, DIRS[job[2]])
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
            else:
                ct.build_harvester(P)
                mem.set_building(tile, -1, K_HARV, 1, 0)
            self.did = True
            t["fails"] = 0
            t.setdefault("placed", set()).add(tile)     # line.duel3 reads the tiles my task has placed
        else:
            t["fails"] += 1
            if t["fails"] >= 3:
                t["fails"] = 0
                self.replan(t, "buildfail %s ti=%s botat=%s bld=%s env=%s" % (job, ct.get_global_resources(), ct.get_tile_builder_bot_id(P), ct.get_tile_building_id(P), ct.get_tile_env(P)))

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
        res = self.go(ct, {t}, ("x", t))
        if res == "blocked":
            self.expl_blk += 1
        if res == "nopath" or self.expl_blk >= 6:
            self.expl_blk = 0
            self.unreach.add(t)
            self.expl = None
        return True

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
        res = self.go(ct, goals, ("guard",))
        if res == "nopath":
            self.guard_retry = r + 20

    def emergency(self, ct):
        """Core healing (da-4 step 2): while the core is under alarm and hurt, builders within heal_radius go to the
        tiles beside the core and heal it (4 HP for 1 Ti, docs/florent-docs.md "Heal")."""
        dcfg = self.cfg["defense"]
        if not (self.head[5] and self.head[8] and dcfg["heal"]):
            return False
        c = self.core_xy()
        if c is None:
            return False
        pos = ct.get_position()
        W = self.W
        i = pos.y * W + pos.x
        if self.dist_core(i) > dcfg["heal_radius"]:
            return False
        fp = set(self.footprint())
        mem = self.mem
        here_ok = i not in mem.blocked or not any(v not in fp and v not in mem.blocked and self.standable(v)
                                                     for f in fp for v, d in mem.nbrs(f))
        for v, d in mem.nbrs(i):
            if v in fp and here_ok:
                P = Position(v % W, v // W)
                if ct.can_heal(P):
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
        res = self.go(ct, ring, ("ring",))
        return res != "nopath"

    def heal_adjacent(self, ct):
        pos = ct.get_position()
        for d in range(4):
            x = pos.x + DX[d]
            y = pos.y + DY[d]
            if 0 <= x < self.W and 0 <= y < self.H:
                P = Position(x, y)
                if ct.can_heal(P):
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
        res = self.go(ct, stand, ("sweep", t))
        if res == "nopath":
            self.sweep_t = None
            return False
        if res == "here":
            P = Position(t % W, t // W)
            if ct.can_fire(P):
                ct.fire(P)
                self.did = True
        return True

    def report_turrets(self):
        c = self.core_xy()
        for x, y, et in self.mem.new_eturrets:
            if c is not None and (x - c[0]) ** 2 + (y - c[1]) ** 2 > 100:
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
        bo = bool(self.cfg["c3"]["narrow"] and self.head[2] and not self.eco)
        if bo != self.mem.blocked_on:
            self.mem.blocked_on = bo
            self.mem.blocked_age = self.cfg["c3"]["age"]
            self.mem.danger_dirty = True
        if self.sched is not None and self.sched_ok and self.sched_core and self.num is not None:
            if self.sched_turn(ct, r):
                self.send_report(ct, r)
                return
            # the order broke: tell the core (R_REOPEN at 63,63) and play this and later rounds by the plan logic
            self.sched_ok = False
            self.queue.insert(0, {"typ": comms.R_REOPEN, "x": 63, "y": 63, "sent": 0})
            self.ev("schedule dropped at r=%d" % r)
        if self.avoid_on and not self.mem.reach_on:
            self.mem.reach_on = True
        ores, enemy = self.mem.sense(ct)
        self.enqueue_sensed(ores, enemy)
        if self.mem.spikes_gone:
            # chain.avoid (13.2 O5): anyone who sees a known enemy spike gone tells the core (it reopens the ores whose
            # blocking spikes are all gone)
            for sp in self.mem.spikes_gone:
                it = {"typ": comms.R_REOPEN, "x": sp % self.W, "y": sp // self.W, "sent": 0, "k": comms.AV_GONE}
                if not any(q["typ"] == it["typ"] and q["x"] == it["x"] and q["y"] == it["y"] and q.get("k") == it["k"]
                           for q in self.queue):
                    self.queue.append(it)
                self.ev("avoid spike gone (%d,%d)" % (sp % self.W, sp // self.W))
            self.mem.spikes_gone = []
        if self.mine_forget:
            for t in [t for t, rr in self.mine_forget.items() if r >= rr]:
                del self.mine_forget[t]
                if t in self.mem.mines:
                    self.mem.mines.discard(t)
                    self.path = None
        if self.mem.new_eturrets:
            self.report_turrets()
        if self.mem.blocked_on and self.mem.blocked and r - self.mem.blocked_r >= 10:
            old = self.mem.blocked
            self.mem.rebuild_blocked(r)          # reach of spikes not seen for a while lapses
            if self.mem.blocked != old:
                self.path = None
        if self.mem.danger_dirty:
            dc = self.cfg["defense"]
            self.mem.rebuild_danger(ct, dc["spike_cost"], dc["turret_line_cost"])
            self.path = None
        self.lost_now = self.mem.lost
        if self.mem.lost:
            if self.logon:
                self.ev("lost %s" % [(x[0], x[1], x[2] % self.W, x[2] // self.W) for x in self.mem.lost])
            self.mem.lost = []
        ctl = self.ctrl
        if self.num is not None and self.num in ctl["cull"] and self.idle_n >= self.cfg["bots"]["idle_rounds"] \
                and self.task is None:
            self.ev("cull")
            self.flush_log(ct, r)
            ct.self_destruct()
            return
        busy = True
        phase = self.head[6]
        in_squad = self.num is not None and (self.sq["mask"] >> self.num) & 1 and phase >= comms.PH_GO
        if self.ld_on and not in_squad and not self.eco:
            dec_line.builder_observe(self, ct, r)
        if in_squad and self.mem.eturrets:
            self.stats["def_squad"] = self.stats.get("def_squad", 0) + 1     # v12 diagnosis 1: defend not consulted
            if self.cfg["debug"]["defx"]:
                self.ev("defx squad - th=")
        if in_squad and self.squadc.turn(ct, r, phase, self.sq):
            pass
        elif not in_squad and defend.defend(self, ct, r):
            pass        # killing the turret that shoots the core comes before healing it (defend acts only when affordable)
        elif not in_squad and spikes.home_clear(self, ct, r):
            pass        # an enemy spike or mine at my chains or core: a spike of mine beside it (spike.home_clear)
        elif self.emergency(ct):
            if self.mem.eturrets and not in_squad:
                # v12 diagnosis 1: defend let the turn go and the core heal took it (P11: "healed the core instead")
                self.stats["def_then_heal"] = self.stats.get("def_then_heal", 0) + 1
                if self.cfg["debug"]["defx"]:
                    self.ev("defx then_heal - th=")
        elif self.ld_on and not in_squad and not self.eco and dec_line.builder_respond(self, ct, r):
            pass        # v10: answer the home alert (heal / rebuild / duel / ring), after core healing
        else:
            used = False
            if self.num is not None and self.num in ctl["pulsers"]:
                used = self.pulse(ct, r, ctl["pulsers"].index(self.num), ctl["pulse_on"])
            else:
                self.pulse_h = None
            if not used and ctl["tiebreak"]:
                used = self.tiebreak(ct)
            if not used:
                t = self.pick_task()
                if t is not None:
                    self.do_task(ct, t, r)
                elif self.script is not None or not self.explore(ct):
                    busy = False
                    if self.raider and not self.eco and spikes.raid(self, ct, r):
                        busy = True             # raid.dry: only on this branch (no task, nothing to explore: 13.2 O12)
                    elif spikes.forward(self, ct, r):
                        busy = True             # spike.forward
                    elif self.sweep(ct, r):
                        busy = True
                    elif not self.eco:
                        self.guard(ct, r)
        if self.raider and (self.task is not None or self.ld is not None) and \
                (self.raid_t is not None or self.raid_g is not None):
            # raid.dry (5.2 item 6, 13.2 O2): a home task or alert comes first; the raid stops this round
            self.stats["raid_task_stop"] = self.stats.get("raid_task_stop", 0) + 1
            self.ev("raid stop task=%s ld=%s" % (self.task is not None, self.ld is not None))
            self.raid_t = None
            self.raid_g = None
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
        self.send_report(ct, r)
        self.flush_log(ct, r)

    def flush_log(self, ct, r):
        if self.logon and self.events:
            p = ct.get_position()
            print("V3LOG r=%d id=%d num=%s pos=(%d,%d) %s" % (r, ct.get_id(), self.num, p.x, p.y, "; ".join(self.events)),
                  file=sys.stderr)
            self.events = []
