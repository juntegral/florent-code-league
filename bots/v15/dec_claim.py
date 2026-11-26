"""dec_claim: which ore my builders go for and how its chain is laid, both sides, in one module (docs/architecture-v15.md
12 item 3, F1, F18; v14 core_unit.key/key0/volt_allowed/contest_pick/av_*/ore_ok/assign/first_open and builder
plan/pick_task/avoid_*). It is the only reader of claim.*, chain.*, volt.first, volt.harvesters, volt.max_chain,
econ.assign_timeout, the chain-plan econ keys and rng.ties (bind; params.py group dec_claim). The other modules reach it
through the functions below (questions: key, first_open, volt_allowed, avoid_active, duel_pay_wait, report_status;
hooks the turn calls at the v14 places: core_* and builder_*), and through the declared store fields it writes (S_CTRL
bits 27-31 the contested ore, S_NEWNUM bits 8-20 the chain.avoid exemption: comms.py).

Core side (c = the CoreUnit):
  the board order          key / key0 (volt.first; the contested ore first), volt_allowed (volt.harvesters)
  claim.contest            contest_pick, once a turn after the reports; core_done (the reopen of the claimed ore)
  chain.avoid              av_close / av_gone / av_exempt_check and the report branches (core_report, core_done)
  the assignment           assign: the board upkeep (timeouts, free workers, the open ores in board order), then the
                           bound assignment METHOD (claim.assign) pairs free workers with open ores. Methods:
                             greedy  the v14 rule (F18 keeps its order): ores in board order; an ore within 2 of one
                                     already claimed waits (not the contested ore); salvo.reserve's value rule with
                                     its running budget; the free worker whose last ore is nearest (no last ore:
                                     1000 + its number), ties to the lower number.
                           A new method (say a Voronoi split or an auction) is one more function registered with
                           @method("<name>") taking (c, ct, r, free, opens, claimed) and giving ores with give(); the
                           board upkeep, the store layout and the builders do not change.
Builder side (b = the Builder):
  pick_task                the ore the core gave me (or my ore of a scripted plan), the contest and avoid re-takes
  plan                     the job list of a chain: script, contest (harvester only), direct, chain_bfs with the
                           avoid reroute, the length limits, far_ore, the build order (claim.first)
  avoid_active / avoid_close and the reports a builder sends for them (builder_spikes_gone, report_status)
  duel_pay_wait            chain.duel_pay (asked by dec_line: a duel spike waits while it would take the next
                           harvester's titanium before the departure stock)"""
import sys

from fcode import Position

import comms
import dec_strike
import world_threat
from mapmem import K_BARR, K_CONV, K_HARV, K_CORE, K_SPLIT
from nav import chain_bfs, chain_risk, walk_bfs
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
    __slots__ = ("first", "contest", "avoid", "duel_pay", "volt_first", "volt_n", "timeout", "assign", "assign_name",
                 "max_chain", "max_chain_far", "volt_max_chain", "far_ore", "claim_only_min_ti", "build_order", "ties",
                 "ring", "path")


def bind(cfg):
    p = ClaimP()
    cl = cfg["claim"]
    ch = cfg["chain"]
    ec = cfg["econ"]
    vo = cfg["volt"]
    p.first = bool(cl["first"])
    p.contest = bool(cl["contest"])
    p.avoid = bool(ch["avoid"])
    p.duel_pay = bool(ch["duel_pay"])
    p.ring = bool(ch["ring"])
    p.path = PATHS[ch["path"]]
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
    return p


