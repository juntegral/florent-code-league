"""dec_claim: which ore my builders go for and how its chain is laid, both sides, in one module (docs/architecture-v15.md
12 item 3, F1, F18; v14 core_unit.key/key0/volt_allowed/contest_pick/ore_ok/assign/first_open and builder
plan/pick_task). It is the only reader of claim.*, chain.*, volt.first, volt.harvesters, volt.max_chain,
econ.assign_timeout, the chain-plan econ keys and rng.ties (bind; params.py group dec_claim). The other modules reach it
through the functions below (questions: key, first_open, volt_allowed; hooks the turn calls at the v14 places: core_*
and builder_*), and through the declared store fields it writes (S_CTRL bits 27-31 the contested ore, S_NEWNUM bits
26-29 the ring owner: comms.py).

Core side (c = the CoreUnit):
  the board order          key / key0 (volt.first; the contested ore first), volt_allowed (volt.harvesters)
  claim.contest            contest_pick, once a turn after the reports; core_done (the reopen of the claimed ore)
  the assignment           assign: the board upkeep (timeouts, free workers, the open ores in board order), then the
                           bound assignment METHOD (claim.assign) pairs free workers with open ores. Methods:
                             greedy  the v14 rule (F18 keeps its order): ores in board order; an ore within 2 of one
                                     already claimed waits (not the contested ore); the free worker whose last ore is
                                     nearest (no last ore: 1000 + its number), ties to the lower number.
                           A new method (say a Voronoi split or an auction) is one more function registered with
                           @method("<name>") taking (c, ct, r, free, opens, claimed) and giving ores with give(); the
                           board upkeep, the store layout and the builders do not change.
Builder side (b = the Builder):
  pick_task                the ore the core gave me (or my ore of a scripted plan) and the contest re-take
  plan                     the job list of a chain: script, contest (harvester only), direct, the chain path method
                           (chain.path), the length limits, far_ore, the build order (claim.first)"""
import sys
import world_econ

from fcode import EntityType, Position

import comms
import dec_strike
import world_threat
from mapmem import K_BARR, K_CONV, K_HARV, K_CORE, K_MINE, K_SPLIT, K_TUR
from nav import chain_bfs, chain_cost, chain_risk, walk_bfs
from run_dlog import dl

NAME = "claim"
METHODS = {}                  # assignment method name -> function(c, ct, r, free, opens, claimed)
BASE = "greedy"               # the method of v14 (and of every bot before v15)
PATHS = {}                    # chain path method name (chain.path) -> function(b, ct, t, sources, goals, lim)


def method(name):
    def reg(f):
        METHODS[name] = f
        return f
    return reg


def path_method(name):
    def reg(f):
        PATHS[name] = f
        return f
    return reg


class ClaimP:
    """The bound settings of dec_claim (read once per unit, bind): the only reader of its keys (architecture 12 F1)."""
    __slots__ = ("cut_idle", "first", "contest", "volt_first", "volt_n", "timeout", "assign", "assign_name",
                 "max_chain", "max_chain_far", "volt_max_chain", "far_ore", "claim_only_min_ti", "build_order", "ties",
                 "ring", "path", "shield", "ghost", "mine", "rekill", "chain_only", "backoff", "far_gate", "reuse")


def bind(cfg):
    p = ClaimP()
    cl = cfg["claim"]
    ch = cfg["chain"]
    ec = cfg["econ"]
    vo = cfg["volt"]
    p.first = bool(cl["first"])
    p.contest = bool(cl["contest"])
    p.ghost = cl["ghost"]
    if not (p.ghost is False or p.ghost == "core"):      # by identity (1 == True)
        raise ValueError("claim.ghost")
    rv = ch["ring"]
    if not (rv is False or rv is True or rv == "mine"):  # by identity (1 == True)
        raise ValueError("chain.ring")
    p.ring = rv is True           # B1: barriers on the first titanium plan's ring
    p.mine = rv == "mine"         # M1 (argument 11 3.1, 12, 13): mines on the ring of every titanium task
    p.rekill = cl["rekill"]
    p.chain_only = cl["chain_only"] is True        # v32 step 1: no harvester without a planned chain (plan)
    p.backoff = int(cl["backoff"] or 0)            # v33r: rounds a tile where my building died in enemy reach is left
    p.far_gate = cl["far_gate"] is True            # v33r: no chainless claim_only harvester on the enemy's half (plan)
    if not (p.rekill is False or p.rekill == "open"):
        raise ValueError("claim.rekill")
    p.path = PATHS[ch["path"]]
    sh = ch["shield"]
    if not (sh is False or (isinstance(sh, tuple) and len(sh) == 4 and all(isinstance(v, int) and v >= 0 for v in sh))):
        raise ValueError("chain.shield")
    p.shield = sh                 # chain.shield (Z, w, slack, r0) or False (shield_path)
    p.volt_first = bool(vo["first"])
    p.volt_n = vo["harvesters"]
    p.volt_max_chain = vo["max_chain"]
    p.timeout = ec["assign_timeout"]
    p.max_chain = ec["max_chain"]
    p.max_chain_far = ec["max_chain_far"]
    p.far_ore = ec["far_ore"]
    p.claim_only_min_ti = ec["claim_only_min_ti"]
    p.build_order = ec["build_order"]
    p.ties = cfg["rng"]["ties"]
    p.assign_name = cl["assign"]
    p.assign = METHODS[p.assign_name]
    p.cut_idle = bool(cl["cut_idle"])      # claim.cut_idle (v51): a cut line goes only to an idle builder
    p.reuse = bool(cfg["regrow"]["on"]) and bool(cfg["regrow"]["reuse"])     # v46 regrow.reuse (plan, builder.do_task)
    return p


# ======================================================================================================== core side
def core_init(c, cfg):
    """CoreUnit.__init__: the bound settings and the claim state the core keeps."""
    c.cp = bind(cfg)
    c.ring_owner = None       # chain.ring: the worker number the core gave the game's first titanium ore to (while it lives)
    c.ring_named = False      # chain.ring: that ore was given (once per game; a dead owner is not replaced)
    c.ring_xy = None          # chain.ring: the ore of that first claim (the owner bit ends when that claim leaves CLAIMED)
    # v14 claim.contest (docs/selection-argument-7.md 5.3 as amended in 13.2 O3)
    c.contest = None          # (x, y) of the contested ore named now (entry "contest" 1), None: none
    c.contest_lock = False    # the named ore was claimed: no other ore is named this game (one a game, 6.1 / O3)
    c.contest_key = None      # what contest_pick last ran on (it runs again only when this changes)
    # claim.ghost "core" (docs/selection-argument-10.md 16): ore (x, y) -> {worker number: round of its R_DONE / R_BLOCKED}
    c.ghost = {}


def core_ore_added(c, e):
    """A new board entry (CoreUnit.add_ore): claim.contest's timing model gives no task on it before it was known."""
    if c.cp.contest:
        e["seen"] = c.r


def core_order_mark(c):
    """The decision-log line of the board order at round 0 (posture.split's class turn; v14 core_unit.posture_class)."""
    if not c.cp.volt_first:
        dl(c.cfg, c.ct, "ore.order", "ti_first", "ti_first")


def core_contest_step(c, r):
    """CoreUnit.turn, after the reports: name the contested ore (claim.contest)."""
    if c.cp.contest:
        contest_pick(c, r)


def core_done(c, typ, x, y, sender, r):
    """CoreUnit.process_reports, an R_DONE or R_BLOCKED: the claim side of it. True when the report is used up here
    (the core does not close the ore)."""
    if not c.cp.contest:
        return False
    e = c.ores.get((x, y))
    if typ == comms.R_DONE and e is not None and e.get("contest") == 2 and \
            (e["state"] != comms.ST_CLAIMED or e["asg"] != sender):
        # claim.contest: a resend of the first claimer's R_DONE (builders resend until they see the ore
        # closed, builder.effect) after the reopen; only the builder now holding the chain task closes it
        c.stats["contest_stale_done"] = c.stats.get("contest_stale_done", 0) + 1
        return True
    if typ == comms.R_DONE and e is not None and e.get("contest") == 1:
        # claim.contest (13.2 O3): my harvester stands on the contested ore; reopen it once for its chain,
        # now an ordinary entry (key0 order, the adjacent-ore wait applies again); its next R_DONE closes it
        e["contest"] = 2
        e["state"] = comms.ST_OPEN
        e["asg"] = comms.ASG_NONE
        c.contest = None
        c.stats["contest_reopened"] = c.stats.get("contest_reopened", 0) + 1
        if c.cfg["debug"]["log"]:
            print("V3CLOG r=%d contest reopen ore=(%d,%d)" % (r, x, y), file=sys.stderr)
        return True
    return False


def core_ended(c, x, y, sender, typ, r):
    """CoreUnit.process_reports, an R_DONE / R_BLOCKED not used up by core_done: claim.ghost "core" remembers that worker
    `sender` ended ore (x, y) (the core gives that ore to that worker no more, assign_greedy)."""
    if c.cp.ghost != "core" or sender is None:
        return
    c.ghost.setdefault((x, y), {})[sender] = r
    if c.cfg["debug"]["log"]:
        print("V3CLOG r=%d ghost mark ore=(%d,%d) w=%d typ=%d id=%s" % (
            r, x, y, sender, typ, c.workers[sender]["id"] if sender in c.workers else "-"), file=sys.stderr)


def core_worker_new(c, num, r):
    """CoreUnit: worker number `num` was taken by a new builder (a spawn into a free number): claim.ghost "core" forgets
    that number everywhere (the old worker of that number is gone)."""
    if c.cp.ghost != "core":
        return
    for ore in list(c.ghost):
        if c.ghost[ore].pop(num, None) is not None and c.cfg["debug"]["log"]:
            print("V3CLOG r=%d ghost clear ore=(%d,%d) w=%d" % (r, ore[0], ore[1], num), file=sys.stderr)
        if not c.ghost[ore]:
            del c.ghost[ore]


