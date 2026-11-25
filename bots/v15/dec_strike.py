"""dec_strike: the sentinel salvo (docs/strategy-v2.md da-6), both sides, in one module (docs/architecture-v15.md 12 item
3, F1; v14 strike.py and squad.py). Core side (StrikeCtl.step, called from CoreUnit.turn): when to leave, who goes,
when to place, when to fire. Builder side (Squad.turn, called from Builder.turn for squad builders): walk to the rally
ring, then build sentinels on the firing tiles. It is the only reader of the strike.*, gate.* and salvo.* settings
(params.py group dec_strike). The other modules reach it only through the questions below (depart_stock_ok,
salvo_need_ti, spend_ok, funded, gate_ti, pay_ok, claim_reserve_on, reads_eharv, counts_ti, hb_ti, holds_fire;
StrikeCtl.home_keep, spawn_held, keeps_reporters, wants_hp_hist) and the declared store fields (S_SQUAD bits 0-18, the
S_HEAD phase, the heartbeat stamp's enemy-harvester count with gate.ahead or fold, titanium only for fold alone: comms.py).

The departure gate's stock test is a method slot (strike.depart, DEPART below):
  threshold  the v14 rule: the stock (ammo // 2 + Voltium) is at least strike.depart_volt.
  fold       (hypotheses 2026-11-25 E3 + A3; the test as amended by selection-argument-9 6.4, 8 W6: (가′)) the
             threshold, and the core does not leave while the strike preparation is folded: my installed titanium
             harvesters are fewer than the enemy titanium harvesters known (core.ti_installed: installed against
             installed, titanium only, the same measure on both sides). While folded the board puts titanium before
             Voltium (dec_claim asks folded()). The builders' questions (core None) keep the threshold.
A formula method (say the stock at which the salvo's expected damage pays for the economy it leaves) is one more
function registered with @depart("<name>") taking (cfg, ct, stock, core); core is None when a builder asks (spend_ok,
dec_claim.duel_pay_wait), so such a method must answer from what a builder knows too, or the builder questions keep the
threshold. The other gates (gate.*) and the squad rules do not change with it.

Rule facts relied on (rules/register.jsonl): a Sentinel hits only the tile it targets (R-SEN-01) and can_fire is True on
an empty tile, where a shot still spends 10 ammo (R-SEN-02), so sentinels shoot only tiles that hold an enemy entity
(turret.py); turrets damage our own buildings (R-TUR-01); attack lines reach 5 tiles straight and 4 diagonally
(R-TUR-02); the core converts ammo at most once per turn, 2 ammo per Voltium (R-AMMO-01, doc:1713)."""
import sys

from fcode import EntityType, Position

import comms
from mapmem import K_HARV
from run_dlog import dl
import world_home
from world_econ import need_ti

from params import BUILDER_SCALE_TI, D8, FLOW_WINDOW, HARV_OUT  # noqa: E402 (params.py world_rules)

NAME = "strike"
DEPART = {}                 # departure stock method name -> function(cfg, ct, stock, core) -> bool
BASE = "threshold"


def depart(name):
    def reg(f):
        DEPART[name] = f
        return f
    return reg


@depart("threshold")
def depart_threshold(cfg, ct, stock, core):
    """v14: the stock (in Voltium: ammo // 2 + Voltium) has reached strike.depart_volt."""
    return stock >= cfg["strike"]["depart_volt"]


@depart("fold")
def depart_fold(cfg, ct, stock, core):
    """E3 + A3: the threshold, and (the core asking) the preparation not folded (StrikeCtl.fold_step)."""
    if not depart_threshold(cfg, ct, stock, core):
        return False
    return core is None or not core.strike.folded


def folded(core):
    """strike.depart = fold and the economy test fails now (StrikeCtl.fold_step): dec_claim's board order puts titanium
    before Voltium (volt.first is set aside while folded)."""
    return core.strike.folded


# ---- questions the other modules ask (architecture 12 F1)
def depart_stock_ok(cfg, ct, stock, core=None):
    """The departure gate's stock test (the bound method strike.depart): True when the stock is enough to leave.
    Asked by the PREP gate, raid.dry (core_unit.raid_step), spend_ok and dec_claim.duel_pay_wait."""
    return DEPART[cfg["strike"]["depart"]](cfg, ct, stock, core)


def salvo_need_ti(cfg, ct):
    """The titanium the salvo's first sentinels need at today's prices (world_econ.need_ti with strike.guns). Asked by
    spike.forward (spikes.py) and spend_ok."""
    return need_ti(ct, cfg["strike"]["guns"])


