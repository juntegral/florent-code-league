"""world_home: the home line as facts, both sides (docs/architecture-v15.md 3.3, 12 F2). It writes facts and events
only and calls no decision: the alerts, their responders and the duel ledger are dec_line's (dec_line.core_turn
writes its published outputs, `alerts`, `asg`, `alerted`, `pairs`, `carry`, `g_need`, into the HomeState record that
the strike gates, the spawn target and the store read).

Core side: HomeState (v10, switch home.sense), the core's one view of its home line (docs/selection-argument-homecut.md
5.1). Builder side: the query functions the line answer reads (home_alert, core_vision, deliv_tiles, track_delivered,
hp_drops, line_to_core). Query functions other modules ask: holders (gate.reserve2), sense_on.

Every number here comes from an engine-confirmed rule (rules/register.jsonl), not from game results:
  HEAL_HP 4      a heal gives +4 HP to my entities on one orthogonal tile for 1 Ti (R-HEAL-01, doc:1028)
  HIT_DMG 2      a builder hit does 2 damage for 2 Ti (R-SCALE-03, R-ATK-02, doc:1016)
  g = ceil(k * HIT_DMG / HEAL_HP)  healers that hold a tile hit by k builders (net change per round >= 0)
  reach          a healer d steps (Manhattan) from the tile stands beside it after d - 1 moves and heals one round later
                 (moving and acting are not in the same round, R-ACT-01); the alert is seen one round after it is written
                 (R-STORE-03) plus its place in the rotation; the tile lives hp / (HIT_DMG * k) more rounds. So a healer
                 is sent only when (d - 1) + 1 + latency <= hp / (HIT_DMG * k).
  FLOW_WINDOW 4  a harvester outputs every 4 rounds (doc:1219): inflow now is the mean over one output period
  spike reach    an enemy spike strikes its 8 neighbours (R-SPK-01): a line tile there is "spike-touched"
  ring           the 12 tiles around the 2x2 core (8 entrances + 4 corners): the core spawns there (doc:897-905)
Classes (cls): CUT = a line tile of mine was lost to the enemy and the inflow has not come back; PRESSED = a line tile of
mine was hurt by the enemy and is not yet healed, or an enemy building stands on my ring, or an enemy spike touches my line
or ring; INTACT otherwise. An enemy builder nearby alone is not PRESSED. No timers: a cause lasts while it is seen.

Events (F2): a report that a decision reads (R_THREAT status R_THREAT_DUEL3, R_THREAT_REFUSE) is queued in
HomeState.events in arrival order; dec_line.core_turn reads them first, in that order, the same round (before it reads
anything else), so its ledger sees them as the v14 HomeState.remote_report did."""
from fcode import Direction, EntityType, Environment, Position, ResourceType

import comms
from mapmem import DIDX, DIRS, K_CONV, K_CORE

DIRS4 = DIRS                     # N, E, S, W (mapmem order; comms.pack_kalert's direction numbers)
DXY = ((0, -1), (1, 0), (0, 1), (-1, 0))

from params import CORE_VIS_R2, FLOW_WINDOW, HEAL_HP, HIT_DMG, LINE, LINEK, STACK  # noqa: F401 (params.py world_rules)

# line.live "stack" (v32): a line tile fed by a live harvester holds a titanium stack at least once in 4 output periods (a
# harvester outputs every FLOW_WINDOW rounds to the least recently used of up to 4 accepting neighbours, doc:1223)
LIVE_WINDOW = 4 * FLOW_WINDOW
# line.relink_fix (v33r): how long a feeder that was live in the round before a cut stays a feeder of the lost tile. A spike
# beside the cut lives 8-30 rounds (experiments/2026-11-29-zero-conn tables), K2 waits for it to leave, then a builder walks.
RELINK_LIVE0 = 3 * LIVE_WINDOW


def sense_on(cfg):
    """home.sense: HomeState and its alerts exist (the owner of the key; builders ask it for their answer)."""
    return bool(cfg["home"]["sense"])