# ======================================================================================================== core side
def core_init(c, cfg):
    """CoreUnit.__init__: the bound settings and the claim state the core keeps."""
    c.cp = bind(cfg)
    c.ring_owner = None       # chain.ring: the worker number the core gave the game's first titanium ore to (while it lives)
    c.ring_named = False      # chain.ring: that ore was given (once per game; a dead owner is not replaced)
    c.ring_xy = None          # chain.ring: the ore of that first claim (the owner bit ends when that claim leaves CLAIMED)
    # v13 chain.avoid (docs/selection-argument-5.md 5.1 as amended in 13.2 O5-O6): the core holds every closure a
    # builder made for spike reach: ore (x, y) -> {"links": blocking spike tiles not yet seen gone, "expo": reach tiles
    # on its chain, "seen": links seen gone}. Only a report that each blocking spike is gone reopens it; volt_retry,
    # a plain R_REOPEN and the builders' memory lapse (c3.age) do not. The one Voltium ore kept open (O6) is av_exempt.
    c.av_closed = {}
    c.av_last = {}            # worker number -> the ore of its last chain.avoid closure (for its AV_LINK reports)
    c.av_exempt = None
    # v14 claim.contest (docs/selection-argument-7.md 5.3 as amended in 13.2 O3)
    c.contest = None          # (x, y) of the contested ore named now (entry "contest" 1), None: none
    c.contest_lock = False    # the named ore was claimed: no other ore is named this game (one a game, 6.1 / O3)
    c.contest_key = None      # what contest_pick last ran on (it runs again only when this changes)


def core_wants_reach(c):
    """chain.avoid: the core's MapMem keeps the reach of the enemy spikes it sees (and the ones seen gone)."""
    return c.cp.avoid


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


def core_report(c, typ, x, y, sender, stamp, r):
    """CoreUnit.process_reports, after R_TI / R_VOLT / R_SQUAD: the chain.avoid reports. True when the report was one
    of them (the v14 elif branches, in their order)."""
    if not c.cp.avoid:
        return False
    if typ == comms.R_BLOCKED and (stamp & 7) >= 1:
        av_close(c, x, y, sender, stamp & 7, r)
        return True
    if typ == comms.R_ESPIKE:
        if stamp & 7 == comms.AV_LINK:
            o = c.av_last.get(sender)
            if o in c.av_closed:
                c.av_closed[o]["links"].add((x, y))
        return True
    if typ == comms.R_REOPEN and (stamp & 7) == comms.AV_GONE and not (x == 63 and y == 63):
        av_gone(c, x, y, r)
        return True
    if typ == comms.R_REOPEN and (x, y) in c.av_closed:
        c.stats["av_reopen_ignored"] = c.stats.get("av_reopen_ignored", 0) + 1   # the spike still stands
        return True
    return False


def core_done(c, typ, x, y, sender, r):
    """CoreUnit.process_reports, an R_DONE or R_BLOCKED: the claim side of it. True when the report is used up here
    (the core does not close the ore)."""
    if c.cp.avoid and (x, y) in c.av_closed:
        del c.av_closed[(x, y)]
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


def core_writes_newnum(c):
    """chain.avoid rewrites the S_NEWNUM slot every round (its exemption bits)."""
    return c.cp.avoid


def core_exempt_bits(c, r):
    """CoreUnit.write_all: the S_NEWNUM bits of the chain.avoid exemption (after the check that it still holds)."""
    av_exempt_check(c)
    ex = c.av_exempt
    if ex is not None:
        c.stats["av_exempt_rounds"] = c.stats.get("av_exempt_rounds", 0) + 1
    if c.cfg["debug"]["log"] and ex != getattr(c, "_ex_logged", None):
        c._ex_logged = ex
        print("V3CLOG r=%d avoid exempt %s" % (r, "ore=(%d,%d)" % ex if ex else "none"), file=sys.stderr)
    return comms.pack_exempt(ex[0] if ex else 0, ex[1] if ex else 0, 1 if ex else 0)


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
    vs = sorted((e for e in c.ores.values() if e["kind"] == 1 and (e["x"], e["y"]) not in c.volt_blocked
                 and (e["x"], e["y"]) not in c.av_closed),
                key=lambda e: c.dist_to_core(e["x"], e["y"]))
    n = c.cp.volt_n
    out = set()
    for e in vs:
        if len(out) >= n:
            break
        out.add((e["x"], e["y"]))
    return out


