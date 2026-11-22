"""HomeState (v10, switch home.sense): the core's one view of its home line, read by the strike gates, the spawn target,
squad selection, responder assignment and the builders' answers (docs/selection-argument-homecut.md 5.1).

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
or ring; INTACT otherwise. An enemy builder nearby alone is not PRESSED. Alerts fire only on a real HP drop, a real loss
or an enemy building seen (E4: an alert that cannot change an action has no value). No timers: a cause lasts while it is
seen."""
from fcode import Direction, EntityType, Environment, Position, ResourceType

import answer
import comms

HEAL_HP = 4
HIT_DMG = 2
FLOW_WINDOW = 4
CORE_VIS_R2 = 36          # core vision radius^2 (doc:897)
STACK = 10.0              # a stack is 10 units (doc:1219, "10 Ti every 4 rounds"); one stack a round on a conveyor

LINE = (EntityType.CONVEYOR, EntityType.HARVESTER, EntityType.SPLITTER)


def switches(cfg):
    """The seven switches of docs/selection-argument-homecut.md section 7 by their names there (home.sense, line.heal,
    line.rebuild, line.duel, ring.hold, gate.reserve, gate.flow) as one flat view."""
    return {"sense": cfg["home"]["sense"], "heal": cfg["line"]["heal"], "rebuild": cfg["line"]["rebuild"],
            "duel": cfg["line"]["duel"] or cfg["line"]["duel2"] or cfg["line"]["duel3"] or cfg["ring"]["corners"],
            "ring": cfg["ring"]["hold"] or cfg["ring"]["hold2"],
            "reserve": cfg["gate"]["reserve"], "flow": cfg["gate"]["flow"],
            # v12 (docs/selection-argument-3.md 5.4, 11): ring.hold2 and line.duel2 run the v10 paths ("ring", "duel")
            # with their own trigger and stop rules
            "ring2": cfg["ring"]["hold2"], "duel2": cfg["line"]["duel2"],
            # v13 (docs/selection-argument-5.md 5.2, 13.2 O1-O2; docs/selection-argument-4.md 5.3 with 5.4 of argument 5)
            "duel3": cfg["line"]["duel3"], "corners": cfg["ring"]["corners"]}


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