def g_of(k):
    """Healers needed against k attackers: ceil(k * HIT_DMG / HEAL_HP)."""
    return -(-k * HIT_DMG // HEAL_HP) if k > 0 else 0


def reach_ok(d, latency, hp, k):
    """(d - 1) moves + 1 heal round + latency <= rounds the tile still lives (hp / (HIT_DMG * k))."""
    if k <= 0:
        return True
    return d + latency <= hp / float(HIT_DMG * k)


def ring_tiles(cx, cy):
    return [(cx + dx, cy + dy) for dx in range(-1, 3) for dy in range(-1, 3) if not (0 <= dx <= 1 and 0 <= dy <= 1)]


def into_core_dir(x, y, cx, cy):
    """Direction from entrance tile (x, y) into the 2x2 core at (cx, cy)."""
    if y == cy - 1:
        return Direction.SOUTH
    if y == cy + 2:
        return Direction.NORTH
    if x == cx + 2:
        return Direction.WEST
    return Direction.EAST


def cheb1(a, b):
    return abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1


def holders(hs, core):
    """gate.reserve2 (5.4): the builders holding a live alert: the responders the core named this round and every
    reporter of a remote tile that has not let go (remote_all; a tile in it is a live alert: dec_line.make_alerts)."""
    out = set(hs.alerted)
    for xy, d in hs.remote_all.items():
        out.update(n for n in d if n in core.workers)
    return out


def my_spikes(hs):
    """My spikes the core sees this round, (x, y) in the order HomeState.known holds them."""
    seen = hs.prev_ids
    return [(info["x"], info["y"]) for b, info in hs.known.items() if b in seen and info["team"] == 1 and
            info["et"] == EntityType.SPIKE]


class HomeState:
    def __init__(self, core, cfg, keep_reporters=False):
        self.on = sense_on(cfg) and not core.eco
        self.cx = core.cx
        self.cy = core.cy
        self.W = core.W
        self.H = core.H
        self.cls = comms.HC_INTACT
        self.known = {}          # building id -> info dict
        self.prev_ids = set()
        self.lost = {}           # (x, y) -> {"r", "before", "kind"}: line tiles lost to the enemy, flow not back yet
        self.remote = {}         # (x, y) -> sender: hit tiles outside core vision, reported by the builder answering
        self.hits = {}           # (x, y) -> {"k", "hp", "max", "spike"}: hit tiles of mine that are not healed yet
        self.espikes = []        # enemy spikes touching my line or ring: (x, y)
        self.espikes_all = []    # every enemy spike the core sees this round: (x, y)
        self.ering = []          # enemy buildings on my ring: (x, y, EntityType)
        self.entr_lost = False   # an entrance line tile of mine was lost to the enemy (ever; ring.hold's trigger reads it)
        self.mine_at = {}        # this round: (x, y) -> info of my line building there
        self.enemy_at = {}       # this round: (x, y) -> EntityType of an enemy building there
        self.hist = []           # (titanium stacks, voltium stacks) on entrance conveyors per round, last FLOW_WINDOW
        self.rate_now = 0.0
        self.volt_now = 0.0
        self.events = []         # [(kind, x, y, sender)] reports a decision reads (dec_line.core_turn empties it)
        # published by dec_line.core_turn (the decision's outputs other modules read)
        self.alerts = []         # [((x, y), kind, need)] in order of the flow a loss would cut
        self.asg = {}            # (x, y) -> [worker numbers]
        self.pairs = []          # [((x, y), num)] carried one a round
        self.alerted = set()     # worker numbers answering an alert (gate.reserve2 keeps them home)
        self.g_need = 0
        self.carry = None        # ((x, y), num) written this round
        self.refused = {}        # (x, y) -> worker numbers that said they cannot answer it (kept while the alert lasts)
        self.ring = set(ring_tiles(self.cx, self.cy))
        self.etiles = comms.entrance_tiles(self.cx, self.cy)
        self.eset = set(self.etiles)
        self.cov_early = bool(cfg["ring"]["cover_early"])     # ring.cover_early (v37): K1 covers standing lines too
        self.cov_volt = bool(cfg["ring"]["cover_volt"])       # ring.cover_volt (v39): and lines from a Voltium harvester
        self.cov_band = int(cfg["ring"]["cover_band"])        # ring.cover_band (v40): K1 cover tiles at Chebyshev 2..band
        self.cov_near = bool(cfg["ring"]["cover_near"])      # ring.cover_near (v44): K1 names the nearest band first
        self.live_volt = bool(cfg["line"]["live_volt"])       # line.live_volt (v39): a Voltium stack is live too
        self.fp = set((self.cx + dx, self.cy + dy) for dx in (0, 1) for dy in (0, 1))
        self.stats = {"alerts_new": 0, "hits_seen": 0, "losses": 0, "pressed_rounds": 0, "cut_rounds": 0,
                      "remote": 0, "max_us": 0}
        # v11 (docs/selection-argument-2.md): gate.reserve2 keeps every reporter of a remote tile (5.4); diagnosis 2 counts
        # why an alert got nobody (debug lines only, 5.5)
        self.r2 = bool(keep_reporters)   # dec_strike StrikeCtl.keeps_reporters (gate.reserve2), given by the core
        self.remote_all = {}     # gate.reserve2: (x, y) -> {sender: round of its last hit report}
        self.r = 0
        self.dbg = bool(cfg["debug"]["report"] or cfg["debug"]["log"])
        self.spike_loss = False      # raid.dry (argument 6, 5.1 item 1 (a)): a line tile of mine lost beside an enemy spike
        # package 4 (docs/selection-argument-13.md 12.10 4): facts for K1 ring.cover and K2 line.relink. cov_on / rel_on are
        # given by dec_line (CoreLine, the only reader of the switches); with both off nothing below is computed and
        # update() is the base's.
        self.cov_on = False
        self.rel_on = False
        self.k_ever = False          # a K alert was carried once: S_NEWNUM carries the kind bits from then on (core_unit)
        self.ring2 = None            # the tiles at Chebyshev 2 of the 2x2 block, in the map, not wall / void (first update)
        self.ent_ti = {}             # entrance tile -> last round a titanium stack stood on its conveyor into the core
        self.n_live_in = 0           # v33b raid.spawn_after: my Ti lines delivering into the core now (len of _k_update's src)
        self.deliv = set()           # this round: my line tiles that deliver titanium (traced up from the delivering entrances)
        self.cover_targets = {}      # this round: cover tile (x, y) -> weight (delivering line tiles among its 8 neighbours)
        self.cover_why = {}          # this round: ring2 tile -> why it is not a cover target although it touches deliv
        self.cov_mines = set()       # ring2 tiles holding my mine this round (my mine is a building to me, R-MIN-11)
        self.cov_clear = []          # this round: ring2 tiles whose mine of mine is gone and that are empty (DL `clear`)
        self.relink_lost = {}        # (x, y) -> {"r", "d" (0 N .. 3 W), "feeders"}: conveyors lost beside an enemy spike
        self.relink_ends = []        # this round: [((x, y), why, entry)] (done / occupied / gone), dec_line prints them
        self.kinds = {}              # published by dec_line.make_alerts: K alert tile -> (comms kind, relink direction)
        # line.live "stack" (v32, given by dec_line like cov_on): the last round each line tile of mine held titanium
        self.live_on = False
        self.ti_seen = {}            # (x, y) -> last round a conveyor / splitter of mine there held a titanium stack
        self.live = set()            # this round: my live line tiles in vision (titanium within LIVE_WINDOW, Ti harvesters)
        self.dead_skip = 0           # K2 losses not kept because the tile was not live (stats)
        self.rfix = False            # line.relink_fix (v33r, given by dec_line like rel_on): K2 on the facts before the cut

    # ---- geometry
    def in_core_vision(self, x, y):
        return min((x - a) ** 2 + (y - b) ** 2 for a, b in self.fp) <= CORE_VIS_R2

    # ---- reports (core.process_reports)
    def remote_report(self, x, y, sender, status, r=0):
        if not self.on:
            return
        if status == comms.R_THREAT_HOLD or status == comms.R_THREAT_UNHOLD:
            # line.hold (dec_line): an event only (the core does not count the tile as hit or remote)
            self.events.append(("hold" if status == comms.R_THREAT_HOLD else "unhold", x, y, sender))
            return
        if status == comms.R_THREAT_DUEL3:
            self.events.append(("duel3", x, y, sender))
            return
        if status == comms.R_THREAT_REFUSE:
            self.refused.setdefault((x, y), set()).add(sender)
            self.events.append(("refuse", x, y, sender))
            if self.r2:
                self._let_go((x, y), sender)
            return
        if self.r2:
            # gate.reserve2 (5.4): every reporter is kept until it lets go (status 0 or a refusal) or dies; the tile stays
            # a remote tile while one of them holds it (v10 kept only the last reporter: VD/borderline.txt, P19)
            d = self.remote_all.setdefault((x, y), {})
            if status & 1:
                if (x, y) not in self.remote:
                    self.stats["remote"] += 1
                d[sender] = r
                self.remote[(x, y)] = sender
            else:
                self._let_go((x, y), sender)
            return
        if status & 1:
            if (x, y) not in self.remote:
                self.stats["remote"] += 1
            self.remote[(x, y)] = sender
        elif self.remote.get((x, y)) == sender:
            del self.remote[(x, y)]

    def _let_go(self, xy, sender):
        d = self.remote_all.get(xy)
        if d is None:
            return
        d.pop(sender, None)
        if d:
            self.remote[xy] = max(d, key=lambda n: (d[n], n))     # the latest holder stays the tile's reporter
        else:
            del self.remote_all[xy]
            self.remote.pop(xy, None)

    # ---- per round (facts only; dec_line.core_turn follows it in core_unit.turn)
    def update(self, core, ct, r):
        if not self.on:
            return
        self.r = r
        me = ct.get_team()
        ids = ct.get_nearby_buildings()
        seen = set()
        mine_at = {}             # (x, y) -> info of my line building there
        enemy_at = {}            # (x, y) -> EntityType of an enemy building there
        nti = nv = 0
        adj_ti = adj_v = 0       # my harvesters on entrance tiles feed the core directly (one output period: 2.5 a round)
        drops = {}
        kon = self.cov_on or self.rel_on
        occ = set()              # package 4: every tile a building I see stands on (2x2 cores: their anchor only)
        my_mines = set()
        ti_ent = []
        for b in ids:
            info = self.known.get(b)
            if info is None:
                p = ct.get_position(b)
                et = ct.get_entity_type(b)
                team = 1 if ct.get_team(b) == me else 2
                info = {"x": p.x, "y": p.y, "et": et, "team": team, "dropped": False}
                if team == 1 and et in LINE:
                    info["max"] = ct.get_max_hp(b)
                    info["hp"] = ct.get_hp(b)
                    info["dir"] = ct.get_direction(b) if et != EntityType.HARVESTER else None
                self.known[b] = info
            seen.add(b)
            xy = (info["x"], info["y"])
            if kon:
                occ.add(xy)
                if info["team"] == 1 and info["et"] == EntityType.MINE:
                    my_mines.add(xy)
            if info["team"] == 1:
                if info["et"] in LINE:
                    hp = ct.get_hp(b)
                    if hp < info["hp"]:
                        drops[xy] = info["hp"] - hp
                        info["dropped"] = True
                    info["hp"] = hp
                    mine_at[xy] = info
                    if self.live_on:
                        self._live_sense(ct, b, xy, info, r)
                    if xy in self.eset and info["et"] == EntityType.HARVESTER:
                        if "ore" not in info:
                            try:
                                info["ore"] = ct.get_tile_env(Position(xy[0], xy[1]))
                            except Exception:
                                info["ore"] = None
                        if info["ore"] == Environment.ORE_VOLTIUM:
                            adj_v += 1
                        else:
                            adj_ti += 1
                    if xy in self.eset and info["et"] == EntityType.CONVEYOR and \
                            info["dir"] == into_core_dir(xy[0], xy[1], self.cx, self.cy):
                        if self.live_on:
                            res = info.get("res")       # read once this round by _live_sense
                        else:
                            try:
                                res = ct.get_stored_resource(b)
                            except Exception:
                                res = None
                        if res == ResourceType.TITANIUM:
                            nti += 1
                            if kon:
                                ti_ent.append(xy)
                        elif res is not None:
                            nv += 1
            else:
                enemy_at[xy] = info["et"]
        espikes_all = [xy for xy, et in enemy_at.items() if et == EntityType.SPIKE]
        # losses: my line building gone from a tile I can see, after a hit by the enemy or beside an enemy spike
        for b in self.prev_ids - seen:
            info = self.known.pop(b, None)
            if info is None or info["team"] != 1 or info["et"] not in LINE:
                continue
            xy = (info["x"], info["y"])
            if not ct.is_in_vision(Position(xy[0], xy[1])):
                continue
            if info["dropped"] or any(cheb1(xy, s) for s in espikes_all):
                if any(cheb1(xy, s) for s in espikes_all):
                    self.spike_loss = True
                self.lost[xy] = {"r": r, "before": self.rate_now + self.volt_now, "kind": info["et"]}
                self.stats["losses"] += 1
                spk = any(cheb1(xy, s) for s in espikes_all)
                # K2 (12.10 4): a conveyor lost beside an enemy spike (not a splitter or a harvester: review 14; without
                # line.relink_fix not a builder's hit without a spike: heal / rebuild's path)
                k2 = self.rel_on and info["et"] == EntityType.CONVEYOR and (spk or (self.rfix and info["dropped"]))
                if k2 and self.live_on and r - self.ti_seen.get(xy, -10 ** 6) > LIVE_WINDOW and \
                        not (self.rfix and xy in self.deliv):
                    self.dead_skip += 1     # line.live: a dead tile (no titanium within LIVE_WINDOW) is not re-laid
                elif k2 and info.get("dir") in DIDX:
                    # self.mine_at, self.live and self.deliv are still last round's (the facts before the cut)
                    fd = self._feeders(xy, self.mine_at)
                    e = {"r": r, "d": DIDX[info["dir"]], "feeders": fd}
                    if self.rfix:
                        e["live0"] = set(f for f in fd if f in self.live)
                        e["why"] = "spike" if spk else "hit"
                    self.relink_lost[xy] = e
                if xy in self.eset:
                    self.entr_lost = True
        self.prev_ids = seen
        # inflow over one harvester output period
        self.hist.append((nti, nv))
        if len(self.hist) > FLOW_WINDOW:
            self.hist.pop(0)
        n = float(len(self.hist))
        self.rate_now = STACK * sum(h[0] for h in self.hist) / n + 2.5 * adj_ti
        self.volt_now = STACK * sum(h[1] for h in self.hist) / n + 2.5 * adj_v
        # enemy builders beside my hurt tiles (a builder hit reaches orthogonal tiles only, doc:1016)
        hurt = [xy for xy, info in mine_at.items() if info["dropped"]]
        eb = []
        if hurt:
            for u in ct.get_nearby_units():
                if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                    p = ct.get_position(u)
                    eb.append((p.x, p.y))
        hits = {}
        for xy in hurt:
            info = mine_at[xy]
            kadj = sum(1 for e in eb if abs(e[0] - xy[0]) + abs(e[1] - xy[1]) == 1)
            d = drops.get(xy, 0)
            k = max(kadj, -(-d // HIT_DMG)) if d > 0 else kadj
            spike = any(cheb1(xy, s) for s in espikes_all)
            hp = info["hp"]
            # the cause lasts while an enemy builder stands orthogonally beside a tile it has hurt (no timer): a tile
            # healed back to full every round by my responder is still being cut (seen: hallands, entrance_blocker,
            # experiments/2026-11-21-v10-local/report.md) and must not read INTACT at the departure gate
            active = d > 0 or hp <= info["max"] - HEAL_HP or kadj > 0
            if not active:
                info["dropped"] = False      # healed as far as a heal goes without waste, nobody hitting it
                continue
            if xy not in self.hits:
                self.stats["hits_seen"] += 1
            prev = self.hits.get(xy)
            hits[xy] = {"k": max(1, k), "hp": hp, "max": info["max"], "spike": spike,
                        "k_seen": max(k, prev["k_seen"] if prev else 0)}
        self.hits = hits
        # flow back: my building on the lost tile again, or the inflow at least what it was before the loss
        for xy in list(self.lost):
            L = self.lost[xy]
            if xy in mine_at or (self.rate_now + self.volt_now >= L["before"] and r > L["r"] + FLOW_WINDOW):
                del self.lost[xy]
        # remote tiles: only while the reporter lives
        if self.r2:
            for xy in list(self.remote_all):
                for n in [n for n in self.remote_all[xy] if n not in core.workers]:
                    self._let_go(xy, n)
            for xy in [xy for xy in self.remote_all if xy in mine_at and not mine_at[xy]["dropped"]]:
                del self.remote_all[xy]
                self.remote.pop(xy, None)
        for xy in [xy for xy, s in self.remote.items() if s not in core.workers]:
            del self.remote[xy]
        for xy in [xy for xy in self.remote if xy in mine_at and not mine_at[xy]["dropped"]]:
            del self.remote[xy]
        # ring and spikes
        self.ering = [(xy[0], xy[1], et) for xy, et in enemy_at.items() if xy in self.ring]
        line_xy = set(mine_at)
        self.espikes = [s for s in espikes_all if any(cheb1(s, t) for t in line_xy) or any(cheb1(s, t) for t in self.ring)]
        self.espikes_all = espikes_all
        if kon:
            try:
                self._k_update(ct, r, mine_at, enemy_at, espikes_all, occ, my_mines, ti_ent, adj_ti)
            except Exception:
                # never raises into the core's turn: no K fact this round (dec_line names no K alert then)
                self.stats["k_errors"] = self.stats.get("k_errors", 0) + 1
                self.deliv = set()
                self.cover_targets = {}
                self.cover_why = {}
                self.relink_ends = []
                self.cov_clear = []
        self.mine_at = mine_at
        self.enemy_at = enemy_at
        # class
        if self.lost:
            self.cls = comms.HC_CUT
        elif self.hits or self.remote or self.ering or self.espikes:
            self.cls = comms.HC_PRESSED
        else:
            self.cls = comms.HC_INTACT
        if self.cls == comms.HC_CUT:
            self.stats["cut_rounds"] += 1
        elif self.cls == comms.HC_PRESSED:
            self.stats["pressed_rounds"] += 1

    # ---- line.live "stack" (v32)
    def _live_sense(self, ct, b, xy, info, r):
        """This round's titanium of my line building b on xy (a conveyor or splitter: its stored stack; a harvester: on
        titanium ore). Writes info["res"] and ti_seen."""
        et = info["et"]
        if et == EntityType.HARVESTER:
            if "ore" not in info:
                try:
                    info["ore"] = ct.get_tile_env(Position(xy[0], xy[1]))
                except Exception:
                    info["ore"] = None
            return
        try:
            res = ct.get_stored_resource(b)
        except Exception:
            res = None
        info["res"] = res
        if res == ResourceType.TITANIUM or (self.live_volt and res == ResourceType.VOLTIUM):
            self.ti_seen[xy] = r

    def _live_set(self, mine_at, r):
        out = set()
        for xy, info in mine_at.items():
            if info["et"] == EntityType.HARVESTER:
                if info.get("ore") == Environment.ORE_TITANIUM or (self.live_volt and info.get("ore") == Environment.ORE_VOLTIUM):
                    out.add(xy)
            elif r - self.ti_seen.get(xy, -10 ** 6) <= LIVE_WINDOW:
                out.add(xy)
        return out

    # ---- package 4 (docs/selection-argument-13.md 12.10 4)
    def _feeders(self, xy, mine_at):
        """The line tiles of mine that fed tile xy (in mine_at): a conveyor beside it facing it, a harvester or a splitter
        orthogonally beside it."""
        out = set()
        for k in range(4):
            u = (xy[0] - DXY[k][0], xy[1] - DXY[k][1])       # the neighbour on the side opposite to direction k
            info = mine_at.get(u)
            if info is None:
                continue
            et = info["et"]
            if et == EntityType.CONVEYOR:
                if info.get("dir") == DIRS4[k]:
                    out.add(u)                              # u + direction k = xy: u faces xy
            elif et == EntityType.HARVESTER or et == EntityType.SPLITTER:
                out.add(u)
        return out

    def _k_update(self, ct, r, mine_at, enemy_at, espikes_all, occ, my_mines, ti_ent, adj_ti):
        if self.ring2 is None:
            ring2 = []
            D = max(2, self.cov_band) if self.cov_on else 2
            for dx in range(-D, D + 2):
                for dy in range(-D, D + 2):
                    if -1 <= dx <= 2 and -1 <= dy <= 2:
                        continue
                    x, y = self.cx + dx, self.cy + dy
                    if not (0 <= x < self.W and 0 <= y < self.H):
                        continue
                    try:
                        e = ct.get_tile_env(Position(x, y))
                    except Exception:
                        continue
                    if e == Environment.WALL or e == Environment.VOID:
                        continue
                    ring2.append((x, y))
            self.ring2 = ring2
        # delivering entrances: an entrance conveyor into the core with a titanium stack in the last FLOW_WINDOW rounds;
        # an entrance harvester of mine on titanium ore delivers by itself (R-HAR-02: into the core beside it)
        for xy in ti_ent:
            self.ent_ti[xy] = r
        src = [xy for xy, rr in self.ent_ti.items() if r - rr < FLOW_WINDOW and xy in mine_at]
        if adj_ti:
            for xy in self.etiles:
                info = mine_at.get(xy)
                if info is not None and info["et"] == EntityType.HARVESTER and info.get("ore") != Environment.ORE_VOLTIUM:
                    src.append(xy)
        self.n_live_in = len(set(src))
        live = self._live_set(mine_at, r) if self.live_on else None
        self.live = live if live is not None else set()
        deliv = set(src)
        todo = list(src)
        while todo and len(deliv) < 64:
            t = todo.pop()
            info = mine_at.get(t)
            if info is None or info["et"] == EntityType.HARVESTER:
                continue                                    # a harvester is a source: nothing feeds it
            for u in self._feeders(t, mine_at):
                if live is not None and u not in live:
                    continue                                # line.live: a feeder with no titanium of late is a dead branch
                if u not in deliv:
                    deliv.add(u)
                    todo.append(u)
        self.deliv = deliv
        # my mines on the ring2 tiles: covered; gone and empty = cleared (DL `clear`)
        mm = set(xy for xy in my_mines if 2 <= self._dcore(xy) <= max(2, self.cov_band))
        self.cov_clear = [xy for xy in sorted(self.cov_mines - mm) if xy not in occ]
        self.cov_mines = mm
        # K2's lost tiles: their ends (the core's sensing this round)
        self.relink_ends = []
        ends = []
        if self.rel_on and self.relink_lost:
            for xy in sorted(self.relink_lost):
                if xy in mine_at:
                    ends.append((xy, "done"))
                elif xy in enemy_at:
                    ends.append((xy, "occupied"))
                elif self.relink_live(xy, mine_at) is None and all(self.in_core_vision(f[0], f[1]) and
                                                                    ct.is_in_vision(Position(f[0], f[1]))
                                                                    for f in self.relink_lost[xy]["feeders"]):
                    ends.append((xy, "gone"))
            for xy, w_ in ends:
                self.relink_ends.append((xy, w_, self.relink_lost.pop(xy)))
        # K1's cover targets
        ct_ = {}
        why = {}
        if self.cov_on:
            cdel = deliv | self._early_lines(mine_at) if self.cov_early else deliv
            for xy in self.ring2:
                if self._dcore(xy) > max(2, self.cov_band):
                    continue
                w = sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (xy[0] + dx, xy[1] + dy) in cdel)
                if w == 0:
                    continue
                if xy in occ:
                    continue                                # a building (my mine too: R-MIN-11) stands there
                if xy in self.relink_lost:
                    why[xy] = "relink"
                    continue
                if any(cheb1(xy, s) for s in espikes_all):
                    why[xy] = "spiked"
                    continue
                if not ct.is_in_vision(Position(xy[0], xy[1])):
                    continue
                ct_[xy] = w
        self.cover_targets = ct_
        self.cover_why = why

    def _dcore(self, xy):
        """Chebyshev distance from tile xy to my 2x2 core block."""
        return max(max(self.cx - xy[0], 0, xy[0] - (self.cx + 1)), max(self.cy - xy[1], 0, xy[1] - (self.cy + 1)))

    def _early_lines(self, mine_at):
        """ring.cover_early (v37): the line tiles (in mine_at) of my standing lines into the core whose trace up from the
        entrance (an entrance conveyor facing the core, through _feeders) reaches a titanium harvester, and my entrance
        harvesters on titanium; no delivery needed."""
        out = set()
        for xy in self.etiles:
            info = mine_at.get(xy)
            if info is None:
                continue
            et = info["et"]
            if et == EntityType.HARVESTER:
                if info.get("ore") == Environment.ORE_TITANIUM or (self.cov_volt and info.get("ore") == Environment.ORE_VOLTIUM):
                    out.add(xy)
                continue
            if et != EntityType.CONVEYOR or info.get("dir") != into_core_dir(xy[0], xy[1], self.cx, self.cy):
                continue
            seen = {xy}
            todo = [xy]
            ok = False
            while todo and len(seen) < 64:
                t = todo.pop()
                for u in self._feeders(t, mine_at):
                    if u in seen:
                        continue
                    seen.add(u)
                    iu = mine_at[u]
                    if iu["et"] == EntityType.HARVESTER:
                        ok = ok or iu.get("ore") == Environment.ORE_TITANIUM or \
                            (self.cov_volt and iu.get("ore") == Environment.ORE_VOLTIUM)
                        continue
                    todo.append(u)
            if ok:
                out |= seen
        return out

    def relink_live(self, xy, mine_at, seen=None):
        """K2: a standing line tile of mine up the feeders of lost tile xy (through other lost tiles of relink_lost), or
        None."""
        seen = set() if seen is None else seen
        seen.add(xy)
        e = self.relink_lost[xy]
        l0 = e.get("live0") if self.rfix and self.r - e["r"] <= RELINK_LIVE0 else None
        if l0 is not None and not e["feeders"]:
            return xy                           # line.relink_fix: no feeder seen at the cut; the lost tile was live
        for f in sorted(e["feeders"]):
            if f in mine_at and (not self.live_on or f in self.live or (l0 is not None and f in l0)):
                return f                        # (line.live: a standing feeder with titanium of late, or a Ti harvester;
                                                # line.relink_fix: or live in the round before the cut)
            if f in self.relink_lost and f not in seen:
                g = self.relink_live(f, mine_at, seen)
                if g is not None:
                    return g
        return None

    def kind_bits(self):
        """S_NEWNUM bits 8-11 for the alert carried this round (self.kinds: tile -> (kind, relink direction))."""
        if self.carry is None:
            return 0
        k = self.kinds.get(self.carry[0])
        if k is None:
            return 0
        return comms.pack_kalert(k[0], k[1])

    def weight(self, core, xy, mine_at):
        """Flow a loss of tile xy would cut: follow my conveyors from xy to an entrance; the core's count of the chains
        planned through that entrance (ore_entr) plus one. 1 when no entrance is found within the tiles I see."""
        seen = set()
        cur = xy
        for _ in range(64):
            if cur in seen:
                break
            seen.add(cur)
            if cur in self.eset:
                return 1.0 + core.eload[self.etiles.index(cur)]
            info = mine_at.get(cur)
            if info is None or info["dir"] is None:
                break
            d = info["dir"]
            cur = (cur[0] + (1 if d == Direction.EAST else -1 if d == Direction.WEST else 0),
                   cur[1] + (1 if d == Direction.SOUTH else -1 if d == Direction.NORTH else 0))
        return 1.0

    # ---- store (core.write_all)
    def head_bits(self):
        if not self.on:
            return 0
        num = self.carry[1] if self.carry is not None else comms.ASG_NONE
        return comms.pack_home_head(self.cls, num)

    def squad_bits(self):
        if not self.on or self.carry is None:
            return 0
        return comms.pack_home_alert(self.carry[0][0], self.carry[0][1])


# ---- builder side (facts the line answer reads; dec_line.builder_observe calls them)
def home_alert(b):
    """The core's home head and alert as this builder last read them: (cls, the named worker number, alert tile or
    None)."""
    cls, num = comms.unpack_home_head(b.head_raw)
    ax, ay, valid = comms.unpack_home_alert(b.sq_raw)
    T = ay * b.W + ax if valid and 0 <= ax < b.W and 0 <= ay < b.H else None
    return cls, num, T


def core_vision(b, x, y):
    """(x, y) is in my core's vision (the builder's copy of HomeState.in_core_vision)."""
    c = b.core_xy()
    if c is None:
        return False
    return min((x - c[0] - dx) ** 2 + (y - c[1] - dy) ** 2 for dx in (0, 1) for dy in (0, 1)) <= CORE_VIS_R2


def deliv_tiles(b, r):
    """The tiles of my lines that deliver now: every harvester of mine that delivered (Builder.delivered) and the
    conveyors from it to the core (my map)."""
    mem = b.mem
    conn = b.connected(r)
    out = set()
    for h in mem.harv:
        if not b.delivered(h, r):
            continue
        out.add(h)
        for v, d in mem.nbrs(h):
            if v not in conn:
                continue
            j = v
            for _ in range(64):
                if j in out and j != v:
                    break
                out.add(j)
                dd = mem.bdir[j] - 1
                if dd < 0:
                    break
                nx = mem.step(j, dd)
                if nx < 0 or not (mem.bkind[nx] == K_CONV and mem.bteam[nx] == 1):
                    break
                j = nx
    return out


def line_to_core(b, h, r):
    """Builder side: the line of my harvester on tile h reaches my core on my map (Builder.delivered: h touches my core,
    or a conveyor of mine beside h that does not point back into h is connected to my core, Builder.connected). A query
    for the next argument on line.hold ("the held harvester's line is connected", docs/verdict-arg8.md 2); no decision
    reads it yet (dec_line logs it with debug.log only)."""
    return b.delivered(h, r)


def line_chains(b, h, r):
    """Builder side: the lines by which my harvester on tile h reaches my core on my map, each as the list of its
    conveyor tiles from the one beside h to the one that points into my core, walked as line_to_core walks them
    (Builder.delivered over Builder.connected: a conveyor of mine beside h that does not point back into h and is
    connected, then each conveyor's facing up to my core; connected follows conveyors only). [] when no line reaches the
    core; [[]] when h touches my core itself (no line tile). Facts only (line.hold C1n asks it: dec_line._line_clear)."""
    mem = b.mem
    conn = b.connected(r)
    out = []
    for v, d in mem.nbrs(h):
        if mem.bkind[v] == K_CORE and mem.bteam[v] == 1:
            return [[]]
        if v not in conn:
            continue
        qd = mem.bdir[v] - 1
        if qd < 0 or mem.step(v, qd) == h:
            continue
        ch = []
        j = v
        for _ in range(65):           # Builder.connected walks at most 65 tiles of one chain
            ch.append(j)
            dd = mem.bdir[j] - 1
            nx = mem.step(j, dd) if dd >= 0 else -1
            if nx < 0 or not (mem.bkind[nx] == K_CONV and mem.bteam[nx] == 1) or nx in ch:
                break
            j = nx
        out.append(ch)
    return out


def track_delivered(b, r):
    """At each output-period check (FLOW_WINDOW rounds, doc:1219) add the harvesters of mine that delivered to b.ld_deliv."""
    mem = b.mem
    if (r % FLOW_WINDOW == 0 or (b.lp.rfix and not any(x[1] == 1 for x in b.lost_now))) and mem.harv:
        # line.relink_fix: also every round with no loss in my sight (my map is then as before any cut I could see)
        for h in mem.harv:
            if b.delivered(h, r):
                b.ld_deliv.add(h)


def hp_drops(b, ct):
    """My line buildings in vision whose HP fell since this builder last read them: [(tile, previous hp, hp)] in the
    order of ct.get_nearby_buildings(); b.ld_hp keeps the last HP read of each."""
    mem = b.mem
    last = b.ld_hp
    out = []
    for bid in ct.get_nearby_buildings():
        info = mem.reg.get(bid)
        if info is None or info[2] != 1 or info[1] not in LINEK:
            continue
        t = info[0][0]
        try:
            hp = ct.get_hp(bid)
        except Exception:
            continue
        prev = last.get(bid)
        last[bid] = hp
        if prev is None or hp >= prev:
            continue
        out.append((t, prev, hp))
    return out