def av_close(c, x, y, sender, expo, r):
    """A builder found no chain to ore (x, y) outside spike reach (builder.avoid_close). Close it and hold the closure,
    unless that leaves no Voltium ore open (O6): then the least exposed Voltium ore (fewest reach tiles on its
    chain) stays open (or is opened again) and is named exempt, so the builders plan it as v12 does (ammo comes only
    from Voltium, R-AMMO-01; the answer that is not a spike needs ammo, defend.py)."""
    e = c.ores.get((x, y))
    if e is None:
        return
    old = c.av_closed.get((x, y))
    c.av_closed[(x, y)] = {"links": old["links"] if old else set(), "expo": expo, "seen": set(), "r": r}
    c.av_last[sender] = (x, y)
    c.stats["av_closed"] = c.stats.get("av_closed", 0) + 1
    keep = None
    if e["kind"] == 1:
        avail = [v for v in c.ores.values() if v["kind"] == 1 and (v["x"], v["y"]) not in c.av_closed and
                 (v["state"] != comms.ST_CLOSED or (v["x"], v["y"]) in c.volt_done)]
        if not avail:
            cands = [o for o in c.av_closed if c.ores.get(o) is not None and c.ores[o]["kind"] == 1]
            keep = min(cands, key=lambda o: (c.av_closed[o]["expo"], c.dist_to_core(o[0], o[1]), o))
    if keep is not None:
        del c.av_closed[keep]
        c.av_exempt = keep
        k = c.ores[keep]
        k["state"] = comms.ST_OPEN
        k["asg"] = comms.ASG_NONE
        c.volt_blocked.discard(keep)
        c.stats["av_kept"] = c.stats.get("av_kept", 0) + 1
        if keep == (x, y):
            return
    c.close(x, y)
    c.ore_entr.pop((x, y), None)
    if e["kind"] == 1:
        c.volt_blocked.add((x, y))


def av_gone(c, x, y, r):
    """Someone saw the enemy spike at (x, y) gone: every closure it blocked loses it; a closure whose blocking spikes
    were all seen gone reopens."""
    for o in list(c.av_closed):
        cl = c.av_closed[o]
        if (x, y) in cl["links"]:
            cl["links"].discard((x, y))
            cl["seen"].add((x, y))
            if not cl["links"]:
                del c.av_closed[o]
                e = c.ores.get(o)
                if e is not None and e["state"] == comms.ST_CLOSED:
                    e["state"] = comms.ST_OPEN
                    e["asg"] = comms.ASG_NONE
                c.volt_blocked.discard(o)
                c.stats["av_reopened"] = c.stats.get("av_reopened", 0) + 1
                if c.cfg["debug"]["log"]:
                    print("V3CLOG r=%d avoid reopen ore=(%d,%d) gone=%s" % (r, o[0], o[1], sorted(cl["seen"])),
                          file=sys.stderr)


def av_exempt_check(c):
    """The exemption lasts while no other Voltium ore is open (O6)."""
    if c.av_exempt is None:
        return
    o = c.av_exempt
    other = [v for v in c.ores.values() if v["kind"] == 1 and (v["x"], v["y"]) != o and
             (v["x"], v["y"]) not in c.av_closed and
             (v["state"] != comms.ST_CLOSED or (v["x"], v["y"]) in c.volt_done)]
    if other or o not in c.ores:
        c.av_exempt = None


def ore_ok(c, ct, e, spent):
    """salvo.reserve (5.2 as amended in section 13): may this OPEN ore be claimed while the salvo is funded? Returns
    (ok, cost). A titanium ore passes the value rule with payback. A Voltium ore is never held (section 13 / review
    O8: its harvester returns no titanium, so the payback rule means nothing for it)."""
    if e["kind"] != 0:
        return True, 0
    m = c.entr_dist(e["x"], e["y"])
    # C = harvester + m conveyors at today's prices; their scale rise adds 132 (0.05 + 0.01 m) to need_ti,
    # 132 = 1.1 * 4 * 30 (dec_strike.need_ti), +5% a harvester, +1% a conveyor (doc:1334)
    cost = ct.get_harvester_cost() + m * ct.get_conveyor_cost()
    return dec_strike.pay_ok(c, ct, cost, 132.0 * (0.05 + 0.01 * m), m, True, spent), cost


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
                  and c.penalty.get(w, -1) <= r)
    if not free:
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
    c.last_ore[w] = (e["x"], e["y"])
    claimed.append((e["x"], e["y"]))
    c.workers[w]["idle"] = -1


