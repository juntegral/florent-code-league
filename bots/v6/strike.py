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
        # strike.budget (experiments/2026-11-20-v5b-transfer/plan.md change 1)
        self.bc = cfg["budget"]
        self.save = 0               # titanium lock: head bit 27, read by builders and the core
        self.save_since = -1
        self.rest_until = -1
        self.ready_since = -1
        self.n_guns = min(self.sc["guns"], 4)     # sentinels this salvo places
        self.stats = {"save_rounds": 0, "sized": {}, "go_timeouts": 0}

    def salvo_ti(self, ct, n):
        """Titanium for n sentinels from the sentinel price now (each one built raises the scale by 20%, doc "Cost
        scaling"; get_sentinel_cost() is read, not modelled), with 10% to spare, as need_ti."""
        try:
            s = ct.get_sentinel_cost() / 30.0
        except Exception:
            s = 2.0
        return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(n))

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
        """core: the CoreUnit. Returns nothing; updates phase, squad, fire and (strike.budget) the titanium lock."""
        if not self.on:
            return
        want = self.step_inner(core, ct, r)
        bc = self.bc
        if not bc["on"] or not want or ct.get_hp() < ct.get_max_hp() or r < self.rest_until:
            self.save = 0           # never while the core is being hit: its heals come first
            self.save_since = -1
            return
        if self.save_since < 0:
            self.save_since = r
        if r - self.save_since > bc["max"]:
            self.save = 0
            self.save_since = -1
            self.rest_until = r + bc["rest"]
            return
        self.save = 1
        self.stats["save_rounds"] += 1

    def step_inner(self, core, ct, r):
        """The phase machine; returns True when the titanium lock is wanted this round."""
        sc = self.sc
        workers = core.workers
        self.squad = set(n for n in self.squad if n in workers)
        ammo = ct.get_global_ammo()
        volt = ct.get_global_voltium()
        stock = ammo // 2 + volt            # in Voltium
        bc = self.bc
        if self.phase == comms.PH_PREP:
            if r < self.next_try:
                return False
            if stock < sc["depart_volt"]:
                return False
            # leave when the titanium for the salvo will be there on arrival (income: passive + measured entrances)
            if ct.get_global_resources() + (2.5 + core.rate) * self.travel(core) < self.need_ti(ct):
                return True         # Voltium on track, titanium short: lock (strike.budget)
            # the squad: workers not pulsing, those without a claim first, then the lowest numbers
            claimed = set(e["asg"] for e in core.ores.values() if e["state"] == comms.ST_CLAIMED)
            cands = sorted((n for n in workers if n not in core.pulsers and n not in core.cull),
                           key=lambda n: (1 if n in claimed else 0, n))
            if len(cands) < 2:
                return False
            k = min(sc["squad"], len(cands) - 1)       # keep at least one builder home
            self.squad = set(cands[:k])
            for n in self.squad:
                core.release(n)
            self.arrived = set()
            self.built = {}
            self.fire = 0
            self.phase = comms.PH_GO
            self.t_phase = r
            self.ready_since = -1
            self.n_guns = min(sc["guns"], 4)
            return False
        if not self.squad:
            if self.no_squad_since < 0:
                self.no_squad_since = r
            if r - self.no_squad_since > 15:
                self.reset(r)
            return False
        self.no_squad_since = -1
        if self.phase == comms.PH_GO:
            ready = len(self.arrived & self.squad) >= len(self.squad) or \
                (self.arrived and r - self.t_phase > sc["arrive_wait"])
            ti = ct.get_global_resources()
            if ready and stock >= sc["fire_volt"] and ti >= min(sc["fire_ti"], self.need_ti(ct)):
                self.phase = comms.PH_PLACE
                self.t_phase = r
                return bc["on"]
            if bc["on"]:
                if ready and stock >= sc["fire_volt"]:
                    if self.ready_since < 0:
                        self.ready_since = r
                    if r - self.ready_since >= bc["wait"]:
                        # the salvo sized to the titanium there is: 3, then 2 sentinels (docs/strategy-v4.md C5 b)
                        for n in range(min(sc["guns"], 4) - 1, bc["min_guns"] - 1, -1):
                            if ti >= self.salvo_ti(ct, n):
                                self.n_guns = n
                                self.stats["sized"][n] = self.stats["sized"].get(n, 0) + 1
                                self.phase = comms.PH_PLACE
                                self.t_phase = r
                                return True
                    return True     # ready, titanium short: lock
                if stock < sc["fire_volt"] and r - self.t_phase > sc["arrive_wait"] + self.travel(core) + bc["go_max"]:
                    self.stats["go_timeouts"] += 1
                    self.reset(r)   # no ammo for a salvo: come home rather than wait beside their core (C5 c)
                    return False
                return stock >= sc["depart_volt"] and ti < min(sc["fire_ti"], self.need_ti(ct))
            return False
        if self.phase == comms.PH_PLACE:
            n = self.n_guns if bc["on"] else min(sc["guns"], 4)
            if self.total_built() >= n or r - self.t_phase > sc["hold_max"] or not sc["hold_fire"]:
                self.phase = comms.PH_FIRE
                self.fire = 1
                self.t_phase = r
                return False
            return bc["on"]     # the sentinels' titanium is spent now
        # PH_FIRE (siege): when the ammo runs dry the sentinels hold again until a new burst's worth is stocked, so the
        # shots come together and outpace the enemy's healing (da-6, "hold_fire"); the squad reinforces and heals
        if self.fire and ammo < 10:
            self.fire = 0
        elif not self.fire and ammo >= 10 * sc["reburst_shots"]:      # 10 ammo a shot (doc:1090)
            self.fire = 1
        return False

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
        guns = self.n_guns if self.bc["on"] and self.phase >= comms.PH_PLACE else self.sc["guns"]
        return comms.pack_squad(mask, self.fire, guns, self.total_built(), len(self.arrived))
