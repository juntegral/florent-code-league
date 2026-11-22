"""The sentinel salvo (docs/strategy-v2.md da-6), core side: when to leave, who goes, when to place, when to fire.

Rule facts relied on (rules/register.jsonl): a Sentinel hits only the tile it targets (R-SEN-01) and can_fire is True on
an empty tile, where a shot still spends 10 ammo (R-SEN-02), so sentinels shoot only tiles that hold an enemy entity
(turret.py); turrets damage our own buildings (R-TUR-01); attack lines reach 5 tiles straight and 4 diagonally
(R-TUR-02); the core converts ammo at most once per turn, 2 ammo per Voltium (R-AMMO-01, doc:1713)."""
import sys

import comms
from mark import mark
import homestate


def need_ti(ct, guns):
    """Titanium for the first min(guns, 4) sentinels at the current scale (+20% each, doc "Cost scaling"),
    with 10% to spare. get_scale_percent() is a percentage (R-SCALE-02). Also read by builders (spike.forward)."""
    try:
        s = float(ct.get_scale_percent())
        if s > 10:
            s = s / 100.0
    except Exception:
        s = 2.0
    n = min(guns, 4)
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(n))


BUILDER_SCALE_TI = 1.1 * 4 * 30 * 0.2   # 26.4: one builder adds 20% to the scale (doc:1334), need_ti's 4 sentinels move by it
HARV_OUT = 2.5                         # a harvester outputs 10 every 4 rounds (doc:1219); also the passive core income
                                       # (10 Ti every 4 rounds, doc:1326)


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

    def travel(self, core):
        """[model] rounds for the squad to walk to the rally ring: Manhattan distance between the cores less the ring."""
        e = core.mem.enemy_guess((core.cx, core.cy))
        if e is None:
            return 30
        return max(5, abs(e[0] - core.cx) + abs(e[1] - core.cy) - self.sc["rally_dist"])

    def step(self, core, ct, r):
        """core: the CoreUnit. Returns nothing; updates phase, squad and fire."""
        if not self.on:
            return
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
            if stock < sc["depart_volt"]:
                return
            if self.cfg["gate"]["ahead"]:
                # v14 gate.ahead (docs/selection-argument-7.md 13.2 O11, I7 H6): leave only while my economy is ahead
                ok, ne = core.econ_ahead()
                if not ok:
                    core.stats["ahead_hold"] = core.stats.get("ahead_hold", 0) + 1
                    if not getattr(self, "ahead_held", False):
                        self.ahead_held = True
                        mark(self.cfg, ct, "gate.ahead", "squad_held_start")
                    return
                if getattr(self, "ahead_held", False):
                    self.ahead_held = False
                    mark(self.cfg, ct, "gate.ahead", "squad_held_end")
                core.stats["ahead_pass"] = core.stats.get("ahead_pass", 0) + 1
                core.stats["ahead_eh_max"] = max(core.stats.get("ahead_eh_max", 0), ne)
            hs = core.hs
            if recall and stock < sc["fire_volt"] and hs.volt_now <= 0:
                # gate.recall (docs/selection-argument-3.md 5.3, I6 H5): a stock below the fire gate with no Voltium
                # coming in (one harvester period, homestate.FLOW_WINDOW) cannot become the salvo on the way: do not leave
                core.stats["recall_hold"] = core.stats.get("recall_hold", 0) + 1
                return
            hc = homestate.switches(self.cfg)
            pressed = hs.on and hs.cls != comms.HC_INTACT
            rate = core.rate
            if pressed and hc["flow"]:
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
            reserve = pressed and (hc["reserve"] or r2)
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
                hold = hs.holders(core) if r2 else hs.alerted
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