def spend_ok(b, ct, cost):
    """A spike or a pre-emption conveyor is paid only if the salvo's titanium stays covered once the stock has reached
    the departure gate (the rule of spikes.forward: need_ti). v14 linedef._pay_ok (v15 step 3: world_econ.spend_ok);
    asked by dec_line (duel spike, ring conveyor) and defend.defend_v (turret.verify)."""
    ti = ct.get_global_resources()
    if ti < cost:
        return False
    stock = ct.get_global_ammo() // 2 + ct.get_global_voltium()
    if depart_stock_ok(b.cfg, ct, stock):
        return ti - cost >= salvo_need_ti(b.cfg, ct)
    return True


def reads_eharv(cfg):
    """gate.ahead reads the enemy harvesters each builder knows: its heartbeat stamp carries the count (comms
    pack_hb_stamp; builder.send_report writes it, core_unit.process_reports reads it)."""
    return bool(cfg["gate"]["ahead"]) or cfg["strike"]["depart"] == "fold"


def counts_ti(cfg):
    """strike.depart = fold: the core keeps its count of my installed titanium harvesters (core_unit.ti_installed)."""
    return cfg["strike"]["depart"] == "fold"


def hb_ti(cfg):
    """strike.depart = fold without gate.ahead: the heartbeat's enemy-harvester count is the titanium ones only (the
    builder's map memory gives the ore kind). With gate.ahead on the count stays all kinds (gate.ahead's measure is
    not changed, econ_ahead) and fold reads the core's own sight only."""
    return cfg["strike"]["depart"] == "fold" and not cfg["gate"]["ahead"]


def fold_heartbeat(b, r, ne):
    """strike.depart = fold alone, Builder.send_report: (sender field, stamp) of a heartbeat. ne: the enemy titanium
    harvesters this builder's map memory knows. The extras (comms.HB_EXT, HB_PEND) are written only when this builder's own
    view says the team is behind: ne is more than the titanium ores the board shows closed (map memory's ore kind, env 3: the
    count the core's ti_done follows, an R_DONE closes the entry) plus my own standing harvester whose R_DONE is not out
    yet. Otherwise the base heartbeat (sender = my number, stamp = the round), so the store does not differ from the base
    store while no builder believes the fold could start (build fix 2026-11-25 b1e3fix 2c: the information crosses the store
    only when the fold may need it). HB_PEND: that standing harvester (core_unit.ti_installed counts it: R_DONE is sent
    after the chain delivers, so a harvester with a chain still going was not counted; EMPEROR heimaey r175)."""
    if ne <= 0:
        return b.num, r
    mem = b.mem
    W = b.W
    closed = sum(1 for (x, y) in b.board_closed if mem.env[y * W + x] == 3)
    t = b.task
    pend = 1 if (t is not None and t["O"] not in b.finished and mem.env[t["O"]] == 3 and
                 mem.bkind[t["O"]] == K_HARV and mem.bteam[t["O"]] == 1) else 0
    if ne <= closed + pend:
        return b.num, r
    sender = b.num | comms.HB_EXT | (comms.HB_PEND if pend else 0)
    return sender, comms.pack_hb_stamp(r, ne)


def holds_fire(cfg):
    """Sentinels hold fire until the S_SQUAD fire bit (strike.hold_fire; turret.sentinel_turn)."""
    return bool(cfg["strike"]["hold_fire"])


def claim_reserve_on(core, ct):
    """salvo.reserve holds new claims to the value rule now (dec_claim's assignment): the switch, and the salvo funded
    and not fired (funded)."""
    return ct is not None and core.cfg["salvo"]["reserve"] and funded(core, ct)


def funded(core, ct):
    """salvo.reserve as amended (docs/selection-argument-2.md section 13, review O3): a combat map (StrikeCtl.on), the
    stock (ammo // 2 + voltium) at fire_volt 140 ("ready": the ammo that ends the core, P5) and the salvo not fired.
    Below 140 Voltium, not titanium, is what binds (review O3), so nothing is held there."""
    sk = core.strike
    if not sk.on or sk.phase >= comms.PH_FIRE:
        return False
    return ct.get_global_ammo() // 2 + ct.get_global_voltium() >= sk.sc["fire_volt"]


def gate_ti(core, ct, rise=0.0):
    """The titanium the PLACE gate asks for, min(fire_ti, need_ti) (strike.py GO branch), after a scale rise that adds
    `rise` to need_ti (section 13 / review O7: the value rule aims at the gate it waits for; a rise above 420 moves
    nothing)."""
    return min(core.strike.sc["fire_ti"], core.strike.need_ti(ct) + rise)


