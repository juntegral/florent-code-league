"""The builder bot: board reading, ore chains, exploration, core defence, reports."""
import random
import sys

from fcode import Position

import comms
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
        self.head = (0, 0, 0, 0, 0, 0, 0)
        self.enemy = (0, 0, 0, 0, 0, 0)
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
        self.head = comms.unpack_head(ct.read_store(comms.S_HEAD))
        self.enemy = comms.unpack_enemy(ct.read_store(comms.S_ENEMY))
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
        for s in range(comms.S_BOARD, comms.S_BOARD + comms.N_BOARD // 2):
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
        return False

    def send_report(self, ct, r):
        if self.num is None or not self.queue:
            return
        keep = [it for it in self.queue if it["sent"] < 3 and not self.effect(it)]
        self.queue = keep
        if not keep:
            return
        P = max(1, (self.head[4] + 1) // 2)
        if r % P != (self.num // 2) % P:
            return
        it = min(keep, key=lambda q: q["sent"])
        ct.write_store(comms.S_REP[self.num & 1], comms.pack_report(it["x"], it["y"], it["typ"], self.num, r & 1023))
        it["sent"] += 1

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
        if ct.can_move(d0):
            ct.move(d0)
            self.did = True
            return "moved"
        for d in DIRS:
            nx = pos.x + DX[DIRS.index(d)]
            ny = pos.y + DY[DIRS.index(d)]
            if abs(nx - gx) + abs(ny - gy) < bd and ct.can_move(d):
                ct.move(d)
                self.did = True
                return "moved"
        return "blocked"

    def go(self, ct, goals, key):
        """Walk toward the nearest tile of goals. Returns here / moved / wait / blocked / nopath."""
        mem = self.mem
        W = self.W
        r = ct.get_current_round()
        pos = ct.get_position()
        i = pos.y * W + pos.x
        if i in goals:
            return "here"
        path = self.path
        if self.path_key != key or not path or self.path_age >= 8 or mem.dir_between(i, path[0]) < 0:
            if ct.get_cpu_time_elapsed() > self.cfg["cpu"]["soft_us"]:
                return self.go_simple(ct, goals)
            tmp = set()
            if self.tmpb:
                self.tmpb = {k: v for k, v in self.tmpb.items() if v > r}
                tmp = set(self.tmpb)
            path = walk_bfs(mem, i, goals, tmp)
            self.path_key = key
            self.path_age = 0
            if path is None:
                self.path = None
                return "nopath"
            self.path = path
        nxt = path[0]
        d = mem.dir_between(i, nxt)
        if ct.can_move(DIRS[d]):
            ct.move(DIRS[d])
            path.pop(0)
            self.path_age += 1
            self.did = True
            return "moved"
        if ct.get_move_cooldown() > 0:
            return "wait"
        self.tmpb[nxt] = r + 3
        self.path = None
        return "blocked"

    def standable(self, v):
        mem = self.mem
        e = mem.env[v]
        if e == 2 or e == 5:
            return False
        k = mem.bkind[v]
        return k == 0 or k == K_CONV or k == K_SPLIT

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

    def sources(self, conn):
        mem = self.mem
        out = []
        fp = self.footprint()
        fps = set(fp)
        for f in fp:
            for v, d in mem.nbrs(f):
                if v not in fps:
                    out.append((v, (d + 2) % 4))
        for q in conn:
            qd = mem.bdir[q] - 1
            for v, d in mem.nbrs(q):
                if d != qd:
                    out.append((v, (d + 2) % 4))
        return out

    def finish(self, t, typ):
        self.ev("finish typ=%d ore=(%d,%d)" % (typ, t["x"], t["y"]))
        self.queue_report(typ, t["x"], t["y"])
        self.finished.add(t["O"])
        self.task = None
        self.path = None

    def replan(self, t, why=""):
        self.ev("replan #%d ore=(%d,%d) %s" % (t["replans"] + 1, t["x"], t["y"], why))
        t["jobs"] = None
        t["replans"] += 1
        self.path = None
        if t["replans"] > 5:
            self.finish(t, comms.R_BLOCKED)

    def plan(self, ct, t, r):
        mem = self.mem
        O = t["O"]
        ec = self.cfg["econ"]
        has_h = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
        conn = self.connected(r)
        for v, d in mem.nbrs(O):
            direct = False
            if mem.bkind[v] == K_CORE and mem.bteam[v] == 1:
                direct = True
            elif v in conn:
                qd = mem.bdir[v] - 1
                if qd >= 0 and mem.step(v, qd) != O:
                    direct = True
            if direct:
                t["jobs"] = [] if has_h else [("h", O)]
                return
        goals = set(v for v, d in mem.nbrs(O) if mem.env[v] in (0, 1) and mem.bkind[v] == 0)
        sources = self.sources(conn)
        path = None
        if goals and sources:
            path = chain_bfs(mem, sources, goals, self.rng, self.cfg["rng"]["ties"])
        if path is None or len(path) > ec["max_chain"]:
            if ec["far_ore"] == "claim_only":
                t["claim_only"] = True
                t["jobs"] = [] if has_h else [("h", O)]
            else:
                self.finish(t, comms.R_BLOCKED)
            return
        conv = [("c", i, d) for (i, d) in reversed(path)]  # receiver end first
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
        hj = [] if has_h else [("h", O)]
        if mode == "claim_first":
            t["jobs"] = hj + list(reversed(conv))
        else:
            t["jobs"] = conv + hj
        if self.logon:
            self.ev("plan ore=(%d,%d) mode=%s jobs=%s" % (t["x"], t["y"], mode, [(j[0], j[1] % self.W, j[1] // self.W) for j in t["jobs"]]))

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
        for (x, y, kind, state, asg) in self.board:
            if state == comms.ST_CLAIMED and asg == self.num:
                i = y * self.W + x
                if i in self.finished:
                    continue
                t = self.task
                if t is not None and t["O"] == i:
                    return t
                self.path = None
                self.task = {"O": i, "x": x, "y": y, "jobs": None, "fails": 0, "replans": 0, "claim_only": False}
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
        job = jobs[0]
        tile = job[1]
        k = mem.bkind[tile]
        e = mem.env[tile]
        if e == 2 or e == 5 or k != 0 or (job[0] == "c" and e in (3, 4)) or (job[0] == "h" and e in (1, 2, 5)):
            self.replan(t, "tile k=%d e=%d job=%s" % (k, e, job[0]))
            return
        stand = set(v for v, d in mem.nbrs(tile) if self.standable(v))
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
        if ok:
            if job[0] == "c":
                ct.build_conveyor(P, DIRS[job[2]])
                mem.set_building(tile, -1, K_CONV, 1, job[2] + 1)
            else:
                ct.build_harvester(P)
                mem.set_building(tile, -1, K_HARV, 1, 0)
            self.did = True
            t["fails"] = 0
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
        if t is None:
            return False
        res = self.go(ct, {t}, ("x", t))
        if res == "nopath":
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
        goals = set(p for p in self.guard_pts if mem.env[p] == 1 and mem.bkind[p] == 0)
        if not goals:
            return
        res = self.go(ct, goals, ("guard",))
        if res == "nopath":
            self.guard_pts = []

    def retake(self, ct, r):
        """late.mode=retake: break an enemy titanium harvester, then build our own on its ore.
        Returns True when it used this turn (moving, hitting or building)."""
        mem = self.mem
        W = self.W
        pos = ct.get_position()
        me = pos.y * W + pos.x
        tgt = None
        bd = 10 ** 9
        for i in range(mem.N):
            if mem.env[i] != 3:
                continue
            free = mem.bkind[i] == 0
            if not (free or (mem.bkind[i] == K_HARV and mem.bteam[i] == 2)):
                continue
            if self.cfg_enemy_side(i) is not True:
                continue
            d = abs(i % W - pos.x) + abs(i // W - pos.y)
            if d < bd:
                bd = d
                tgt = i
        if tgt is None:
            return False
        if mem.bkind[tgt] == 0:
            P = Position(tgt % W, tgt // W)
            if abs(tgt % W - pos.x) + abs(tgt // W - pos.y) == 1:
                if ct.can_build_harvester(P):
                    ct.build_harvester(P)
                    mem.set_building(tgt, -1, K_HARV, 1, 0)
                    self.did = True
                return True
        else:
            for v, d in mem.nbrs(me):
                if v == tgt:
                    P = Position(tgt % W, tgt // W)
                    if ct.can_fire(P):
                        ct.fire(P)
                        self.did = True
                    return True
        stand = set(v for v, d in mem.nbrs(tgt) if self.standable(v))
        if not stand:
            return False
        res = self.go(ct, stand, ("retake", tgt))
        return res in ("moved", "here", "wait")

    def cfg_enemy_side(self, i):
        """True when ore tile i is nearer the enemy core than ours (the only ones worth retaking)."""
        core = self.core_xy()
        en = self.mem.enemy_guess(core)
        if core is None or en is None:
            return None
        x = i % self.W
        y = i // self.W
        return abs(x - en[0]) + abs(y - en[1]) < abs(x - core[0]) + abs(y - core[1])

    def emergency(self, ct):
        dcfg = self.cfg["defense"]
        if not (self.head[5] and dcfg["heal_core"]):
            return False
        c = self.core_xy()
        if c is None:
            return False
        pos = ct.get_position()
        W = self.W
        i = pos.y * W + pos.x
        if self.dist_core(i) > dcfg["respond_dist"]:
            return False
        fp = set(self.footprint())
        mem = self.mem
        for v, d in mem.nbrs(i):
            if v in fp:
                P = Position(v % W, v // W)
                if ct.can_heal(P):
                    ct.heal(P)
                    self.did = True
                    return True
        for v, d in mem.nbrs(i):
            if v in fp:
                return True  # beside the core with nothing to heal: stay
        ring = set()
        for f in fp:
            for v, d in mem.nbrs(f):
                if v not in fp and mem.env[v] == 1 and mem.bkind[v] == 0:
                    ring.add(v)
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

    # ------------------------------------------------------------ turn
    def turn(self, ct):
        r = ct.get_current_round()
        self.did = False
        self.read_comms(ct)
        ores, enemy = self.mem.sense(ct)
        self.enqueue_sensed(ores, enemy)
        if self.mem.lost:
            if self.logon:
                self.ev("lost %s" % [(x[0], x[1], x[2] % self.W, x[2] // self.W) for x in self.mem.lost])
            self.mem.lost = []
        if not self.emergency(ct):
            t = self.pick_task()
            if t is not None:
                self.do_task(ct, t, r)
            else:
                if not self.explore(ct):
                    if self.cfg["late"]["mode"] == "retake" and self.retake(ct, r):
                        pass
                    else:
                        self.guard(ct, r)
        if not self.did:
            self.heal_adjacent(ct)
        self.send_report(ct, r)
        if self.logon:
            if self.events:
                p = ct.get_position()
                print("V1LOG r=%d id=%d num=%s pos=(%d,%d) %s" % (r, ct.get_id(), self.num, p.x, p.y, "; ".join(self.events)), file=sys.stderr)
                self.events = []