def core_ctrl_bits(c, sel):
    """CoreUnit.write_all: the S_CTRL bits of the contested ore (its position in the written board sel)."""
    if c.cp.contest and c.contest is not None:
        for k, e in enumerate(sel):
            if (e["x"], e["y"]) == c.contest and e.get("contest") == 1:
                return comms.pack_contest(k, 1)       # claim.contest: the board position of the contested ore
    return 0


def core_ring_bits(c):
    """chain.ring: the S_NEWNUM bits naming the owner of the game's first titanium ore (0 before it is given, and after the
    owner died: its number may be given to a new builder, which must not inherit the ring)."""
    if c.ring_owner is not None and c.ring_owner not in c.workers:
        c.ring_owner = None
    if c.ring_owner is None:
        return 0
    return comms.pack_ring_owner(c.ring_owner, 1)


def ring_claim_left(c, e):
    """chain.ring, presend fix 2026-11-25 (docs/build-presend10-2026-11-25.md B1): the first titanium claim leaves the
    owner's CLAIMED state (timeout back to open, the owner released, any reassign). The owner bit ends: the core cannot see
    whether the owner has made its task, but a task made already holds ring_first/ring_ore (builder side, once), so ending
    the bit changes nothing for it, and a task made after the claim lapsed is not that plan (a late fire of the ring, the
    Cookie heimaey r500 / Pantheon tjorn r361 kind). No ring for that game after this (the owner is not replaced)."""
    if c.cp.ring and c.ring_owner is not None and c.ring_xy == (e["x"], e["y"]) and e["asg"] == c.ring_owner:
        c.ring_owner = None
        c.stats["ring_owner_cleared"] = c.stats.get("ring_owner_cleared", 0) + 1


def key(c, e):
    """The board order (a sort key of an ore entry): the contested ore first, then key0."""
    if e.get("contest") == 1:
        return (-1, 0)          # claim.contest: the named contested ore goes before Voltium (5.3)
    return key0(c, e)


def key0(c, e):
    """The board order without claim.contest: a scripted order, else Voltium first (volt.first) or titanium first, then
    the distance to my core."""
    if "order" in e:
        return (0, e["order"])
    if e.get("cut") is not None and c.lam_on and c.cfg["lam"]["relink"]:
        return (-2, c.dist_to_core(e["x"], e["y"]))      # lam.relink (v48): a cut line first (rho 54)
    if e["kind"] == 1 and c.lam_on and c.lam.vrush:
        return (-1, c.dist_to_core(e["x"], e["y"]))      # lam.rush_volt (v53): the answer's ammo under a threat
    if e["kind"] == 1 and getattr(c, "tl_volt", False):
        return (-1, c.dist_to_core(e["x"], e["y"]))      # tl.plan (v69): the finishing sentinels' ammo
    if c.cp.volt_first and not dec_strike.folded(c):    # strike.depart = fold (E3 + A3): titanium first while folded
        return (0 if e["kind"] == 1 else 1, c.dist_to_core(e["x"], e["y"]))
    return (e["kind"], c.dist_to_core(e["x"], e["y"]))


def contest_pick(c, r):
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
    if c.contest_lock or c.eco or c.script is not None or r >= c.W + c.H:
        return              # (r + d_u + 1 <= d_e + 1 needs r < W + H: no ore can pass after that)
    if c.split and c.near != 1:
        return
    mem = c.mem
    if mem.enemy_core is not None:
        en = (mem.enemy_core,)
    else:
        en = tuple(sorted(set(mem.core_partner_xy(cd, c.cx, c.cy) for cd in mem.cands)))
    cur = c.ores.get(c.contest) if c.contest is not None else None
    if cur is not None and (cur["state"] != comms.ST_OPEN or cur.get("contest") != 1):
        if cur.get("contest") == 1:
            cur["contest"] = 0
        c.contest = None
    nopen = sum(1 for e in c.ores.values() if e["state"] == comms.ST_OPEN)
    ck = (len(c.ores), nopen, en, r if nopen else 0)
    if ck == c.contest_key:
        return
    c.contest_key = ck
    if not en:
        return

    def d_e(x, y):
        ds = [max(ex - x, 0, x - (ex + 1)) + max(ey - y, 0, y - (ey + 1)) for ex, ey in en]
        return min(ds), max(ds)

    va = volt_allowed(c)
    seq = sorted((e for e in c.ores.values() if e["kind"] == 0 or (e["x"], e["y"]) in va),
                 key=lambda e: key0(c, e))
    free = [k + 1 for k in range(max(1, c.n_open))]
    done = {}
    best = None
    bk = None
    for e in seq:
        p = (e["x"], e["y"])
        du = c.dist_to_core(p[0], p[1])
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
        if c.contest is not None:
            c.ores[c.contest]["contest"] = 0
            c.contest = None
        return
    p = (best["x"], best["y"])
    if p != c.contest:
        if c.contest is not None and c.contest in c.ores:
            c.ores[c.contest]["contest"] = 0
        best["contest"] = 1
        c.contest = p
        c.stats["contest_named"] = c.stats.get("contest_named", 0) + 1
        dl(c.cfg, c.ct, "ore.contest", "contest", "contest_named", p)
        if c.cfg["debug"]["log"]:
            print("V3CLOG r=%d contest named ore=(%d,%d) du=%d de=%d enemy=%s" % (
                r, p[0], p[1], bk[0], bk[1], list(en)), file=sys.stderr)


def volt_allowed(c):
    """Voltium ores that may be worked: the volt.harvesters nearest to my core, less those already done."""
    vs = sorted((e for e in c.ores.values() if e["kind"] == 1 and (e["x"], e["y"]) not in c.volt_blocked),
                key=lambda e: c.dist_to_core(e["x"], e["y"]))
    n = c.cp.volt_n
    out = set()
    for e in vs:
        if len(out) >= n:
            break
        out.add((e["x"], e["y"]))
    return out


def assign(c, r, ct=None):
    """The core's assignment, once after the strike step and again after a spawn (CoreUnit.turn): the board upkeep
    (a claim held longer than econ.assign_timeout, or by a dead worker, returns to open; that worker gets no task for
    100 rounds), the free workers (not busy, not pulsing, not culled, not in the squad, no penalty), the open ores
    (Voltium only the volt_allowed ones; on a scripted map the extras wait), sorted by the board order key; then the
    bound method pairs them (architecture 12 F18: its order is the v14 order)."""
    if c.script is not None and c.script.get("owners"):
        return      # each builder takes its own ores of the plan (builder.pick_task); the board only records them
    timeout = c.cp.timeout
    busy = set()
    for e in c.ores.values():
        if e["state"] == comms.ST_CLAIMED:
            if r - e["since"] > timeout or e["asg"] not in c.workers:
                if e["asg"] in c.workers:
                    c.penalty[e["asg"]] = r + 100
                ring_claim_left(c, e)
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE
            else:
                busy.add(e["asg"])
    free = sorted(w for w in c.workers if w not in busy and w not in c.pulsers and w not in c.cull
                  and w not in c.strike.squad
                  and c.penalty.get(w, -1) <= r
                  and not (c.raid_off and w == c.raid_num))     # raid.off (C1-2): the raider gets no ore
    if not free:
        rc_preempt(c, r, busy, ct)
        return
    opens = [e for e in c.ores.values() if e["state"] == comms.ST_OPEN]
    if any(e["kind"] == 1 for e in opens):
        va = volt_allowed(c)
        opens = [e for e in opens if e["kind"] == 0 or (e["x"], e["y"]) in va]
    if c.script is not None:
        chain_left = any(e["state"] != comms.ST_CLOSED for e in c.ores.values() if not e.get("extra"))
        if chain_left or c.rate < 72.0:
            opens = [e for e in opens if not e.get("extra")]
    opens.sort(key=lambda e: key(c, e))
    claimed = [(e["x"], e["y"]) for e in c.ores.values() if e["state"] == comms.ST_CLAIMED]
    c.cp.assign(c, ct, r, free, opens, claimed)
    rc_preempt(c, r, busy, ct)


RC_PRE_AGE = 10     # reconnect.on: a claim younger than this is not taken back
RC_PRE_GAP = 30     # reconnect.on: a worker is preempted at most once in this many rounds
RC_PRE_FRESH = 40   # reconnect.on: only a cut at most this old (half of the cut harvesters die within 17 rounds, a
                    # quarter after 74: experiments/2026-12-02-v135-relink, server losses) and once per cut


def rc_preempt(c, r, busy, ct=None):
    """reconnect.on (v135), core side: a cut titanium line (an ore lam.on_cut marked: rewatch or a builder's R_REOPEN)
    still open after the assignment takes the claim of a working builder whose own claim is no cut line, held at least
    RC_PRE_AGE rounds (the nearest by its last ore); that claim reopens. Only a cut at most RC_PRE_FRESH rounds old, once
    per cut (a dead harvester's ore preempted again and again took a builder off its expansion every 150 rounds:
    clm70b sognefjord B local). Not on a scripted economy map, not the raider,
    the squad, pulsers or culled builders; one preemption per worker per RC_PRE_GAP rounds. Mark: V3CLOG / DL
    line.reconnect preempt (debug)."""
    if not c.cfg["reconnect"]["preempt"] or c.eco or (c.script is not None and c.script.get("owners")):
        return
    cuts = [e for e in c.ores.values() if e["state"] == comms.ST_OPEN and e["kind"] == 0 and e.get("cut") is not None]
    if not cuts:
        return
    cuts.sort(key=lambda e: key(c, e))
    pre = getattr(c, "rc_pre", None)
    if pre is None:
        pre = c.rc_pre = {}
    done = getattr(c, "rc_pre_ore", None)
    if done is None:
        done = c.rc_pre_ore = {}
    for e in cuts:
        if r - e["cut"] > RC_PRE_FRESH or done.get((e["x"], e["y"])) == e["cut"]:
            continue            # only a fresh cut (its harvester is likely alive), and once per cut
        claimed = [(o["x"], o["y"]) for o in c.ores.values() if o["state"] == comms.ST_CLAIMED]
        if any(abs(e["x"] - cx) + abs(e["y"] - cy) <= 2 for cx, cy in claimed):
            continue            # the worker on the ore beside it chains both (assign_greedy's rule)
        best = None
        for o in c.ores.values():
            w = o["asg"]
            if o["state"] != comms.ST_CLAIMED or o.get("cut") is not None or w not in c.workers or \
                    r - o["since"] < RC_PRE_AGE or r - pre.get(w, -10 ** 6) < RC_PRE_GAP or \
                    w in c.pulsers or w in c.cull or w in c.strike.squad or (c.raid_off and w == c.raid_num):
                continue
            lo = c.last_ore.get(w) or (o["x"], o["y"])
            d = abs(lo[0] - e["x"]) + abs(lo[1] - e["y"])
            if best is None or d < best[0]:
                best = (d, w, o)
        if best is None:
            return
        d, w, o = best
        ring_claim_left(c, o)
        o["state"] = comms.ST_OPEN
        o["asg"] = comms.ASG_NONE
        pre[w] = r
        c.stats["rc_preempt"] = c.stats.get("rc_preempt", 0) + 1
        if c.cfg["debug"]["log"]:
            print("V3CLOG r=%d rc preempt ore=(%d,%d) w=%d from=(%d,%d)" % (r, e["x"], e["y"], w, o["x"], o["y"]),
                  file=sys.stderr)
        done[(e["x"], e["y"])] = e["cut"]
        if ct is not None:
            dl(c.cfg, ct, "line.reconnect", "preempt", "w%d from=%d,%d" % (w, o["x"], o["y"]), (e["x"], e["y"]))
        give(c, e, w, r, [])