def pay_ok(core, ct, cost, rise, m, payback, spent=0):
    """The value rule of salvo.reserve (5.2 as amended in 13; a calculation [model] on rule counts, review O13).
    cost: titanium of the new spending at today's prices; rise: what its scale rise adds to need_ti; m: its conveyors
    (build rounds m + 1, one action a round, R-ACT-01). Allowed when the gate stays covered after paying
    (Ti - C >= gate after the rise); otherwise, if payback (a titanium line), when it pays for itself before the gate
    opens: (C + d) / 2.5 + (m + 1) < W, d = the rise of the gate, W = (gate - Ti) / (2.5 + rate) the rounds still to wait
    (the forecast term of the departure gate, strike.py PREP; 2.5 = a harvester's output and the passive income).
    No haul delay is counted (lenient). spent: titanium already allowed this round (claims are not paid at once)."""
    ti = ct.get_global_resources() - spent
    g0 = gate_ti(core, ct)
    g1 = gate_ti(core, ct, rise)
    if ti - cost >= g1:
        return True
    if not payback:
        return False
    w = (g0 - ti) / (HARV_OUT + max(0.0, core.rate))
    return (cost + (g1 - g0)) / HARV_OUT + (m + 1) < w


class StrikeCtl:
    def __init__(self, cfg, eco):
        self.cfg = cfg
        self.sc = cfg["strike"]
        self.on = self.sc["mode"] == "burst" and not eco
        self.phase = comms.PH_PREP
        self.squad = set()          # worker numbers in the squad
        self.arrived = set()
        self.built = {}             # number -> sentinels it reports built
        self.t_phase = 0
        self.next_try = 0
        self.fire = 0
        self.no_squad_since = -1
        self.all_in = -1            # salvo.first4: round every living squad builder had arrived (-1: not yet)
        self.starve = 0             # gate.recall: rounds in a row in GO starved of Voltium (5.3)
        self.folded = False         # strike.depart = fold: the economy test fails now (fold_step)
        self.fold_run = 0           # fold: rounds in a row the test said the other state

    def total_built(self):
        return sum(self.built.values())

    def report(self, sender, x, y):
        if sender not in self.squad:
            return
        if x == 1:
            self.arrived.add(sender)
        elif x == 2:
            self.built[sender] = max(self.built.get(sender, 0), y)

    def need_ti(self, ct):
        return need_ti(ct, self.sc["guns"])

    # ---- questions the core asks (architecture 12 F1)
    def home_keep(self, core):
        """Builders that stay home while the squad is away (target_builders): strike.home_keep, with gate.reserve the
        healers the hit tiles need (world_home.g_of) if that is more."""
        keep = self.sc["home_keep"]
        if core.hs.on and self.cfg["gate"]["reserve"]:
            keep = max(keep, core.hs.g_need)    # gate.reserve: the healers the hit tiles need (world_home.g_of)
        return keep

    def spawn_held(self, core, ct):
        """salvo.reserve (5.2 as amended in section 13): a builder pays nothing back in titanium, so while the salvo is
        funded it is spawned only when the PLACE gate stays covered after it, need_ti raised by its own scale rise
        (26.4). Not held while fewer than home_keep builders are home (review O5: da-5 keeps two home). True: hold the
        spawn this round (counted in rsv_spawn_held)."""
        if self.cfg["salvo"]["reserve"] and funded(core, ct) and \
                core.n_alive(ct) - self.away() >= self.sc["home_keep"]:
            if ct.get_global_resources() - ct.get_builder_bot_cost() < gate_ti(core, ct, BUILDER_SCALE_TI):
                core.stats["rsv_spawn_held"] = core.stats.get("rsv_spawn_held", 0) + 1
                return True
        return False

    def keeps_reporters(self):
        """gate.reserve2 (docs/selection-argument-2.md 5.4): HomeState keeps every reporter of a remote tile."""
        return bool(self.cfg["gate"]["reserve2"])

    def wants_hp_hist(self):
        """gate.clock reads my core's HP over the last alarm_hold rounds (core_unit.clock_rho)."""
        return bool(self.cfg["gate"]["clock"])

    def travel(self, core):
        """[model] rounds for the squad to walk to the rally ring: Manhattan distance between the cores less the ring."""
        e = core.mem.enemy_guess((core.cx, core.cy))
        if e is None:
            return 30
        return max(5, abs(e[0] - core.cx) + abs(e[1] - core.cy) - self.sc["rally_dist"])

    def fold_step(self, core, ct):
        """strike.depart = fold (hypotheses 2026-11-25 E3 + A3; cards I7 H5, H6, I5 H1, 1단계 가설; the test of
        selection-argument-9 6.4 as amended in 8 W6, (가′)): the preparation is folded while my installed titanium
        harvesters are fewer than the enemy titanium harvesters known (core.ti_installed: installed against installed,
        titanium only, on both sides). Before, the test set a lagging measure (my inflow, an exponential mean from 0)
        against one that does not lag (harvesters seen), and a delivery against an installation (8 W6,
        docs/prep-next-build-e3-a2-a4.md E3); gate.ahead keeps that measure (econ_ahead, not changed).
        Constants (8 W6: from the rules or the argument text, not tuned):
          tie   equal counts do not fold. The fold is for being behind (the longer clock should not race, I7 H6); the
                local threshold written before the result (selection-argument-9 9 item 2) counts a fold as a misfire
                when my installed titanium harvesters are >= the enemy's, so a tie is "not behind".
          FLOW_WINDOW  the fold STARTS only after the test has said "behind" FLOW_WINDOW (4) rounds in a row; it ENDS at the
                first round the test says "not behind" (below).
                A harvester outputs one stack every 4 rounds (R-HAR-02, doc:1219), so a count difference that lasts
                less than one output period moves at most one stack per harvester of difference; and my R_DONE reaches
                the core a round or more after the build (the report queue, then the store read one round later,
                R-STORE-03, STORE_LAG 2), within the window when nothing else is queued (추론).
        The decision log marks each start and end (the core's board order and its departure change from that round)."""
        mine, theirs = core.ti_installed(ct, core.r)
        f = mine < theirs
        if f == self.folded:
            self.fold_run = 0
        elif not f:
            # the end is at once (build fix 2026-11-25 b1e3fix 2a): the count of mine lags the truth when a harvester is added (an R_DONE or a
            # heartbeat is read STORE_LAG 2 rounds after it is written, R-STORE-03, after waiting at most one report period
            # P for the builder's slot, Builder.send_report), and a loss is seen by sight; so "not behind" in the count is
            # "not behind" in the truth, late by that lag at most, and a window after it only adds to the lag (4 rounds, FLOW_WINDOW, had held the fold
            # 5-7 rounds into a tie of the truth in 4 of the 22 starts of the server games)
            self.fold_run = 0
            self.folded = False
            core.stats["fold_ends"] = core.stats.get("fold_ends", 0) + 1
            dl(self.cfg, ct, "strike", "fold", "fold_end")
        else:
            self.fold_run += 1
            if self.fold_run >= FLOW_WINDOW:
                self.fold_run = 0
                self.folded = True
                core.stats["fold_starts"] = core.stats.get("fold_starts", 0) + 1
                dl(self.cfg, ct, "strike", "fold", "fold_start")
        if self.folded:
            core.stats["fold_rounds"] = core.stats.get("fold_rounds", 0) + 1

    def step(self, core, ct, r):
        """core: the CoreUnit. Returns nothing; updates phase, squad and fire."""
        if not self.on:
            return
        if self.sc["depart"] == "fold" and self.phase == comms.PH_PREP:
            self.fold_step(core, ct)
        elif self.folded:
            self.folded = False
            dl(self.cfg, ct, "strike", "fold", "fold_end")
        sc = self.sc
        workers = core.workers
        self.squad = set(n for n in self.squad if n in workers)
        ammo = ct.get_global_ammo()
        volt = ct.get_global_voltium()
        stock = ammo // 2 + volt            # in Voltium
        recall = self.cfg["gate"]["recall"] and core.hs.on
        if self.phase == comms.PH_PREP:
            if r < self.next_try:
                return
            if not depart_stock_ok(self.cfg, ct, stock, core):
                return
            if self.cfg["gate"]["ahead"]:
                # v14 gate.ahead (docs/selection-argument-7.md 13.2 O11, I7 H6): leave only while my economy is ahead
                ok, ne = core.econ_ahead()
                if not ok:
                    core.stats["ahead_hold"] = core.stats.get("ahead_hold", 0) + 1
                    if not getattr(self, "ahead_held", False):
                        self.ahead_held = True
                        dl(self.cfg, ct, "strike", "gate.ahead", "squad_held_start")
                    return
                if getattr(self, "ahead_held", False):
                    self.ahead_held = False
                    dl(self.cfg, ct, "strike", "gate.ahead", "squad_held_end")
                core.stats["ahead_pass"] = core.stats.get("ahead_pass", 0) + 1
                core.stats["ahead_eh_max"] = max(core.stats.get("ahead_eh_max", 0), ne)
            hs = core.hs
            if recall and stock < sc["fire_volt"] and hs.volt_now <= 0:
                # gate.recall (docs/selection-argument-3.md 5.3, I6 H5): a stock below the fire gate with no Voltium
                # coming in (one harvester period, homestate.FLOW_WINDOW) cannot become the salvo on the way: do not leave
                core.stats["recall_hold"] = core.stats.get("recall_hold", 0) + 1
                return
            pressed = hs.on and hs.cls != comms.HC_INTACT
            rate = core.rate
            if pressed and self.cfg["gate"]["flow"]:
                # gate.flow (I6 H5): under pressure the forecast uses the inflow of the last harvester period, and with
                # no Voltium coming in a stock below the fire gate waits for the Voltium line (rebuilt meanwhile)
                rate = min(rate, hs.rate_now)
                if stock < sc["fire_volt"] and hs.volt_now <= 0:
                    hs.stats["flow_hold"] = hs.stats.get("flow_hold", 0) + 1
                    return
            # leave when the titanium for the salvo will be there on arrival (income: passive + measured entrances)
            if ct.get_global_resources() + (2.5 + rate) * self.travel(core) < self.need_ti(ct):
                return
            ck = self.cfg["gate"]["clock"]
            rho = core.clock_rho() if ck else 0.0
            if rho > 0:
                # v13 gate.clock (docs/selection-argument-5.md 5.3 as amended in 13.2 O8, I7 H1/H6): their clock is my
                # core HP / rho (net loss a round over alarm_hold, heals included); mine is the walk D (travel, the
                # model of this gate) plus the rounds my sentinels need on a 500 HP core: guns of them, 18 every 2 rounds
                # each (doc:1706), 500 / (18 * guns / 2) (guns 6: 9.3). Not leaving when mine is not shorter
                d = self.travel(core)
                ours = d + 500.0 / (18.0 * self.sc["guns"] / 2.0)
                theirs = ct.get_hp() / rho
                core.stats["clock_rho_max"] = max(core.stats.get("clock_rho_max", 0), round(rho, 2))
                if ours >= theirs:
                    core.stats["clock_hold"] = core.stats.get("clock_hold", 0) + 1
                    if self.cfg["debug"]["log"]:
                        print("V3CLOG r=%d clock hold hp=%d rho=%.2f D=%d ours=%.1f theirs=%.1f" %
                              (r, ct.get_hp(), rho, d, ours, theirs), file=sys.stderr)
                    return
                if self.cfg["debug"]["log"]:
                    print("V3CLOG r=%d clock pass hp=%d rho=%.2f D=%d ours=%.1f theirs=%.1f" %
                          (r, ct.get_hp(), rho, d, ours, theirs), file=sys.stderr)
            # the squad: workers not pulsing, those without a claim first, then the lowest numbers
            claimed = set(e["asg"] for e in core.ores.values() if e["state"] == comms.ST_CLAIMED)
            r2 = pressed and self.cfg["gate"]["reserve2"]
            reserve = pressed and (self.cfg["gate"]["reserve"] or r2)
            cands = sorted((n for n in workers if n not in core.pulsers and n not in core.cull),
                           key=lambda n: (1 if n in claimed else 0, n))
            if reserve:
                # gate.reserve (5.4 items 1-2): max(1, min(g_need, home_keep)) builders stay home, and the builders
                # answering alerts are among those who stay (never in the squad). One hit tile with k <= 2 keeps the
                # squad size of v4d; only who stays changes. With too few the squad leaves next round (no lockout)
                # v11 gate.reserve2 (docs/selection-argument-2.md 5.4): who stays = every holder of a live alert
                # (HomeState.holders: the named responders and every reporter that has not let go), not only the
                # responders the core named this round; the count rule is the same
                stay = max(1, min(hs.g_need, sc["home_keep"]))
                stay0 = stay
                if rho > 0:
                    stay = sc["home_keep"]      # gate.clock (5.3 item 3): the core is being hit: home_keep stay
                hold = world_home.holders(hs, core) if r2 else hs.alerted
                free = [n for n in cands if n not in hold]
                k = min(sc["squad"], len(cands) - stay, len(free))
                if rho > 0:
                    k0 = min(sc["squad"], len(cands) - stay0, len(free))
                    if k < 1 and k0 >= 1:
                        core.stats["clock_keep_wait"] = core.stats.get("clock_keep_wait", 0) + 1
                    elif k >= 1:
                        core.stats["clock_keep"] = core.stats.get("clock_keep", 0) + 1
                        if k < k0:
                            core.stats["clock_shrunk"] = core.stats.get("clock_shrunk", 0) + 1
                if k < 1:
                    hs.stats["reserve_wait"] = hs.stats.get("reserve_wait", 0) + 1
                    return
                cands = free
                hs.stats["reserve_departs"] = hs.stats.get("reserve_departs", 0) + 1
                if r2:
                    hs.stats["r2_departs"] = hs.stats.get("r2_departs", 0) + 1
                    hs.stats["r2_held"] = hs.stats.get("r2_held", 0) + sum(1 for n in hold if n in workers)
            elif rho > 0:
                # gate.clock (5.3 item 3, 13.2 O8): leaving while the core is being hit keeps home_keep builders home
                # (the number of the PRESSED branch); with too few the squad waits as that branch does
                k = min(sc["squad"], len(cands) - sc["home_keep"])
                k0 = min(sc["squad"], len(cands) - 1) if len(cands) >= 2 else 0
                if k < 1:
                    core.stats["clock_keep_wait"] = core.stats.get("clock_keep_wait", 0) + 1
                    return
                core.stats["clock_keep"] = core.stats.get("clock_keep", 0) + 1
                if k < k0:
                    core.stats["clock_shrunk"] = core.stats.get("clock_shrunk", 0) + 1
            else:
                if len(cands) < 2:
                    return
                k = min(sc["squad"], len(cands) - 1)       # keep at least one builder home
            self.squad = set(cands[:k])
            if ck and self.cfg["debug"]["log"]:
                print("V3CLOG r=%d depart hp=%d rho=%.2f squad=%d cands=%d pressed=%d" %
                      (r, ct.get_hp(), rho, k, len(cands), 1 if pressed else 0), file=sys.stderr)
            for n in self.squad:
                core.release(n)
            self.arrived = set()
            self.built = {}
            self.fire = 0
            self.phase = comms.PH_GO
            self.t_phase = r
            return
        if not self.squad:
            if self.no_squad_since < 0:
                self.no_squad_since = r
            if r - self.no_squad_since > 15:
                self.reset(r)
            return
        self.no_squad_since = -1
        if self.phase == comms.PH_GO:
            if recall:
                # gate.recall (5.3): starved = stock below the fire gate and no Voltium inflow in the last harvester
                # period (HomeState.volt_now <= 0). After more than 2D starved rounds in a row (D = travel(core), the
                # walk model of the departure gate) the squad is called home: waiting w then turning back costs at most
                # twice the best choice whatever the length of the cut, least at w = 2D (a calculation [model]:
                # experiments/2026-11-21-selection-3/thresholds3.txt:39-41)
                if stock < sc["fire_volt"] and core.hs.volt_now <= 0:
                    self.starve += 1
                else:
                    self.starve = 0
                if self.starve > 2 * self.travel(core):
                    core.stats["recalls"] = core.stats.get("recalls", 0) + 1
                    core.stats["recall_r"] = r
                    self.starve = 0
                    self.reset(r)
                    return
            arr = len(self.arrived & self.squad)
            if self.cfg["salvo"]["first4"]:
                # salvo.first4 (docs/selection-argument-2.md section 13, review O4): place as soon as one living squad
                # builder has arrived; the late ones still walk to their spots and build after PLACE (squad.py, PLACE
                # branch). FIRE then waits for min(guns, 4) sentinels (PLACE branch below), so a lone start does not
                # fire with one (the review's count: median 1 at FIRE when not all had arrived). arrive_wait is not read.
                ready = arr >= 1
            else:
                ready = arr >= len(self.squad) or (self.arrived and r - self.t_phase > sc["arrive_wait"])
            if ready and stock >= sc["fire_volt"] and ct.get_global_resources() >= min(sc["fire_ti"], self.need_ti(ct)):
                self.phase = comms.PH_PLACE
                self.t_phase = r
                self.all_in = r if arr >= len(self.squad) else -1
                if self.cfg["salvo"]["first4"] and arr < len(self.squad):
                    core.stats["first_place"] = core.stats.get("first_place", 0) + 1
                core.stats["places"] = core.stats.get("places", 0) + 1
            return
        if self.phase == comms.PH_PLACE:
            if self.cfg["salvo"]["first4"]:
                # salvo.first4: hold_max counts from the round every living squad builder has arrived (when the base
                # would have placed), not from a lone PLACE; until then only min(guns, 4) built releases the salvo.
                # Not a new number: the same hold_max, started where the base starts it (implementation choice: without
                # it a squad that cannot build four would hold fire for ever).
                if self.all_in < 0 and len(self.arrived & self.squad) >= len(self.squad):
                    self.all_in = r
                timeout = self.all_in >= 0 and r - max(self.t_phase, self.all_in) > sc["hold_max"]
            else:
                timeout = r - self.t_phase > sc["hold_max"]
            if self.total_built() >= min(sc["guns"], 4) or timeout or not sc["hold_fire"]:
                self.phase = comms.PH_FIRE
                self.fire = 1
                self.t_phase = r
            return
        # PH_FIRE (siege): when the ammo runs dry the sentinels hold again until a new burst's worth is stocked, so the
        # shots come together and outpace the enemy's healing (da-6, "hold_fire"); the squad reinforces and heals
        if self.fire and ammo < 10:
            self.fire = 0
        elif not self.fire and ammo >= 10 * sc["reburst_shots"]:      # 10 ammo a shot (doc:1090)
            self.fire = 1

    def reset(self, r):
        self.starve = 0
        self.phase = comms.PH_PREP
        self.squad = set()
        self.arrived = set()
        self.built = {}
        self.fire = 1                         # sentinels already standing keep shooting
        self.next_try = r + self.sc["retry_gap"]
        self.no_squad_since = -1

    def away(self):
        """Squad members who are out of the home economy (for the builder target)."""
        return len(self.squad) if self.phase >= comms.PH_GO else 0

    def pack(self):
        mask = 0
        for n in self.squad:
            mask |= 1 << (n & 7)
        return comms.pack_squad(mask, self.fire, self.sc["guns"], self.total_built(), len(self.arrived))