class HomeState:
    def __init__(self, core, cfg):
        hc = switches(cfg)
        self.on = bool(hc["sense"]) and not core.eco
        self.duel = bool(hc["duel"])
        self.ring_on = bool(hc["ring"])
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
        self.ering = []          # enemy buildings on my ring: (x, y, EntityType)
        self.ring_trig = False   # ring.hold: an enemy barrier on my ring, or an entrance conveyor lost to the enemy
        self.free_entr = []      # free entrance tiles (ring.hold targets)
        self.hist = []           # (titanium stacks, voltium stacks) on entrance conveyors per round, last FLOW_WINDOW
        self.rate_now = 0.0
        self.volt_now = 0.0
        self.alerts = []         # [((x, y), kind, need)] in order of the flow a loss would cut
        self.asg = {}            # (x, y) -> [worker numbers]
        self.pairs = []          # [((x, y), num)] carried one a round
        self.alerted = set()     # worker numbers answering an alert (gate.reserve keeps them home)
        self.refused = {}        # (x, y) -> worker numbers that said they cannot answer it (kept while the alert lasts)
        self.g_need = 0
        self.carry = None        # ((x, y), num) written this round
        self.ring = set(ring_tiles(self.cx, self.cy))
        self.etiles = comms.entrance_tiles(self.cx, self.cy)
        self.eset = set(self.etiles)
        self.fp = set((self.cx + dx, self.cy + dy) for dx in (0, 1) for dy in (0, 1))
        self.stats = {"alerts_new": 0, "hits_seen": 0, "losses": 0, "pressed_rounds": 0, "cut_rounds": 0,
                      "remote": 0, "max_us": 0}
        # v11 (docs/selection-argument-2.md): gate.reserve2 keeps every reporter of a remote tile (5.4); home.replace reads
        # the pinned responders (5.3); diagnosis 2 counts why an alert got nobody (debug lines only, 5.5)
        self.r2 = bool(cfg["gate"]["reserve2"])
        self.remote_all = {}     # gate.reserve2: (x, y) -> {sender: round of its last hit report}
        self.r = 0
        self.pin_now = 0         # home.replace: pinned responders this round (core_unit.turn)
        self.dbg = bool(cfg["debug"]["report"] or cfg["debug"]["log"])
        # v12 ring.hold2 (docs/selection-argument-3.md 5.4): the trigger is an enemy barrier on my ring only; an
        # entrance tile the "ring" alert named (ring_sent) on which my conveyor then stood (ring_placed) and was lost
        # (ring_lost) is never named again this game
        self.ring2 = bool(hc["ring2"])
        self.ring_sent = set()
        self.ring_placed = set()
        self.ring_lost = set()
        # v12 line.duel2 (5.4 item 3): enemy spikes taken out of the duel alerts for the game: a spike of mine seen beside
        # it for more than the spike clock (14), or seen beside it and then gone while it stands
        self.duel2 = bool(hc["duel2"])
        self.duel_seen = {}
        self.duel_done = set()
        self.duel_alerted = set()    # every tile ever named in a duel alert (a refusal may come when it no longer is one)
        # v13 line.duel3 (5.2 as amended in 13.2 O2): enemy spikes out of my vision that a builder saw touching a line of
        # mine that was delivering (R_THREAT status R_THREAT_DUEL3): (x, y) -> reporter. Named as duel alerts (the
        # reporter first) until a refusal ends them for the game (duel_done), the line.duel2 bookkeeping. They do not
        # change cls (the class stays the state of the line the core sees).
        self.d3on = bool(hc["duel3"])
        self.d3 = {}
        self.spike_loss = False      # raid.dry (argument 6, 5.1 item 1 (a)): a line tile of mine lost beside an enemy spike
        # v13 ring.corners (docs/selection-argument-4.md 5.3; trigger of docs/selection-argument-5.md 5.4): a duel on an
        # enemy spike at d2 is named on a free corner tile of my ring beside it (the spot), once per corner and game; a
        # refusal of a corner alert (every end of that duel) ends the corner and its enemy spike for the game
        self.corners_on = bool(hc["corners"])
        self.corner_tiles = [(self.cx - 1, self.cy - 1), (self.cx + 2, self.cy - 1), (self.cx - 1, self.cy + 2),
                             (self.cx + 2, self.cy + 2)]
        self.corner_done = set()
        self.corner_for = {}         # corner (x, y) named -> the enemy spike (x, y) its duel is on

    # ---- geometry
    def in_core_vision(self, x, y):
        return min((x - a) ** 2 + (y - b) ** 2 for a, b in self.fp) <= CORE_VIS_R2

    # ---- reports (core.process_reports)
    def remote_report(self, x, y, sender, status, r=0):
        if not self.on:
            return
        if status == comms.R_THREAT_DUEL3:
            if self.d3on and (x, y) not in self.duel_done and not self.in_core_vision(x, y):
                if (x, y) not in self.d3:
                    self.stats["d3_reports"] = self.stats.get("d3_reports", 0) + 1
                self.d3.setdefault((x, y), sender)
            return
        if status == comms.R_THREAT_REFUSE:
            self.refused.setdefault((x, y), set()).add(sender)
            if self.corners_on and (x, y) in self.corner_for:
                self.corner_done.add((x, y))
                e = self.corner_for.pop((x, y))
                if e not in self.duel_done:
                    self.duel_done.add(e)
                    self.stats["duel2_done"] = self.stats.get("duel2_done", 0) + 1
                self.stats["corner_done"] = self.stats.get("corner_done", 0) + 1
            if (self.duel2 or self.d3on) and (x, y) in self.duel_alerted and (x, y) not in self.duel_done:
                # line.duel2 (5.4 item 3, "one duel per enemy spike and game"): any refusal of a duel alert ends that
                # target for the game. Added after the scene games: a second builder re-dueled an enemy spike whose first
                # duel spike was lost out of the core's sight (experiments/2026-11-21-v12-local/scene.txt, "AGAIN")
                self.duel_done.add((x, y))
                self.stats["duel2_done"] = self.stats.get("duel2_done", 0) + 1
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

    def holders(self, core):
        """gate.reserve2 (5.4): the builders holding a live alert: the responders the core named this round and every
        reporter of a remote tile that has not let go (remote_all; a tile in it is a live alert: make_alerts)."""
        out = set(self.alerted)
        for xy, d in self.remote_all.items():
            out.update(n for n in d if n in core.workers)
        return out

    def pinned(self, core):
        """home.replace (5.3): responders named for a hit tile that an enemy builder stands orthogonally beside, the cause
        lasting longer than the tile's max HP / 2 rounds (HIT_DMG 2 a round), i.e. longer than the tile would
        have lived unhealed (conveyor 10, harvester 15 rounds): only the healing holds it. A count of builders.
        Damage 2 a hit: doc:1016, R-ATK-02 (section 13 / review O9; R-SCALE-03 is the 2 Ti cost of a hit)."""
        if not self.on:
            return 0
        n = 0
        for xy, h in self.hits.items():
            if h.get("kadj", 0) > 0 and self.r - h["since"] > h["max"] / float(HIT_DMG):
                n += len(self.asg.get(xy, ()))
        return n

    # ---- per round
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
            if info["team"] == 1:
                if info["et"] in LINE:
                    hp = ct.get_hp(b)
                    if hp < info["hp"]:
                        drops[xy] = info["hp"] - hp
                        info["dropped"] = True
                    info["hp"] = hp
                    mine_at[xy] = info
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
                        try:
                            res = ct.get_stored_resource(b)
                        except Exception:
                            res = None
                        if res == ResourceType.TITANIUM:
                            nti += 1
                        elif res is not None:
                            nv += 1
            else:
                enemy_at[xy] = info["et"]
        espikes_all = [xy for xy, et in enemy_at.items() if et == EntityType.SPIKE]
        if self.duel2:
            mysp = [(info["x"], info["y"]) for b, info in self.known.items() if b in seen and info["team"] == 1 and
                    info["et"] == EntityType.SPIKE]
            for s in espikes_all:
                near = any(cheb1(s, m) and s != m for m in mysp)
                if near and s not in self.duel_seen:
                    self.duel_seen[s] = r
                if s in self.duel_seen and s not in self.duel_done and \
                        (not near or r - self.duel_seen[s] > answer.spike_clock(EntityType.SPIKE)):
                    self.duel_done.add(s)
                    self.stats["duel2_done"] = self.stats.get("duel2_done", 0) + 1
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
                if xy in self.eset and not self.ring2:
                    self.ring_trig = True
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
                        "k_seen": max(k, prev["k_seen"] if prev else 0),
                        "kadj": kadj, "since": prev["since"] if prev else r}     # v11 home.replace: start of the cause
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
        if any(et == EntityType.BARRIER for x, y, et in self.ering):
            self.ring_trig = True
        line_xy = set(mine_at)
        self.espikes = [s for s in espikes_all if any(cheb1(s, t) for t in line_xy) or any(cheb1(s, t) for t in self.ring)]
        if self.ring2:
            for xy in self.ring_sent:
                if xy in mine_at:
                    self.ring_placed.add(xy)
            for xy in [xy for xy in self.ring_placed if xy not in mine_at]:
                if ct.is_in_vision(Position(xy[0], xy[1])):
                    self.ring_placed.discard(xy)
                    self.ring_lost.add(xy)
                    self.stats["ring2_lost"] = self.stats.get("ring2_lost", 0) + 1
        self.free_entr = []
        if self.ring_trig:
            for xy in self.etiles:
                x, y = xy
                if 0 <= x < self.W and 0 <= y < self.H and xy not in mine_at and xy not in enemy_at and \
                        not any(cheb1(xy, s) for s in espikes_all) and xy not in self.ring_lost:
                    P = Position(x, y)
                    try:
                        if ct.is_in_vision(P) and ct.get_tile_env(P) == Environment.EMPTY and \
                                ct.get_tile_building_id(P) is None:
                            self.free_entr.append(xy)
                    except Exception:
                        pass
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
        self.make_alerts(core, ct, r, mine_at)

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

    def corner_spots(self, ct, mine_at):
        """ring.corners: enemy spike at d2 (Chebyshev 2 from my 2x2 block, R-CORE-01) -> the free corner tile of my ring
        beside it, not used before this game (corner_done), with no other live enemy spike in reach of it (n_e = 1, the
        rule of line.duel2: argument 3 P18). A corner already named for a spike stays its spot. No corner: the spike
        gets a plain duel alert (as without the switch)."""
        es = [s for s in self.espikes]
        allsp = set(es)
        out = {}
        for c, s in self.corner_for.items():
            if s in allsp and s not in self.duel_done:
                out[s] = c
        used = set(out.values())
        for s in es:
            if s in out or s in self.duel_done:
                continue
            d = max(max(self.cx - s[0], 0, s[0] - (self.cx + 1)), max(self.cy - s[1], 0, s[1] - (self.cy + 1)))
            if d != 2:
                continue
            for c in self.corner_tiles:
                if c in self.corner_done or c in used or not cheb1(c, s):
                    continue
                x, y = c
                if not (0 <= x < self.W and 0 <= y < self.H) or c in mine_at:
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

    def make_alerts(self, core, ct, r, mine_at):
        al = []
        for xy, h in self.hits.items():
            if h["spike"]:
                continue                          # a spike-touched tile dies before an answer arrives (duel instead)
            al.append((-self.weight(core, xy, mine_at), xy, "heal", g_of(h["k"])))
        for xy, s in self.remote.items():
            if xy not in self.hits:
                al.append((-1.0, xy, "remote", 1))
        if self.duel:
            cfor = {}
            if self.corners_on:
                cfor = self.corner_spots(ct, mine_at)
            for s in self.espikes:
                if s in self.duel_done:
                    continue
                w = max([self.weight(core, t, mine_at) for t in mine_at if cheb1(s, t)] or [1.0])
                c = cfor.get(s)
                if c is not None:
                    # ring.corners: the alert names the corner tile (the builder reads the enemy spike beside it)
                    if c not in self.corner_for:
                        self.stats["corner_alerts"] = self.stats.get("corner_alerts", 0) + 1
                    self.corner_for[c] = s
                    al.append((-w, c, "corner", 1))
                    continue
                if self.duel2:
                    self.duel_alerted.add(s)
                al.append((-w, s, "duel", 1))
            if self.d3on:
                for s in [s for s in self.d3 if s in self.duel_done]:
                    del self.d3[s]
                for s in sorted(self.d3):
                    self.duel_alerted.add(s)
                    al.append((-1.0, s, "duel3", 1))      # the core does not see that line: weight 1
        if self.ring_on and self.ring_trig and self.free_entr:
            al.append((-100.0, self.free_entr[0], "ring", 1))
            if self.ring2:
                self.ring_sent.add(self.free_entr[0])
        al.sort()
        self.alerts = [(xy, kind, need) for w, xy, kind, need in al]
        live = set(xy for xy, kind, need in self.alerts)
        for xy in [xy for xy in self.refused if xy not in live]:
            del self.refused[xy]
        self.g_need = sum(need for xy, kind, need in self.alerts if kind in ("heal", "remote"))
        # responders: keep those already given, fill from free builders nearest the tile (last heartbeat position)
        away = core.strike.squad if core.strike.phase >= comms.PH_GO else set()
        bad = set(away) | set(core.pulsers) | set(core.cull)
        old = self.asg
        asg = {}
        used = set()
        lat = 1 + len(self.alerts)
        for xy, kind, need in self.alerts:
            no = self.refused.get(xy, ())
            keep = [n for n in old.get(xy, []) if n in core.workers and n not in bad and n not in used and n not in no]
            if kind == "duel3" and not keep:
                s = self.d3.get(xy)
                keep = [s] if s is not None and s in core.workers and s not in bad and s not in used and s not in no else []
            if kind == "remote":
                s = self.remote.get(xy)
                keep = [s] if s is not None and s in core.workers and s not in bad else []
                if self.r2:
                    # gate.reserve2: every live reporter of the tile keeps answering it
                    keep = sorted(n for n in self.remote_all.get(xy, ()) if n in core.workers and n not in bad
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
                    h = self.hits[xy]
                    if not reach_ok(d, lat, h["hp"], h["k"]):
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
            if not got and self.dbg:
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
                self.stats["al_none_" + why] = self.stats.get("al_none_" + why, 0) + 1
            if got:
                asg[xy] = got
                used.update(got)
                if xy not in old:
                    self.stats["alerts_new"] += 1
        self.asg = asg
        self.alerted = used
        self.pairs = [(xy, n) for xy, kind, need in self.alerts for n in asg.get(xy, [])]
        if self.pairs:
            self.carry = self.pairs[r % len(self.pairs)]
        elif self.alerts:
            self.carry = (self.alerts[r % len(self.alerts)][0], comms.ASG_NONE)
        else:
            self.carry = None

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
