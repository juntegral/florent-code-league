"""The sentinel salvo (docs/strategy-v2.md da-6), core side: when to leave, who goes, when to place, when to fire.

Rule facts relied on (rules/register.jsonl): a Sentinel hits only the tile it targets (R-SEN-01) and can_fire is True on
an empty tile, where a shot still spends 10 ammo (R-SEN-02), so sentinels shoot only tiles that hold an enemy entity
(turret.py); turrets damage our own buildings (R-TUR-01); attack lines reach 5 tiles straight and 4 diagonally
(R-TUR-02); the core converts ammo at most once per turn, 2 ammo per Voltium (R-AMMO-01, doc:1713)."""
import comms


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
        self.lc = cfg["lean"]
        self.r_now = 0
        self.walk = None            # strike.lean: rounds the first squad took from GO to its first arrival
        self.stats = {"lean_place": 0}

    def total_built(self):
        return sum(self.built.values())

    def report(self, sender, x, y):
        if sender not in self.squad:
            return
        if x == 1:
            if not self.arrived and self.walk is None and self.phase == comms.PH_GO:
                self.walk = self.r_now - self.t_phase      # strike.lean: the walk as measured
            self.arrived.add(sender)
        elif x == 2:
            self.built[sender] = max(self.built.get(sender, 0), y)

    def need_ti(self, ct):
        return need_ti(ct, self.sc["guns"])

    def travel(self, core):
        """[model] rounds for the squad to walk to the rally ring: Manhattan distance between the cores less the ring."""
        if self.lc["on"] and self.walk is not None:
            return max(5, self.walk)        # strike.lean: the first squad's measured walk, not the Manhattan model
        e = core.mem.enemy_guess((core.cx, core.cy))
        if e is None:
            return 30
        return max(5, abs(e[0] - core.cx) + abs(e[1] - core.cy) - self.sc["rally_dist"])

    def step(self, core, ct, r):
        """core: the CoreUnit. Returns nothing; updates phase, squad and fire."""
        self.r_now = r
        if not self.on:
            return
        sc = self.sc
        workers = core.workers
        self.squad = set(n for n in self.squad if n in workers)
        ammo = ct.get_global_ammo()
        volt = ct.get_global_voltium()
        stock = ammo // 2 + volt            # in Voltium
        if self.phase == comms.PH_PREP:
            if r < self.next_try:
                return
            if stock < sc["depart_volt"]:
                return
            # leave when the titanium for the salvo will be there on arrival (income: passive + measured entrances)
            if ct.get_global_resources() + (2.5 + core.rate) * self.travel(core) < self.need_ti(ct):
                return
            # the squad: workers not pulsing, those without a claim first, then the lowest numbers
            claimed = set(e["asg"] for e in core.ores.values() if e["state"] == comms.ST_CLAIMED)
            cands = sorted((n for n in workers if n not in core.pulsers and n not in core.cull),
                           key=lambda n: (1 if n in claimed else 0, n))
            if len(cands) < 2:
                return
            k = min(sc["squad"], len(cands) - 1)       # keep at least one builder home
            self.squad = set(cands[:k])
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
            lc = self.lc
            if lc["on"]:
                # strike.lean (plan.md C1): place as soon as one has arrived, the stock is there and two sentinels are paid
                ready = len(self.arrived & self.squad) >= min(lc["arrive_min"], len(self.squad))
                ti_ok = ct.get_global_resources() >= need_ti(ct, lc["place_guns_min"])
            else:
                ready = len(self.arrived & self.squad) >= len(self.squad) or \
                    (self.arrived and r - self.t_phase > sc["arrive_wait"])
                ti_ok = ct.get_global_resources() >= min(sc["fire_ti"], self.need_ti(ct))
            if ready and stock >= sc["fire_volt"] and ti_ok:
                self.phase = comms.PH_PLACE
                self.t_phase = r
                if lc["on"]:
                    self.stats["lean_place"] += 1
            return
        if self.phase == comms.PH_PLACE:
            if self.total_built() >= min(sc["guns"], 4) or r - self.t_phase > sc["hold_max"] or not sc["hold_fire"]:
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
