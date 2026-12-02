"""reconnect (v135, docs/build-v135-relink-2026-12-02.md): an abandoned harvester's line is re-laid before the home-guard
branches, and my home spikes never shut a builder's walk.

reconnect.on = (D, left, free) — Builder.turn branch "reconnect", after defend / emergency (core heal), before rmine /
  icpt / sidespike / zguard / land / ring / antilau / deny / choke / snatch / unspike / ld / raid. My task of this round
  (dec_claim.pick_task: the ore the core gave me on the board) is done here when
    - a titanium harvester of mine stands on its ore (my map) and that harvester was not built by this task (it stood
      before: a cut line the core reopened, or a harvester whose chain was never finished),
    - it does not deliver (Builder.delivered_on over my connected set),
    - the ore is within Chebyshev D of my core block, and at least `left` rounds remain.
  free = 1: the task's builds keep no R* (world_econ.b_reserve) while promoted.
  Marks (debug.mark): DL line.reconnect take (first promoted turn on an ore), done (the ore delivers again; chosen
  "after=<rounds since take>").
  Why (server games v90+ against the top five, experiments/2026-12-02-v135-relink): in our losses a cut titanium ore is
  back after a median 237 rounds and 36% come back by r500 (the opponents in the same games: 58 rounds, 96%); the local
  diagnosis games show the reopened task assigned but its builder's turns taken by unspike / defend for 100+ rounds and
  its conveyors held for R* (bank_hold).

reconnect.seal = R (0 = off) — a spike spot of unspike, the duel (dec_line) or side.spike within Chebyshev R of my core
  block is refused when the spike there would cut the walk between its orthogonal neighbours (a bounded search around
  the tile finds no way round). Mark: DL line.reconnect seal (once per tile).
  Why: in 24 of 134 server losses (dovre B 9 of 14) my own buildings, mostly spikes, shut every builder of mine out of
  my core's area for a while (seal.py); in the dovre B diagnosis game four spikes of unspike sealed the core from r300 to
  the end and three harvesters stayed cut for 860 rounds (replan_nopath)."""
import comms
from mapmem import K_CONV, K_HARV, K_MINE, K_SPLIT
from run_dlog import dl

SEAL_BOX = 5      # the bounded search around a spike spot: Chebyshev box radius
POCKET = 4        # a side of at most this many tiles that does not reach the box edge is a dead-end pocket


def on(b):
    return b.cfg["reconnect"]["on"]


def _cheb_core(b, i):
    c = b.core_xy()
    if c is None:
        return 99
    W = b.W
    x, y = i % W, i // W
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def _conn(b, r):
    """My connected set for this round's checks, one walk per turn (Builder.connected_peek, the round cache untouched)."""
    c = getattr(b, "rc_cn", None)
    if c is None or c[0] != r:
        c = b.rc_cn = (r, b.connected_peek(r))
    return c[1]


def want(b, ct, r, t):
    """True when task t is a reconnect (see the module doc)."""
    cf = on(b)
    if not cf or t is None:
        return False
    D, left = cf[0], cf[1]
    if 1000 - r < left:
        return False
    mem = b.mem
    O = t["O"]
    if len(cf) > 3 and cf[3] and mem.bkind[O] == 0 and mem.env[O] == 3 and O in getattr(b, "rc_lost", ()):
        # v145 reconnect.on (D, left, free, dead=1): the ore of a harvester of mine that died (I saw it standing, now
        # the tile is empty) is rebuilt before the home-guard branches - once no enemy spike I know reaches it (the
        # spike first: unspike / side.spike / the duel answer it)
        import spikes
        if _cheb_core(b, O) > D or spikes.in_reach(b.W, O, spikes.enemy_spikes(mem)):
            return False
        return True
    if mem.bkind[O] != K_HARV or mem.bteam[O] != 1 or mem.env[O] != 3:
        return False
    if O in t.get("placed", ()):
        return False
    if _cheb_core(b, O) > D:
        return False
    return not b.delivered_on(O, _conn(b, r))


def _peek(b, r):
    """The task dec_claim.pick_task would return this round, read from the board without its side effects (a new
    task, the walk reset, the retake bookkeeping): my task when it is that ore, else a stub {"O": ore}. None on a
    scripted map with owners (no promotion there) or with no claim of mine."""
    if b.num is None:
        return None
    sc = b.script
    if sc is not None and sc.get("owners") and not b.eco_off:
        return None
    rt = b.cfg["reconnect"]["retake"]
    t = b.task
    for x, y, kind, state, asg in b.board:
        if state == comms.ST_CLAIMED and asg == b.num:
            i = y * b.W + x
            if i in b.finished:
                fr = b.fin_done.get(i) if rt else None
                if fr is None or r - fr <= rt:
                    continue
            if t is not None and t["O"] == i:
                return t
            return {"O": i}
    return None


