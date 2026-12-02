"""Fast economy model of one team on a race map (docs/build-own-econ-plan-2026-12-02.md, 2절).

It plays a race_sched seat order (spawns, deaths, ops) the way bots/v15/race_sched.py does and the engine rules as the
register states them, with no enemy:
- turn order: the core first, then the builders in spawn order (doc:870); a builder spawned in round r first runs in r+1
  (R-CORE-03); one move or one action per round (R-ACT-01); destroy is free, takes no action and removes its scale share
  at once (R-DES-01); self-destruct removes +20 at once (R-SCALE-06).
- cost = floor(base x scale / 100), scale = 100 + 1 per conveyor / splitter / barrier / mine, 5 per harvester,
  20 per builder (R-SCALE-01, doc:1334); start 500 Ti; passive +10 at the end of rounds 3, 7, 11, ... (R-PASS-01).
- after all units: resources move (distribute). A harvester outputs on the round it is built and then every 4 rounds,
  to the least recently used accepting neighbour; with none it waits and loses nothing (R-HAR-02/03/04). A conveyor
  passes its stack one tile a round to the tile it faces (a conveyor that does not face back, a splitter whose back it
  is, or the core); a splitter passes to the least recently used of its front and two sides; a stack moves at most once
  a round; a tile whose stack leaves this round can take a new one in the same round (seen in replays).
Validated against engine replays by validate.py (exact per-round match is the target; the report says how far it is).
"""
from board import N4, DIRS, TI, VOLT

SHARE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "builder": 20,
         "launcher": 10, "spike": 10, "gunner": 20, "sentinel": 20}
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "builder": 30,
        "launcher": 20, "spike": 20, "gunner": 20, "sentinel": 30}
STUCK = 25
END_R = 990
PASSABLE = ("conveyor", "splitter")
ORDER = ("north", "east", "south", "west")


def expand(ops):
    out = []
    for a in ops:
        if a[0] == "p":
            for r in range(a[1], a[2] + 1):
                out.append(("d", r, a[3], a[4]))
                out.append(("b", r, "harvester", a[3], a[4], None))
        else:
            out.append(tuple(a))
    return out


class Bld:
    __slots__ = ("kind", "dir", "stack", "lru", "due", "born", "bid", "lin")

    def __init__(self, kind, d, r, bid):
        self.kind, self.dir, self.stack, self.lru, self.due, self.born, self.bid = kind, d, None, {}, r, r, bid
        self.lin = {}   # input side -> last round a stack came in from it (receiver round robin)


class Bot:
    __slots__ = ("k", "pos", "ops", "i", "stuck", "death", "alive", "born")

    def __init__(self, k, pos, ops, death, r):
        self.k, self.pos, self.ops, self.i, self.stuck, self.death, self.alive, self.born = k, pos, ops, 0, 0, death, True, r