@method("greedy")
def assign_greedy(c, ct, r, free, opens, claimed):
    """v14's assignment (core_unit.assign): ores in board order, each to the free worker whose last ore is nearest."""
    # salvo.reserve (docs/selection-argument-2.md 5.2): while the salvo is funded and not fired, a new claim passes the
    # value rule; claims already given run to the end (a half-built chain is worth something only when finished)
    rsv = dec_strike.claim_reserve_on(c, ct)
    spent = 0
    for e in opens:
        if not free:
            break
        # an ore next to one another worker is on waits: the same worker can chain both (no parallel lines)
        # (claim.contest: not the named contested ore, 5.3 / O3)
        if any(abs(e["x"] - cx) + abs(e["y"] - cy) <= 2 for cx, cy in claimed) and e.get("contest") != 1:
            continue
        if rsv:
            ok, cost = ore_ok(c, ct, e, spent)
            if not ok:
                c.stats["rsv_ore_held"] = c.stats.get("rsv_ore_held", 0) + 1
                continue
            spent += cost
            c.stats["rsv_ore_ok"] = c.stats.get("rsv_ore_ok", 0) + 1
        best = None
        bd = 0
        for w in free:
            lo = c.last_ore.get(w)
            d = 1000 + w if lo is None else abs(lo[0] - e["x"]) + abs(lo[1] - e["y"])
            if best is None or d < bd:
                best = w
                bd = d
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
    # v13 chain.avoid (docs/selection-argument-5.md 5.1 as amended in 13.2 O5-O6): the plan leaves out the reach of the
    # enemy spikes I know; the core holds the closures and names the one Voltium ore kept open (avoid_exempt, read
    # from the S_NEWNUM slot)
    b.avoid_exempt = None
    b.av_fin = {}             # chain.avoid: ore tile I closed -> True once the board showed it closed
    # v14 claim.contest (docs/selection-argument-7.md 5.3 as amended in 13.2 O3)
    b.contest_k = None        # claim.contest: board position of the contested ore this round (None: none)
    b.co_fin = set()          # claim.contest: ore tiles I finished as harvester-only contested claims
    b.ring_ore = None         # chain.ring: the ore of the one task that may ring (ring_task_init), once per game
    b.ring_bit = False        # chain.ring: the core names me the owner of the game's first titanium ore (S_NEWNUM)
    b.ring_first = None       # chain.ring: (x, y) of the ore I planned a ring for (logging only)