def step(b, ct, r):
    """The branch: True when my task of this round is a reconnect and this turn went to it."""
    b.rc_now = None
    cf = on(b)
    if cf and len(cf) > 3 and cf[3] and r % 5 == 0:
        # v145 "dead": the titanium ores my map shows holding a harvester of mine (a later empty tile there is a loss)
        mem = b.mem
        lost = getattr(b, "rc_lost", None)
        if lost is None:
            lost = b.rc_lost = set()
        bk, bt, ev = mem.bkind, mem.bteam, mem.env
        for i in range(len(bk)):
            if bk[i] == K_HARV and bt[i] == 1 and ev[i] == 3:
                lost.add(i)
    last = getattr(b, "rc_last", None)
    if last is not None:
        O0, r0 = last
        if b.delivered_on(O0, _conn(b, r)):
            dl(b.cfg, ct, "line.reconnect", "done", "after=%d" % (r - r0), (O0 % b.W, O0 // b.W), b)
            b.stats["rc_done"] = b.stats.get("rc_done", 0) + 1
            b.rc_last = None
        elif r - r0 > 300:
            b.rc_last = None
    t = _peek(b, r)
    if not want(b, ct, r, t):
        if b.logon and t is not None and r % 10 == 0:
            mem = b.mem
            O = t["O"]
            b.ev("rc no ore=(%d,%d) k=%d tm=%d env=%d placed=%d d=%d" % (
                O % b.W, O // b.W, mem.bkind[O], mem.bteam[O], mem.env[O], O in t.get("placed", ()), _cheb_core(b, O)))
        return False
    import dec_claim
    t = dec_claim.pick_task(b)      # the same task as the peek (now made, with pick_task's own bookkeeping)
    if t is None or not want(b, ct, r, t):
        return False
    O = t["O"]
    if t.get("rc") is None:
        t["rc"] = r
        b.rc_last = (O, r)
        dl(b.cfg, ct, "line.reconnect", "take", "d=%d%s" % (_cheb_core(b, O), " dead" if b.mem.bkind[O] == 0 else ""),
           (O % b.W, O // b.W), b)
        b.stats["rc_take"] = b.stats.get("rc_take", 0) + 1
    b.rc_now = O
    b.branch_now = "task"
    b.do_task(ct, t, r)
    b.rc_now = None
    b.stats["rc_turns"] = b.stats.get("rc_turns", 0) + 1
    return True


def free(b, O):
    """do_task: the build of a promoted reconnect keeps no R* (reconnect.on free = 1)."""
    cf = on(b)
    return bool(cf) and len(cf) > 2 and bool(cf[2]) and getattr(b, "rc_now", None) == O


def _pass(mem, v):
    e = mem.env[v]
    if e == 2 or e == 5:
        return False
    k = mem.bkind[v]
    return k == 0 or k == K_CONV or k == K_SPLIT or (k == K_MINE and mem.bteam[v] == 1)


def _comp(mem, W, g, gx, gy, start, cap):
    """Tiles reached from start without stepping on g, inside the box of Chebyshev SEAL_BOX around g (at most cap), and
    whether the search touched the box edge."""
    seen = {start}
    todo = [start]
    edge = False
    while todo and len(seen) < cap:
        u = todo.pop()
        for v, d in mem.nbrs(u):
            if v == g or v in seen or not _pass(mem, v):
                continue
            vx, vy = v % W, v // W
            if abs(vx - gx) > SEAL_BOX or abs(vy - gy) > SEAL_BOX:
                edge = True
                continue
            seen.add(v)
            todo.append(v)
    return seen, edge


def seals(b, ct, g):
    """reconnect.seal: True when tile g is within R of my core block and a building on g cuts the walk between two of
    its passable orthogonal neighbours: no way round inside the box of Chebyshev SEAL_BOX around g (unknown tiles pass),
    and each side is a passage (its search reaches the box edge or holds more than POCKET tiles), not a dead-end pocket."""
    R = b.cfg["reconnect"]["seal"]
    if not R or _cheb_core(b, g) > R:
        return False
    mem = b.mem
    W = b.W
    gx, gy = g % W, g // W
    nb = [v for v, d in mem.nbrs(g) if _pass(mem, v)]
    if len(nb) < 2:
        return False
    parts = []
    left = list(nb)
    while left:
        v0 = left.pop(0)
        seen, edge = _comp(mem, W, g, gx, gy, v0, 200)
        left = [v for v in left if v not in seen]
        parts.append(edge or len(seen) > POCKET)
    if sum(1 for p in parts if p) < 2:
        return False
    s = getattr(b, "rc_sealdl", None)
    if s is None:
        s = b.rc_sealdl = set()
    if g not in s:
        s.add(g)
        dl(b.cfg, ct, "line.reconnect", "seal", "n=%d parts=%d" % (len(nb), len(parts)), (gx, gy), b)
    b.stats["rc_seal"] = b.stats.get("rc_seal", 0) + 1
    return True