class Sim:
    def __init__(self, board, core, seat, rounds=1000, trace=False, die_now=True):
        self.b = board
        self.core = tuple(core)
        self.foot = board.foot(core)
        self.seat = seat
        self.R = rounds
        self.ti = 500
        self.col = 0
        self.scale = 100
        self.bld = {}
        self.bots = []
        self.next_spawn = 0
        self.nid = 0
        self.trace = trace
        self.log = []           # per round (ti, collected, harvesters)
        self.moves = []         # per round list of (from, to) when trace
        self.die_now = die_now
        self._dep = None
        self.arrived = set()
        self.exec = {}          # (builder k, op index) -> round the op was done
        self.stuck_max = STUCK
        self.pulled = set()
        self.due = set()
        self.events = []        # (round, what) build / skip notes

    # ---- costs -----------------------------------------------------------------------------------------------------
    def cost(self, kind):
        return BASE[kind] * self.scale // 100

    def occupied_by_bot(self, t):
        return any(bt.alive and bt.pos == t for bt in self.bots)

    def passable(self, t):
        if not self.b.open(*t) or t in self.foot:
            return False
        bd = self.bld.get(t)
        if bd is not None and bd.kind not in PASSABLE:
            return False
        return not self.occupied_by_bot(t)

    def can_build(self, bot, kind, t):
        x, y = t
        if abs(bot.pos[0] - x) + abs(bot.pos[1] - y) != 1:
            return False
        if not self.b.open(x, y) or t in self.foot or t in self.bld:
            return False
        if kind == "harvester" and self.b.terrain(x, y) not in (TI, VOLT):
            return False
        if kind != "conveyor" and self.occupied_by_bot(t):
            return False
        return self.ti >= self.cost(kind)

    def build(self, kind, t, d, r):
        self.ti -= self.cost(kind)
        self.nid += 1
        self.bld[t] = Bld(kind, d, r, self.nid)
        self.scale += SHARE[kind]
        if kind in PASSABLE:
            self._dep = None

    def destroy(self, t):
        bd = self.bld.pop(t, None)
        if bd is not None:
            self.scale -= SHARE[bd.kind]
            if bd.kind in PASSABLE:
                self._dep = None

    # ---- units -----------------------------------------------------------------------------------------------------
    def core_turn(self, r):
        sp = self.seat["spawns"]
        if self.next_spawn < len(sp) and sp[self.next_spawn][0] <= r:
            _, x, y = sp[self.next_spawn]
            t = (x, y)
            if self.passable(t) and self.ti >= self.cost("builder"):
                self.ti -= self.cost("builder")
                self.scale += SHARE["builder"]
                k = self.next_spawn
                self.bots.append(Bot(k, t, expand(self.seat["ops"].get(k, [])), self.seat["deaths"][k], r))
                self.next_spawn += 1

    def die(self, bot):
        bot.alive = False
        self.scale -= SHARE["builder"]

    def bot_turn(self, bot, r):
        ops = bot.ops
        n = len(ops)
        if bot.i >= n:
            if bot.death is not None and r >= bot.death:
                self.die(bot)
                return
            if r >= END_R:
                x, y = bot.pos
                for dx, dy in N4:
                    t = (x + dx, y + dy)
                    if self.b.inside(*t) and self.can_build(bot, "harvester", t):
                        self.build("harvester", t, None, r)
                        self.events.append((r, "end-harvester", t))
                        break
            return
        acted = False
        while bot.i < n and ops[bot.i][1] <= r:
            a = ops[bot.i]
            op = a[0]
            ok = False
            if op == "d":
                t = (a[2], a[3])
                if abs(bot.pos[0] - t[0]) + abs(bot.pos[1] - t[1]) == 1 and t in self.bld:
                    self.destroy(t)
                    ok = True
                elif t not in self.bld:
                    ok = True
            elif acted:
                break
            elif op == "q":
                if r > a[2]:
                    ok = True
                else:
                    t = (a[3], a[4])
                    if self.ti >= self.cost("harvester") + a[5]:
                        bd = self.bld.get(t)
                        if bd is not None and bd.kind == "harvester" and abs(bot.pos[0] - t[0]) + abs(bot.pos[1] - t[1]) == 1:
                            self.destroy(t)
                        if t not in self.bld and self.can_build(bot, "harvester", t):
                            self.build("harvester", t, None, r)
                    break
            elif op == "m":
                t = (a[2], a[3])
                if bot.pos == t:
                    ok = True
                elif abs(bot.pos[0] - t[0]) + abs(bot.pos[1] - t[1]) == 1 and self.passable(t):
                    bot.pos = t
                    ok = acted = True
            else:
                t = (a[3], a[4])
                kind = a[2]
                if self.can_build(bot, kind, t):
                    self.build(kind, t, a[5], r)
                    ok = acted = True
            if ok:
                self.exec[(bot.k, bot.i)] = r
                bot.i += 1
                bot.stuck = 0
                continue
            bot.stuck += 1
            if bot.stuck > self.stuck_max:
                self.events.append((r, "skip", bot.k, ops[bot.i]))
                bot.i += 1
                bot.stuck = 0
            break
        if bot.i >= n and bot.death is not None and r >= bot.death and self.die_now:
            self.die(bot)

    # ---- resources -------------------------------------------------------------------------------------------------
    def accepts(self, src, t, moved_out):
        """Can the building on t (or the core) take a stack from tile src this round?"""
        if t in self.foot:
            return True
        bd = self.bld.get(t)
        if bd is None:
            return False
        if bd.kind == "conveyor":
            dx, dy = DIRS[bd.dir]
            if (t[0] + dx, t[1] + dy) == src:
                return False
        elif bd.kind == "splitter":
            dx, dy = DIRS[bd.dir]
            if (t[0] - dx, t[1] - dy) != src:
                return False
        else:
            return False
        return bd.stack is None or t in moved_out

    def outs_of(self, t, bd):
        if bd.kind == "conveyor":
            dx, dy = DIRS[bd.dir]
            return [(t[0] + dx, t[1] + dy)]
        d = bd.dir
        i = ORDER.index(d)
        res = []
        for dd in (ORDER[i], ORDER[(i - 1) % 4], ORDER[(i + 1) % 4]):
            dx, dy = DIRS[dd]
            res.append((t[0] + dx, t[1] + dy))
        return res

    def _depths(self):
        """Steps from each conveyor / splitter to the core along accepting outputs (sinks first); None = no way."""
        if self._dep is not None:
            return self._dep
        dep = {}
        pre = {}
        for t, bd in self.bld.items():
            if bd.kind in PASSABLE:
                for o in self.outs_of(t, bd):
                    pre.setdefault(o, []).append(t)
        frontier = []
        for t, bd in self.bld.items():
            if bd.kind in PASSABLE and any(o in self.foot for o in self.outs_of(t, bd)):
                dep[t] = 0
                frontier.append(t)
        while frontier:
            nxt = []
            for o in frontier:
                for t in pre.get(o, ()):
                    if t not in dep and self._takes(t, o):
                        dep[t] = dep[o] + 1
                        nxt.append(t)
            frontier = nxt
        self._dep = dep
        return dep

    def _takes(self, src, t):
        """The building on t takes stacks from tile src (direction rule only)."""
        if t in self.foot:
            return True
        bd = self.bld.get(t)
        if bd is None:
            return False
        if bd.kind == "conveyor":
            dx, dy = DIRS[bd.dir]
            return (t[0] + dx, t[1] + dy) != src
        if bd.kind == "splitter":
            dx, dy = DIRS[bd.dir]
            return (t[0] - dx, t[1] - dy) == src
        return False

    def _free(self, src, t):
        if t in self.foot:
            return True
        bd = self.bld.get(t)
        return bd is not None and bd.stack is None and self._takes(src, t)

    def _put(self, src, o, stack, r, moves):
        if o in self.foot:
            self.col += 10
            self.ti += 10
        else:
            self.bld[o].stack = stack
            self.arrived.add(o)
        moves.append((src, o))

    def _harv_out(self, h, r, moves, only=None):
        """Due harvester on h outputs to its least recently used free receiver (when ONLY is given: only if that is
        ONLY). True when it output."""
        bd = self.bld[h]
        cand = [o for o in ((h[0] + dx, h[1] + dy) for dx, dy in N4) if self._free(h, o)]
        if not cand:
            return False
        cand.sort(key=lambda o: (bd.lru.get(o, -1), ORDER.index(self._dname(h, o))))
        o = cand[0]
        if only is not None and o != only:
            return False
        bd.lru[o] = r
        bd.due = r + 4
        self._put(h, o, ("h", h, r), r, moves)
        return True

    @staticmethod
    def _dname(a, b):
        d = (b[0] - a[0], b[1] - a[1])
        return {(0, -1): "north", (1, 0): "east", (0, 1): "south", (-1, 0): "west"}[d]

    def distribute_push(self, r):
        """Sinks first: a conveyor / splitter passes its stack on, then a due harvester beside it may fill it (a
        harvester wins a freed tile over the conveyor behind it, replay r75 / r79 of TF's varanger order); then the
        harvesters left output to any free receiver."""
        moves = []
        self.arrived = set()
        dep = self._depths()
        tiles = [t for t, bd in self.bld.items() if bd.kind in PASSABLE]
        tiles.sort(key=lambda t: (dep.get(t, 10 ** 6), t))
        due = {t for t, bd in self.bld.items() if bd.kind == "harvester" and bd.due <= r}
        hnear = {}
        for h in due:
            for dx, dy in N4:
                hnear.setdefault((h[0] + dx, h[1] + dy), []).append(h)
        done = set()

        def resolve(t):
            done.add(t)
            bd = self.bld[t]
            if bd.stack is not None and t not in self.arrived:
                outs = self.outs_of(t, bd)
                for o in outs:      # a stack moves into a tile whose own stack moves on first (chains pipeline)
                    ob = self.bld.get(o)
                    if ob is not None and ob.kind in PASSABLE and o not in done and ob.stack is not None and self._takes(t, o):
                        resolve(o)
                cand = [o for o in outs if self._free(t, o)]
                if cand:
                    if bd.kind == "splitter":
                        cand.sort(key=lambda o: (bd.lru.get(o, -1), ORDER.index(self._dname(t, o))))
                    o = cand[0]
                    st = bd.stack
                    bd.stack = None
                    bd.lru[o] = r
                    self._put(t, o, st, r, moves)
            if bd.stack is None and t in hnear:
                for h in sorted(hnear[t], key=lambda h: self.bld[h].bid):
                    if h in due and self._harv_out(h, r, moves, only=t):
                        due.discard(h)
                        break

        for t in tiles:
            if t not in done:
                resolve(t)
        for h in sorted(due, key=lambda h: self.bld[h].bid):
            self._harv_out(h, r, moves)
        if self.trace:
            self.moves.append(moves)

    SPLIT_TIE = (1, 0, 3)   # ties among unused splitter outputs: right of the facing, the facing, then left (r95)

    def _tie(self, s, bd, o):
        dn = ORDER.index(self._dname(s, o))
        if bd.kind == "splitter":
            f = ORDER.index(bd.dir)
            return self.SPLIT_TIE.index((dn - f) % 4)
        return dn

    # The resource phase (after all units). Replay-checked rules (TF / own varanger orders):
    # - the core takes a stack from every conveyor / splitter facing it (and from a harvester beside it);
    # - a freed or empty tile takes one stack a round, from the least recently used input side that offers one; a
    #   conveyor offers to the tile it faces, a splitter to its least recently used free output, a due harvester to its
    #   least recently used receiver among those empty at the start of the round or freed this round (found by playing
    #   the round again until the harvesters' choices hold: replay r13 / r35 / r75 / r79);
    # - a tile that took a stack does not pass it on in the same round.
    def _t_free(self, src, t, st):
        if t in self.foot:
            return True
        bd = self.bld.get(t)
        return bd is not None and st.get(t) is None and self._takes(src, t)

    def _transport(self, r, pref, due):
        st = {t: bd.stack for t, bd in self.bld.items() if bd.kind in PASSABLE}
        moves, arrived, pulled, vacated = [], set(), set(), set()
        lru, lin = {}, {}
        outh = {}
        delivered = [0]

        def offers(t):
            out = []
            for dx, dy in N4:
                sd = (t[0] + dx, t[1] + dy)
                bd = self.bld.get(sd)
                if bd is None or not self._takes(sd, t):
                    continue
                if bd.kind == "harvester":
                    if sd in due and sd not in outh and pref.get(sd) == t:
                        out.append(sd)
                elif bd.kind in PASSABLE:
                    if st.get(sd) is None or sd in arrived:
                        continue
                    if bd.kind == "conveyor":
                        if self.outs_of(sd, bd)[0] == t:
                            out.append(sd)
                    else:
                        cand = [o for o in self.outs_of(sd, bd) if self._t_free(sd, o, st)]
                        cand.sort(key=lambda o: (lru.get((sd, o), bd.lru.get(o, -1)), self._tie(sd, bd, o)))
                        if cand and cand[0] == t:
                            out.append(sd)
            return out

        def pull(t):
            while True:
                if t in pulled:
                    return
                pulled.add(t)
                bd = self.bld[t]
                of = offers(t)
                if not of:
                    return
                of.sort(key=lambda sd: (lin.get((t, sd), bd.lin.get(sd, -1)), ORDER.index(self._dname(t, sd))))
                sd = of[0]
                lin[(t, sd)] = r
                arrived.add(t)
                moves.append((sd, t))
                if self.bld[sd].kind == "harvester":
                    outh[sd] = t
                    st[t] = ("h", sd, r)
                    return
                lru[(sd, t)] = r
                st[t] = st[sd]
                st[sd] = None
                vacated.add(sd)
                t = sd

        for t, bd in sorted(self.bld.items(), key=lambda kv: kv[1].bid):
            if bd.kind in PASSABLE and st.get(t) is not None and t not in arrived:
                outs = self.outs_of(t, bd)
                if bd.kind == "splitter":
                    cand = [o for o in outs if self._t_free(t, o, st)]
                    cand.sort(key=lambda o: (lru.get((t, o), bd.lru.get(o, -1)), self._tie(t, bd, o)))
                    cand = cand[:1] if cand and cand[0] in self.foot else []
                else:
                    cand = [o for o in outs if o in self.foot]
                if cand:
                    lru[(t, cand[0])] = r
                    st[t] = None
                    vacated.add(t)
                    delivered[0] += 1
                    moves.append((t, cand[0]))
                    pull(t)
            elif bd.kind == "harvester" and t in due and pref.get(t) in self.foot:
                outh[t] = pref[t]
                delivered[0] += 1
                moves.append((t, pref[t]))
        dep = self._depths()
        tiles = [t for t, bd in self.bld.items() if bd.kind in PASSABLE]
        tiles.sort(key=lambda t: (dep.get(t, 10 ** 6), t))
        for t in tiles:
            if t not in pulled and st.get(t) is None:
                pull(t)
        return st, moves, vacated, lru, lin, delivered[0], outh

    def distribute(self, r):
        due = {t for t, bd in self.bld.items() if bd.kind == "harvester" and bd.due <= r}
        start_empty = {t for t, bd in self.bld.items() if bd.kind in PASSABLE and bd.stack is None}
        vacated = set()
        pref = None
        res = None
        for _ in range(8):
            newpref = {}
            for h in due:
                bd = self.bld[h]
                cand = []
                for dx, dy in N4:
                    o = (h[0] + dx, h[1] + dy)
                    if o in self.foot:
                        cand.append(o)
                    elif (o in self.bld and self.bld[o].kind in PASSABLE and self._takes(h, o)
                          and (o in start_empty or o in vacated)):
                        cand.append(o)
                if cand:
                    cand.sort(key=lambda o: (bd.lru.get(o, -1), ORDER.index(self._dname(h, o))))
                    newpref[h] = cand[0]
            if newpref == pref:
                break
            pref = newpref
            res = self._transport(r, pref, due)
            vacated = vacated | res[2]
        st, moves, _vac, lru, lin, delivered, outh = res
        for t, bd in self.bld.items():
            if bd.kind in PASSABLE:
                bd.stack = st.get(t)
        for (a, o), rr in lru.items():
            self.bld[a].lru[o] = rr
        for (t, sd), rr in lin.items():
            self.bld[t].lin[sd] = rr
        self.col += 10 * delivered
        self.ti += 10 * delivered
        for h, o in outh.items():
            bd = self.bld[h]
            bd.lru[o] = r
            bd.due = r + 4
        if self.trace:
            self.moves.append(moves)

    def run(self):
        for r in range(self.R):
            self.core_turn(r)
            for bot in list(self.bots):
                if bot.alive and bot.born < r:
                    self.bot_turn(bot, r)
            self.distribute(r)
            if r % 4 == 3:
                self.ti += 10
            nh = sum(1 for bd in self.bld.values() if bd.kind == "harvester")
            self.log.append((self.col, nh, self.ti))
        return self.log[-1]