def builder_read(b, ct, raw_ctrl, bclosed):
    """Builder.read_comms, at its end: the claim fields of the store (the contested ore's board position in S_CTRL, the
    chain.avoid exemption in S_NEWNUM) and the closures of mine the board now shows closed."""
    for O in b.av_fin:
        if (O % b.W, O // b.W) in bclosed:
            b.av_fin[O] = True
    if b.cp.ring:
        on, ov = comms.unpack_ring_owner(ct.read_store(comms.S_NEWNUM))
        b.ring_bit = bool(ov and b.num is not None and on == b.num)
    if b.cp.contest:
        k, kv = comms.unpack_contest(raw_ctrl)
        b.contest_k = k if kv else None
    if b.cp.avoid:
        ex, ey, exv = comms.unpack_exempt(ct.read_store(comms.S_NEWNUM))
        b.avoid_exempt = ey * b.W + ex if exv and 0 <= ex < b.W and 0 <= ey < b.H else None


def report_status(b, typ):
    """Builder.send_report: the status bits of a report that carries none (None: the round stamp)."""
    if b.cp.avoid and typ in (comms.R_BLOCKED, comms.R_REOPEN, comms.R_ESPIKE):
        return 0        # chain.avoid: the core reads the status bits of these three (comms.AV_*), so plain ones say 0
    return None


def builder_finished(b, t, typ):
    """Builder.finish: a contested claim done as harvester only."""
    if t.get("contest") and typ == comms.R_DONE:
        b.co_fin.add(t["O"])


def builder_pre_sense(b):
    """Builder.turn, before the map sense: chain.avoid keeps the reach of the enemy spikes I see."""
    if b.cp.avoid and not b.mem.reach_on:
        b.mem.reach_on = True


def builder_spikes_gone(b):
    """Builder.turn, after the map sense: anyone who sees a known enemy spike gone tells the core (chain.avoid, 13.2 O5:
    it reopens the ores whose blocking spikes are all gone)."""
    if b.mem.spikes_gone:
        for sp in b.mem.spikes_gone:
            it = {"typ": comms.R_REOPEN, "x": sp % b.W, "y": sp // b.W, "sent": 0, "k": comms.AV_GONE}
            if not any(q["typ"] == it["typ"] and q["x"] == it["x"] and q["y"] == it["y"] and q.get("k") == it["k"]
                       for q in b.queue):
                b.queue.append(it)
            b.ev("avoid spike gone (%d,%d)" % (sp % b.W, sp // b.W))
        b.mem.spikes_gone = []


def duel_pay_on(b):
    """chain.duel_pay is on: dec_line checks the duel spike's payment again on the build turn (v14 linedef.duel)."""
    return b.cp.duel_pay


def duel_pay_wait(b, ct, cost):
    """chain.duel_pay (docs/selection-argument-5.md 13.2 O7, E3: early, the investment comes first), asked by dec_line
    for a duel spike of `cost` titanium: True when it must wait, i.e. below the departure stock it would take the
    titanium of the next harvester (Ti < spike cost + harvester cost, both at the engine's current prices)."""
    if not b.cp.duel_pay:
        return False
    stock = ct.get_global_ammo() // 2 + ct.get_global_voltium()
    return not dec_strike.depart_stock_ok(b.cfg, ct, stock) and \
        ct.get_global_resources() < cost + ct.get_harvester_cost()


def avoid_active(b, O, r):
    """chain.avoid on for ore O this round: the switch, a known core, O not the Voltium ore the core keeps open (O6),
    and at least one live enemy spike known (otherwise the plan is v12's)."""
    if not b.cp.avoid or not b.head[2] or O == b.avoid_exempt:
        return False
    if b.mem.reach_r != r:
        b.mem.rebuild_reach(r, b.cfg["c3"]["age"])
    return bool(b.mem.reach)


def avoid_close(b, t, O, path, r, why):
    """chain.avoid (5.1 item 3, 13.2 O5-O6): no chain to ore O outside spike reach. The core closes O (R_BLOCKED with
    the exposure in the status bits: reach tiles on the would-be chain and the ore) and links it to the spikes that
    block it (R_ESPIKE status AV_LINK, one per spike); it reopens O only when each of them was seen gone."""
    mem = b.mem
    reach = mem.reach
    tiles = set([O])
    if path:
        tiles.update(i for i, d in path)
    hit = [i for i in tiles if i in reach]
    W = b.W
    links = sorted(set(s for s in mem.live_spikes(r, b.cfg["c3"]["age"]) for h in hit
                       if abs(s % W - h % W) <= 1 and abs(s // W - h // W) <= 1 and s != h))
    expo = max(1, min(len(hit), comms.AV_EXPO_MAX))
    b.queue = [it for it in b.queue if not (it["typ"] == comms.R_BLOCKED and it["x"] == t["x"]
                                                   and it["y"] == t["y"])]
    b.queue.append({"typ": comms.R_BLOCKED, "x": t["x"], "y": t["y"], "sent": 0, "k": expo})
    for sp in links:
        b.queue.append({"typ": comms.R_ESPIKE, "x": sp % W, "y": sp // W, "sent": 0, "k": comms.AV_LINK})
    b.finished.add(O)
    b.av_fin[O] = False
    if b.logon:
        b.task_drop_dl(t, "avoid_close")       # debug.log only (Builder.task_drop_dl)
    b.task = None
    b.path = None
    b.stats["avoid_closed"] = b.stats.get("avoid_closed", 0) + 1
    b.ev("avoid close ore=(%d,%d) %s expo=%d links=%s" % (t["x"], t["y"], why, expo,
                                                             [(sp % W, sp // W) for sp in links]))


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
            if not has_h and avoid_active(b, O, r) and O in mem.reach:
                b.stats["avoid_refused"] = b.stats.get("avoid_refused", 0) + 1
                avoid_close(b, t, O, None, r, "ore in reach (direct)")
                return
            t["avoidable"] = True
            t["jobs"] = [] if has_h else [("h", O)]
            ring_step(b, ct, t, O)
            if not has_h and v in conn:
                b.report_join(v, r, False, O)
            return
    goals = set(v for v, d in mem.nbrs(O) if mem.env[v] in (0, 1) and mem.bkind[v] == 0)
    sources = b.sources(conn, r)
    lim = p.max_chain
    if mem.env[O] == 4:
        lim = min(lim, p.volt_max_chain)
    core = b.core_xy()
    en = mem.enemy_guess(core)
    if not b.eco and core is not None and en is not None:
        ox = O % b.W
        oy = O // b.W
        if abs(ox - core[0]) + abs(oy - core[1]) > abs(ox - en[0]) + abs(oy - en[1]):
            lim = p.max_chain_far
    path = None
    if goals and sources:
        path = p.path(b, ct, t, sources, goals, lim)        # the chain path method (chain.path: bfs / risk)
    if avoid_active(b, O, r):
        # v13 chain.avoid (5.1 items 2-3): the chain may not touch the reach of a known live enemy spike (a conveyor
        # there dies in 2 strikes, a harvester in 3: P9). When the v12 path touches it, look for one round it (other
        # entrances included: the sources are every entrance and joinable line); none within the limit: close the ore
        reach = mem.reach
        hit = O in reach or (path is not None and any(i in reach for i, d in path))
        if hit:
            b.stats["avoid_refused"] = b.stats.get("avoid_refused", 0) + 1
            p2 = None
            if O not in reach:
                g2 = set(g for g in goals if g not in reach)
                s2 = [sd for sd in sources if sd[0] not in reach]
                if g2 and s2:
                    p2 = chain_bfs(mem, s2, g2, b.rng, p.ties, avoid=reach)
            if p2 is not None and len(p2) <= lim:
                b.stats["avoid_rerouted"] = b.stats.get("avoid_rerouted", 0) + 1
                b.ev("avoid reroute ore=(%d,%d) len %s -> %d" % (t["x"], t["y"], len(path) if path else None,
                                                                     len(p2)))
                path = p2
            elif O in reach or (path is not None and len(path) <= lim):
                avoid_close(b, t, O, path, r, "ore in reach" if O in reach else "no way round")
                return
            # otherwise the v12 path is over the limit anyway: the v12 branch below (claim only or blocked); a
            # claim-only harvester stands outside reach here (O not in reach)
    t["avoidable"] = True
    if path is None or len(path) > lim:
        # a harvester without a chain only counts for the second tiebreak (R-TIE-02) and denies the ore; a
        # Voltium one gives no ammo, and titanium is short before the salvo, so only claim when rich
        if p.far_ore == "claim_only" and mem.env[O] != 4 and ct.get_global_resources() >= p.claim_only_min_ti:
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
    Never on economy maps or scripted chains (plan returns before)."""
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
            if i in b.finished and i in b.av_fin and (b.av_fin[i] or i == b.avoid_exempt):
                # chain.avoid: an ore I closed, seen closed on the board, is claimed for me again: the core reopened
                # it (its blocking spikes were seen gone, or it is the Voltium ore kept open)
                b.finished.discard(i)
                del b.av_fin[i]
            if i in b.finished:
                continue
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