# ===================================================================================================== builder side
# v14 squad.py: the sentinel salvo, builder side (docs/strategy-v2.md da-6): walk to the rally ring, then build
# sentinels 3-5 tiles (Chebyshev) from the enemy core block, out of reach of spikes beside the core (a spike reaches its
# 8 neighbours only, R-SPK-01, so a home spike on the core's ring reaches 2 tiles from the block), each facing a core
# tile on its line (5 tiles straight, 4 diagonal: R-TUR-02). Sentinels hold fire until the core's S_SQUAD fire bit
# (turret.py).
def cheb_block(x, y, ex, ey):
    """Chebyshev distance from (x, y) to the 2x2 block whose top-left is (ex, ey)."""
    dx = max(ex - x, 0, x - (ex + 1))
    dy = max(ey - y, 0, y - (ey + 1))
    return max(dx, dy)


def spike_near(mem, i):
    W = mem.W
    x = i % W
    y = i // W
    for (t, (et, dr)) in mem.eturrets.items():
        if et == EntityType.SPIKE and abs(t % W - x) <= 1 and abs(t // W - y) <= 1:
            return True
    return False


class Squad:
    def __init__(self, b):
        self.b = b
        self.arrived_sent = False
        self.built = 0
        self.spots = None
        self.spots_key = None
        self.spots_r = -100
        self.target = None
        self.fails = 0
        self.bad = set()

    def enemy(self):
        b = self.b
        mem = b.mem
        if mem.enemy_core is not None:
            return mem.enemy_core
        return mem.enemy_guess(b.core_xy())

    def rally_goals(self, e):
        b = self.b
        mem = b.mem
        W = b.W
        rd = b.cfg["strike"]["rally_dist"]
        goals = set()
        for y in range(max(0, e[1] - rd), min(b.H, e[1] + 2 + rd)):
            for x in range(max(0, e[0] - rd), min(W, e[0] + 2 + rd)):
                c = cheb_block(x, y, e[0], e[1])
                if rd - 1 <= c <= rd:
                    i = y * W + x
                    if b.standable(i) and i not in mem.mines and (mem.danger is None or mem.danger[i] == 0):
                        goals.add(i)
        return b.narrow(goals)

    def compute_spots(self, e):
        b = self.b
        mem = b.mem
        W = b.W
        H = b.H
        sc = b.cfg["strike"]
        lo = sc["ring_min"]
        hi = sc["ring_max"]
        core = set((e[0] + a, e[1] + c) for a in (0, 1) for c in (0, 1))
        out = []
        for y in range(max(0, e[1] - hi), min(H, e[1] + 2 + hi)):
            for x in range(max(0, e[0] - hi), min(W, e[0] + 2 + hi)):
                d = cheb_block(x, y, e[0], e[1])
                if d < lo or d > hi:
                    continue
                i = y * W + x
                if mem.env[i] in (2, 5) or mem.bkind[i] != 0 or i in mem.mines or i in self.bad:
                    continue
                if sc["avoid_spike"] and spike_near(mem, i):
                    continue
                face = None
                for dx, dy, dr in D8:
                    reach = 5 if (dx == 0 or dy == 0) else 4
                    for k in range(1, reach + 1):
                        if (x + k * dx, y + k * dy) in core:
                            face = dr
                            break
                    if face is not None:
                        break
                if face is None:
                    continue
                stand = [v for v, dd in mem.nbrs(i) if b.standable(v) and v not in mem.mines]
                if not stand:
                    continue
                out.append((i, face, d))
        return out

    def turn(self, ct, r, phase, sq):
        """Returns True when the turn was used."""
        b = self.b
        mem = b.mem
        e = self.enemy()
        if e is None:
            return False
        pos = ct.get_position()
        me = pos.y * b.W + pos.x
        if phase == comms.PH_GO:
            goals = self.rally_goals(e)
            if me in goals or cheb_block(pos.x, pos.y, e[0], e[1]) <= b.cfg["strike"]["rally_dist"]:
                if not self.arrived_sent:
                    self.arrived_sent = True
                    b.queue.append({"typ": comms.R_SQUAD, "x": 1, "y": 0, "sent": 0})
                    b.ev("go arrived at (%d,%d) cheb=%d" % (pos.x, pos.y, cheb_block(pos.x, pos.y, e[0], e[1])))
                return True
            if not goals:
                b.ev("go nogoals e=(%d,%d)" % e)          # diagnosis 1 (5.5): the turn falls to the home actions
                return False
            res = b.go(ct, goals, ("rally", e))
            b.ev("go res=%s at (%d,%d) cheb=%d e=(%d,%d)" % (res, pos.x, pos.y, cheb_block(pos.x, pos.y, e[0], e[1]),
                                                             e[0], e[1]))
            return res != "nopath"
        # placing and firing: build my share of sentinels, then more if the salvo is short and titanium allows
        sc = b.cfg["strike"]
        share = (sc["guns"] + max(1, bin(sq["mask"]).count("1")) - 1) // max(1, bin(sq["mask"]).count("1"))
        want = self.built < share or (sc["reinforce"] and sq["built"] < sc["guns"] and self.built < share + 2)
        if not want:
            return self.guard(ct, e)
        if self.spots is None or self.spots_key != e or r - self.spots_r >= 10:
            if ct.get_cpu_time_elapsed() > b.cfg["cpu"]["soft_us"] // 2:
                return True
            self.spots = self.compute_spots(e)
            self.spots_key = e
            self.spots_r = r
            self.target = None
        if self.target is not None:
            i, face, d = self.target
            if mem.bkind[i] != 0 or i in mem.mines:
                self.target = None
        if self.target is None:
            best = None
            bd = 0
            for (i, face, d) in self.spots:
                if mem.bkind[i] != 0:
                    continue
                dist = abs(i % b.W - pos.x) + abs(i // b.W - pos.y) - d    # near me, then far from the core
                if best is None or dist < bd:
                    best = (i, face, d)
                    bd = dist
            self.target = best
            self.fails = 0
        if self.target is None:
            return self.guard(ct, e)
        i, face, d = self.target
        stand = b.narrow(set(v for v, dd in mem.nbrs(i) if b.standable(v) and v not in mem.mines))
        if not stand:
            self.bad.add(i)
            self.target = None
            return True
        res = b.go(ct, stand, ("spot", i))
        if res == "nopath":
            self.bad.add(i)
            self.target = None
            return True
        if res != "here":
            return True
        P = Position(i % b.W, i // b.W)
        if ct.get_global_resources() < ct.get_sentinel_cost():
            return True
        if ct.can_build_sentinel(P, face):
            ct.build_sentinel(P, face)
            mem.set_building(i, -1, 6, 1, 0)
            mem.myturrets[i] = EntityType.SENTINEL
            self.built += 1
            b.did = True
            b.queue.append({"typ": comms.R_SQUAD, "x": 2, "y": self.built, "sent": 0})
            b.ev("sentinel at (%d,%d) facing %s" % (P.x, P.y, face))
            self.target = None
        else:
            self.fails += 1
            if self.fails >= 3:
                self.bad.add(i)
                self.target = None
        return True

    def guard(self, ct, e):
        """Stay beside my sentinels; heal_adjacent (builder turn) mends them."""
        b = self.b
        mem = b.mem
        mine = [t for t, et in mem.myturrets.items() if et == EntityType.SENTINEL
                and cheb_block(t % b.W, t // b.W, e[0], e[1]) <= b.cfg["strike"]["ring_max"] + 1]
        if not mine:
            return False
        goals = set()
        for t in mine:
            for v, dd in mem.nbrs(t):
                if b.standable(v) and v not in mem.mines:
                    goals.add(v)
        goals = b.narrow(goals)
        pos = ct.get_position()
        me = pos.y * b.W + pos.x
        if me in goals or not goals:
            return True
        b.go(ct, goals, ("sguard",))
        return True