def give(c, e, w, r, claimed):
    """Ore entry e goes to worker w this round (every method gives through this)."""
    e["state"] = comms.ST_CLAIMED
    e["asg"] = w
    e["since"] = r
    if c.cp.ring and not c.ring_named and e["kind"] == 0 and not c.eco:
        c.ring_named = True     # chain.ring: the team's first titanium plan of the game: this worker's task, once
        c.ring_owner = w
        c.ring_xy = (e["x"], e["y"])
    if e.get("contest") == 1 and not c.contest_lock:
        c.contest_lock = True
        c.stats["contest_claimed"] = c.stats.get("contest_claimed", 0) + 1
        if c.cfg["debug"]["log"]:
            print("V3CLOG r=%d contest claimed ore=(%d,%d) by=%d" % (r, e["x"], e["y"], w), file=sys.stderr)
    if c.cfg["debug"]["log"]:
        print("V3CLOG r=%d give ore=(%d,%d) w=%d" % (r, e["x"], e["y"], w), file=sys.stderr)
    c.last_ore[w] = (e["x"], e["y"])
    claimed.append((e["x"], e["y"]))
    c.workers[w]["idle"] = -1


@method("greedy")
def assign_greedy(c, ct, r, free, opens, claimed):
    """v14's assignment (core_unit.assign): ores in board order, each to the free worker whose last ore is nearest."""
    for e in opens:
        if not free:
            break
        # an ore next to one another worker is on waits: the same worker can chain both (no parallel lines)
        # (claim.contest: not the named contested ore, 5.3 / O3)
        # (lam.rush_volt, v53: not the Voltium ore the answer's ammo waits for: local v53log vs rusht heimaey A, (9,2)
        # open from r62 waited beside a claimed titanium ore until r161)
        if any(abs(e["x"] - cx) + abs(e["y"] - cy) <= 2 for cx, cy in claimed) and e.get("contest") != 1 and \
                not (e["kind"] == 1 and ((c.lam_on and c.lam.vrush) or getattr(c, "tl_volt", False))):
            continue
        gh = c.ghost.get((e["x"], e["y"])) if c.cp.ghost == "core" else None
        best = None
        bd = 0
        cand = free
        if c.cp.cut_idle and "cut" in e:
            # claim.cut_idle (v51): a cut line waits for a builder that reported idle (R_IDLE) rather than going to one
            # busy in ld / unspike / raid that holds it unplanned (v50 local: cut ores given and never planned)
            cand = [w for w in free if c.workers[w]["idle"] >= 0]
            if not cand:
                c.stats["cut_wait"] = c.stats.get("cut_wait", 0) + 1
                continue
            c.stats["cut_idle_give"] = c.stats.get("cut_idle_give", 0) + 1
            if c.cfg["debug"]["log"]:
                print("V3CLOG r=%d cut_idle give ore=(%d,%d) cand=%s" % (r, e["x"], e["y"], cand), file=sys.stderr)
        for w in cand:
            lo = c.last_ore.get(w)
            d = 1000 + w if lo is None else abs(lo[0] - e["x"]) + abs(lo[1] - e["y"])
            if best is None or d < bd:
                best = w
                bd = d
        if gh and best in gh:
            # claim.ghost "core" (argument 10 16): the worker that ended this ore is not given it again (it would not take it)
            first = best
            best = None
            bd = 0
            for w in free:
                if w in gh:
                    continue
                lo = c.last_ore.get(w)
                d = 1000 + w if lo is None else abs(lo[0] - e["x"]) + abs(lo[1] - e["y"])
                if best is None or d < bd:
                    best = w
                    bd = d
            c.stats["ghost_skip"] = c.stats.get("ghost_skip", 0) + 1
            if c.cfg["debug"]["log"]:
                print("DL commit claim ghost skip ore=(%d,%d) w=%d r=%d" % (e["x"], e["y"], first, r), file=sys.stderr)
                print("V3CLOG r=%d ghost skip-detail ore=(%d,%d) w=%d mr=%d born=%d id=%s others=%d to=%s" % (
                    r, e["x"], e["y"], first, gh[first], c.workers[first]["born"], c.workers[first]["id"], sum(1 for w in free if w not in gh),
                    "none" if best is None else best), file=sys.stderr)
            if best is None:
                continue
        free.remove(best)
        give(c, e, best, r, claimed)


def first_open(c):
    """The first open ore in board order (dec_spawn: the ring tile a new builder is born on faces it)."""
    opens = [e for e in c.ores.values() if e["state"] == comms.ST_OPEN]
    if not opens:
        return None
    return min(opens, key=lambda e: key(c, e))


# ===================================================================================================== builder side
def builder_init(b, cfg):
    """Builder.__init__: the bound settings and the claim state a builder keeps."""
    b.cp = bind(cfg)
    # v14 claim.contest (docs/selection-argument-7.md 5.3 as amended in 13.2 O3)
    b.contest_k = None        # claim.contest: board position of the contested ore this round (None: none)
    b.co_fin = set()          # claim.contest: ore tiles I finished as harvester-only contested claims
    b.ring_ore = None         # chain.ring: the ore of the one task that may ring (ring_task_init), once per game
    b.ring_bit = False        # chain.ring: the core names me the owner of the game's first titanium ore (S_NEWNUM)
    b.ring_first = None       # chain.ring: (x, y) of the ore I planned a ring for (logging only)
    b.mring = None            # chain.ring "mine" (M1): my live ring {O, tiles, k, laid, used, paused, end, why, ...} (mine_step)
    b.rk = {}                 # claim.rekill "open" (M2): killed titanium tile of mine -> round I saw it lost
    b.rk_sent = set()         # M2: tiles I reopened (once, until my harvester stands there again or it dies again)
    b.rk_why = {}             # M2: tile -> the last skip reason written (debug.log: a line when it changes)


def builder_read(b, ct, raw_ctrl):
    """Builder.read_comms, at its end: the claim fields of the store (the contested ore's board position in S_CTRL, the
    chain.ring owner in S_NEWNUM)."""
    if b.cp.ring:
        on, ov = comms.unpack_ring_owner(ct.read_store(comms.S_NEWNUM))
        b.ring_bit = bool(ov and b.num is not None and on == b.num)
    if b.cp.contest:
        k, kv = comms.unpack_contest(raw_ctrl)
        b.contest_k = k if kv else None


def builder_finished(b, t, typ):
    """Builder.finish: a contested claim done as harvester only."""
    if t.get("contest") and typ == comms.R_DONE:
        b.co_fin.add(t["O"])


def _enemy_near(mem, W, i, d):
    """regrow.reuse (v46): an enemy building on a tile within Chebyshev d of tile i in this memory."""
    x0 = i % W
    y0 = i // W
    for y in range(max(0, y0 - d), min(mem.H, y0 + d + 1)):
        for x in range(max(0, x0 - d), min(W, x0 + d + 1)):
            j = y * W + x
            if mem.bteam[j] == 2 and mem.bkind[j] != 0:
                return True
    return False


