"""dec_line: the answer to a cut or hurt home line and the spike duel, both sides, in one module (docs/architecture-v15.md
4.4, 12 F2, F8; v14 linedef.py and the decision half of homestate.py). The facts it reads are world_home's; it is the
only reader of the line.* and ring.* settings (bind). Builder side: builder_observe, builder_respond
(called from Builder.turn after core healing and before pulse and tasks; squad builders and economy maps never answer).
Core side: CoreLine, core_turn (called from CoreUnit.turn right after HomeState.update), which publishes the alerts.

The duel is three steps (12 F8). Targets in the core's vision (the "duel" alerts) always run the clocked rules (no key
since the cleanup of 2026-11-26, docs/cleanup-r1-2026-11-26.md: line.duel2's rules: n_e = 1, the 14-round spike clock,
once per enemy spike, a refusal ends the target for the game, the core's ledger of my spikes beside it; the v10 and off
values of the old line.duel.in_vision key were removed). The other two are params keys:
  line.duel.out_vision  off / clocked         targets out of the core's vision that a builder reports (v13 line.duel3),
                        always on the clocked rules.
  line.duel.guard       on / off              the builder that placed a duel spike keeps that duel when another alert
                        names it (v12 line.duel2 5.4 items 2-3; in v14 it was on whenever duel2 or duel3 was).
ring.corners duels run the clocked rules too (as in v14).

A builder answers one alert at a time: the tile the core named it for (head bits 29-31 = my number, the tile in S_SQUAD
bits 19-31: world_home.py, dec_line.make_alerts), or a hit line tile of mine it sees outside the core's vision (it reports it with R_THREAT so
the core counts it). What to do is read on the spot from the tile, not from the message:
  heal (line.heal)       my conveyor / harvester / splitter on the tile: stand on an orthogonal neighbour (heal reaches
                         orthogonal tiles only, R-HEAL-01) and heal when hp <= max - HEAL_HP (a heal adds HEAL_HP: no heal
                         is wasted). With k >= 3 attackers nobody stays alone (g = ceil(k/2) healers hold it). Released
                         when hp > max - HEAL_HP and no enemy builder is in my vision.
  rebuild (line.rebuild) (a) the tile I answered dies: a conveyor (same direction) or harvester goes back on it at once,
                         never within the 8 tiles of a live enemy spike (R-SPK-01); a conveyor may go under an enemy
                         builder (R-BLD-02). (b) one of my harvesters that delivered at the last output-period check
                         (FLOW_WINDOW = 4 rounds, doc:1219) no longer reaches the core after a conveyor of mine was lost:
                         R_REOPEN once for its ore (the core reopens a closed ore on it: core_unit.process_reports).
  duel (line.duel)       an enemy spike touching my line or ring: my spike on a free tile beside it, the builder on a tile
                         out of the enemy spike's reach beside mine, healing it, until the enemy spike is gone (spike vs
                         spike: 12 every 4 rounds each, R-SPK-01, and my +HEAL_HP a round, R-HEAL-01). Paid only when the
                         salvo's titanium stays covered once the stock has reached the departure gate
                         (dec_strike.spend_ok).
  ring (ring.hold)       after the first enemy barrier on my ring or the first entrance conveyor lost: conveyors pointing
                         into the core on the free entrance tiles (no building goes on an occupied tile, R-BLD-04;
                         conveyors do not block movement, doc:1366-1376). Paid by the same rule as the duel spike.
The rest of the numbers are rules: hit damage 2 (R-SCALE-03), one action or one move a round (R-ACT-01), store writes
seen one round later (R-STORE-03: an alert I just released is not taken again from the store for 2 rounds, the write
round and the read round)."""
import sys

from fcode import EntityType, Environment, Position

import answer
from run_dlog import dl
from run_dlog import p4 as p4log
import comms
import dec_strike
import spikes
import reconnect
import world_econ
import world_home
import world_threat
from mapmem import DIDX, DIRS, K_CONV, K_HARV, K_MINE, K_SPLIT
from nav import walk_bfs

from params import FLOW_WINDOW, HEAL_HP, HIT_DMG, LINEK, SPIKE_DMG, SPIKE_RELOAD, STORE_LAG  # noqa: F401 (world_rules)
from params import CONV_TI, HARV_OUT, ROUND_LIMIT


NAME = "line"
OUT_VISION = ("off", "clocked")
RELAY = (False, "shadow", True, "act")


class LineP:
    """The bound settings of dec_line (read once per unit, bind): the only reader of the line.* and ring.* keys
    (architecture 12 F1)."""
    __slots__ = ("heal", "rebuild", "out_vision", "guard", "ring_hold", "ring2", "corners", "out_on", "ring", "relay",
                 "cover", "relink", "kon", "live", "rfix")


def bind(cfg):
    ln = cfg["line"]
    rg = cfg["ring"]
    p = LineP()
    p.heal = bool(ln["heal"])
    p.rebuild = bool(ln["rebuild"])
    p.out_vision = ln["duel.out_vision"]
    p.guard = bool(ln["duel.guard"])
    p.ring_hold = bool(rg["hold"])
    p.ring2 = bool(rg["hold2"])
    p.corners = bool(rg["corners"])
    p.out_on = p.out_vision == "clocked"
    p.ring = p.ring_hold or p.ring2
    p.relay = ln["relay"]                       # R3: False / "shadow" (relay_*, log only) / True (acting R3) / "act"
    if not (p.relay is False or p.relay is True or p.relay == "shadow" or p.relay == "act"):    # RELAY, by identity (1 == True)
        raise ValueError("line.relay")
    # package 4 (docs/selection-argument-13.md 12.10, 14.3): K1 ring.cover ("mine_any"), K2 line.relink ("core")
    p.cover = rg["cover"] == "mine_any" and rg["cover"] is not True
    p.relink = ln["relink"] == "core" and ln["relink"] is not True
    p.kon = p.cover or p.relink
    p.live = ln["live"] == "stack"                # v32 step 2: the core's live-line knowledge for K1 / K2 (world_home)
    p.rfix = bool(ln["relink_fix"]) and p.relink   # v33r: K2 on the facts before the cut (world_home, track_delivered)
    if not (ln["live"] is False or p.live):
        raise ValueError("line.live")
    return p


def _st(b):
    s = b.stats
    for k in ("ld_take_core", "ld_take_self", "ld_heals", "ld_rebuilds", "ld_reopen", "ld_duel_spikes", "ld_ring_conv",
              "ld_release", "ld_rounds"):
        s.setdefault(k, 0)
    return s