def plan(b, ct, t, r):
    """The job list of task t (v14 Builder.plan; called from Builder.do_task when the task has none)."""
    mem = b.mem
    O = t["O"]
    p = b.cp
    has_h = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
    b.planning_volt = mem.env[O] == 4
    if b.script is not None and not t.get("noscript"):
        o = (O % b.W, O // b.W)
        ch = b.script["chains"].get(o)
        if ch is not None:
            t["jobs"] = [("c", y * b.W + x, d) for x, y, d in ch["conv"]] + ([] if has_h else [("h", O)])
            t["claim_only"] = True     # the downstream line may still be under construction by another builder
            if not t.get("joined"):
                t["joined"] = True
                b.queue.append({"typ": comms.R_JOINF if ch["fresh"] else comms.R_JOIN, "x": o[0], "y": o[1],
                                   "sent": 0, "k": ch["entr"]})
            return
        if o in b.script["extras"]:
            t["claim_only"] = True
            t["jobs"] = [] if has_h else [("h", O)]
            return
    if t.get("contest"):
        # v14 claim.contest (13.2 O3): the contested ore is a harvester-only task; its chain comes when the core reopens
        # it after my harvester stands. Not where an enemy conveyor touches the ore (R-HAR-04: it would take the stacks)
        if enemy_conv_beside(b, O):
            t["contest"] = False
            b.stats["contest_leak"] = b.stats.get("contest_leak", 0) + 1
        else:
            t["claim_only"] = True
            t["jobs"] = [] if has_h else [("h", O)]
            b.stats["contest_tasks"] = b.stats.get("contest_tasks", 0) + 1
            if b.logon:
                b.ev("contest plan ore=(%d,%d) has_h=%d" % (t["x"], t["y"], 1 if has_h else 0))
            return
    conn = b.connected(r)
    for v, d in mem.nbrs(O):
        direct = False
        if mem.bkind[v] == K_CORE and mem.bteam[v] == 1:
            direct = True
        elif v in conn:
            qd = mem.bdir[v] - 1
            if qd >= 0 and mem.step(v, qd) != O and b.line_ok(v, r):
                direct = True
        if direct:
            t["jobs"] = [] if has_h else [("h", O)]
            ring_step(b, ct, t, O)
            if not has_h and v in conn:
                b.report_join(v, r, False, O)
            return
    # chain.ring "mine" (argument 11 12.3): my own mine is a free tile for the chain (do_task destroys it and builds, R-MIN-09);
    # with no mine of mine on the map (M1 off) this is the base's test
    goals = set(v for v, d in mem.nbrs(O) if mem.env[v] in (0, 1) and (mem.bkind[v] == 0 or mem.own_mine(v)))
    if b.cfg["race"]["adopt"]:
        tips = chain_tips(mem, O, conn)
        if tips:
            goals |= tips       # race.adopt (v63): the line ends on the open tip of my half-built chain from this ore
            b.stats["adopt_tips"] = b.stats.get("adopt_tips", 0) + 1
    sources = b.sources(conn, r)
    lim = p.max_chain
    if mem.env[O] == 4:
        lim = min(lim, p.volt_max_chain)
    core = b.core_xy()
    en = mem.enemy_guess(core)
    far_half = False
    if not b.eco and core is not None and en is not None:
        ox = O % b.W
        oy = O // b.W
        if abs(ox - core[0]) + abs(oy - core[1]) > abs(ox - en[0]) + abs(oy - en[1]):
            lim = p.max_chain_far
            far_half = True
    path = None
    if p.reuse:
        # regrow.reuse (v46): my conveyors not connected to my core in my memory are free tiles for this plan, less those
        # this task found still live (t["noreuse"], builder.reuse_ok)
        mem.reuse = set(i for i in mem.conv if i not in conn and mem.bteam[i] == 1 and mem.bkind[i] == K_CONV)
        # ... and my spikes with no enemy building within Chebyshev 2 in my memory (a duel / unspike spike whose target is
        # gone: on a maze map such spikes beside my core close the corridors, docs/build-v46-2026-11-29.md 1); a gunner or
        # sentinel on the tile is found at the build (builder.reuse_ok: spikes only) and the task replans without it
        W = b.W
        for i in range(mem.N):
            if mem.bkind[i] == K_TUR and mem.bteam[i] == 1 and not _enemy_near(mem, W, i, 2):
                mem.reuse.add(i)
        mem.reuse -= t.get("noreuse", set())
        goals |= set(v for v, d in mem.nbrs(O) if v in mem.reuse and mem.env[v] in (0, 1))
    if goals and sources:
        path = p.path(b, ct, t, sources, goals, lim)        # the chain path method (chain.path: bfs / risk)
        if p.shield:
            path = shield_path(b, ct, t, sources, goals, lim, path)     # chain.shield (trunk design 4)
    if p.reuse:
        t["reuse"] = set(i for i, d in path if i in mem.reuse) if path is not None else set()
        if t["reuse"]:
            b.stats["regrow_reuse"] = b.stats.get("regrow_reuse", 0) + 1
            dl(b.cfg, ct, "regrow", "reuse", "n=%d" % len(t["reuse"]), (t["x"], t["y"]), b)
            b.ev("regrow reuse ore=(%d,%d) n=%d len=%d" % (t["x"], t["y"], len(t["reuse"]), len(path)))
        mem.reuse = set()
    if path is None or len(path) > lim:
        if b.logon:
            print("DL plan_far r%d ore=%d,%d d=%d goals=%d sources=%d path=%s lim=%d ti=%d h=%d" % (
                r, O % b.W, O // b.W, b.dist_core(O), len(goals), len(sources), "-" if path is None else len(path), lim,
                ct.get_global_resources(), 1 if has_h else 0), file=sys.stderr)
        # a harvester without a chain only counts for the second tiebreak (R-TIE-02) and denies the ore; a
        # Voltium one gives no ammo, and titanium is short before the salvo, so only claim when rich
        gated = False
        if p.far_ore == "claim_only" and mem.env[O] != 4 and ct.get_global_resources() >= p.claim_only_min_ti and \
                not p.chain_only and p.far_gate and far_half and not has_h:
            gated = True                # claim.far_gate (v33r): no chainless harvester on the enemy's half
            dl(b.cfg, ct, "claim.far_gate", "skip", "plan_far", (t["x"], t["y"]), b)
            b.ev("far_gate skip ore=(%d,%d) path=%s lim=%d" % (t["x"], t["y"], "-" if path is None else len(path), lim))
        if p.far_ore == "claim_only" and mem.env[O] != 4 and ct.get_global_resources() >= p.claim_only_min_ti and \
                not p.chain_only and not gated:
            t["claim_only"] = True
            t["jobs"] = [] if has_h else [("h", O)]
        else:
            b.finish(t, comms.R_BLOCKED, "plan_far")
        return
    conv = [("c", i, d) for (i, d) in reversed(path)]  # receiver end first
    pm, pd = path[-1]
    nxt = mem.step(pm, pd)
    if nxt >= 0 and mem.bkind[nxt] == K_CORE:
        b.report_join(pm, r, True, O)
    elif nxt >= 0:
        b.report_join(nxt, r, False, O)
    mode = p.build_order
    if mode == "claim_if_contested":
        core = b.core_xy()
        en = mem.enemy_guess(core)
        ox = O % b.W
        oy = O // b.W
        mode = "out"
        if en is not None and core is not None:
            dour = b.dist_core(O)
            dx = max(en[0] - ox, 0, ox - (en[0] + 1))
            dy = max(en[1] - oy, 0, oy - (en[1] + 1))
            if dx + dy <= dour:
                mode = "claim_first"
    if p.first and mode == "out" and b.posture_on():
        # v14 claim.first (5.2): the harvester first, then the chain from the ore back (R-HAR-03: a harvester with no
        # receiver loses nothing); an enemy conveyor beside the ore keeps "out" (R-HAR-04)
        if enemy_conv_beside(b, O):
            b.stats["first_leak"] = b.stats.get("first_leak", 0) + 1
        else:
            mode = "claim_first"
            b.stats["first_plans"] = b.stats.get("first_plans", 0) + 1
            dl(b.cfg, b.ct, "chain.plan", "claim_first", "claim", (O % b.W, O // b.W), b)
    hj = [] if has_h else [("h", O)]
    if mode == "claim_first":
        t["jobs"] = hj + list(reversed(conv))
    else:
        t["jobs"] = conv + hj
    ring_step(b, ct, t, O)
    if b.logon:
        b.ev("plan ore=(%d,%d) mode=%s jobs=%s" % (t["x"], t["y"], mode, [(j[0], j[1] % b.W, j[1] // b.W) for j in t["jobs"]]))


def chain_tips(mem, O, conn):
    """race.adopt (v63, race_sched.py): the open tips of my conveyor chains that leave ore O and do not reach my core:
    from each conveyor of mine beside O that does not face O and is not connected, follow the facings over my conveyors;
    the tile the last one faces, when it is free (empty or my mine, not walled), is a tip. A chain plan that ends there
    joins the half-built line (a harvester on O feeds the conveyor beside it, R-HAR-03) instead of laying a second one
    around it."""
    out = set()
    for v, d in mem.nbrs(O):
        if mem.bkind[v] != K_CONV or mem.bteam[v] != 1 or v in conn:
            continue
        qd = mem.bdir[v] - 1
        if qd < 0 or mem.step(v, qd) == O:
            continue
        j = v
        seen = set()
        while j >= 0 and j not in seen and mem.bkind[j] == K_CONV and mem.bteam[j] == 1 and len(seen) < 64:
            seen.add(j)
            qd = mem.bdir[j] - 1
            j = mem.step(j, qd) if qd >= 0 else -1
        if j >= 0 and j not in seen and j != O and mem.env[j] in (0, 1) and (mem.bkind[j] == 0 or mem.own_mine(j)):
            out.add(j)
    return out


def ring_task_init(b, t):
    """chain.ring, build fix 2026-11-25 (docs/build-b1e3fix-2026-11-25.md 1): Builder.pick_task, a task just made. The ring
    is the team's first titanium plan of the game, one ore per game, decided once (docs/verdict-arg9.md 6 W1). The core
    names the owner of that plan in the store (comms.pack_ring_owner) in the round it gives the first titanium ore, in the
    same write as the board that shows the claim; the owner was free then, so the task it makes while that bit stands and
    before it has made any task under it is that plan. Every builder reads the same bit; no map or board order is
    consulted (the rule before, ring_first_ok, read per-builder maps and boards and let a later plan after a lost
    harvester ring: Cookie heimaey r500, Pantheon tjorn r361)."""
    if b.cp.ring and b.ring_ore is None and b.ring_bit:
        b.ring_ore = t["O"]
        t["ring_first"] = True


def ring_step(b, ct, t, O):
    """chain.ring (hypotheses 2026-11-25 B1 + E4; cards I8 H1, H4, H6 and I6 H4, 1단계 가설): the chain plan's step
    `ring`. For my team's first titanium harvester only (E4: the first harvester first; ring_task_init), the empty tiles
    among the harvester's 8 neighbours get a barrier after the harvester
    and its chain, before the task ends (so before this builder extends to another ore). A building on a tile keeps the
    enemy from building there (R-BLD-04; my conveyor tiles too, R-BLD-06), and a spike needs a tile beside the harvester
    to strike it (R-SPK-01), so a covered ring leaves no spike spot at distance 1.
      Covered for free (no job): walls and void, tiles holding a building, tiles of this chain's own conveyors.
      Left out (open): ore tiles (a barrier closes the ore, R-BLD-01), found mines, the 12 ring tiles of my core (a spawn
      needs one, R-SPAWN-01).
      No ring when a known enemy spike already stands beside the harvester (world_threat spike_reach): the spot is
      taken, the answer is line.hold's (C1).
      The rule that decides whether the ring is worth it: all the open empty tiles k are covered or none (one free tile
      is still a spike spot), and k x barrier price <= harvester price at the engine's current prices (both scale with
      the one cost factor, R-SCALE-01): one averted spike kill, which costs at least the harvester's rebuild, pays for
      the ring. The builder turns (k builds and the walks between, R-ACT-01) and the +1% scale each barrier adds
      (docs/florent-docs.md:1704) are the price that rule does not count (open for the stage-3 argument).
    Never on economy maps or scripted chains (plan returns before).
    chain.ring "mine" (M1) goes to mine_step instead."""
    if b.cp.mine:
        mine_step(b, ct, t, O)
        return
    if not b.cp.ring or b.eco:
        return
    mem = b.mem
    W = b.W
    H = b.H
    if t.get("ring_done"):
        # a plan made again for this task (Builder.replan) keeps the ring tiles not built yet: the ring is the task's,
        # not the plan's (build fix 2026-11-25, B1 ③: the ring was lost on replan, EMPEROR dovre r130). Tiles do_task
        # left for good (ring_drop) are not asked again; no new decision-log line (the ring was planned once)
        if t.get("ring_tiles") and not world_threat.has(world_threat.threat(mem, ct).spike_reach, O):
            planned = set(j[1] for j in t["jobs"])
            drop = t.get("ring_drop", ())
            t["jobs"].extend(("b", v) for v in t["ring_tiles"]
                             if v not in planned and v not in drop and mem.bkind[v] == 0)
        return
    if not t.get("ring_first") or t.get("ring_decided"):
        return                  # not the team's first titanium plan (ring_task_init), or already decided
    if mem.env[O] == 0:
        t["ring_later"] = True  # not seen yet (build fix 2026-11-25: senja's first titanium plan (22, 1) at r2 was
        return                  # unseen): decided when I see it (ring_seen), the board cannot tell its kind
    if mem.env[O] != 3:
        return
    t["ring_decided"] = True    # decided once: a replan of this task does not ask again, whatever the answer
    th = world_threat.threat(mem, ct)
    if world_threat.has(th.spike_reach, O):
        b.stats["ring_late"] = b.stats.get("ring_late", 0) + 1
        return                  # an enemy spike already stands beside it: no ring can deny that spot (line.hold's case)
    jobs = t["jobs"]
    planned = set(j[1] for j in jobs)
    core = b.core_xy()
    cring = set()
    if core is not None:
        cring = set(y * W + x for x, y in ((core[0] + dx, core[1] + dy) for dx in range(-1, 3) for dy in range(-1, 3)
                                           if not (0 <= dx <= 1 and 0 <= dy <= 1)) if 0 <= x < W and 0 <= y < H)
    ox = O % W
    oy = O // W
    tiles = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            x = ox + dx
            y = oy + dy
            if not (dx or dy) or not (0 <= x < W and 0 <= y < H):
                continue
            v = y * W + x
            e = mem.env[v]
            if v in planned or e == 2 or e == 5 or mem.bkind[v] != 0:
                continue
            if e == 3 or e == 4 or v in mem.mines or v in cring:
                continue
            tiles.append(v)
    t["ring_done"] = True
    k = len(tiles)
    shut = set(tiles)
    shut.add(O)                 # the harvester's own tile is not walkable once it stands (doc:1366-1376)
    if any(ring_cuts(mem, v, shut, True) for v in tiles):
        k = 0                   # with the whole ring up, a barrier there would split the walkable tiles round it: that
                                # tile stays open, so the ring is not whole (all or none)
    # the build order: tiles with no stand outside the ring first (built from a ring tile that still has a way out),
    # then the rest; each must have a stand when its turn comes (ring_stand_ok), else the ring is not whole
    outside = dict((v, any(b.standable(u) and u not in mem.mines and ring_out(W, O, u) for u, d in mem.nbrs(v)))
                   for v in tiles)
    order = [v for v in tiles if not outside[v]] + [v for v in tiles if outside[v]]
    done = set()
    for v in order:
        if k == 0:
            break
        if not any(ring_stand_ok(b, O, u, done, True) for u, d in mem.nbrs(v)):
            k = 0
        done.add(v)
    tiles = order
    if k == 0 or k * ct.get_barrier_cost() > ct.get_harvester_cost():
        b.stats["ring_skip"] = b.stats.get("ring_skip", 0) + 1
        return
    jobs.extend(("b", v) for v in tiles)
    t["ring_tiles"] = list(tiles)
    b.ring_first = (ox, oy)
    b.stats["ring_plans"] = b.stats.get("ring_plans", 0) + 1
    dl(b.cfg, ct, "chain.plan", "ring", "barrier", (ox, oy), b)


def ring_seen(b, ct, t, O):
    """chain.ring: the ring step of a plan made before I saw the ore (ring_step set ring_later), once my map knows its
    terrain (Builder.do_task, every turn of the task until then)."""
    if t.get("ring_later") and b.mem.env[O] != 0:
        del t["ring_later"]
        ring_step(b, ct, t, O)


def ring_pick(b, t, O, here):
    """chain.ring, build fix 2026-11-25 (B1 ③): when the next job is a ring barrier, the ring tile whose stand is the
    nearest walk from here goes first, among the tiles whose barrier leaves every other ring tile left a stand
    (ring_stand_ok with that tile counted built, for the tiles that have one now: the plan's never-shut-in rule, kept).
    The plan's fixed order made the
    builder cross the ring between tiles (senja: (23, 0) from (24, 0), then (22, 0) across the harvesters, then back to
    (24, 0); EMPEROR dovre: the first barrier 35 rounds after the harvester while the stand of (28, 25) was on the
    builder's way). Asked again only when the head job changes. One walk (nav.walk_bfs) per change."""
    jobs = t["jobs"]
    if not jobs or jobs[0][0] != "b" or t.get("ring_head") == jobs[0][1]:
        return
    mem = b.mem
    rest = [j[1] for j in jobs if j[0] == "b"]
    t["ring_head"] = jobs[0][1]
    if len(rest) < 2:
        return
    now = {}
    for v in rest:
        now[v] = set(u for u, d in mem.nbrs(v) if ring_stand_ok(b, O, u))
    stands = {}
    for v in rest:
        if now[v] and all(any(ring_stand_ok(b, O, u, (v,)) for u, d in mem.nbrs(w)) for w in rest
                          if w != v and now[w]):
            stands[v] = now[v]
    if len(stands) < 2:
        return
    goals = set()
    for sv in stands.values():
        goals |= sv
    path = walk_bfs(mem, here, goals, set(b.tmpb))
    if path is None:
        return
    end = path[-1] if path else here
    pick = next((v for v in rest if v in stands and end in stands[v]), None)
    if pick is None or pick == jobs[0][1]:
        return
    k = next(i for i, j in enumerate(jobs) if j[0] == "b" and j[1] == pick)
    jobs.insert(0, jobs.pop(k))
    t["ring_head"] = pick
    b.stats["ring_reorder"] = b.stats.get("ring_reorder", 0) + 1


def ring_early(b, ct, t, O, here, stand):
    """chain.ring, build fix 2026-11-25 (B1 ③, the ring's priority: docs/verdict-arg8.md 5 item 2): while the chain
    and harvester jobs of this task are not done, and I am about to walk away to the next job's stand tiles (`stand`,
    Builder.do_task; when I can build the job from here, the job goes first), a ring tile orthogonally beside me gets
    its barrier now, when (0) the next job keeps a stand tile that is not a ring tile, (1) it is known empty and passes the build-time checks of do_task (no mine, ring_cuts with every
    ring tile and the ore shut), (2) I keep a way on (an orthogonal neighbour of mine, not a ring tile, I can stand on,
    the ore tile included before the harvester stands), and (3) the ore keeps an orthogonal neighbour, not a ring tile,
    to build the harvester from (empty or a conveyor). Returns True when it built (the turn is used: R-ACT-01).
    Why: the ring after the whole chain left the builder on the far side of the harvester (EMPEROR dovre, seat B: the
    harvester built from the dead-end corridor (29, 24) at r5, the first south barrier r40, the enemy spike on the free
    ring tile (28, 25) r42), while during the chain it stood beside three of the four ring tiles (r1-r4). Only turns
    I would walk are used, so each barrier costs one round of the chain, not a walk."""
    jobs = t["jobs"]
    if not jobs or jobs[0][0] == "b":
        return False
    rest = set(j[1] for j in jobs if j[0] == "b")
    if not rest:
        return False
    mem = b.mem
    W = b.W
    cost = ct.get_barrier_cost()
    if ct.get_global_resources() < cost:
        return False
    shut = rest | {O}
    for v, d in mem.nbrs(here):
        if v not in rest or mem.bkind[v] != 0 or mem.env[v] != 1 or v in mem.mines:
            continue
        if v in stand and not (set(stand) - rest - {v}):
            continue            # the next job keeps a stand tile that no ring barrier takes
        if ring_cuts(mem, v, shut):
            continue
        if not any(u != v and u not in rest and (b.standable(u) or u == O) for u, dd in mem.nbrs(here)):
            continue
        if not any(u != v and u not in rest and (mem.bkind[u] == 0 or mem.bkind[u] == K_CONV) and mem.env[u] in (1, 3, 4)
                   for u, dd in mem.nbrs(O)):
            continue
        P = Position(v % W, v // W)
        if not ct.can_build_barrier(P):
            continue
        if world_econ.hold(b, ct, "ring_barrier", ct.get_barrier_cost()):
            return False
        ct.build_barrier(P)
        mem.set_building(v, -1, K_BARR, 1, 0)
        b.did = True
        b.stats["ring_barriers"] = b.stats.get("ring_barriers", 0) + 1
        b.stats["ring_early"] = b.stats.get("ring_early", 0) + 1
        t["jobs"] = [j for j in jobs if not (j[0] == "b" and j[1] == v)]
        return True
    return False


def ring_wait(b, here, stand):
    """chain.ring, build fix 2026-11-25 (B1 ③): a ring barrier's stand has no walk now, but has one when the tiles
    blocked for a few rounds (Builder.tmpb: a builder of mine stood in the way, kept 3 rounds, Builder.go_inner) are
    left out: wait for them instead of dropping the tile (senja: (22, 0) dropped at r31 for a friend on (25, 2), the one
    way out of the corner, experiments/2026-11-25-build-c1b1/README.md)."""
    return bool(b.tmpb) and walk_bfs(b.mem, here, set(stand), set()) is not None


def ring_dropped(t, tile):
    """chain.ring: do_task left this ring tile for good (no barrier possible): a new plan of the task does not ask it
    again (ring_step)."""
    t.setdefault("ring_drop", set()).add(tile)


def ring_out(W, O, u):
    """chain.ring: tile u is outside the ring of O (Chebyshev distance > 1): where a ring barrier is built from."""
    return max(abs(u % W - O % W), abs(u // W - O // W)) > 1


def ring_stand_ok(b, O, u, done=(), unknown_ok=False):
    """chain.ring: a builder may stand on u to build a ring barrier of O: u is standable, not a found mine, not O and not
    a ring tile already built (done), and either outside the ring or with a walkable orthogonal neighbour outside it, so
    the builder is never shut in by the ring it builds (the dovre scene: a builder on an edge tile between two of its
    barriers and the harvester)."""
    mem = b.mem
    W = b.W
    if u == O or u in done or u in mem.mines or not b.standable(u):
        return False
    if ring_out(W, O, u):
        return True
    for v, d in mem.nbrs(u):
        if v == O or not ring_out(W, O, v) or v in mem.mines:
            continue
        e = mem.env[v]
        k = mem.bkind[v]
        if (e in (1, 3, 4) or (unknown_ok and e == 0)) and (k == 0 or k == K_CONV or k == K_SPLIT):
            return True
    return False


def ring_cuts(mem, v, shut=(), unknown_ok=False):
    """chain.ring: a barrier on tile v would split the walkable tiles around it (barriers block walking: doc:1366-1376;
    walls, void and buildings other than conveyors and splitters too): going round v's 8 neighbours in order, each
    consecutive pair is orthogonally adjacent, so the walkable ones (known empty or ore with no blocking building, not
    in `shut`) must form at most one run. Unknown tiles count as walkable when planning (unknown_ok: the chain plan
    treats them as open too) and are seen by build time, when do_task asks again with what the builder sees then.
    A local test: it may refuse a barrier a wider search would allow, never the other way round within the 3 x 3
    block."""
    W = mem.W
    H = mem.H
    x = v % W
    y = v // W
    ok = []
    for dx, dy in ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)):
        nx = x + dx
        ny = y + dy
        if not (0 <= nx < W and 0 <= ny < H):
            ok.append(False)
            continue
        j = ny * W + nx
        e = mem.env[j]
        k = mem.bkind[j]
        ok.append((e in (1, 3, 4) or (unknown_ok and e == 0)) and (k == 0 or k == K_CONV or k == K_SPLIT) and
                  j not in shut)
    runs = sum(1 for i in range(8) if ok[i] and not ok[i - 1])
    if all(ok):
        runs = 1
    return runs > 1


@path_method("bfs")
def path_bfs(b, ct, t, sources, goals, lim):
    """chain.path = bfs (v14, every bot before): the shortest conveyor path, ties by fewer unknown tiles, then the
    builder's generator (nav.chain_bfs)."""
    return chain_bfs(b.mem, sources, goals, b.rng, b.cp.ties)


@path_method("risk")
def path_risk(b, ct, t, sources, goals, lim):
    """chain.path = risk (hypotheses 2026-11-25 A2; card I3, method Dial: the cheapest path with small integer costs,
    원문 미확보 (Dial 1969); 1단계 가설 I8 H2): the bfs path first (the same draws of the generator), and when it runs
    through the reach of a known enemy spike (world_threat spike_reach: a spike strikes its 8 neighbours, R-SPK-01, and a
    conveyor there dies in two strikes, 20 HP, R-SPK-01, the engine's max HP), the cheapest path in which a reach tile
    costs 1 + lim (nav.chain_risk), so any path within the plan's own length limit `lim` with fewer reach tiles beats
    one with more. It is taken when it is within lim and has fewer reach tiles; else the bfs path is built as before
    (the detour is too long: the plan's rule). The decision log marks each detour taken."""
    mem = b.mem
    path = chain_bfs(mem, sources, goals, b.rng, b.cp.ties)
    if path is None:
        return None
    th = world_threat.threat(mem, ct)
    risk = th.spike_reach
    if b.cp.backoff:
        risk |= th.line_reach        # claim.backoff (v33r): a known turret's firing tiles are reach too
    if not risk:
        return path
    hit = sum(1 for i, d in path if (risk >> i) & 1)
    if hit == 0:
        return path
    p2 = chain_risk(mem, sources, goals, risk, lim)
    if p2 is None or len(p2) > lim:
        return path
    hit2 = sum(1 for i, d in p2 if (risk >> i) & 1)
    if hit2 >= hit:
        return path
    b.stats["risk_detours"] = b.stats.get("risk_detours", 0) + 1
    dl(b.cfg, ct, "chain.plan", "risk", "detour", (t["x"], t["y"]), b)
    b.ev("risk detour ore=(%d,%d) len %d -> %d reach %d -> %d" % (t["x"], t["y"], len(path), len(p2), hit, hit2))
    return p2


def shield_path(b, ct, t, sources, goals, lim, path):
    """chain.shield (docs/trunk-line-design-2026-12-01.md 4; off = False): after the chain.path method, near my core the
    chain prefers tiles with few open neighbours. A spike strikes its 8 neighbours (R-SPK-01) and cannot stand on a
    building, wall or void tile (R-BLD-04), so a line tile whose 8 neighbours are walls, void or buildings (my other lane,
    a barrier, a mine) has no spike spot beside it; two lanes laid side by side have no tile that touches both except at
    their ends (the trunk rule the winners follow: O(1) 48a73b2b, docs/build-v98-others-defence-2026-12-01.md 3b).
    Value (Z, w, slack, r0), from round r0 on (before it `path` stands: the opening's Ti is the scarce thing; a fano smoke
    game with r0 = 0 laid 4 more conveyors by r11 and had 2 connected harvesters at r60, the base 4): inside Chebyshev Z of my core block a free tile costs 1 + (w x open neighbours) // 8 (an open
    neighbour = walkable, no building known, unknown tiles count as open); a tile in a known enemy spike's reach costs
    1 + lim more (as chain.path risk). The cheaper path is taken when it is at most `slack` tiles longer than `path`,
    within lim, and has fewer open neighbours along it; else `path` stands. Decision log: `chain.shield take` (dot on
    the ore). No random draw (the bfs draws of `path` stay as they were)."""
    sh = b.cp.shield
    if not sh or path is None:
        return path
    Z, w, slack, r0 = sh
    if ct.get_current_round() < r0:
        return path
    core = b.core_xy()
    if core is None:
        return path
    mem = b.mem
    W = b.W
    H = b.H
    cx, cy = core
    env = mem.env
    bk = mem.bkind
    mines = mem.mines
    extra = {}
    for y in range(max(0, cy - Z), min(H, cy + 2 + Z)):
        for x in range(max(0, cx - Z), min(W, cx + 2 + Z)):
            i = y * W + x
            if env[i] not in (0, 1) or (cx <= x <= cx + 1 and cy <= y <= cy + 1):
                continue
            n = 0
            for dy in (-1, 0, 1):
                yy = y + dy
                if yy < 0 or yy >= H:
                    continue
                for dx in (-1, 0, 1):
                    xx = x + dx
                    if (dx == 0 and dy == 0) or xx < 0 or xx >= W:
                        continue
                    j = yy * W + xx
                    if env[j] in (2, 5) or bk[j] != 0 or j in mines:
                        continue
                    n += 1
            c = (w * n) // 8
            if c:
                extra[i] = c
    th = world_threat.threat(mem, ct)
    risk = th.spike_reach
    if risk:
        for i in range(mem.N):
            if (risk >> i) & 1:
                extra[i] = extra.get(i, 0) + lim
    if not extra:
        return path
    p2 = chain_cost(mem, sources, goals, extra)
    if p2 is None or len(p2) > lim or len(p2) > len(path) + slack:
        return path
    e1 = sum(extra.get(i, 0) for i, d in path)
    e2 = sum(extra.get(i, 0) for i, d in p2)
    if e2 >= e1:
        return path
    b.stats["shield_take"] = b.stats.get("shield_take", 0) + 1
    dl(b.cfg, ct, "chain.shield", "take", "len %d->%d open %d->%d" % (len(path), len(p2), e1, e2), (t["x"], t["y"]), b)
    b.ev("shield ore=(%d,%d) len %d -> %d open %d -> %d" % (t["x"], t["y"], len(path), len(p2), e1, e2))
    return p2


def backoff_gate(b, ct, t, O, job, r):
    """claim.backoff (v33r, docs/build-v33r-2026-11-29.md 2), before the walk to a harvester or conveyor job of task t on
    ore O. The harvester of O not standing, and O inside a known enemy turret's firing tiles (line_reach) or kept by
    world_threat.backoff_on: the task ends R_BLOCKED `backoff` (before more of its chain is laid). A conveyor job on a kept
    tile: one replan (chain.path "risk" counts the reach); the same tile again means no other path, and it is built.
    True: the task ended or was replanned this turn."""
    mem = b.mem
    if not (mem.bkind[O] == K_HARV and mem.bteam[O] == 1):
        th = world_threat.threat(mem, ct)
        if world_threat.has(th.line_reach, O) or world_threat.backoff_on(b, ct, O, r):
            dl(b.cfg, ct, "claim.backoff", "skip", "h", (t["x"], t["y"]), b)
            b.ev("backoff skip h ore=(%d,%d)" % (t["x"], t["y"]))
            b.stats["backoff_h"] = b.stats.get("backoff_h", 0) + 1
            b.finish(t, comms.R_BLOCKED, "backoff")
            return True
    if job[0] != "c":
        return False
    tile = job[1]
    if not world_threat.backoff_on(b, ct, tile, r):
        return False
    tried = t.setdefault("bo_tried", set())
    if tile in tried:
        return False                    # replanned once and the planner kept the tile: no other path
    tried.add(tile)
    dl(b.cfg, ct, "claim.backoff", "skip", "c", (tile % b.W, tile // b.W), b)
    b.ev("backoff replan c=(%d,%d) ore=(%d,%d)" % (tile % b.W, tile // b.W, t["x"], t["y"]))
    b.stats["backoff_c"] = b.stats.get("backoff_c", 0) + 1
    b.replan(t, "backoff")
    return True


def enemy_conv_beside(b, O):
    """An enemy conveyor on a neighbour of ore O (R-HAR-04: it would take the stacks)."""
    mem = b.mem
    return any(mem.bteam[v] == 2 and mem.bkind[v] == K_CONV for v, d in mem.nbrs(O))


def pick_task(b):
    """The task of this round: my next ore of a scripted plan with owners, else the ore the core gave me on the board
    (v14 Builder.pick_task)."""
    if b.num is None:
        if b.logon and b.task is not None:
            b.task_drop_dl(b.task, "pick_nonum")    # debug.log only (Builder.task_drop_dl)
        b.task = None
        return None
    sc = b.script
    if sc is not None and sc.get("owners") and not b.eco_off:
        # a known economy map with owners: my next ore of the plan, at once (no round trip through the core)
        mem = b.mem
        for k, o in enumerate(sc["order"]):
            if sc["owners"][k] != b.num:
                continue
            i = o[1] * b.W + o[0]
            if i in b.finished:
                continue
            t = b.task
            if mem.bkind[i] == K_HARV and mem.bteam[i] == 1 and (t is None or t["O"] != i or not t["jobs"]):
                b.finished.add(i)
                b.queue_report(comms.R_DONE, o[0], o[1])
                continue
            if t is not None and t["O"] == i:
                return t
            if b.logon and t is not None:
                b.task_drop_dl(t, "pick_script_next")   # debug.log only: my plan's next ore replaces the task
            b.path = None
            b.task = {"O": i, "x": o[0], "y": o[1], "jobs": None, "fails": 0, "replans": 0, "claim_only": False}
            return b.task
        if b.logon and b.task is not None:
            b.task_drop_dl(b.task, "pick_script_none")  # debug.log only: no ore of my plan is left
        b.task = None
        return None
    for k, (x, y, kind, state, asg) in enumerate(b.board):
        if state == comms.ST_CLAIMED and asg == b.num:
            i = y * b.W + x
            if b.cp.contest and i in b.finished and i in b.co_fin and b.contest_k != k:
                # claim.contest (13.2 O3): the core reopened the contested ore I claimed and gave it to me again: now
                # its chain (an ordinary task; its second R_DONE must go out, so the first is forgotten). While the
                # core still names this entry as the contested one it has not read my R_DONE yet: wait
                b.finished.discard(i)
                b.co_fin.discard(i)
                b.queued.discard((comms.R_DONE, x, y))
                b.queue = [it for it in b.queue if not (it["typ"] == comms.R_DONE and it["x"] == x
                                                               and it["y"] == y)]
                b.stats["contest_rechain"] = b.stats.get("contest_rechain", 0) + 1
            if i in b.finished:
                rt = b.cfg["reconnect"]["retake"]
                fr = b.fin_done.get(i) if rt else None
                if fr is None or b.ct.get_current_round() - fr <= rt:
                    continue
                # reconnect.retake (v135): the core gave me again an ore I ended with R_DONE (a cut line it reopened):
                # take it (without this the claim is a ghost until econ.assign_timeout, then a 100-round penalty)
                b.finished.discard(i)
                del b.fin_done[i]
                b.stats["rc_retake"] = b.stats.get("rc_retake", 0) + 1
                dl(b.cfg, b.ct, "line.reconnect", "retake", "fin=%d" % fr, (x, y), b)
            t = b.task
            if t is not None and t["O"] == i:
                return t
            if b.logon and t is not None:
                b.task_drop_dl(t, "pick_board_other")   # debug.log only: another claim of mine on the board replaces it
            b.path = None
            b.task = {"O": i, "x": x, "y": y, "jobs": None, "fails": 0, "replans": 0, "claim_only": False}
            ring_task_init(b, b.task)       # chain.ring: the team's first titanium plan (named by the core)
            if b.cp.contest and b.contest_k == k and b.posture_on() and i not in b.co_fin:
                b.task["contest"] = True
            return b.task
    if b.logon and b.task is not None:
        b.task_drop_dl(b.task, "pick_board_gone")      # debug.log only: the board no longer claims the ore for me
    b.task = None
    return None


# ============================== package 2 "가시 막기" (docs/selection-argument-11.md 3, 4 (다), 5, 8; 12 and 13 win over them)
# M1 chain.ring "mine": the ring of every titanium task gets a mine on each free tile; M2 claim.rekill "open": a builder that
# senses one of my killed titanium harvester tiles empty, with no enemy spike beside it, reopens that ore once. The
# commitment of a ring (start, pause, end) is written in Builder.commit_step; the DL lines go to stderr under debug.log only
# (MARK's stdout and dots are not touched, so the off arms play byte for byte as the base).
RING_ENDS = ("done", "h_lost", "spiked", "ti", "nostand", "fail", "task")


def p2_dl(b, ct, what, xy, rest=""):
    """debug.log only: one stderr line `DL pkg2 <what> r<round> b<num>@<birth> u<id> <x>,<y> <rest>`."""
    if b.logon:
        print("DL pkg2 %s r%d b%s@%d u%d %d,%d %s" % (what, ct.get_current_round(), "?" if b.num is None else b.num,
                                                      b.start_round, ct.get_id(), xy[0], xy[1], rest), file=sys.stderr)


def mine_covered(mem, v):
    """M1: a ring tile needs no mine: a building of either team stands there (R-BLD-04: nothing else can be built on it; my
    mine there R-MIN-07), it is a wall or void, or it holds an enemy mine I found (the enemy's own building)."""
    return mem.bkind[v] != 0 or mem.env[v] == 2 or mem.env[v] == 5 or v in mem.mines


def mine_step(b, ct, t, O):
    """M1, the chain plan's step `ring` with chain.ring "mine" (argument 11 3.1, 8 item 3; 12.3): for every titanium task
    (env 3; not economy maps, not scripted chains or the claim-only and contest plans, which return before), after the
    harvester and chain jobs the task gets a job ("m", v) for every free tile v of the harvester's 8 neighbours: on the map,
    not a wall or void, no building, not a tile of this plan's own jobs (its conveyors cover it), not my core's 4 x 4 block
    (an enemy spike cannot stand there, R-SPK-02), not a found enemy mine. Ore tiles are in (R-BLD-01: a mine may stand on
    ore; a later harvester there destroys it first, R-MIN-09). No shut-in rule and no k x price rule (a mine does not block
    walking, R-MIN-05; 3.1 "판 안의 값 규칙(없음)"). The ring is the task's, not the plan's: a replan keeps the tiles not
    covered yet. The commitment's end conditions are checked in mring_check (commit_step) and do_mine."""
    if b.eco:
        return
    mem = b.mem
    mr = t.get("mring")
    if b.mring is not None and b.mring is not mr:
        mring_check(b, ct, ct.get_current_round(), "task")    # the ring of a task that left me this turn ends first
    if mr is not None:
        if mr["end"] is None:
            planned = set(j[1] for j in t["jobs"])
            t["jobs"].extend(("m", v) for v in mr["tiles"] if v not in planned and not mine_covered(mem, v))
        return
    if mem.env[O] == 0:
        t["ring_later"] = True      # decided when I see the ore (ring_seen): the board cannot tell its kind
        return
    if mem.env[O] != 3:
        return                      # titanium only (the lever is titanium; m4)
    W = b.W
    H = b.H
    planned = set(j[1] for j in t["jobs"])
    core = b.core_xy()
    cblock = set()
    if core is not None:
        cblock = set(y * W + x for x, y in ((core[0] + dx, core[1] + dy) for dx in range(-1, 3) for dy in range(-1, 3))
                     if 0 <= x < W and 0 <= y < H)
    ox = O % W
    oy = O // W
    tiles = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            x = ox + dx
            y = oy + dy
            if not (dx or dy) or not (0 <= x < W and 0 <= y < H):
                continue
            v = y * W + x
            if v in planned or v in cblock or mine_covered(mem, v):
                continue
            tiles.append(v)
    mr = {"O": O, "tiles": tiles, "k": len(tiles), "r0": ct.get_current_round(), "laid": 0, "early": 0, "used": 0,
          "paused": 0, "spell": 0, "pauses": 0, "end": None, "why": None, "logged": False, "h_seen": False,
          "head": False}
    t["mring"] = mr
    t["jobs"].extend(("m", v) for v in tiles)
    b.mring = mr
    b.stats["mring_plans"] = b.stats.get("mring_plans", 0) + 1


def mring_end(b, t, mr, why):
    """M1: the ring's commitment ends (RING_ENDS); its jobs not done leave the task. The line is written by commit_step."""
    if mr["end"] is not None:
        return
    mr["end"] = b.ct.get_current_round()
    mr["why"] = why
    if t is not None and t.get("jobs"):
        t["jobs"] = [j for j in t["jobs"] if j[0] != "m"]


def mring_check(b, ct, r, st):
    """M1, Builder.commit_step: the end conditions of my live ring, after this turn's decision, and its lines (start once,
    pause per round, end once). `task` also when the board no longer shows the ore claimed by me. `done`: every ring tile is covered (any building, R-BLD-04); `h_lost`: the harvester I saw
    standing on the ore is gone from my map; `spiked`: a known enemy spike stands in the ring (world_threat spike_reach of
    the ore: the spot is taken, it dies in 9 rounds); `task`: the task ended or left me otherwise (finish, replan limit,
    the board, the squad's drop). `ti`, `nostand`, `fail` are set in do_mine / mine_early. Pause (not an end): another
    branch took the turn (st != "task": defend, emergency, ld, squad, hold, ...); the ring's jobs stay in the task."""
    mr = b.mring
    if mr is None:
        return
    mem = b.mem
    O = mr["O"]
    t = b.task
    if mr["end"] is None:
        mine = t is not None and t.get("mring") is mr
        if mine and b.num is not None:
            # the board no longer gives me the ore (the core took it back while another branch held my turns, e.g. the
            # squad: the task is not mine any more, pick_task drops it when it runs again)
            xo = O % b.W
            yo = O // b.W
            mine = any(x == xo and y == yo and state == comms.ST_CLAIMED and asg == b.num
                       for x, y, kind, state, asg in b.board)
        hnow = mem.bkind[O] == K_HARV and mem.bteam[O] == 1
        if hnow:
            mr["h_seen"] = True
        if all(mine_covered(mem, v) for v in mr["tiles"]):
            mring_end(b, t if mine else None, mr, "done")
        elif mr["h_seen"] and not hnow:
            mring_end(b, t if mine else None, mr, "h_lost")
        elif not mine:
            mring_end(b, None, mr, "task")
        elif world_threat.has(world_threat.threat(mem, ct).spike_reach, O):
            mring_end(b, t, mr, "spiked")
    xy = (O % b.W, O // b.W)
    if b.logon and not mr["logged"]:
        mr["logged"] = True
        p2_dl(b, ct, "ring start", xy, "k=%d tiles=%s r0=%d" % (
            mr["k"], ";".join("%d:%d" % (v % b.W, v // b.W) for v in mr["tiles"]) or "-", mr["r0"]))
    if mr["end"] is None:
        if st != "task":
            if mr["spell"] == 0:
                mr["pauses"] += 1
            mr["spell"] += 1
            mr["paused"] += 1
            p2_dl(b, ct, "ring pause", xy, "why=%s n=%d tot=%d" % (st, mr["spell"], mr["paused"]))
        else:
            mr["spell"] = 0
        return
    left = sum(1 for v in mr["tiles"] if not mine_covered(mem, v))
    p2_dl(b, ct, "ring end", xy, "why=%s k=%d laid=%d early=%d used=%d paused=%d pauses=%d left=%d h=%d r0=%d" % (
        mr["why"], mr["k"], mr["laid"], mr["early"], mr["used"], mr["paused"], mr["pauses"], left,
        1 if mr["h_seen"] else 0, mr["r0"]))
    b.mring = None


def mine_gate(ct):
    """M1's Ti gate (3.1, 4 (다) `ti`): after the mine the balance stays >= the harvester price now (engine prices)."""
    return ct.get_global_resources() - ct.get_mine_cost() >= ct.get_harvester_cost()


def mine_lay(b, ct, t, mr, v, early):
    """M1: lay my mine on ring tile v (orthogonally beside me, I can act, the gate passed). Returns True when built."""
    P = Position(v % b.W, v // b.W)
    if not ct.can_build_mine(P):
        return False
    if world_econ.hold(b, ct, "cover_mine", ct.get_mine_cost()):
        return False
    ct.build_mine(P)
    b.mem.set_building(v, -1, K_MINE, 1, 0)
    b.did = True
    mr["laid"] += 1
    if early:
        mr["early"] += 1
    t["jobs"] = [j for j in t["jobs"] if not (j[0] == "m" and j[1] == v)]
    b.stats["mring_mines"] = b.stats.get("mring_mines", 0) + 1
    mem = b.mem
    O = mr["O"]
    p2_dl(b, ct, "ring mine", (O % b.W, O // b.W), "at=%d,%d n=%d early=%d h=%d ti=%d hc=%d" % (
        P.x, P.y, mr["laid"], 1 if early else 0, 1 if (mem.bkind[O] == K_HARV and mem.bteam[O] == 1) else 0,
        ct.get_global_resources(), ct.get_harvester_cost()))
    return True


def mine_job_round(b, ct, mr, kind):
    """M1, 13.5: one round of this builder's turn went to the ring (job `m`: walk, build or wait; or ring_early)."""
    mr["used"] += 1
    O = mr["O"]
    if b.logon and not mr["head"]:
        mr["head"] = True
        p2_dl(b, ct, "ring head", (O % b.W, O // b.W), "kind=%s" % kind)
    p2_dl(b, ct, "ring job", (O % b.W, O // b.W), "kind=%s n=%d" % (kind, mr["used"]))


def mine_early(b, ct, t, O, here, stand):
    """M1, ring_early for mines (8 item 3: fewer walks): while a chain or harvester job of this task is the head and I am
    about to walk away to its stand tiles, a ring tile orthogonally beside me that needs a mine gets it now (the turn is
    used, R-ACT-01). No shut-in checks: a mine does not block walking (R-MIN-05). The ore must still be free of any building
    but my harvester (else the task is about to end). Returns True when it built. An early ring whose task then ends with
    no harvester is counted apart (13.4 B7: `ring end why=task h=0`)."""
    mr = t.get("mring")
    if mr is None or mr["end"] is not None:
        return False
    mem = b.mem
    if mem.bkind[O] != 0 and not (mem.bkind[O] == K_HARV and mem.bteam[O] == 1):
        return False
    rest = set(j[1] for j in t["jobs"] if j[0] == "m")
    if not rest or not ct.can_act():
        return False
    for v, d in mem.nbrs(here):
        if v not in rest or mine_covered(mem, v) or mem.env[v] not in (1, 3, 4):
            continue
        if not mine_gate(ct):
            return False        # not here: the gate ends the ring only when a mine is the job (do_mine)
        if mine_lay(b, ct, t, mr, v, True):
            mine_job_round(b, ct, mr, "early")
            return True
    return False


def mine_pick(b, t, here):
    """M1, ring_pick for mines (no shut-in rule): the head job is a ring mine; the ring tile beside me goes first, else the
    one whose stand is the nearest walk from here (one nav.walk_bfs to every stand of the ring tiles left). Asked again only
    when the head changes."""
    jobs = t["jobs"]
    if not jobs or jobs[0][0] != "m" or t.get("mring_head") == jobs[0][1]:
        return
    mem = b.mem
    rest = [j[1] for j in jobs if j[0] == "m"]
    t["mring_head"] = jobs[0][1]
    if len(rest) < 2:
        return
    near = set(u for u, d in mem.nbrs(here))
    pick = next((v for v in rest if v in near), None)
    if pick is None:
        stands = {}
        for v in rest:
            stands[v] = set(u for u, d in mem.nbrs(v) if b.standable(u) and u not in mem.mines)
        goals = set()
        for sv in stands.values():
            goals |= sv
        path = walk_bfs(mem, here, goals, set(b.tmpb)) if goals else None
        if path is None:
            return
        end = path[-1] if path else here
        pick = next((v for v in rest if end in stands[v]), None)
    if pick is None or pick == jobs[0][1]:
        return
    k = next(i for i, j in enumerate(jobs) if j[0] == "m" and j[1] == pick)
    jobs.insert(0, jobs.pop(k))
    t["mring_head"] = pick


def rekill_lost(b, lost):
    """M2 (claim.rekill "open", argument 11 3.2, 8 item 5): my titanium harvesters seen disappearing this turn
    (MapMem.lost) become killed tiles; a tile I reopened before is forgotten when it dies again."""
    mem = b.mem
    r = b.ct.get_current_round()
    for kind, team, i in lost:
        if kind == K_HARV and team == 1 and mem.env[i] == 3:
            b.rk[i] = r
            b.rk_sent.discard(i)
            b.rk_why.pop(i, None)


def rekill_step(b, ct, r):
    """M2: for each killed titanium tile of mine I know, by this turn's sensing only (verdict-arg10 V4: never the map
    alone): the tile and its 8 neighbours are all in my vision (ct.is_in_vision), no building stands on the tile
    (ct.get_tile_building_id; my harvester there again: forget the tile), no enemy spike stands on its 8 neighbours, and
    the board shows the ore closed (the R_DONE of its old task; an open or claimed ore is being handled). Then R_REOPEN
    once (the core opens a closed ore: core_unit.process_reports). Titanium only. The core's P5 (claim.ghost "core") keeps
    the reopened ore from a worker that ended it."""
    if not b.rk:
        return
    mem = b.mem
    W = b.W
    H = b.H
    me = ct.get_team()
    for i in list(b.rk):
        x = i % W
        y = i // W
        P = Position(x, y)
        if mem.bkind[i] == K_HARV and mem.bteam[i] == 1:
            del b.rk[i]                 # my harvester stands there again (rebuilt)
            b.rk_sent.discard(i)
            b.rk_why.pop(i, None)
            continue
        if i in b.rk_sent:
            continue
        why = None
        if not ct.is_in_vision(P):
            why = "unseen"
        else:
            nb = [Position(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                  if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H]
            if not all(ct.is_in_vision(q) for q in nb):
                why = "unseen"
            else:
                bid = ct.get_tile_building_id(P)
                if bid is not None:
                    if ct.get_team(bid) != me:
                        why = "enemy_bld"
                    elif ct.get_entity_type(bid) == EntityType.HARVESTER:
                        del b.rk[i]
                        b.rk_why.pop(i, None)
                        continue
                    else:
                        why = "own_bld"
                if why is None:
                    for q in nb:
                        qb = ct.get_tile_building_id(q)
                        if qb is not None and ct.get_team(qb) != me and ct.get_entity_type(qb) == EntityType.SPIKE:
                            why = "spike"
                            break
                if why is None and (x, y) not in b.board_closed:
                    why = "notclosed"
        if why is not None:
            if b.rk_why.get(i) != why:
                b.rk_why[i] = why
                p2_dl(b, ct, "rekill skip", (x, y), "why=%s lost=%d" % (why, b.rk[i]))
            continue
        b.queue.append({"typ": comms.R_REOPEN, "x": x, "y": y, "sent": 0})
        b.rk_sent.add(i)
        b.rk_why[i] = "open"
        b.stats["rekill_open"] = b.stats.get("rekill_open", 0) + 1
        p2_dl(b, ct, "rekill open", (x, y), "lost=%d" % b.rk[i])