def _cheb1(W, a, t):
    return abs(a % W - t % W) <= 1 and abs(a // W - t // W) <= 1


def _spiked(b, t):
    W = b.W
    return any(_cheb1(W, s, t) for s in spikes.enemy_spikes(b.mem))


def _enemy_builders(b, ct):
    me = ct.get_team()
    out = []
    for u in ct.get_nearby_units():
        if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
            p = ct.get_position(u)
            out.append(p.y * b.W + p.x)
    return out


def _friends_beside(b, ct, t):
    me = ct.get_team()
    myid = ct.get_id()
    n = 0
    for v, d in b.mem.nbrs(t):
        try:
            bot = ct.get_tile_builder_bot_id(Position(v % b.W, v // b.W))
        except Exception:
            bot = None
        if bot is not None and bot != myid and ct.get_team(bot) == me:
            n += 1
    return n


def _duel_pay(b, ct):
    """A duel spike's titanium (line.duel2 / line.duel3 / ring.corners): the salvo's rule (dec_strike.spend_ok)."""
    return dec_strike.spend_ok(b, ct, ct.get_spike_cost())


def take(b, T, r, src):
    mem = b.mem
    was = None
    if mem.bteam[T] == 1 and mem.bkind[T] in LINEK:
        was = (mem.bkind[T], mem.bdir[T])
    b.ld = {"T": T, "src": src, "since": r, "was": was, "g": None}
    b.path = None
    if b.lp.kon and src == "core":
        # package 4 (12.10 3, 6): the kind of the alert the core carried this round (S_NEWNUM bits 8-11, read_comms)
        k = b.k_kind
        kind = "cover" if (k == comms.KA_COVER and b.lp.cover) else "relink" if (k == comms.KA_RELINK and b.lp.relink) else None
        if kind is not None:
            b.ld["kind"] = kind
            b.ld["kdir"] = b.k_dir
            b.ld["kw"] = None
            pos = b.ct.get_position()
            p4(b, "%s heard" % kind, T, "m=%d" % (abs(pos.x - T % b.W) + abs(pos.y - T // b.W)))
            if kind == "relink":
                b.relink_heard.add(T)
    st = _st(b)
    st["ld_take_core" if src == "core" else "ld_take_self"] += 1
    b.ev("ld take %s (%d,%d) was=%s" % (src, T % b.W, T // b.W, was))


def release(b, r, why="", refuse=False):
    """Done with the alert. refuse: this builder cannot answer it (no path, no spot, the switch for that kind is off, the
    tile is not what the core saw); for a core-named alert the core is told (R_THREAT, status R_THREAT_REFUSE) and names
    another builder or nobody, and I do not take that tile again while the core still carries it to me."""
    ld = b.ld
    if ld is None:
        return
    T = ld["T"]
    if ld["src"] == "self":
        b.queue.append({"typ": comms.R_THREAT, "x": T % b.W, "y": T // b.W, "sent": 0, "k": 0})
    elif refuse:
        b.queue.append({"typ": comms.R_THREAT, "x": T % b.W, "y": T // b.W, "sent": 0, "k": comms.R_THREAT_REFUSE})
        b.ld_refused.add(T)
    if refuse and (b.cfg["debug"]["report"] or b.cfg["debug"]["log"]):
        # diagnosis 2 (docs/selection-argument-2.md 5.5, report lines only): refusals by reason (nostand, nopath, ...)
        k = "ld_refuse_" + "".join(c if c.isalnum() else "_" for c in why)
        b.stats[k] = b.stats.get(k, 0) + 1
    if ld.get("kind") == "relink":
        b.relink_heard.discard(T)
    b.ld_rel = (T, r)
    b.ld_why = why
    b.ld = None
    b.path = None
    _st(b)["ld_release"] += 1
    b.ev("ld release (%d,%d) %s" % (T % b.W, T // b.W, why))


def builder_observe(b, ct, r):
    """Every turn of a home builder: learn the core's alert, see hits outside the core's vision, report lost flow
    (v14 linedef.observe; the facts are world_home's, the choices here)."""
    p = b.lp
    if b.ld is not None and b.ld.get("hold") and b.ld.get("hsent") is None:
        # line.hold: my hold report went out at the end of an earlier turn once no unsent copy is left in my queue
        # (Builder.send_report; an R_THREAT report is sent once, Builder.effect)
        hx = b.ld["T"] % b.W
        hy = b.ld["T"] // b.W
        if not any(it["typ"] == comms.R_THREAT and it["x"] == hx and it["y"] == hy and it.get("k") == comms.R_THREAT_HOLD
                   and it["sent"] == 0 for it in b.queue):
            b.ld["hsent"] = r - 1
    cls, num, T = world_home.home_alert(b)
    if cls == comms.HC_INTACT:
        b.ld_refused.clear()
    if T is not None and b.num is not None:
        if num != b.num:
            b.ld_refused.discard(T)          # the core names someone else for it: my refusal has been read
        elif T not in b.ld_refused:
            rel = b.ld_rel
            guard = p.guard and b.ld is not None and b.ld.get("g") is not None and b.ld["T"] != T
            if guard:
                # v12 line.duel2 (5.4 items 2-3), v15 line.duel.guard: the builder that placed a duel spike heals it
                # until one of the duel's own ends (the spike clock, its spike or the enemy spike gone), each of which
                # refuses the alert so the core ends that target. Taking another alert here dropped the duel silently,
                # and the core named a second builder that re-dueled the same enemy spike after the first spike was
                # lost (scene.txt "AGAIN", b26 spike_mine A: builder 1 left (10,5) for (5,6) at r35, builder 3 re-dueled
                # it at r63)
                _st(b)["ld_duel2_keep"] = _st(b).get("ld_duel2_keep", 0) + 1
                if b.ld.get("dl_kept") != T and not (rel is not None and rel[0] == T and r - rel[1] <= STORE_LAG):
                    # decision log (v15 seeding step): the guard step changes what I do (without it I take T)
                    b.ld["dl_kept"] = T
                    dl(b.cfg, ct, "line.duel", "guard", "keep", (T % b.W, T // b.W), b)
            elif b.ld is not None and b.ld.get("hold") and b.ld["T"] != T and b.ld.get("hsent") is not None and \
                    r > b.ld["hsent"] + STORE_LAG and _core_sees_hold(b, ct):
                # line.hold, build fix 2026-11-25 (verdict-arg8 V8): the core has had my hold report for STORE_LAG
                # rounds and names me all the same. It names no holder (core_turn: `bad |= held`), so it let my hold go:
                # it sees the tile and no harvester of mine or no enemy spike beside it there (core_turn, HomeState
                # espikes_all = the spikes the core sees). Trusted only when the core sees the harvester's tile and every
                # spike my map holds beside it (_core_sees_hold): a spike out of its sight would make a false drop
                # (Cookie tjorn rerun r188). I let go too and take its alert (keep lines after the harvester was gone:
                # Cookie senja r170, fano r118, heimaey r220, r245, experiments/2026-11-25-arg8-cf/README.md 3.1)
                _st(b)["ld_hold_dropped"] = _st(b).get("ld_hold_dropped", 0) + 1
                _unhold(b, r, "hold core dropped")
                if not (rel is not None and rel[0] == T and r - rel[1] <= STORE_LAG):
                    take(b, T, r, "core")
            elif b.ld is not None and b.ld.get("hold") and b.ld["T"] != T:
                # line.hold (hypotheses 2026-11-25 C1): the builder healing a spiked harvester keeps it when the core
                # names it for another tile (without it I take T and the harvester dies at the spike's next strikes).
                # No refusal: a refused clocked duel alert would end that duel target for the game (_core_events)
                _st(b)["ld_hold_keep"] = _st(b).get("ld_hold_keep", 0) + 1
                if b.ld.get("dl_kept") != T and not (rel is not None and rel[0] == T and r - rel[1] <= STORE_LAG):
                    b.ld["dl_kept"] = T
                    dl(b.cfg, ct, "line.heal", "harvester_hold", "keep", (T % b.W, T // b.W), b)
            elif (b.ld is None or b.ld["T"] != T) and not (rel is not None and rel[0] == T and r - rel[1] <= STORE_LAG):
                take(b, T, r, "core")
    if b.ld is None and b.num is not None and b.num not in b.ctrl["pulsers"] \
            and b.num not in b.ctrl["cull"]:
        hold_sense(b, ct, r)
    if p.heal and b.ld is None and b.num is not None and b.num not in b.ctrl["pulsers"] \
            and b.num not in b.ctrl["cull"]:
        self_sense(b, ct, r)
    if p.rebuild:
        world_home.track_delivered(b, r)
        reopen_check(b, ct, r)
    if p.relay is not False:
        relay_paths(b, ct, r)
    if p.out_on:
        duel3_sense(b, ct, r)


def duel3_sense(b, ct, r):
    """v13 line.duel3 (docs/selection-argument-5.md 5.2 as amended in 13.2 O1-O2): an enemy spike in my vision, out of the
    core's vision, on the 8 neighbours of a tile of a line of mine that was delivering (at the last output-period check,
    FLOW_WINDOW = 4 rounds, doc:1219) or of a tile my task has placed: tell the core once (R_THREAT status
    R_THREAT_DUEL3). The core names a duel on it (line.duel2's rules, once per spike and game: HomeState.d3). Spikes
    with a spike of mine beside them are left (spikes.my_spike_near: a duel is on or was)."""
    if r % FLOW_WINDOW == 0:
        b.ld_dtiles = world_home.deliv_tiles(b, r)
    mem = b.mem
    W = b.W
    tk = b.task
    placed = tk.get("placed", ()) if tk is not None else ()
    for s, (et, dr) in list(mem.eturrets.items()):
        if et != EntityType.SPIKE or s in b.d3_sent:
            continue
        x = s % W
        y = s // W
        if world_home.core_vision(b, x, y):
            continue
        P = Position(x, y)
        try:
            if not ct.is_in_vision(P):
                continue
        except Exception:
            continue
        via = None
        for t in b.ld_dtiles:
            if _cheb1(W, s, t):
                via = ("deliv", t)
                break
        if via is None:
            for t in placed:
                if _cheb1(W, s, t) and mem.bteam[t] == 1:
                    via = ("task", t)
                    break
        if via is None or spikes.my_spike_near(mem, s) is not None:
            continue
        b.d3_sent.add(s)
        b.queue.append({"typ": comms.R_THREAT, "x": x, "y": y, "sent": 0, "k": comms.R_THREAT_DUEL3})
        _st(b)["ld_duel3_report"] = _st(b).get("ld_duel3_report", 0) + 1
        b.ev("ld duel3 report (%d,%d) via %s (%d,%d)" % (x, y, via[0], via[1] % W, via[1] // W))


def self_sense(b, ct, r):
    """A real HP drop on my line building outside the core's vision, that I can reach in time (world_home.reach_ok with
    no alert latency) and that has fewer than g healers beside it: I answer it and tell the core (R_THREAT, hit)."""
    drops = world_home.hp_drops(b, ct)
    W = b.W
    pos = ct.get_position()
    me_i = pos.y * W + pos.x
    eb = None
    best = None
    for t, prev, hp in drops:
        x = t % W
        y = t // W
        if world_home.core_vision(b, x, y) or _spiked(b, t):
            continue
        if eb is None:
            eb = _enemy_builders(b, ct)
        kadj = sum(1 for e in eb if abs(e % W - x) + abs(e // W - y) == 1)
        k = max(1, kadj, -(-(prev - hp) // HIT_DMG))
        d = abs(x - pos.x) + abs(y - pos.y)
        if not world_home.reach_ok(d, 0, hp, k):
            continue
        g = world_home.g_of(k)
        if _friends_beside(b, ct, t) >= g:
            continue
        if g >= 2 and t != me_i:
            continue          # k >= 3: nobody goes alone
        if best is None or d < best[0]:
            best = (d, t)
    if best is not None:
        t = best[1]
        take(b, t, r, "self")
        b.queue.append({"typ": comms.R_THREAT, "x": t % W, "y": t // W, "sent": 0, "k": comms.R_THREAT_HIT})


def hold_need(n_e):
    """line.hold: healers that hold a tile against n_e enemy spikes: a spike takes SPIKE_DMG every SPIKE_RELOAD rounds
    (R-SPK-01), a healer gives HEAL_HP every round (R-HEAL-01), so g healers hold when g x HEAL_HP x SPIKE_RELOAD >=
    n_e x SPIKE_DMG (16 >= 12: one healer holds one spike; two spikes need two: I6 H1 (나))."""
    return -(-n_e * SPIKE_DMG // (SPIKE_RELOAD * HEAL_HP))


def hold_in_time(hp, mx, m, n_e):
    """line.hold reach check, the rules arithmetic of hypotheses C1 in the worst phase: every one of the n_e spikes
    strikes this round after my turn and then every SPIKE_RELOAD rounds (R-SPK-01). The worst phase is t = 0, not t = 1:
    a spike built last round runs for the first time this round (R-SPK-05) and the spikes run after the units of the
    round (P38 run order), so the HP I read this turn does not hold this round's strike yet (build C1/B1 2026-11-25,
    experiments/2026-11-25-build-c1b1/spike_phase.txt: spike born r0 - 1, first strike in r0 after our builders' moves,
    harvester gone at r0 + 8 in five takes). My first heal lands m rounds from now (m moves, then the heal: moving and
    acting are not in one round, R-ACT-01; m = 0: this turn), +HEAL_HP a round up to max HP (R-HEAL-01, R-HEAL-02), a
    strike counted before a heal in the same round (at t = 0 too: conservative when the spike ran before me). True when
    the tile never reaches 0 HP until one reload after the first heal (from then on the heals outpace the strikes,
    hold_need)."""
    for t in range(0, m + SPIKE_RELOAD + 1):
        if t % SPIKE_RELOAD == 0:
            hp -= n_e * SPIKE_DMG
            if hp <= 0:
                return False
        if t >= m:
            hp = min(mx, hp + HEAL_HP)
    return True


def _core_sees_hold(b, ct):
    """line.hold: my core sees the held harvester's tile and every enemy spike my map holds beside it
    (world_home.core_vision), so its view of the hold is the true one."""
    T = b.ld["T"]
    W = b.W
    if not world_home.core_vision(b, T % W, T // W):
        return False
    th = world_threat.threat(b.mem, ct)
    return all(world_home.core_vision(b, s % W, s // W) for s in world_threat.spikes_beside(th, W, T))


def _seen_now(ct, W, s):
    try:
        return ct.is_in_vision(Position(s % W, s // W))
    except Exception:
        return False


def hold_stands(b, th, T):
    """Orthogonal neighbours of T (heal reaches orthogonal tiles only, R-HEAL-01) I can stand on, not a found mine and
    out of every known enemy spike's reach (world_threat spike_reach, R-SPK-01: the healer is not struck)."""
    mem = b.mem
    return [v for v, d in mem.nbrs(T) if b.standable(v) and v not in mem.mines and
            not world_threat.has(th.spike_reach, v)]


def hold_sense(b, ct, r):
    """line.hold (hypotheses 2026-11-25 C1; card I6 H1 (나), H7, 1단계 가설): an enemy spike stands beside a harvester
    of mine that I see. I take it (and heal it from a tile out of the spike's reach) when one healer holds it
    (hold_need) and I reach it in time (hold_in_time with m = my walk to a stand tile: nav.walk_bfs on my map, Manhattan
    first as a lower bound) and no friend already stands on a stand tile of it (a holder). The spike tiles and their
    reach are world_threat's. A harvester I let go of as covered or out of reach is not taken again for one spike
    reload (R-SPK-01).
    In and out of the core's vision alike (the core names no heal for a spike-touched tile: make_alerts). I tell the
    core (R_THREAT_HOLD; R_THREAT_UNHOLD when I let go): it names a holder for no other alert and keeps it home
    (CoreLine.holds), so the duel on that spike goes to another builder."""
    mem = b.mem
    if not mem.harv or not mem.eturrets:
        return
    if b.emergency_due(ct):
        return                  # my turns go to the core's heal first (Builder.turn): the reach check would not hold
    th = world_threat.threat(mem, ct)
    if not th.spikes or not th.spike_reach:
        return
    W = b.W
    pos = ct.get_position()
    here = pos.y * W + pos.x
    me = ct.get_team()
    best = None
    for h in sorted(mem.harv):
        if not world_threat.has(th.spike_reach, h):
            continue
        P = Position(h % W, h // W)
        try:
            if not ct.is_in_vision(P):
                continue
            bid = ct.get_tile_building_id(P)
            if bid is None or ct.get_team(bid) != me or ct.get_entity_type(bid) != EntityType.HARVESTER:
                continue
            hp = ct.get_hp(bid)
            mx = ct.get_max_hp(bid)
        except Exception:
            continue
        sb = world_threat.spikes_beside(th, W, h)
        n_e = len(sb)
        if n_e == 0 or hold_need(n_e) > 1:
            continue            # two spikes or more: nobody goes alone (one healer loses, I6 H1 (나))
        if not all(_seen_now(ct, W, s) for s in sb):
            continue            # build fix 2026-11-25: a spike my map holds out of my sight may be gone (Cookie fano rerun
                                # r187: (5, 6) gone at r172, still on the map), so I take only on spikes I see now
        if r < b.ld_hold_bad.get(h, -1):
            continue            # let go of it lately (covered, no stand or path): asked again one spike reload later
                                # (R-SPK-01), not every turn; a new spike after the old one went is asked at once
        if _line_clear(b, th, h, r) != (True, True):
            continue            # C1n (selection-argument-9 8 W3): hold only a harvester whose line reaches the core and
                                # has a line no known spike reaches
        st = hold_stands(b, th, h)
        if not st or _friends_on(b, ct, st) >= hold_need(n_e):
            continue
        lb = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in st)
        if not hold_in_time(hp, mx, lb, n_e) or (best is not None and lb >= best[0]):
            continue
        if here in st:
            m = 0
        else:
            path = walk_bfs(mem, here, set(st), set(b.tmpb))
            if path is None:
                continue
            m = len(path)
        if not hold_in_time(hp, mx, m, n_e):
            continue
        if best is None or m < best[0]:
            best = (m, h, hp)
    if best is None:
        return
    h = best[1]
    x = h % W
    y = h // W
    take(b, h, r, "hold")
    b.ld["hold"] = True
    b.ld["hsent"] = None        # the round my hold report went out (builder_observe), for the core-dropped check
    _st(b)["ld_hold_take"] = _st(b).get("ld_hold_take", 0) + 1
    b.queue.append({"typ": comms.R_THREAT, "x": x, "y": y, "sent": 0, "k": comms.R_THREAT_HOLD})
    dl(b.cfg, ct, "line.heal", "harvester_hold", "heal", (x, y), b)
    if b.logon:
        # world_home.line_to_core and _line_clear at the take (C1n's (a) and (b)), logged for the scene reading
        la, lb2 = _line_clear(b, world_threat.threat(mem, ct), h, r)
        b.ev("ld hold take (%d,%d) m=%d hp=%d line=%d clear=%d" % (x, y, best[0], best[2], 1 if la else 0,
                                                                    1 if lb2 else 0))


def _line_clear(b, th, h, r):
    """line.hold C1n (selection-argument-9 8 W3; card I6 3절 Birnbaum, a series chain H -> line tiles -> core): (a) the
    line of my harvester h reaches my core on my map (world_home.line_to_core), and (b) one of its lines
    (world_home.line_chains) has no tile in the 8 neighbours of a known enemy spike (world_threat spike_reach, R-SPK-01:
    a spike strikes its 8 neighbours). Then only h is struck, and a heal of 0.75 Ti a round holds a delivery of 2.5 a
    round (R-HEAL-01, R-SPK-01, R-HAR-02). One clear line is enough: a harvester's output goes to whichever adjacent
    building takes it (doc:1215), so a second line in reach being cut leaves the clear one delivering (추론). Every
    spike my map holds counts, seen now or not (a spike out of sight may be gone: the stricter reading of "known live",
    fewer takes). Returns (a, b); b is False when a is."""
    if not world_home.line_to_core(b, h, r):
        return False, False
    sr = th.spike_reach
    for ch in world_home.line_chains(b, h, r):
        if not any(world_threat.has(sr, t) for t in ch):
            return True, True
    return True, False


def _unhold(b, r, why):
    """End a hold: tell the core (R_THREAT_UNHOLD; a hold report of this tile not yet sent is dropped so the two cannot
    arrive in the wrong order) and release the alert (src hold: no other message)."""
    T = b.ld["T"]
    x = T % b.W
    y = T // b.W
    if why not in ("hold spike gone", "hold harvester gone"):
        b.ld_hold_bad[T] = r + SPIKE_RELOAD     # covered, no stand, no path: not asked again before the next reload
    b.queue = [it for it in b.queue if not (it["typ"] == comms.R_THREAT and it["x"] == x and it["y"] == y and
                                                    it.get("k") == comms.R_THREAT_HOLD)]
    b.queue.append({"typ": comms.R_THREAT, "x": x, "y": y, "sent": 0, "k": comms.R_THREAT_UNHOLD})
    release(b, r, why)
    return False


def hold_drop(b, r, why):
    """line.hold: let go of the hold for a reason outside it (Builder.turn: the core put me in the squad; the hold's
    reach check counted every turn of mine, R-ACT-01). The core is told (R_THREAT_UNHOLD)."""
    if b.ld is not None and b.ld.get("hold"):
        _unhold(b, r, why)


def holding(b):
    """line.hold: this builder holds a harvester (Builder.turn gives its turn to the hold before defend: the reach check
    of hold_sense counted every turn of mine)."""
    return b.ld is not None and bool(b.ld.get("hold"))


def hold(b, ct, r):
    """line.hold: stay on a stand tile of the harvester out of the spike's reach and heal it whenever a heal is not
    wasted (hp <= max - HEAL_HP), until the spikes beside it or the harvester are gone. Released, never refused."""
    mem = b.mem
    W = b.W
    T = b.ld["T"]
    P = Position(T % W, T // W)
    if mem.bkind[T] != K_HARV or mem.bteam[T] != 1:
        return _unhold(b, r, "hold harvester gone")
    th = world_threat.threat(mem, ct)
    if not world_threat.spikes_beside(th, W, T):
        return _unhold(b, r, "hold spike gone")
    ca, cb = _line_clear(b, th, T, r)
    if not ca:
        return _unhold(b, r, "hold line cut")        # C1n (a) failed: the line no longer reaches my core
    if not cb:
        return _unhold(b, r, "hold line spiked")     # C1n (b) failed: every line of it has a tile in spike reach
    st = hold_stands(b, th, T)
    if not st:
        return _unhold(b, r, "hold nostand")
    pos = ct.get_position()
    here = pos.y * W + pos.x
    if _friends_on(b, ct, st) >= hold_need(len(world_threat.spikes_beside(th, W, T))) and \
            (here not in st or _friend_on_lower(b, ct, st, here)):
        return _unhold(b, r, "hold covered")     # another builder of mine holds it (the one on the lower tile stays)
    if here in st:
        bid = ct.get_tile_building_id(P) if ct.is_in_vision(P) else None
        if bid is not None and ct.get_hp(bid) <= ct.get_max_hp(bid) - HEAL_HP and ct.can_heal(P):
            ct.heal(P)
            b.did = True
            _st(b)["ld_heals"] += 1
            _st(b)["ld_hold_heals"] = _st(b).get("ld_hold_heals", 0) + 1
            if b.logon:
                b.ev("ld hold heal (%d,%d)" % (T % W, T // W))      # 1 Ti (R-HEAL-01): counted by the build check
        return True
    res = b.go(ct, set(st), ("ldh", T))
    if res == "nopath":
        return _unhold(b, r, "hold nopath")
    return True


def _friends_on(b, ct, tiles):
    """Builders of mine (not me) standing on these tiles."""
    me = ct.get_team()
    myid = ct.get_id()
    n = 0
    for v in tiles:
        try:
            bot = ct.get_tile_builder_bot_id(Position(v % b.W, v // b.W))
        except Exception:
            bot = None
        if bot is not None and bot != myid and ct.get_team(bot) == me:
            n += 1
    return n


def _friend_on_lower(b, ct, st, here):
    """Another builder of mine stands on a stand tile with a lower tile index than mine (tile, not id: rng.yield tile,
    architecture 6)."""
    me = ct.get_team()
    myid = ct.get_id()
    for v in st:
        if v >= here:
            continue
        try:
            bot = ct.get_tile_builder_bot_id(Position(v % b.W, v // b.W))
        except Exception:
            bot = None
        if bot is not None and bot != myid and ct.get_team(bot) == me:
            return True
    return False


def reopen_check(b, ct, r):
    """line.rebuild (b): one of my harvesters that delivered at the last output-period check (world_home.track_delivered)
    no longer reaches the core after a conveyor of mine was lost: R_REOPEN once for its ore."""
    mem = b.mem
    dv = b.ld_deliv          # (not `dl`: that name is the decision log, run_dlog.dl)
    if not dv or not any(x[1] == 1 and x[0] in (K_CONV, K_SPLIT) for x in b.lost_now):
        return
    W = b.W
    for h in list(dv):
        if h not in mem.harv:
            dv.discard(h)
            continue
        if not b.delivered(h, r):
            dv.discard(h)
            xy = (h % W, h // W)
            if xy in b.board_closed:
                wh = _hold_window(b, ct, h) if b.lp.relay is True and _r3_holds(b, h) else None
                if wh is not None:
                    # line.relay True, F10 (14.7 item 7): no base reopen while R3 can still lay H's bundle; held until
                    # the bundle ends without H delivering again or R3 can no longer act on it (_r3_release), and at
                    # most W = walk + k + 8 rounds (build fix presend10: _hold_window). The core is told (R_REOPEN with
                    # the hold flag and W in the stamp, core_reopen_hold) and sends the reopen itself when W has run out
                    # or this builder is gone: a hold held only here died with its builder.
                    b.r3_defer[h] = r
                    b.r3_cap[h] = r + wh
                    b.queue.append({"typ": comms.R_REOPEN, "x": xy[0], "y": xy[1], "sent": 0,
                                    "st": R3_HOLD_FLAG | min(wh, 255)})
                    _r3log(b, ct, r, "reopen-held h=%d,%d k=%d W=%d" % (xy[0], xy[1], len(b.r3_lost[h]), wh))
                    dl(b.cfg, ct, "line", "relay_hold", "reopen_held,k=%d" % len(b.r3_lost[h]), xy, b)
                    continue
                b.queue.append({"typ": comms.R_REOPEN, "x": xy[0], "y": xy[1], "sent": 0})
                _st(b)["ld_reopen"] += 1
                b.ev("ld reopen (%d,%d)" % xy)
                if h in b.r3_lost:
                    # line.relay F10 (14.7 item 7): a base reopen sent while H has a bundle (shadow; or, with True, a
                    # bundle R3 can no longer lay here: _r3_holds)
                    _r3log(b, ct, r, "reopen h=%d,%d k=%d" % (xy[0], xy[1], len(b.r3_lost[h])))


# ---- line.relay (R3: docs/selection-argument-9.md 14.5, 14.7; docs/build-r3shadow-2026-11-25.md,
# docs/build-r3active-2026-11-25.md). "shadow": these functions write R3S lines on stderr and change no action, no report
# and no state another function reads (the r3_* fields of Builder and MapMem.r3 / lost3 are read here only); no
# decision-log dot, since in shadow nothing changes what a unit does (docs/change-process.md "스위치 작동 확인").
# True (acting R3): the same knowledge and the same fire rule; at a fire the builder lays the bundle (relay_site,
# _act_step) and the base reopen of that H is held (reopen_check, _r3_holds, _r3_release). Each change of what a unit does
# draws a decision-log dot: `line relay` at a fire (the dot on H), `line relay_hold` at a held reopen.

R3_HOLD_FLAG = 256       # the stamp of an R_REOPEN with line.relay True: bit 8 = a hold message (W in bits 0-7, 0 = cancelled);
                         # every other R_REOPEN carries the round in bits 0-7 (builder.send_report)
R3_LOG_CAP = 3000        # R3S lines per builder (a bound on output; a capped builder prints one `capped` line)


def _r3log(b, ct, r, msg):
    n = b.r3_n
    if n > R3_LOG_CAP:
        return
    b.r3_n = n + 1
    try:
        p = ct.get_position()
        if n == R3_LOG_CAP:
            msg = "capped"
        print("R3S r%d u%d n%s p%d,%d %s" % (r, ct.get_id(), b.num, p.x, p.y, msg), file=sys.stderr)
    except Exception:
        pass


def _xy(W, t):
    return "%d,%d" % (t % W, t // W)


def relay_paths(b, ct, r):
    """At each output-period check, for every harvester H of mine that delivers on my map (Builder.delivered), keep the
    tiles of its lines with their directions (world_home.line_chains: the conveyors from the one beside H to the core).
    Only when this round's connected set is already built (track_delivered builds it at the check when I know a
    harvester), so the shadow never fills that cache at another point of the turn. A delivering H ends its bundle."""
    if r % FLOW_WINDOW != 0 or b._cr != r:
        return
    mem = b.mem
    ht = b.r3_ht
    path = b.r3_path
    for h in sorted(mem.harv):
        if not b.delivered(h, r):
            continue
        new = {}
        for ch in world_home.line_chains(b, h, r):
            for t in ch:
                new[t] = mem.bdir[t]
        old = ht.get(h)
        if old != new:
            if old:
                for t in old:
                    m = path.get(t)
                    if m is not None:
                        m.pop(h, None)
                        if not m:
                            del path[t]
            for t, d in new.items():
                path.setdefault(t, {})[h] = d
            ht[h] = new
        if h in b.r3_lost:
            _r3_end(b, ct, r, h, "deliv")


def relay_note(b, ct, r):
    """My conveyors seen gone this turn (MapMem.lost3, kind/direction/F1 copied before clear_building): each one that
    was on the line of a harvester H of mine when H last delivered, in the same direction, joins H's bundle. Tiles of
    my task's chain.ring plan are left out (B1's ring, 14.7 item 7: barriers there, never a conveyor of a line)."""
    mem = b.mem
    lost = mem.lost3
    mem.lost3 = []
    tk = b.task
    ring = tk.get("ring_tiles", ()) if tk is not None else ()
    W = b.W
    for t, d, f1 in lost:
        hs = b.r3_path.get(t)
        if not hs or t in ring:
            continue
        for h in sorted(hs):
            if hs[h] != d:
                continue
            bun = b.r3_lost.setdefault(h, {})
            bun[t] = (d, r, f1)
            _r3log(b, ct, r, "lost h=%s t=%s d=%d f1=%d k=%d" % (_xy(W, h), _xy(W, t), d, 1 if f1 else 0, len(bun)))


def _r3_end(b, ct, r, h, why):
    bun = b.r3_lost.pop(h, None)
    b.r3_last.pop(h, None)
    for k in [k for k in b.r3_tile if k[0] == h]:
        del b.r3_tile[k]
    if bun is not None:
        _r3log(b, ct, r, "end h=%s why=%s k=%d" % (_xy(b.W, h), why, len(bun)))
    if b.r3_act is not None and b.r3_act["h"] == h:
        # the bundle ended under the acting R3: H delivers again (deliv), every tile holds my conveyor in its old
        # direction (alldone) or H is gone from my map (hgone). "act" (argument 10 14.2 item 5): H delivering ends the act
        # with its own reason, deliv
        if why == "deliv" and b.lp.relay == "act":
            _act_end(b, ct, r, "deliv", "bundle")
        else:
            _act_end(b, ct, r, "h-dead" if why == "hgone" else "done", why)
    if h in b.r3_defer:
        if why == "deliv":
            _r3_drop(b, ct, r, h, why)
        else:
            _r3_release(b, ct, r, h, why)


def _bundle_walk(b, ct, miss):
    """Steps from my tile to a tile beside one of the bundle's empty tiles (0 when I stand on one), -1 with none or no way."""
    mem = b.mem
    W = b.W
    pos = ct.get_position()
    st = set()
    for t in miss:
        for v, dd in mem.nbrs(t):
            if b.standable(v) and v not in mem.mines:
                st.add(v)
    here = pos.y * W + pos.x
    if here in st:
        return 0
    if st:
        pth = walk_bfs(mem, here, st, b.tmpb)
        return len(pth) if pth is not None else -1
    return -1


def _hold_window(b, ct, h):
    """Build fix presend10 (docs/build-presend10-2026-11-25.md R3): the longest a base reopen of H may be held, W = walk + k +
    8 rounds (14.7 item 6: the window R3 has to lay k tiles), counted from the hold. None = do not hold: no tile of the bundle
    is empty, or no way to a tile beside one (R3 cannot act, so the hold would only delay the base reopen)."""
    bun = b.r3_lost.get(h)
    if not bun:
        return None
    miss = [t for t in bun if b.mem.bkind[t] == 0]
    if not miss:
        return None
    walk = _bundle_walk(b, ct, miss)
    if walk < 0:
        return None
    return walk + len(miss) + 8


def relay_eval(b, ct, r, busy, act=False):
    """Each turn of a builder with a bundle: would R3 fire now (14.5 as amended in 14.7)? busy = the branch that took the
    turn, or None at R3's place in Builder.turn (before the task). Logs a `fire` line once per H, and a `near` line with
    every failing condition (the first one first) whenever that list changes. Reads my map only; no action.
    act (line.relay True, at R3's place): return (H, k, walk, W, missing tiles) at the first fire, the rest of the
    bundles waiting for a later turn; and an H whose reopen is held (b.r3_defer) gets it back once R3 can no longer act on
    it here (used, nof1, other, occ: _r3_release). Returns None otherwise."""
    mem = b.mem
    W = b.W
    sp = None
    conn = None
    for h in sorted(b.r3_lost):
        bun = b.r3_lost[h]
        if h not in mem.harv:
            _r3_end(b, ct, r, h, "hgone")
            continue
        if conn is None:
            conn = b.connected_peek(r)
        if b.delivered_on(h, conn):
            _r3_end(b, ct, r, h, "deliv")
            continue
        if sp is None:
            sp = spikes.enemy_spikes(mem)
        miss = []
        other = []
        occ = []
        for t in sorted(bun):
            d = bun[t][0]
            k = mem.bkind[t]
            if k == 0:
                st = "miss"
                miss.append(t)
            elif k == K_CONV and mem.bteam[t] == 1:
                st = "done" if mem.bdir[t] == d else "other"
                if st == "other":
                    other.append(t)
            else:
                st = "occ"
                occ.append(t)
            if st in ("done", "other") and b.r3_tile.get((h, t)) != st:
                # 14.7 item 1: my conveyor already in the old direction = done; another direction = stop (a branch)
                _r3log(b, ct, r, "tile h=%s t=%s %s d=%d now=%d" % (_xy(W, h), _xy(W, t), st, d, mem.bdir[t]))
            b.r3_tile[(h, t)] = st
        if not miss and not other and not occ:
            _r3_end(b, ct, r, h, "alldone")
            continue
        fails = []
        if h in b.r3_used:
            fails.append("used")
        if h in b.r3_own:
            fails.append("owned")       # "act" (argument 10 14.2 item 1): another builder's act on H is live
        if busy is not None:
            fails.append("busy:" + busy)
        else:
            if b.ld is not None:
                fails.append("busy:ldheld")
            if b.num is None:
                fails.append("busy:nonum")
            elif b.num in b.ctrl["pulsers"]:
                fails.append("busy:pulser")
            elif b.num in b.ctrl["cull"]:
                fails.append("busy:cull")
            if b.eco:
                fails.append("busy:eco")
        if other:
            fails.append("other")
        if occ:
            fails.append("occ")
        if any(not bun[t][2] for t in miss):
            fails.append("nof1")
        if any(_cheb1(W, s, t) for t in miss for s in sp):
            fails.append("tspike")
        if any(_cheb1(W, s, h) for s in sp):
            fails.append("hspike")
        k = len(miss)
        if (ROUND_LIMIT - 1 - r) * HARV_OUT < CONV_TI * k:
            fails.append("end")
        if h in b.r3_defer:
            why = "used" if "used" in fails else "nof1" if "nof1" in fails else "other" if other else "occ" if occ else None
            if why is None and "end" in fails:
                why = "end"         # presend10: the game ends before the bundle could pay: it never can act
            if why is None and h not in b.r3_used and r >= b.r3_cap.get(h, r):
                why = "cap"         # presend10: R3 has not acted within W of the hold (tspike, hspike, busy, or just slow)
            if why is not None:
                _r3_release(b, ct, r, h, why)
        if fails and (fails[0] == "used" or b.r3_last.get(h) == ",".join(fails)):
            continue
        vis = 0
        try:
            vis = 1 if any(ct.is_in_vision(Position(t % W, t // W)) for t in miss) else 0
        except Exception:
            pass
        tiles = " ".join("%s:%d:%d" % (_xy(W, t), bun[t][0], 1 if bun[t][2] else 0) for t in miss)
        if not fails and act and b.lp.relay == "act" and not _send_round(b, r):
            continue                    # "act": a fire waits for my report round (the owner's claim goes out with it)
        if not fails:
            b.r3_used.add(h)
            b.r3_last[h] = "fire"
            walk = _bundle_walk(b, ct, miss)
            _r3log(b, ct, r, "fire h=%s k=%d walk=%d W=%d vis=%d tiles=%s" % (
                _xy(W, h), k, walk, (walk + k + 8) if walk >= 0 else -1, vis, tiles))
            if act:
                return (h, k, walk, (walk + k + 8) if walk >= 0 else -1, miss)
            continue
        key = ",".join(fails)
        b.r3_last[h] = key
        _r3log(b, ct, r, "near h=%s fail=%s k=%d vis=%d tiles=%s" % (_xy(W, h), key, k, vis, tiles))
    return None


# ---- line.relay True: the acting R3 (selection-argument-9 14.5-14.7; docs/build-r3active-2026-11-25.md)

# R3_TI_WAIT — rounds a bundle may wait for titanium in all before it stops (end reason "ti"). The passive income alone
#   is 10 Ti every 4 rounds (doc:1326, FLOW_WINDOW = the output period), more than one conveyor (CONV_TI 3 Ti x the
#   cost scale, doc:1334); still short after FLOW_WINDOW rounds of waiting means the team's titanium goes elsewhere, and
#   the window W (14.7 item 6: walk + k + 4 + 4) has no more room for a wait (Ti waits are the "late" branch, 14.7 item 6).
R3_TI_WAIT = FLOW_WINDOW


def relay_site(b, ct, r):
    """R3's place in Builder.turn (before the task, 14.7 item 7). "shadow": relay_eval, log only, the turn is not used.
    True / "act": go on with the bundle in hand (_act_step), or start one when relay_eval fires. Returns True when R3 used
    the turn (a move, a build, or a wait at the tile); the task then waits for a later turn.
    "act" (argument 10 14.2 item 1, the owner rule): a fire goes out only in my report round (relay_eval, _send_round) with
    my claim on H (relay_claim); the even worker number of the round's pair starts at once, the odd one starts the next
    round unless the even one claimed the same H in the same round (relay_claims)."""
    if b.lp.relay is not True and b.lp.relay != "act":
        relay_eval(b, ct, r, None)
        return False
    if b.r3_act is not None and _act_step(b, ct, r):
        return True
    if not b.r3_lost:
        return False
    f = relay_eval(b, ct, r, None, act=True)
    if f is None:
        return False
    if b.lp.relay == "act":
        relay_claim(b, f[0], R3_CLAIM_START)
        b.r3_cl = (f[0], r)
        if b.num & 1:
            b.r3_pend = (f, r)          # the odd one of the pair: start next round unless the even one claimed H too
            _r3log(b, ct, r, "claim h=%s pend" % _xy(b.W, f[0]))
            _ev(b, "fire", r, f[0], "why=pend k=%d walk=%d W=%d" % (f[1], f[2], f[3]))
            return False
    _act_start(b, ct, r, f, 0)
    return _act_step(b, ct, r)


def _act_start(b, ct, r, f, pend):
    h, k, walk, Wn, miss = f
    W = b.W
    b.r3_act = {"h": h, "r0": r, "k": k, "walk0": walk, "W": Wn, "built": 0, "spent": 0, "tiw": 0, "moves": 0,
                "waits": 0, "paused": 0, "pauses": 0, "inp": False, "pn": 0}
    b.path = None
    st = _st(b)
    st["r3_fire"] = st.get("r3_fire", 0) + 1
    _r3log(b, ct, r, "act h=%s k=%d walk=%d W=%d" % (_xy(W, h), k, walk, Wn))
    _ev(b, "start", r, h, "why=fire k=%d walk=%d W=%d pend=%d" % (k, walk, Wn, pend))
    # one token (tools/replay/dl_decode.py reads 8 fields); the dot and the line's tile are H
    dl(b.cfg, ct, "line", "relay", "k=%d,tiles=%s" % (k, ";".join(_xy(W, t) for t in miss)), (h % W, h // W), b)


# ---- line.relay "act": the owner rule (argument 10 14.2 item 1) over the report slots
# R3_CLAIM_START / R3_CLAIM_END — an R_REOPEN on H's tile whose stamp is the write round (r & 511) XOR this value: my act on
#   H starts / ends. A plain R_REOPEN carries the write round itself (builder.send_report), so the core and the builders tell
#   a claim from a reopen by the XOR with the round the word was written in (the round before the reader's: one writer per
#   slot and round, every word is read the round after it is written). The core ignores a claim (core_claim_msg).
R3_CLAIM_START = 256
R3_CLAIM_END = 128


def _send_round(b, r):
    """My report round (Builder.send_report's rotation): the round my claim is written, with the one of my pair partner."""
    if b.num is None:
        return False
    P = max(1, (max(1, b.head[4]) + 1) // 2)
    return r % P == (b.num // 2) % P


def relay_claim(b, h, kind):
    """Queue a claim on H (start or end); send_report writes it first, ahead of every other report."""
    b.queue.append({"typ": comms.R_REOPEN, "x": h % b.W, "y": h // b.W, "sent": 0, "r3c": kind})


def relay_claims(b, ct, r):
    """"act", Builder.read_comms: read the claims of the last round in the two report slots. An owner per H (b.r3_own: H ->
    the worker number of its live act; the lower number when two start H in the same round); an end clears it. Then my
    pending odd fire (relay_site): yield when the even one of my pair claimed the same H in the same round, else start."""
    seen = b.r3_seen
    first = seen[0] is None
    starts = {}
    for k, s in enumerate(comms.S_REP):
        v = ct.read_store(s)
        if v == seen[k]:
            continue
        seen[k] = v
        if first:
            continue                    # my first read: a word of an earlier round is not told apart (no claim of mine yet)
        x, y, typ, snd, stamp, valid = comms.unpack_report(v)
        if typ != comms.R_REOPEN or not valid or snd == b.num:
            continue
        d = stamp ^ ((r - 1) & 511)
        h = y * b.W + x
        if d == R3_CLAIM_END:
            if b.r3_own.get(h) == snd:
                del b.r3_own[h]
        elif d == R3_CLAIM_START:
            if b.r3_cl == (h, r - 1) and snd > b.num:
                continue                # the odd one of my pair claimed my H in my round: it yields (it reads mine)
            starts.setdefault(h, []).append(snd)
    nid = ct.read_store(comms.S_NEWID)
    if nid != b.r3_nid:
        if b.r3_nid is not None:
            n = ct.read_store(comms.S_NEWNUM) & 63      # a new worker took this number: its earlier owner is gone
            for h in [h for h, o in b.r3_own.items() if o == n]:
                del b.r3_own[h]
        b.r3_nid = nid
    mine = b.r3_act["h"] if b.r3_act is not None else None
    for h, ss in starts.items():
        if h != mine and h not in b.r3_own:
            b.r3_own[h] = min(ss)
    pd = b.r3_pend
    if pd is None:
        return
    b.r3_pend = None
    f, r0 = pd
    h = f[0]
    o = b.r3_own.get(h)
    if o is not None and o < b.num:
        b.r3_used.discard(h)            # not an act of mine: H may be mine later, once that act ends
        b.r3_last[h] = "yield"
        st = _st(b)
        st["r3_yield"] = st.get("r3_yield", 0) + 1
        _r3log(b, ct, r, "yield h=%s to=%d" % (_xy(b.W, h), o))
        _ev(b, "yield", r, h, "why=pair o=%d" % o)
        return
    b.r3_own.pop(h, None)
    _act_start(b, ct, r, f, 1)


def _ev(b, what, r, h, rest):
    """"act": one bookkeeping event of my act, printed by Builder.commit_step as `DL commit relay ...` (debug.log only)."""
    if b.logon:
        try:
            uid = b.ct.get_id()
        except Exception:
            uid = -1
        b.r3_evq.append("DL commit relay %s r%d b%s@%d u%d %s %s" % (what, r, b.num, b.start_round, uid, _xy(b.W, h), rest))


def core_claim_msg(stamp, r):
    """CoreUnit.process_reports, "act": an R_REOPEN that is a builder's claim (relay_claims), not a reopen: ignored."""
    return (stamp ^ ((r - 1) & 511)) in (R3_CLAIM_START, R3_CLAIM_END)


def relay_pause(b, ct, r, br):
    """"act" (argument 10 14.2 item 4), Builder.commit_step: another branch took a turn of the act in hand: the act pauses
    (it is not ended); the round is not counted against W. relay_resume: the act took the turn again."""
    a = b.r3_act
    a["paused"] += 1
    if not a["inp"]:
        a["inp"] = True
        a["pauses"] += 1
        a["pn"] = 0
    a["pn"] += 1
    st = _st(b)
    st["r3_pause_rounds"] = st.get("r3_pause_rounds", 0) + 1
    _ev(b, "pause", r, a["h"], "why=%s n=%d tot=%d" % (br, a["pn"], a["paused"]))


def relay_resume(b, ct, r):
    a = b.r3_act
    if a["inp"]:
        a["inp"] = False
        _ev(b, "resume", r, a["h"], "why=site n=%d tot=%d" % (a["pn"], a["paused"]))


def relay_interrupt(b, ct, r, br):
    """Another branch took a turn of a bundle in hand (squad, hold, defend, emergency, ld, pulse): R3 stops
    for H (no retry: once per H and builder, 14.7 item 5)."""
    _act_end(b, ct, r, "interrupted", br)


def _act_end(b, ct, r, why, note=""):
    a = b.r3_act
    if a is None:
        return False
    b.r3_act = None
    b.path = None
    h = a["h"]
    st = _st(b)
    key = "r3_end_" + "".join(c if c.isalnum() else "_" for c in why)
    st[key] = st.get(key, 0) + 1
    _r3log(b, ct, r, "stop h=%s why=%s%s built=%d spent=%d tiw=%d moves=%d waits=%d rounds=%d k=%d W=%d" % (
        _xy(b.W, h), why, (" note=" + note) if note else "", a["built"], a["spent"], a["tiw"], a["moves"], a["waits"],
        r - a["r0"], a["k"], a["W"]))
    if b.lp.relay == "act":
        relay_claim(b, h, R3_CLAIM_END)     # the owner rule: H is free for another builder's act once this is read
        _ev(b, "end", r, h, "why=%s note=%s built=%d spent=%d used=%d paused=%d pauses=%d k=%d W=%d" % (
            why, note or "-", a["built"], a["spent"], r - a["r0"] - a["paused"], a["paused"], a["pauses"], a["k"], a["W"]))
    if why != "done" and h in b.r3_defer:
        _r3_release(b, ct, r, h, why)
    return False


def _h_stands(b, ct, h):
    """My harvester on H: by vision when H is in my vision, else my map."""
    W = b.W
    P = Position(h % W, h // W)
    try:
        if ct.is_in_vision(P):
            bid = ct.get_tile_building_id(P)
            return bid is not None and ct.get_team(bid) == ct.get_team() and \
                ct.get_entity_type(bid) == EntityType.HARVESTER
    except Exception:
        pass
    return h in b.mem.harv


def _tile_state(b, ct, t, d):
    """empty / done (my conveyor in direction d) / other-dir (my conveyor, another direction) / occupied (any other
    building): by vision when t is in my vision, else my map."""
    W = b.W
    P = Position(t % W, t // W)
    try:
        if ct.is_in_vision(P):
            bid = ct.get_tile_building_id(P)
            if bid is None:
                return "empty"
            if ct.get_team(bid) == ct.get_team() and ct.get_entity_type(bid) == EntityType.CONVEYOR:
                return "done" if DIDX.get(ct.get_direction(bid), -1) + 1 == d else "other-dir"
            return "occupied"
    except Exception:
        pass
    mem = b.mem
    k = mem.bkind[t]
    if k == 0:
        return "empty"
    if k == K_CONV and mem.bteam[t] == 1:
        return "done" if mem.bdir[t] == d else "other-dir"
    return "occupied"


def _act_step(b, ct, r):
    """One turn of the bundle in hand. Every turn, before anything: H stands (vision, else map), no enemy spike my map
    holds (or this turn sees) within Chebyshev 1 of H or of a missing tile, each bundle tile empty or my conveyor in
    its old direction (done); another direction or another building stops the bundle. Then build the missing tile
    beside me (the tile and its 8 neighbours read by vision right before the build), or walk to a tile beside one.
    Returns True when the turn was used; every stop returns False and marks nothing new (H is used since the fire)."""
    a = b.r3_act
    h = a["h"]
    mem = b.mem
    W = b.W
    act = b.lp.relay == "act"
    if act and h in mem.harv and b.delivered_on(h, b.connected_peek(r)):
        return _act_end(b, ct, r, "deliv")      # argument 10 14.2 item 5: H delivers (whoever linked it), first
    bun = b.r3_lost.get(h)
    if bun is None:
        return _act_end(b, ct, r, "done", "nobundle")
    if not _h_stands(b, ct, h):
        return _act_end(b, ct, r, "h-dead")
    sp = spikes.enemy_spikes(mem)
    if any(_cheb1(W, s, h) for s in sp) or _live_enemy_spikes(b, ct, h, -1):
        return _act_end(b, ct, r, "spike", "h")
    miss = []
    for t in sorted(bun):
        st = _tile_state(b, ct, t, bun[t][0])
        if st == "other-dir" and act:
            return _act_end(b, ct, r, "race_lost", _xy(W, t))   # 14.2 item 2: another line of mine took the tile first
        if st == "other-dir" or st == "occupied":
            return _act_end(b, ct, r, st, _xy(W, t))
        if st == "empty":
            miss.append(t)
    if not miss:
        return _act_end(b, ct, r, "done")
    if any(_cheb1(W, s, t) for t in miss for s in sp):
        return _act_end(b, ct, r, "spike", "tile")
    if a["W"] >= 0 and r - a["r0"] - a.get("paused", 0) > a["W"]:
        return _act_end(b, ct, r, "late")       # "act" (14.2 item 4): W counts the rounds the act used the turn only
    if (ROUND_LIMIT - 1 - r) * HARV_OUT < CONV_TI * len(miss):
        return _act_end(b, ct, r, "end")
    pos = ct.get_position()
    here = pos.y * W + pos.x
    adj = [t for t in miss if mem.dir_between(here, t) >= 0]
    if adj:
        t = adj[0]
        d = bun[t][0]
        if _live_enemy_spikes(b, ct, t, -1):
            return _act_end(b, ct, r, "spike", "tile")
        if not ct.can_act():
            a["waits"] += 1
            return True
        cost = ct.get_conveyor_cost()
        if ct.get_global_resources() < cost:
            a["tiw"] += 1
            if a["tiw"] > R3_TI_WAIT:
                return _act_end(b, ct, r, "ti")
            return True
        P = Position(t % W, t // W)
        if not ct.can_build_conveyor(P, DIRS[d - 1]):
            return _act_end(b, ct, r, "cannot", _xy(W, t))
        ct.build_conveyor(P, DIRS[d - 1])
        mem.set_building(t, -1, K_CONV, 1, d)
        b.did = True
        a["built"] += 1
        a["spent"] += cost
        _r3log(b, ct, r, "build h=%s t=%s d=%d cost=%d left=%d" % (_xy(W, h), _xy(W, t), d, cost, len(miss) - 1))
        return True
    goals = set()
    for t in miss:
        goals.update(_stand(b, t))
    if not goals:
        return _act_end(b, ct, r, "nostand")
    res = b.go(ct, goals, ("r3", h))
    if res == "nopath":
        return _act_end(b, ct, r, "nopath")
    if res == "moved":
        a["moves"] += 1
    else:
        a["waits"] += 1
    return True


def _r3_holds(b, h):
    """The base reopen of H waits (F10): H has a bundle R3 can still lay here (not used, or in hand) whose every tile was
    lost with a spike beside it (F1); the other fire conditions (busy, spikes) can still change."""
    bun = b.r3_lost.get(h)
    if not bun:
        return False
    if h in b.r3_used and not (b.r3_act is not None and b.r3_act["h"] == h):
        return False
    return all(v[2] for v in bun.values())


def _r3_release(b, ct, r, h, why):
    """Send the held base reopen of H now (reopen_check's message), if its ore is still closed on my board."""
    r0 = b.r3_defer.pop(h, None)
    b.r3_cap.pop(h, None)
    if r0 is None:
        return
    W = b.W
    xy = (h % W, h // W)
    if xy in b.board_closed:
        b.queue.append({"typ": comms.R_REOPEN, "x": xy[0], "y": xy[1], "sent": 0})
        _st(b)["ld_reopen"] += 1
        b.ev("ld reopen (%d,%d) r3 %s" % (xy[0], xy[1], why))
        _r3log(b, ct, r, "reopen-sent h=%d,%d why=%s held=%d" % (xy[0], xy[1], why, r - r0))
    else:
        _r3log(b, ct, r, "reopen-drop h=%d,%d why=%s held=%d" % (xy[0], xy[1], why + "+open", r - r0))


def _r3_drop(b, ct, r, h, why):
    r0 = b.r3_defer.pop(h, None)
    b.r3_cap.pop(h, None)
    if r0 is not None:
        # H delivers again: the core's copy of the hold is cancelled (the hold flag with W = 0), twice
        b.queue.append({"typ": comms.R_REOPEN, "x": h % b.W, "y": h // b.W, "sent": 0, "st": R3_HOLD_FLAG, "n": 2})
        _r3log(b, ct, r, "reopen-drop h=%s why=%s held=%d" % (_xy(b.W, h), why, r - r0))


def _stand(b, t):
    mem = b.mem
    sp = spikes.enemy_spikes(mem)
    out = [v for v, d in mem.nbrs(t) if b.standable(v) and v not in mem.mines and not spikes.in_reach(b.W, v, sp)]
    if not out:
        out = [v for v, d in mem.nbrs(t) if b.standable(v) and v not in mem.mines]
    return out


def _walk(b, ct, r, t, key):
    st = _stand(b, t)
    if not st:
        release(b, r, "nostand", refuse=True)
        return False
    res = b.go(ct, set(st), key)
    if res == "nopath":
        release(b, r, "nopath", refuse=True)
        return False
    return True


def builder_respond(b, ct, r):
    """The alert this builder answers, one action or move (v14 linedef.respond). Returns True when the turn was used."""
    ld = b.ld
    if ld is None:
        return False
    p = b.lp
    mem = b.mem
    W = b.W
    T = ld["T"]
    P = Position(T % W, T // W)
    _st(b)["ld_rounds"] += 1
    if ld.get("hold"):
        return hold(b, ct, r)
    kind = ld.get("kind")
    if kind == "cover" or kind == "relink":
        # K1 (package 4, the "mine_any" form answers on the alert branch) / K2; an exception gives the turn on (12.10 11)
        try:
            return cover_respond(b, ct, r) if kind == "cover" else relink_respond(b, ct, r)
        except Exception:
            _st(b)["k_errors"] = _st(b).get("k_errors", 0) + 1
            p4(b, "%s error" % kind, T)
            return False
    pos = ct.get_position()
    here = pos.y * W + pos.x
    adj = mem.dir_between(here, T) >= 0
    tur = mem.eturrets.get(T)
    if not ct.is_in_vision(P) and ld.get("g") is None and (tur is None or tur[0] != EntityType.SPIKE) \
            and not (mem.bteam[T] == 1 and mem.bkind[T] in LINEK):
        # a tile the core named that my map does not show as mine or as an enemy spike: walk until I see it, then read
        # it on the spot (dropping it here would make the core name me again every STORE_LAG rounds)
        return _walk(b, ct, r, T, ("ld", T))
    if tur is not None and tur[0] == EntityType.SPIKE:
        return duel(b, ct, r)
    if ld.get("g") is not None:
        return duel(b, ct, r)
    if p.corners and _is_corner(b, T):
        return corner(b, ct, r)
    if mem.bteam[T] == 1 and mem.bkind[T] in LINEK:
        if ld["was"] is None:
            ld["was"] = (mem.bkind[T], mem.bdir[T])
        if not p.heal:
            return _drop(b, r, "heal off")
        if not ct.is_in_vision(P):
            return _walk(b, ct, r, T, ("ld", T))
        bid = ct.get_tile_building_id(P)
        if bid is None:
            return _walk(b, ct, r, T, ("ld", T))
        hp = ct.get_hp(bid)
        mx = ct.get_max_hp(bid)
        eb = _enemy_builders(b, ct)
        kadj = sum(1 for e in eb if abs(e % W - P.x) + abs(e // W - P.y) == 1)
        if kadj >= 3 and _friends_beside(b, ct, T) + (1 if adj else 0) < world_home.g_of(kadj):
            return _drop(b, r, "k>=3 alone")
        if adj:
            if hp <= mx - HEAL_HP and ct.can_heal(P):
                ct.heal(P)
                b.did = True
                _st(b)["ld_heals"] += 1
                return True
            if hp > mx - HEAL_HP and not eb:
                release(b, r, "healed")
                return False
            return True
        return _walk(b, ct, r, T, ("ld", T))
    if mem.bkind[T] == 0:
        c = b.core_xy()
        entr = comms.entrance_tiles(c[0], c[1]) if c is not None else []
        if ld["was"] is not None and p.rebuild:
            return rebuild(b, ct, r, adj)
        if p.ring and (T % W, T // W) in entr:
            return ring(b, ct, r, adj, entr)
        return _drop(b, r, "empty")
    return _drop(b, r, "occupied")


# ---- package 4 (docs/selection-argument-13.md 12.10 6, 7, 9; 14.2): K1 cover and K2 relink, builder side
def p4(b, what, T, rest=""):
    """`DL pkg4 <what> ...` (run_dlog.p4) for builder b at tile index T (None: its own tile)."""
    p4log(b.cfg, b.ct, b, what, None if T is None else (T % b.W, T // b.W), rest)


def _k_refuse(b, r, kind, why):
    p4(b, "%s refuse" % kind, b.ld["T"], "why=%s" % why)
    return _drop(b, r, "%s %s" % (kind, why))


def _mine_hv_after(ct):
    """The harvester price once my mine stands: a mine adds 1% to the team scale (R-SCALE-01, doc:1395, doc:1688); the
    price is floor(20 x scale) (R-SCALE-01). Never below the engine's price now."""
    hv = ct.get_harvester_cost()
    try:
        sc = float(ct.get_scale_percent())
        if sc <= 10:
            sc *= 100.0                   # a percentage (R-SCALE-02); a factor is read as one
        hv1 = int(20 * (sc + 1.0) / 100.0 + 1e-9)
    except Exception:
        hv1 = hv
    return max(hv, hv1)


def _k_spikes_by(b, T):
    """Enemy spikes of my map among the 8 neighbours of T, and whether every one of them is in my vision now."""
    W = b.W
    sp = [s for s in spikes.enemy_spikes(b.mem) if _cheb1(W, s, T)]
    seen = all(b.ct.is_in_vision(Position(s % W, s // W)) for s in sp)
    return sp, seen


def cover_respond(b, ct, r):
    """K1 (12.10 6): lay my mine on the cover tile T the core named. Ends: a building on T (my mine: `done`, else
    `occupied`), an enemy spike beside T (`spiked`), no line tile of mine beside T while I see all of its 8 neighbours
    (`untarget`), no stand / no path. A bot on T or a stock short of mine + the harvester at the raised scale: the turn goes
    back to the chain (the alert stays; DL `wait`, commit_step). Returns True when the turn was used."""
    mem = b.mem
    W = b.W
    ld = b.ld
    T = ld["T"]
    P = Position(T % W, T // W)
    if not ct.is_in_vision(P):
        # my map may be stale there: walk until I see the tile, then read it on the spot (as builder_respond does)
        st = _stand(b, T)
        if not st:
            return _k_refuse(b, r, "cover", "nostand")
        if b.go(ct, set(st), ("ldc", T)) == "nopath":
            return _k_refuse(b, r, "cover", "nopath")
        return True
    if mem.bkind[T] != 0:
        if mem.bkind[T] == K_MINE and mem.bteam[T] == 1:
            p4(b, "cover end", T, "why=done")
            release(b, r, "cover done")
            return False
        return _k_refuse(b, r, "cover", "occupied")
    sp, seen = _k_spikes_by(b, T)
    if sp and seen:
        return _k_refuse(b, r, "cover", "spiked")
    x, y = T % W, T // W
    nb = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < b.H]
    if all(ct.is_in_vision(Position(a, c)) for a, c in nb) and \
            not any(mem.bteam[c * W + a] == 1 and mem.bkind[c * W + a] in LINEK for a, c in nb):
        return _k_refuse(b, r, "cover", "untarget")
    pos = ct.get_position()
    here = pos.y * W + pos.x
    if mem.dir_between(here, T) < 0 or sp:
        st = _stand(b, T)
        if not st:
            return _k_refuse(b, r, "cover", "nostand")
        res = b.go(ct, set(st), ("ldc", T))
        if res == "nopath":
            return _k_refuse(b, r, "cover", "nopath")
        return True
    if not ct.can_act():
        return True
    try:
        bot = ct.get_tile_builder_bot_id(P)
    except Exception:
        bot = None
    if bot is not None:
        ld["kw"] = "bot"
        return False                            # nothing can be built under a bot but a conveyor (R-BLD-02)
    ti0 = ct.get_global_resources()
    mc = ct.get_mine_cost()
    hv1 = _mine_hv_after(ct)
    if ti0 - mc < hv1:
        ld["kw"] = "ti"
        return False
    if not ct.can_build_mine(P):
        return _k_refuse(b, r, "cover", "occupied")      # something stands there that my map does not show
    if world_econ.hold(b, ct, "cover_mine", mc):
        ld["kw"] = "ti"
        return False
    ct.build_mine(P)
    mem.set_building(T, -1, K_MINE, 1, 0)
    b.did = True
    _st(b)["k1_mines"] = _st(b).get("k1_mines", 0) + 1
    p4(b, "cover mine", T, "ti0=%d mc=%d hv=%d" % (ti0, mc, hv1))
    p4(b, "cover after", T, "ti=%d hv=%d" % (ct.get_global_resources(), ct.get_harvester_cost()))
    dl(b.cfg, ct, "ring.cover", "mine", "mine", (P.x, P.y), b)
    release(b, r, "cover mine")
    return True


def _up_harv_gone(b, T, d):
    """K2's gate G1 (12.5): follow my map up the line that fed T (a conveyor of mine facing the tile, 64 tiles at most);
    True when the end of it is beside a tile where I saw my harvester die (mem.harv_gone) and no harvester of mine stands
    beside the traced tiles. Unknown (no such end): False (relink)."""
    mem = b.mem
    cur = T
    seen = {T}
    for _ in range(64):
        nxt = None
        for v, dd in mem.nbrs(cur):
            if mem.bkind[v] == K_HARV and mem.bteam[v] == 1:
                return False
            if v not in seen and mem.bkind[v] == K_CONV and mem.bteam[v] == 1 and mem.bdir[v] > 0 and \
                    mem.step(v, mem.bdir[v] - 1) == cur:
                nxt = v
        if nxt is None:
            return any(v in mem.harv_gone for v, dd in mem.nbrs(cur))
        seen.add(nxt)
        cur = nxt
    return False


def relink_respond(b, ct, r):
    """K2 (12.10 6): re-lay the conveyor the core named, in the lost direction (the alert's), by dec_line.rebuild. Ends: my
    conveyor on T (`done`), another building (`occupied`), my map saw the line's harvester die (G1 `noharv`), an enemy
    spike I see beside T (`spike`; one my map holds out of my sight: walk until I see the tile), no stand / no path."""
    mem = b.mem
    W = b.W
    ld = b.ld
    T = ld["T"]
    if not ct.is_in_vision(Position(T % W, T // W)):
        # my map may be stale there (the conveyor the spike killed): walk until I see the tile
        st = _stand(b, T)
        if not st:
            return _k_refuse(b, r, "relink", "nostand")
        if b.go(ct, set(st), ("ldr", T)) == "nopath":
            return _k_refuse(b, r, "relink", "nopath")
        return True
    if mem.bkind[T] == K_CONV and mem.bteam[T] == 1:
        p4(b, "relink end", T, "why=done")
        release(b, r, "relink done")
        return False
    if mem.bkind[T] != 0:
        return _k_refuse(b, r, "relink", "occupied")
    d = ld.get("kdir") or 0
    if _up_harv_gone(b, T, d):
        return _k_refuse(b, r, "relink", "noharv")
    sp, seen = _k_spikes_by(b, T)
    if sp and seen:
        return _k_refuse(b, r, "relink", "spike")
    pos = ct.get_position()
    adj = mem.dir_between(pos.y * W + pos.x, T) >= 0
    if sp or not adj:
        st = _stand(b, T)
        if not st:
            return _k_refuse(b, r, "relink", "nostand")
        res = b.go(ct, set(st), ("ldr", T))
        if res == "nopath":
            return _k_refuse(b, r, "relink", "nopath")
        return True
    ld["was"] = (K_CONV, d + 1)
    ti0 = ct.get_global_resources()
    used = rebuild(b, ct, r, adj)
    if b.ld is None:
        why = getattr(b, "ld_why", "") or ""
        p4(b, "relink refuse", T, "why=%s" % ("spike" if "spike" in why else "occupied" if "cannot" in why else "nodir"))
        return used
    if b.did and mem.bkind[T] == K_CONV and mem.bteam[T] == 1:
        p4(b, "relink build", T, "dir=%d ti0=%d ti=%d" % (d, ti0, ct.get_global_resources()))
        dl(b.cfg, ct, "line.relink", "build", "conv", (T % W, T // W), b)
        p4(b, "relink end", T, "why=done")
        release(b, r, "relink built")
    elif used and not b.did:
        ld["kw"] = "ti" if ct.get_global_resources() < ct.get_conveyor_cost() else "act"
    return used


def k_wait(b, ct, r, st):
    """commit_step (12.10 6): the builder holding a K alert gave this turn to another branch: `DL pkg4 cover|relink wait`
    once per change of the branch (st) or of the reason the alert gave the turn back (bot, ti)."""
    ld = b.ld
    if ld is None or ld.get("kind") is None:
        b.k_wait_last = None
        return
    key = (ld["T"], st, ld.get("kw"))
    if st == "ld" and ld.get("kw") is None:
        return                                  # the alert had the turn (a walk, a wait for the cooldown): no line
    if key != b.k_wait_last:
        b.k_wait_last = key
        p4(b, "%s wait" % ld["kind"], ld["T"], "st=%s%s" % (st, "" if ld.get("kw") is None else " kw=" + ld["kw"]))
    ld["kw"] = None


def _own_mine_spot(b, g, en):
    """K1 (12.10 7): tile g holds my mine and would be a spike spot without it (spikes.spot_ok's other conditions)."""
    mem = b.mem
    if not mem.own_mine(g) or g in mem.mines:
        return False
    if en is not None and spikes.cheb_block(g % b.W, g // b.W, en) <= 1:
        return False        # R-SPK-02
    return True


def _is_corner(b, T):
    c = b.core_xy()
    if c is None:
        return False
    return (T % b.W, T // b.W) in ((c[0] - 1, c[1] - 1), (c[0] + 2, c[1] - 1), (c[0] - 1, c[1] + 2), (c[0] + 2, c[1] + 2))


def corner(b, ct, r):
    """v13 ring.corners (docs/selection-argument-4.md 5.3, trigger of docs/selection-argument-5.md 5.4): the core named a
    corner tile of my ring; the duel's enemy spike is the one at d2 beside it, the spot is the corner itself, the rest is
    line.duel2's (n_e = 1, heal from outside reach, the 14-round clock). Every end is a refusal (once per corner)."""
    ld = b.ld
    T = ld["T"]
    if "E" not in ld:
        W = b.W
        c = b.core_xy()
        cand = [s for s in spikes.enemy_spikes(b.mem) if _cheb1(W, s, T) and
                max(max(c[0] - s % W, 0, s % W - (c[0] + 1)), max(c[1] - s // W, 0, s // W - (c[1] + 1))) == 2]
        if not cand:
            return _drop(b, r, "corner no spike")
        ld["E"] = min(cand)
        ld["spot"] = T
    return duel(b, ct, r)


def _drop(b, r, why):
    release(b, r, why, refuse=True)
    return False


def rebuild(b, ct, r, adj):
    mem = b.mem
    W = b.W
    ld = b.ld
    T = ld["T"]
    P = Position(T % W, T // W)
    if _spiked(b, T):
        return _drop(b, r, "spike reach")
    if b.cp.backoff and world_threat.backoff_on(b, ct, T, r):
        dl(b.cfg, ct, "claim.backoff", "skip", "rebuild", (T % W, T // W), b)
        return _drop(b, r, "backoff")      # claim.backoff (v33r): a tile where my building died in enemy reach, kept
    if not adj:
        return _walk(b, ct, r, T, ("ldr", T))
    kind, dr = ld["was"]
    if not ct.can_act():
        return True
    if kind == K_HARV:
        cost = ct.get_harvester_cost()
        if ct.get_global_resources() < cost:
            return True
        if ct.can_build_harvester(P):
            ct.build_harvester(P)
            mem.set_building(T, -1, K_HARV, 1, 0)
            b.did = True
            _st(b)["ld_rebuilds"] += 1
            return True
        return _drop(b, r, "cannot rebuild harvester")
    if dr <= 0:
        return _drop(b, r, "no direction")
    cost = ct.get_conveyor_cost()
    if ct.get_global_resources() < cost:
        return True
    if ct.can_build_conveyor(P, DIRS[dr - 1]):
        ct.build_conveyor(P, DIRS[dr - 1])
        mem.set_building(T, -1, K_CONV, 1, dr)
        b.did = True
        _st(b)["ld_rebuilds"] += 1
        b.ev("ld rebuild (%d,%d)" % (T % W, T // W))
        return True
    return _drop(b, r, "cannot rebuild conveyor")


def ring(b, ct, r, adj, entr):
    mem = b.mem
    W = b.W
    c = b.core_xy()
    pos = ct.get_position()
    sp = spikes.enemy_spikes(mem)      # never inside a live enemy spike's reach (its strike costs the enemy nothing: P7)
    if b.lp.ring2:
        # v12 ring.hold2 (docs/selection-argument-3.md 5.4): only the tile the core named (the core keeps the tiles
        # lost after a placement, HomeState.ring_lost, out of its alerts; the builder does not know them, so it does not
        # pick another tile as ring.hold does). Implementation choice, not in the design text: it keeps rule 3 of 5.4
        # with no new message.
        T = b.ld["T"]
        if not (mem.env[T] == 1 and mem.bkind[T] == 0 and T not in mem.mines and not spikes.in_reach(W, T, sp)):
            return _drop(b, r, "ring2 tile not free")
        free = [(0, T)]
        entr = ()
    else:
        free = []
    for x, y in entr:
        if 0 <= x < W and 0 <= y < b.H:
            i = y * W + x
            if mem.env[i] == 1 and mem.bkind[i] == 0 and i not in mem.mines and not spikes.in_reach(W, i, sp):
                free.append((abs(x - pos.x) + abs(y - pos.y), i))
    if not free:
        release(b, r, "ring full")
        return False
    free.sort()
    t = free[0][1]
    if t != b.ld["T"]:
        b.ld["T"] = t
        adj = mem.dir_between(pos.y * W + pos.x, t) >= 0
    P = Position(t % W, t // W)
    d = world_home.into_core_dir(P.x, P.y, c[0], c[1])
    if not adj:
        return _walk(b, ct, r, t, ("ldg", t))
    if not dec_strike.spend_ok(b, ct, ct.get_conveyor_cost()):
        release(b, r, "ring unpaid")       # not a refusal: the core names a builder again once it is paid for
        return False
    if not ct.can_act():
        return True
    if ct.can_build_conveyor(P, d):
        ct.build_conveyor(P, d)
        mem.set_building(t, -1, K_CONV, 1, DIRS.index(d) + 1)
        b.did = True
        _st(b)["ld_ring_conv"] += 1
        b.ev("ld ring conveyor (%d,%d)" % (P.x, P.y))
        return True
    return _drop(b, r, "ring cannot build")


def _live_enemy_spikes(b, ct, gi, T):
    """Enemy spikes other than T on the 8 neighbours of gi that this turn sees."""
    W = b.W
    me = ct.get_team()
    n = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x = gi % W + dx
            y = gi // W + dy
            j = y * W + x
            if (dx or dy) and 0 <= x < W and 0 <= y < b.H and j != T:
                P = Position(x, y)
                try:
                    if ct.is_in_vision(P):
                        bid = ct.get_tile_building_id(P)
                        if bid is not None and ct.get_team(bid) != me and ct.get_entity_type(bid) == EntityType.SPIKE:
                            n += 1
                except Exception:
                    pass
    return n


def _finish(b, ct, ld, T, why):
    """unspike.finish (v136, read here too): True when the enemy spike T is in my sight with at most `hp` HP and this duel
    was finished fewer than `tries` times (each True counts one)."""
    fin = b.cfg["unspike"]["finish"]
    if not fin or ld.get("fin", 0) >= fin[1]:
        return False
    W = b.W
    P = Position(T % W, T // W)
    try:
        if not ct.is_in_vision(P):
            return False
        bid = ct.get_tile_building_id(P)
        if bid is None or ct.get_team(bid) == ct.get_team():
            return False
        hp = ct.get_hp(bid)
    except Exception:
        return False
    if hp > fin[0]:
        return False
    try:
        # winning the heal race: no enemy builder on an orthogonal neighbour of the target (the only tiles it is healed
        # from, R-HEAL-01) in my sight; with one there a heal +4 a round outruns my spike's 3 a round
        me = ct.get_team()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            Q = Position(P.x + dx, P.y + dy)
            if 0 <= Q.x < b.W and 0 <= Q.y < b.H and ct.is_in_vision(Q):
                u = ct.get_tile_builder_bot_id(Q)
                if u is not None and ct.get_team(u) != me:
                    return False
    except Exception:
        return False
    ld["fin"] = ld.get("fin", 0) + 1
    dl(b.cfg, ct, "spike.duel", "finish", "duel %s hp=%d n=%d" % (why, hp, ld["fin"]), (P.x, P.y), b)
    return True


def duel(b, ct, r):
    mem = b.mem
    W = b.W
    ld = b.ld
    T = ld.get("E", ld["T"])       # ring.corners: the alert tile is the corner, the target the enemy spike beside it
    cn = "spot" in ld
    sp = spikes.enemy_spikes(mem)
    p = b.lp
    d3 = p.out_on and not cn and not world_home.core_vision(b, T % W, T // W)
    if T not in sp:
        # line.duel3: the core cannot see an out-of-vision target go, so the end is a refusal (it ends the target for the
        # game, HomeState.duel_done); in the core's vision the core sees it itself (v12); ring.corners: a refusal too
        release(b, r, "enemy spike gone", refuse=d3 or cn)
        return False
    g = ld.get("g")
    if g is not None and g not in mem.myturrets and _finish(b, ct, ld, T, "lost"):
        ld.pop("g", None)               # unspike.finish (v136): the enemy spike is nearly dead: my spike goes up again
        ld.pop("gr", None)
        g = None
    if g is not None:
        if g not in mem.myturrets:
            return _drop(b, r, "duel2 my spike gone")   # a refusal: the core ends this target (HomeState.duel_done)
        if r - ld["gr"] >= answer.spike_clock(EntityType.SPIKE) and _finish(b, ct, ld, T, "clock"):
            ld["gr"] = r                # unspike.finish (v136): keep healing my spike, the enemy spike is nearly dead
        if r - ld["gr"] >= answer.spike_clock(EntityType.SPIKE):
            # v12 line.duel2 (docs/selection-argument-3.md 5.4 item 3): the spike clock (14) has run since my spike went
            # up and the enemy spike still stands: it is being healed or out-hit (P18); let it go, my spike stays (the
            # core takes the target out of its duel alerts for the game: HomeState.duel_done)
            _st(b)["ld_duel2_stop"] = _st(b).get("ld_duel2_stop", 0) + 1
            dl(b.cfg, ct, "line.duel", "out_vision.clocked" if d3 else "in_vision.clocked", "duel_stop", None, b)
            return _drop(b, r, "duel2 clock")
        pos = ct.get_position()
        here = pos.y * W + pos.x
        if mem.dir_between(here, g) >= 0 and not spikes.in_reach(W, here, sp):
            P = Position(g % W, g // W)
            bid = ct.get_tile_building_id(P)
            if bid is not None and ct.get_hp(bid) <= ct.get_max_hp(bid) - HEAL_HP and ct.can_heal(P):
                ct.heal(P)
                b.did = True
                _st(b)["ld_heals"] += 1
            return True
        sd = spikes.stands(b, g, sp)
        if not sd:
            return _drop(b, r, "no guard stand")
        res = b.go(ct, set(sd), ("ldd", g))
        if res == "nopath":
            return _drop(b, r, "guard nopath")
        return True
    en = mem.enemy_guess(b.core_xy())
    pos = ct.get_position()
    best = None
    others = [s2 for s2 in sp if s2 != T]
    if spikes.my_spike_near(mem, T) is not None:
        return _drop(b, r, "duel2 dueled")    # one spike of mine per enemy spike and game (5.4 item 3)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            gx = T % W + dx
            gy = T // W + dy
            if cn and gy * W + gx != ld["spot"]:
                continue                # ring.corners: the corner is the only spot
            if (dx or dy) and 0 <= gx < W and 0 <= gy < b.H:
                gi = gy * W + gx
                if spikes.in_reach(W, gi, others):
                    continue            # line.duel2 (5.4 item 1): n_e = 1 only; with n_e >= 2 one healer loses (P18)
                if d3 and world_home.core_vision(b, gx, gy):
                    continue            # line.duel3: its spikes stand out of the core's vision (in it: line.duel2's share)
                if p.relink and gi in b.relink_heard:
                    continue            # K2 (12.10 7): a lost line tile the core named for re-laying is no duel spot
                if gi not in ld.get("bad", ()) and (spikes.spot_ok(b, gi, en) or
                                                     (p.cover and _own_mine_spot(b, gi, en))) and \
                        not reconnect.seals(b, ct, gi):   # reconnect.seal (v135): no duel spike that shuts my walk
                    sd = spikes.stands(b, gi, sp)
                    if sd:
                        d = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in sd)
                        if best is None or (d, gi) < best[:2]:
                            best = (d, gi, sd)
    if best is None:
        return _drop(b, r, "no duel spot")
    gi, sd = best[1], best[2]
    pos_i = pos.y * W + pos.x
    if pos_i in sd and not _duel_pay(b, ct):
        return True           # beside the spot, waiting for the titanium (the salvo's share is never touched)
    res = b.go(ct, set(sd), ("ldd", gi))
    if res == "nopath":
        ld.setdefault("bad", set()).add(gi)
        return True                        # another spot next round; none left: "no duel spot"
    if res != "here":
        return True
    if not ct.can_act() or ct.get_global_resources() < ct.get_spike_cost():
        return True
    P = Position(gi % W, gi // W)
    if _live_enemy_spikes(b, ct, gi, T) > 0:
        # line.duel2 (5.4 item 1): n_e = 1 checked on what this turn sees, right before the build (my map may not hold
        # an enemy spike placed since; added after the scene games found two placements with n_e = 2)
        ld.setdefault("bad", set()).add(gi)
        return True
    if p.cover and mem.own_mine(gi):
        # K1 (12.10 7): my cover mine on the duel spot is destroyed and the spike built in the same round (R-MIN-09)
        if not ct.can_destroy(P):
            ld.setdefault("bad", set()).add(gi)
            return True
        ct.destroy(P)
        mem.clear_building(gi)
        p4(b, "cover yield", gi, "why=duel")
    if ct.can_build_spike(P):
        ct.build_spike(P)
        mem.set_building(gi, -1, 6, 1, 0)
        mem.myturrets[gi] = EntityType.SPIKE
        b.did = True
        ld["g"] = gi
        ld["gr"] = r
        _st(b)["ld_duel_spikes"] += 1
        dl(b.cfg, ct, "line.duel", "out_vision.clocked" if d3 else "in_vision.clocked", "duel_spike", (gi % W, gi // W),
           b)
        if d3:
            _st(b)["ld_duel3_spikes"] = _st(b).get("ld_duel3_spikes", 0) + 1
        if cn:
            _st(b)["ld_corner_spikes"] = _st(b).get("ld_corner_spikes", 0) + 1
        if b.logon:
            b.ev("ld duel spike (%d,%d) on (%d,%d)%s ne=%d" % (gi % W, gi // W, T % W, T // W,
                                                              " d3" if d3 else " corner" if cn else "",
                                                              _live_enemy_spikes(b, ct, gi, T) + 1))
        return True
    ld.setdefault("bad", set()).add(gi)    # something stands there that my map does not show
    return True


# =====================================================================================================================
# core side (v14 homestate.HomeState: the duel ledger of update and remote_report, corner_spots, make_alerts)
# =====================================================================================================================
def core_reopen_hold(cl, core, x, y, sender, stamp, r):
    """CoreUnit.process_reports, an R_REOPEN, line.relay True (build fix presend10): the core keeps the held reopen of a
    builder (the hold flag in the stamp, W in its low 8 bits): the ore stays closed until that builder sends the plain
    reopen (released), cancels (stamp W = 0: H delivers again), W + 4 rounds have passed since the message, or the sender is
    no longer one of my workers (core_relay_tick). Returns True for a hold or cancel message; any other R_REOPEN of that ore
    ends the hold and is handled as before (returns False)."""
    xy = (x, y)
    if stamp & R3_HOLD_FLAG:
        w = stamp & 255
        if w == 0:
            if cl.r3_hold.pop(xy, None) is not None:
                core.stats["r3_core_cancel"] = core.stats.get("r3_core_cancel", 0) + 1
        else:
            cl.r3_hold[xy] = (sender, r + w + 4)
            core.stats["r3_core_hold"] = core.stats.get("r3_core_hold", 0) + 1
        return True
    cl.r3_hold.pop(xy, None)
    return False


def core_relay_tick(cl, core, r):
    """CoreUnit.turn, after the reports: a held reopen whose sender died or whose W ran out is sent now (the core does
    what the plain R_REOPEN does: a closed ore opens)."""
    if not cl.r3_hold:
        return
    for xy, (snd, dead) in list(cl.r3_hold.items()):
        why = "death" if snd not in core.workers else "cap" if r >= dead else None
        if why is None:
            continue
        del cl.r3_hold[xy]
        e = core.ores.get(xy)
        if e is not None and e["state"] == comms.ST_CLOSED:
            e["state"] = comms.ST_OPEN
            e["asg"] = comms.ASG_NONE
            key = "r3_core_sent_" + why
            core.stats[key] = core.stats.get(key, 0) + 1


class CoreLine:
    """The core's line-answer and duel state. The facts it reads are core.hs (world_home.HomeState); what it decides
    (the alert list and its responders) it publishes there: hs.alerts, hs.asg, hs.alerted, hs.pairs, hs.carry,
    hs.g_need."""

    def __init__(self, core, cfg):
        p = bind(cfg)
        self.p = p
        self.r3_hold = {}            # line.relay True: ore (x, y) -> (the holding builder's number, the round its hold lapses)
        cx, cy = core.cx, core.cy
        # v12 line.duel2 (5.4 item 3) = v15 in_vision clocked: enemy spikes taken out of the duel alerts for the game: a
        # spike of mine seen beside it for more than the spike clock (14), or seen beside it and then gone while it stands
        self.duel_seen = {}
        self.duel_done = set()
        self.dl_named = set()        # decision log only: in-vision duel targets already logged (DL ... alert)
        self.duel_alerted = set()    # every tile ever named in a clocked duel alert (a refusal may come when it no
                                     # longer is one)
        # v13 line.duel3 (5.2 as amended in 13.2 O2) = v15 out_vision clocked: enemy spikes out of my vision that a
        # builder saw touching a line of mine that was delivering (R_THREAT status R_THREAT_DUEL3): (x, y) -> reporter.
        # Named as duel alerts (the reporter first) until a refusal ends them for the game (duel_done). They do not
        # change cls (the class stays the state of the line the core sees).
        self.d3 = {}
        # v13 ring.corners (docs/selection-argument-4.md 5.3; trigger of docs/selection-argument-5.md 5.4): a duel on an
        # enemy spike at d2 is named on a free corner tile of my ring beside it (the spot), once per corner and game; a
        # refusal of a corner alert (every end of that duel) ends the corner and its enemy spike for the game
        self.corner_tiles = [(cx - 1, cy - 1), (cx + 2, cy - 1), (cx - 1, cy + 2), (cx + 2, cy + 2)]
        self.corner_done = set()
        self.corner_for = {}         # corner (x, y) named -> the enemy spike (x, y) its duel is on
        # ring.hold: the trigger (an enemy barrier on my ring, or an entrance conveyor lost to the enemy) and the free
        # entrance tiles; v12 ring.hold2 (docs/selection-argument-3.md 5.4): the trigger is an enemy barrier on my ring
        # only; an entrance tile the "ring" alert named (ring_sent) on which my conveyor then stood (ring_placed) and was
        # lost (ring_lost) is never named again this game
        self.ring_trig = False
        self.free_entr = []
        self.ring_sent = set()
        self.ring_placed = set()
        self.ring_lost = set()
        # line.hold (hypotheses 2026-11-25 C1): (x, y) of my harvester -> worker numbers that told me they hold it
        # (R_THREAT_HOLD); they are named for no other alert and count as alert holders (gate.reserve2) while it lasts
        self.holds = {}
        # package 4 (docs/selection-argument-13.md 12.10 4-5, 14): K1 one cover tile at a time (cov_cur, its responder
        # cov_n), K2 the lost tiles named; the DL bookkeeping of what was last said per tile (a line when it changes)
        hs = core.hs
        hs.cov_on = bool(p.cover and hs.on)
        hs.rel_on = bool(p.relink and hs.on)
        hs.live_on = bool(p.live and p.kon and hs.on)
        hs.rfix = bool(p.rfix and hs.rel_on)
        self.rel_fixdl = set()       # line.relink_fix: tiles whose alert the fix let through (one DL dot each)
        self.cov_cur = None
        self.cov_n = None
        self.cov_al = False          # cov_cur is in the alert list (`cover alert` said for it)
        self.cov_skip = {}           # tile -> the last skip reason said
        self.cov_queued = set()      # tiles said `queue` while they wait
        self.rel_named = {}          # relink tile -> the worker number last said in `relink alert` (None: none named)
        self.rel_skip = {}
        self.k_nobody = {}           # (kind, tile) -> the last "nobody" reason said (noidle / outranked / refuse)


def _k_core_dl(core, ct, what, xy, rest=""):
    p4log(core.cfg, ct, None, what, xy, rest)


def _k_cover_alerts(ln, core, ct, r, al, kinds):
    """K1, core side (12.10 5, 14.2, 14.3): one cover tile at a time; its alert is the lightest of all (-0.5: every other
    alert weighs 1 or more). Every skip reason is said once per tile when it changes: queue (another tile has the turn),
    ti (no tile opened: stock < harvester + mine), wait (the open tile's alert held back: stock < harvester + mine),
    spiked (a delivering tile with an enemy spike beside it), untarget (a waiting tile left the targets), and from the
    responder loop noidle / outranked / refuse."""
    hs = core.hs
    tg = hs.cover_targets
    for xy in hs.cov_clear:
        _k_core_dl(core, ct, "cover clear", xy)
    cur = ln.cov_cur
    if cur is not None and cur not in tg:
        if cur in hs.cov_mines or cur in hs.mine_at or cur in hs.enemy_at:
            why = "done bld=%s" % ("mine" if cur in hs.cov_mines else "line" if cur in hs.mine_at else "enemy")
        elif hs.cover_why.get(cur) == "spiked":
            why = "spiked"
        else:
            why = "untarget"
        _k_core_dl(core, ct, "cover end", cur, "why=%s n=%s" % (why, "-" if ln.cov_n is None else ln.cov_n))
        ln.cov_cur = None
        ln.cov_n = None
        ln.cov_al = False
        ln.cov_skip.pop(cur, None)
        ln.k_nobody.pop(("cover", cur), None)
    if ln.cov_n is not None and ln.cov_cur is not None:
        if ln.cov_n not in core.workers:
            _k_core_dl(core, ct, "cover end", ln.cov_cur, "why=dead n=%d" % ln.cov_n)
            ln.cov_n = None
        elif core.raid_off and ln.cov_n == core.raid_num:
            _k_core_dl(core, ct, "cover end", ln.cov_cur, "why=raider n=%d" % ln.cov_n)
            ln.cov_n = None
    for xy, w in sorted(hs.cover_why.items()):
        if w == "spiked" and ln.cov_skip.get(xy) != "spiked":
            ln.cov_skip[xy] = "spiked"
            _k_core_dl(core, ct, "cover skip", xy, "why=spiked")
    for xy in [xy for xy, w in ln.cov_skip.items() if w == "spiked" and hs.cover_why.get(xy) != "spiked"]:
        del ln.cov_skip[xy]                     # no longer spiked: a new spike says it again
    for xy in sorted(xy for xy in ln.cov_queued if xy not in tg):
        ln.cov_queued.discard(xy)
        if xy != ln.cov_cur:
            _k_core_dl(core, ct, "cover skip", xy, "why=untarget")
            ln.cov_skip.pop(xy, None)
    gate = ct.get_global_resources() >= ct.get_harvester_cost() + ct.get_mine_cost()
    if gate and tg and core.lam.gated("cover", world_econ.RHO_MINE):
        gate = False        # econ.lambda (v48): a K1 cover mine (rho 1.3) waits while titanium buys more elsewhere
    if ln.cov_cur is None and tg:
        if hs.cov_near:
            best = min(tg, key=lambda t: (hs._dcore(t), -tg[t], t))   # v44 ring.cover_near: the nearest band first
        else:
            best = min(tg, key=lambda t: (-tg[t], hs._dcore(t), t))   # v40 ring.cover_band: the nearer band first on a tie (band 2: v39)
        if gate:
            ln.cov_cur = best
            ln.cov_queued.discard(best)
        elif ln.cov_skip.get(best) != "ti":
            ln.cov_skip[best] = "ti"
            _k_core_dl(core, ct, "cover skip", best, "why=ti ti=%d" % ct.get_global_resources())
    for xy in sorted(tg):
        if xy != ln.cov_cur and xy not in ln.cov_queued and ln.cov_cur is not None:
            ln.cov_queued.add(xy)
            ln.cov_skip[xy] = "queue"
            _k_core_dl(core, ct, "cover skip", xy, "why=queue cur=%d,%d" % ln.cov_cur)
    if ln.cov_cur is None:
        return
    if not gate:
        if ln.cov_skip.get(ln.cov_cur) != "wait":
            ln.cov_skip[ln.cov_cur] = "wait"
            _k_core_dl(core, ct, "cover skip", ln.cov_cur, "why=wait ti=%d" % ct.get_global_resources())
        return
    if ln.cov_skip.get(ln.cov_cur) == "wait":
        ln.cov_skip.pop(ln.cov_cur, None)
    al.append((-0.5, ln.cov_cur, "cover", 1))
    kinds[ln.cov_cur] = (comms.KA_COVER, 0)


def _k_relink_weight(hs, core, xy, d, mine_at):
    """The flow a re-laid conveyor on xy (direction d) would carry: hs.weight from the tile it points to (xy itself when it
    is an entrance)."""
    if xy in hs.eset:
        return hs.weight(core, xy, mine_at)
    nx = (xy[0] + world_home.DXY[d][0], xy[1] + world_home.DXY[d][1])
    return hs.weight(core, nx, mine_at)


def _k_relink_alerts(ln, core, ct, r, al, kinds, mine_at):
    """K2, core side (12.10 5): each lost tile of relink_lost that this round's sensing shows empty, no enemy spike beside
    (espikes_all), in my vision, a conveyor paid for, and a standing feeder up its line. Skip reasons said once per tile when
    they change: vision, occupied (a building of mine that is no line tile, e.g. my duel spike), spike, ti, nofeed."""
    hs = core.hs
    for xy, why, e in hs.relink_ends:
        _k_core_dl(core, ct, "relink end", xy, "why=%s lost_r=%d" % (why, e["r"]))
        ln.rel_named.pop(xy, None)
        ln.rel_skip.pop(xy, None)
        ln.k_nobody.pop(("relink", xy), None)
    cheb1 = world_home.cheb1
    for xy in sorted(hs.relink_lost):
        e = hs.relink_lost[xy]
        P = Position(xy[0], xy[1])
        why = None
        if not (hs.in_core_vision(xy[0], xy[1]) and ct.is_in_vision(P)):
            why = "vision"
        elif ct.get_tile_building_id(P) is not None:
            why = "occupied"
        elif any(cheb1(xy, sp) for sp in hs.espikes_all):
            why = "spike"
        elif ct.get_global_resources() < ct.get_conveyor_cost():
            why = "ti"
        else:
            g = hs.relink_live(xy, mine_at)
            if g is None:
                why = "nofeed"
            elif hs.rfix and xy not in ln.rel_fixdl and (e.get("why") == "hit" or g == xy or
                                                        (hs.live_on and g not in hs.live)):
                # line.relink_fix let this alert through (a builder's hit, an unseen feeder, a feeder live before the cut)
                ln.rel_fixdl.add(xy)
                _k_core_dl(core, ct, "relink fix", xy, "why=%s g=%d,%d lost_r=%d" % (e.get("why"), g[0], g[1], e["r"]))
                dl(core.cfg, ct, "line.relink", "fix", e.get("why") or "-", xy)
        if why is not None:
            if ln.rel_skip.get(xy) != why:
                ln.rel_skip[xy] = why
                _k_core_dl(core, ct, "relink skip", xy, "why=%s lost_r=%d" % (why, e["r"]))
            if xy in ln.rel_named:
                del ln.rel_named[xy]
            continue
        ln.rel_skip.pop(xy, None)
        w = _k_relink_weight(hs, core, xy, e["d"], mine_at)
        al.append((-w, xy, "relink", 1))
        kinds[xy] = (comms.KA_RELINK, e["d"])


def _k_named(ln, core, ct, r, xy, kind, got, why_none):
    """The DL of a K alert's responder (12.10 5): `alert` when the alert enters the list or its responder changes
    (n=- : nobody); with nobody, `skip why=noidle|outranked|refuse` once per change."""
    hs = core.hs
    n = got[0] if got else None
    if kind == "cover":
        if not ln.cov_al or n != ln.cov_n:
            ln.cov_al = True
            _k_core_dl(core, ct, "cover alert", xy, "n=%s w=%d" % ("-" if n is None else n, hs.cover_targets.get(xy, 0)))
            dl(core.cfg, ct, "ring.cover", "alert", "n%s" % ("-" if n is None else n), xy)
            ln.cov_n = n
        if n is None and ln.k_nobody.get((kind, xy)) != why_none:
            ln.k_nobody[(kind, xy)] = why_none
            _k_core_dl(core, ct, "cover skip", xy, "why=%s" % why_none)
        elif n is not None:
            ln.k_nobody.pop((kind, xy), None)
    else:
        e = hs.relink_lost.get(xy)
        if xy not in ln.rel_named or ln.rel_named[xy] != n:
            ln.rel_named[xy] = n
            _k_core_dl(core, ct, "relink alert", xy, "n=%s lost_r=%d dir=%d" % ("-" if n is None else n,
                                                                              e["r"] if e else -1, e["d"] if e else -1))
            dl(core.cfg, ct, "line.relink", "alert", "n%s" % ("-" if n is None else n), xy)
        if n is None and ln.k_nobody.get((kind, xy)) != why_none:
            ln.k_nobody[(kind, xy)] = why_none
            _k_core_dl(core, ct, "relink skip", xy, "why=%s" % why_none)
        elif n is not None:
            ln.k_nobody.pop((kind, xy), None)


def _core_events(ln, hs):
    """The reports of this round (world_home.HomeState.events) in arrival order: v14 HomeState.remote_report's ledger."""
    p = ln.p
    st = hs.stats
    for kind, x, y, sender in hs.events:
        if kind == "hold" or kind == "unhold":
            if kind == "hold":
                ln.holds.setdefault((x, y), set()).add(sender)
            elif (x, y) in ln.holds:
                ln.holds[(x, y)].discard(sender)
                if not ln.holds[(x, y)]:
                    del ln.holds[(x, y)]
            continue
        if kind == "duel3":
            if p.out_on and (x, y) not in ln.duel_done and not hs.in_core_vision(x, y):
                if (x, y) not in ln.d3:
                    st["d3_reports"] = st.get("d3_reports", 0) + 1
                ln.d3.setdefault((x, y), sender)
            continue
        # a refusal
        if p.corners and (x, y) in ln.corner_for:
            ln.corner_done.add((x, y))
            e = ln.corner_for.pop((x, y))
            if e not in ln.duel_done:
                ln.duel_done.add(e)
                st["duel2_done"] = st.get("duel2_done", 0) + 1
            st["corner_done"] = st.get("corner_done", 0) + 1
        if (x, y) in ln.duel_alerted and (x, y) not in ln.duel_done:
            # line.duel2 (5.4 item 3, "one duel per enemy spike and game"): any refusal of a clocked duel alert ends that
            # target for the game. Added after the scene games: a second builder re-dueled an enemy spike whose first
            # duel spike was lost out of the core's sight (experiments/2026-11-21-v12-local/scene.txt, "AGAIN")
            ln.duel_done.add((x, y))
            st["duel2_done"] = st.get("duel2_done", 0) + 1
    hs.events = []


def core_turn(ln, core, ct, r):
    """Once a core round, right after world_home.HomeState.update (same round, same order as v14 HomeState.update)."""
    hs = core.hs
    if not hs.on:
        return
    p = ln.p
    _core_events(ln, hs)
    if ln.holds:
        # a hold ends with its holder, or, where the core sees the tile, with the harvester or the spikes beside it
        for xy in list(ln.holds):
            ln.holds[xy] = set(n for n in ln.holds[xy] if n in core.workers)
            seen = hs.in_core_vision(xy[0], xy[1]) and ct.is_in_vision(Position(xy[0], xy[1]))
            if not ln.holds[xy] or (seen and (xy not in hs.mine_at or
                                               not any(world_home.cheb1(xy, s) for s in hs.espikes_all))):
                del ln.holds[xy]
    mysp = world_home.my_spikes(hs)
    for s in hs.espikes_all:
        near = any(world_home.cheb1(s, m) and s != m for m in mysp)
        if near and s not in ln.duel_seen:
            ln.duel_seen[s] = r
        if s in ln.duel_seen and s not in ln.duel_done and \
                (not near or r - ln.duel_seen[s] > answer.spike_clock(EntityType.SPIKE)):
            ln.duel_done.add(s)
            hs.stats["duel2_done"] = hs.stats.get("duel2_done", 0) + 1
    if hs.entr_lost and not p.ring2:
        ln.ring_trig = True
    if any(et == EntityType.BARRIER for x, y, et in hs.ering):
        ln.ring_trig = True
    mine_at = hs.mine_at
    if p.ring2:
        for xy in ln.ring_sent:
            if xy in mine_at:
                ln.ring_placed.add(xy)
        for xy in [xy for xy in ln.ring_placed if xy not in mine_at]:
            if ct.is_in_vision(Position(xy[0], xy[1])):
                ln.ring_placed.discard(xy)
                ln.ring_lost.add(xy)
                hs.stats["ring2_lost"] = hs.stats.get("ring2_lost", 0) + 1
    ln.free_entr = []
    if ln.ring_trig:
        espikes_all = hs.espikes_all
        enemy_at = hs.enemy_at
        for xy in hs.etiles:
            x, y = xy
            if 0 <= x < hs.W and 0 <= y < hs.H and xy not in mine_at and xy not in enemy_at and \
                    not any(world_home.cheb1(xy, s) for s in espikes_all) and xy not in ln.ring_lost:
                P = Position(x, y)
                try:
                    if ct.is_in_vision(P) and ct.get_tile_env(P) == Environment.EMPTY and \
                            ct.get_tile_building_id(P) is None:
                        ln.free_entr.append(xy)
                except Exception:
                    pass
    make_alerts(ln, core, ct, r, mine_at)


def corner_spots(ln, hs, ct, mine_at):
    """ring.corners: enemy spike at d2 (Chebyshev 2 from my 2x2 block, R-CORE-01) -> the free corner tile of my ring
    beside it, not used before this game (corner_done), with no other live enemy spike in reach of it (n_e = 1, the
    rule of line.duel2: argument 3 P18). A corner already named for a spike stays its spot. No corner: the spike
    gets a plain duel alert (as without the switch)."""
    cheb1 = world_home.cheb1
    es = [s for s in hs.espikes]
    allsp = set(es)
    out = {}
    for c, s in ln.corner_for.items():
        if s in allsp and s not in ln.duel_done:
            out[s] = c
    used = set(out.values())
    for s in es:
        if s in out or s in ln.duel_done:
            continue
        d = max(max(hs.cx - s[0], 0, s[0] - (hs.cx + 1)), max(hs.cy - s[1], 0, s[1] - (hs.cy + 1)))
        if d != 2:
            continue
        for c in ln.corner_tiles:
            if c in ln.corner_done or c in used or not cheb1(c, s):
                continue
            x, y = c
            if not (0 <= x < hs.W and 0 <= y < hs.H) or c in mine_at:
                continue
            if any(cheb1(c, o) for o in allsp if o != s):
                continue            # n_e >= 2
            P = Position(x, y)
            try:
                if not (ct.is_in_vision(P) and ct.get_tile_env(P) == Environment.EMPTY and
                        ct.get_tile_building_id(P) is None):
                    continue
            except Exception:
                continue
            out[s] = c
            used.add(c)
            break
    return out


def make_alerts(ln, core, ct, r, mine_at):
    """The alert list in order of the flow a loss would cut, and its responders (published on core.hs)."""
    hs = core.hs
    p = ln.p
    cheb1 = world_home.cheb1
    al = []
    for xy, h in hs.hits.items():
        if h["spike"]:
            continue                          # a spike-touched tile dies before an answer arrives (duel instead)
        al.append((-hs.weight(core, xy, mine_at), xy, "heal", world_home.g_of(h["k"])))
    for xy, s in hs.remote.items():
        if xy not in hs.hits:
            al.append((-1.0, xy, "remote", 1))
    cfor = {}
    if p.corners:
        cfor = corner_spots(ln, hs, ct, mine_at)
    for s in hs.espikes:
        if s in ln.duel_done:
            continue
        w = max([hs.weight(core, t, mine_at) for t in mine_at if cheb1(s, t)] or [1.0])
        c = cfor.get(s)
        if c is not None:
            # ring.corners: the alert names the corner tile (the builder reads the enemy spike beside it)
            if c not in ln.corner_for:
                hs.stats["corner_alerts"] = hs.stats.get("corner_alerts", 0) + 1
            ln.corner_for[c] = s
            al.append((-w, c, "corner", 1))
            continue
        ln.duel_alerted.add(s)
        if s not in ln.dl_named:
            # decision log (v15 seeding step): the core's own act of the in-vision duel, naming the target
            # (the store changes this round, before any builder's duel_spike line)
            ln.dl_named.add(s)
            dl(core.cfg, ct, "line.duel", "in_vision.clocked", "alert", s)
        al.append((-w, s, "duel", 1))
    if p.out_on:
        for s in [s for s in ln.d3 if s in ln.duel_done]:
            del ln.d3[s]
        for s in sorted(ln.d3):
            ln.duel_alerted.add(s)
            al.append((-1.0, s, "duel3", 1))      # the core does not see that line: weight 1
    if p.ring and ln.ring_trig and ln.free_entr:
        al.append((-100.0, ln.free_entr[0], "ring", 1))
        if p.ring2:
            ln.ring_sent.add(ln.free_entr[0])
    kinds = {}
    if p.kon:
        # package 4 (12.10 5): with both switches off not one line of this function changes
        try:
            if hs.rel_on:
                _k_relink_alerts(ln, core, ct, r, al, kinds, mine_at)
            if hs.cov_on:
                _k_cover_alerts(ln, core, ct, r, al, kinds)
        except Exception:
            al = [a for a in al if a[2] not in ("cover", "relink")]
            kinds = {}
            hs.stats["k_errors"] = hs.stats.get("k_errors", 0) + 1
            _k_core_dl(core, ct, "k error", (hs.cx, hs.cy), "where=alerts")
        if kinds:
            hs.k_ever = True
    hs.kinds = kinds
    al.sort()
    hs.alerts = [(xy, kind, need) for w, xy, kind, need in al]
    live = set(xy for xy, kind, need in hs.alerts)
    for xy in [xy for xy in hs.refused if xy not in live]:
        del hs.refused[xy]
    hs.g_need = sum(need for xy, kind, need in hs.alerts if kind in ("heal", "remote"))
    # responders: keep those already given, fill from free builders nearest the tile (last heartbeat position)
    away = core.strike.squad if core.strike.phase >= comms.PH_GO else set()
    bad = set(away) | set(core.pulsers) | set(core.cull)
    held = set()
    for ns in ln.holds.values():
        held |= ns
    bad |= held                               # line.hold: a holder is named for nothing else
    if core.raid_off and core.raid_num is not None:
        bad.add(core.raid_num)                # raid.off (C1-2): the raider answers no home alert
    old = hs.asg
    asg = {}
    used = set()
    lat = 1 + len(hs.alerts)
    for xy, kind, need in hs.alerts:
        no = hs.refused.get(xy, ())
        keep = [n for n in old.get(xy, []) if n in core.workers and n not in bad and n not in used and n not in no]
        if kind == "duel3" and not keep:
            s = ln.d3.get(xy)
            keep = [s] if s is not None and s in core.workers and s not in bad and s not in used and s not in no else []
        if kind == "remote":
            s = hs.remote.get(xy)
            keep = [s] if s is not None and s in core.workers and s not in bad else []
            if hs.r2:
                # gate.reserve2: every live reporter of the tile keeps answering it
                keep = sorted(n for n in hs.remote_all.get(xy, ()) if n in core.workers and n not in bad
                              and n not in used)
        cands = []
        for n, w in core.workers.items():
            if n in used or n in bad or n in keep or n in no:
                continue
            pos = w.get("pos")
            if pos is None:
                continue
            d = abs(pos[0] - xy[0]) + abs(pos[1] - xy[1])
            if kind == "heal":
                h = hs.hits[xy]
                if not world_home.reach_ok(d, lat, h["hp"], h["k"]):
                    continue
            cands.append((d, n))
        cands.sort()
        got = list(keep)
        for d, n in cands:
            if len(got) >= need:
                break
            got.append(n)
        alone = kind == "heal" and need >= 2 and len(got) < need
        if alone:
            got = []                          # k >= 3: nobody goes alone (the tile is left to the rebuild)
        if kind == "cover" or kind == "relink":
            why_none = None
            if not got:
                free = [n for n, w in core.workers.items() if n not in bad and w.get("pos") is not None]
                if not free:
                    why_none = "noidle"
                elif all(n in used for n in free):
                    why_none = "outranked"
                elif all(n in used or n in no for n in free):
                    why_none = "refuse"
                else:
                    why_none = "noidle"
            try:
                _k_named(ln, core, ct, r, xy, kind, got, why_none)
            except Exception:
                pass                          # bookkeeping lines only (12.10 11)
        if not got and hs.dbg:
            # diagnosis 2 (docs/selection-argument-2.md 5.5, report lines only): why this alert got nobody this round
            if alone:
                why = "alone"
            elif no and any(n in no for n in core.workers):
                why = "refused"
            elif kind == "heal" and any(w.get("pos") is not None and n not in bad and n not in used
                                        for n, w in core.workers.items()):
                why = "reach"
            else:
                why = "nobody"
            hs.stats["al_none_" + why] = hs.stats.get("al_none_" + why, 0) + 1
        if got:
            asg[xy] = got
            used.update(got)
            if xy not in old:
                hs.stats["alerts_new"] += 1
    hs.asg = asg
    hs.alerted = used | held                  # line.hold: holders stay home (gate.reserve2, holders)
    hs.pairs = [(xy, n) for xy, kind, need in hs.alerts for n in asg.get(xy, [])]
    if hs.pairs:
        hs.carry = hs.pairs[r % len(hs.pairs)]
    elif hs.alerts:
        hs.carry = (hs.alerts[r % len(hs.alerts)][0], comms.ASG_NONE)
    else:
        hs.carry = None
