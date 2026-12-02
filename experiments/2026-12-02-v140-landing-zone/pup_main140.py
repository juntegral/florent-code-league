"""(v140: pup_main128 + v121 spikeaware from pup_main126g, merged by diff3.) PUP: a puppet of one top team's play on one map and seat (a local test opponent, never an upload).

The TFP puppet (experiments/2026-11-30-v70-tfb/tfp_main.py) generalised to any team, map and seat. mkpup.py turns one
decoded server game (team X beat us on map M, we sat in seat S) into a per-builder script; this file plays it back from
pup_cfg.json (script + map walls), next to the base bot (real_main.py = a copy of our own upload's main.py):
- Core: spawns each scripted builder at its round and tile, in script order (later when Ti or the tile is short), and
  converts all Voltium to ammo every turn (Voltium pays for nothing else). After the server game's last round (and the
  last scripted spawn) the base bot's core takes over: continued pressure with our own play.
- A builder takes the script the core spawned it for (a shared module table; else the script whose spawn tile is its
  first tile and whose spawn round is the latest <= its first round, within 40 rounds; else it is a base-bot builder).
  It runs its steps in order, none before its round: move, throw (waits to be thrown), build (scripted facing), heal,
  attack, destroy; one move and one action per round. A blocked move walks around (BFS over the map walls plus what it
  sees and remembers). A build whose tile is taken: a turret whose scripted line reached our core takes the nearest free
  tile whose line reaches our core; another turret the nearest free tile (r^2 <= 9) with the same facing; any other build
  is skipped after 4 tries. While it waits for a step's round it heals a damaged friendly building beside it.
- After its script: a builder that built a turret aimed at our core keeps building sentinels at core-line tiles when the
  Ti pays one (healing them meanwhile); any other builder becomes a base-bot builder.
- Sentinels fire at an enemy builder first, then our core, then any enemy building; spikes strike any adjacent enemy;
  gunners fire their target; launchers do the scripted throws.
Marks (stdout): `pup <event> r<round> ...`."""
import json
import os
from collections import deque

from fcode import Direction, EntityType, Position

import real_main

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pup_cfg.json")))
SC = CFG["script"]
MW, MH = CFG["w"], CFG["h"]
E = tuple(SC["E"])
OWN = tuple(SC["own"])
ECORE = {(E[0] + i, E[1] + j) for i in (0, 1) for j in (0, 1)}
OCORE = {(OWN[0] + i, OWN[1] + j) for i in (0, 1) for j in (0, 1)}
WALLS = {tuple(t) for t in CFG.get("walls", [])}
BOTS = SC["bots"]
THROWS = SC.get("throws", [])
# v122 (docs/build-v122-sognefjord-tf-2026-12-01.md): the server team's launchers that vanished with no damage and no
# builder beside them (TF's hop launchers self-destruct the round after their throw): [round, x, y]. The gauntlet puppet
# kept them standing (+10 % cost scale each; the r5 conveyor on (30,11) never built), so its economy fell behind.
LSD = SC.get("lsd", [])     # [built round, removed round, x, y]: the puppet's launcher lives as many rounds
# v87 (experiments/2026-12-01-v87-sognefjord-clankers/): "react" = (reach, max_enemy_beside) or absent (off: every older
# puppet). On, a scripted builder within `reach` steps of an enemy spike standing on the puppet's own half leaves its
# script to build a counter-spike on a free tile within r^2 2 of it (server Clankers sognefjord killed our raid spikes
# with counter-spikes in 10-20 rounds; the fixed script did not, so our raid alone broke the puppet's economy).
REACT = SC.get("react")
# v108 (docs/build-v108-samso-fano-a-tf-2026-12-01.md): "mineaware" = True or absent (off: every older puppet). Server TF
# senses our hidden mines on the tile it is about to step onto (R-MIN-01: a builder's can_fire is True on a mine tile,
# False on an empty one): samso A v69 its walker left x=4 at (4,12) beside our mine (4,11) and walked x=3 past the
# mines (4,11) (4,10) (4,9); fano A v78 it attacked our mine (3,9) from (2,9) r38-43 (event 'attack'). On, the next
# step's tile is checked: a mine there is attacked when it is the scripted tile, else walked round.
MINEAWARE = bool(SC.get("mineaware"))
# v140: "avoid" = tiles the puppet never walks onto (our landing-mine tiles of the cell). The puppet's mine sense needs
# action cooldown 0 and missed a mine one step after a throw; server TF built its spike the round after landing (cooldown
# 0, so it can sense, R-MIN-01). A landing ON the tile (a throw) is not a walk and still sets the mine off.
AVOID = {tuple(t) for t in SC.get("avoid", [])}
# v121 (docs/build-v121-samso-a-tf-stop-2026-12-01.md): "spikeaware" = True or absent (off: every older puppet). Server
# TF never walks into or stands in our spikes' reach (Chebyshev 1): samso A v84-v88 (4 games) its walker at (4,11) r19
# saw our new spike (4,10) r20, stepped back to (4,12) and walked x=2 / x=1 round all our spikes to (7,1) r40. On, (1) a
# scripted move whose tile is in reach is skipped (with every following such move) and the builder walks on at once to
# the next scripted tile out of reach, or to the stand of the next build; (2) build stands in reach are not used while
# another is free, and a turret whose tile is in reach goes to the nearest free tile out of reach with a line to our
# core (turret_alt); (3) a builder standing in reach steps out first. Marks: `pup spike r.. skip x,y` / `alt` / `dodge`.
SPIKEAWARE = bool(SC.get("spikeaware"))
# v128 (docs/build-v128-dovre-a-fable-2026-12-02.md): "patient" = N or absent (off: every older puppet). An economy build
# (conveyor / harvester / splitter) whose tile cannot be built now is given up after N tries instead of 2. Server Fable
# dovre (8eb799a5 g3) built its Voltium line (17,20) r152 .. (15,23) r188 while our builder 3 crossed (17,19)-(17,21)
# r150-155; the puppet, one to three rounds late, met that builder on (17,20), skipped the line and never fed its
# sentinels (Voltium collected 0, ammo 0; server 130 Voltium by r210, ammo 260-580), so its r223 sentinel never fired.
PATIENT = int(SC.get("patient") or 0)
ECO = ("conveyor", "harvester", "splitter")
ORES = {tuple(t) for t in CFG.get("ores", [])}
OHALF = (lambda x: x < MW // 2) if OWN[0] < MW // 2 else (lambda x: x >= MW // 2)
LAST_SPAWN = max([b["born"][0] for b in BOTS] or [0])
END = max(LAST_SPAWN + 1, SC.get("rounds", 0))
# Units share no Python state (each unit loads its own modules), so the core and its scripted builders talk through the
# team store (writes visible next round): slot 15 = the core's spawn notice (script, first step, heartbeat slot, round);
# slots 0..13 = one scripted builder's heartbeat each (script, round, next step; step 0x3fff = finished).
NOTE, NSLOT, KDONE = 15, 14, 0x3FFF


def notice(j, k, s, r):
    return (1 << 31) | ((j & 63) << 25) | ((s & 15) << 21) | ((r & 255) << 13) | min(k, 8191)


def heartbeat(j, r, k):
    return (1 << 31) | ((j & 63) << 24) | ((r & 1023) << 14) | min(k, KDONE)
DIRS8 = [Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
         Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST]
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
KIND = {"conveyor": EntityType.CONVEYOR, "splitter": EntityType.SPLITTER, "harvester": EntityType.HARVESTER,
        "barrier": EntityType.BARRIER, "gunner": EntityType.GUNNER, "sentinel": EntityType.SENTINEL,
        "launcher": EntityType.LAUNCHER, "spike": EntityType.SPIKE, "mine": EntityType.MINE}
DIRECTED = ("conveyor", "splitter", "gunner", "sentinel")
TURRETS = ("gunner", "sentinel")
# v126 fidelity fix: a builder walks over its own team's mines (docs/florent-docs.md Mine: "Never your own team");
# the older puppets kept their own mine as a wall (Fable fano B: its r0 builder lays (8,6) r5 and steps on it r6 on
# the server; the puppet stood r4-r10 and walked on our (8,8) mine).
SOFT = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.MINE)


def ray_hits(t, d):
    dx, dy = d.delta()
    k = 1
    while True:
        x, y = t[0] + k * dx, t[1] + k * dy
        if (k * dx) ** 2 + (k * dy) ** 2 > 32 or not (0 <= x < MW and 0 <= y < MH):
            return False
        if (x, y) in ECORE:
            return True
        if (x, y) in WALLS:
            return False
        k += 1


def aims_at(t, d, tiles, r2):
    """Does a turret at t facing d reach one of tiles (straight line, within r2)?"""
    dx, dy = d.delta()
    if dx == 0 and dy == 0:
        return False
    k = 1
    while (k * dx) ** 2 + (k * dy) ** 2 <= r2:
        if (t[0] + k * dx, t[1] + k * dy) in tiles:
            return True
        k += 1
    return False


def facing_for(t, prefer=None):
    if prefer is not None and ray_hits(t, prefer):
        return prefer
    for d in DIRS8:
        if ray_hits(t, d):
            return d
    return None


class Player:
    def __init__(self):
        self.real = None
        self.mode = None
        self.i = None
        self.k = 0
        self.wait = 0
        self.block = {}  # remembered impassable buildings
        self.soft = set()  # remembered conveyors / splitters (passable, not buildable)
        self.bots = set()  # builder bots seen this turn
        self.danger = set()  # tiles an enemy spike reaches (remembered spikes)
        self.threats = []  # enemy sentinels / gunners seen this turn whose line reaches our own core
        self.tourer = False
        self.goal = None
        self.moved = self.acted = False
        self.spawned = set()
        self.thrown = set()
        self.born_r = None
        self.born_l = self.life_l = None  # v122 launcher: its first round, its server lifetime (LSD) or None
        self.slot = None  # builder: its heartbeat slot
        self.slots = {}  # core: heartbeat slot -> scripted builder record
        self.done = set()
        self.resp = {}

    def say(self, s):
        print("pup " + s)

    def base(self, ct):
        if self.real is None:
            self.real = real_main.Player()
        self.real.run(ct)

    # ---------------------------------------------------------------- dispatch
    def run(self, ct):
        r = ct.get_current_round()
        et = ct.get_entity_type()
        if self.mode is None:
            self.mode = "turret"
            if et == EntityType.CORE:
                self.mode = "core"
            elif et == EntityType.BUILDER_BOT:
                p = ct.get_position()
                self.born_r = r
                c = [q for q, b in enumerate(BOTS) if (b["born"][1], b["born"][2]) == (p.x, p.y) and b["born"][0] <= r <= b["born"][0] + 40]
                j = max(c, key=lambda q: BOTS[q]["born"][0]) if c else None
                if r <= END:
                    self.i = j
                    self.mode = "script" if j is not None else "real"
                    self.read_notice(ct, r)
                    if self.mode == "script":
                        self.say("bot r%d i=%d k=%d at=%d,%d slot=%s" % (r, self.i, self.k, p.x, p.y, self.slot))
                else:
                    self.mode = "real"
        elif self.born_r is not None and r <= self.born_r + 1 and self.mode in ("script", "real") and self.slot is None:
            i0 = self.i
            self.read_notice(ct, r)
            if self.i != i0:
                self.say("bot r%d i=%d k=%d slot=%s (notice)" % (r, self.i, self.k, self.slot))
        try:
            if self.mode == "core":
                self.core(ct, r)
            elif self.mode in ("script", "tour"):
                self.sense(ct)
                self.moved = self.acted = False
                if self.mode == "script":
                    if not self.guard(ct, r) and not self.react(ct, r):
                        self.script(ct, r)
                    if self.slot is not None:
                        ct.write_store(self.slot, heartbeat(self.i, r, self.k if self.mode == "script" else KDONE))
                        if self.mode != "script":
                            self.slot = None
                else:
                    self.tour(ct, r)
            elif self.mode == "turret":
                self.turret(ct, r, et)
            else:
                self.base(ct)
        except Exception as e:  # a test opponent: never stop on its own error
            self.say("err r%d %s %s" % (r, self.mode, str(e)[:80]))

    def read_notice(self, ct, r):
        """The core's spawn notice of this builder (written the round it was spawned, readable from the next)."""
        n = ct.read_store(NOTE)
        if not n >> 31:
            return
        nr = (n >> 13) & 255
        if nr not in ((r - 1) & 255, r & 255) or nr not in ((self.born_r - 1) & 255, self.born_r & 255):
            return
        j, s, k = (n >> 25) & 63, (n >> 21) & 15, n & 8191
        if j >= len(BOTS):
            return
        self.i, self.k = j, k
        self.slot = s if s < NSLOT else None
        self.mode = "script"

    # ---------------------------------------------------------------- core
    def core(self, ct, r):
        if r > END:
            self.base(ct)
        else:
            self.read_heartbeats(ct, r)
            due = False
            for j, b in enumerate(BOTS):
                if j in self.spawned or b["born"][0] > r:
                    continue
                due = True
                t = Position(b["born"][1], b["born"][2])
                if ct.can_spawn(t):
                    ct.spawn_builder(t)
                    self.spawned.add(j)
                    self.announce(ct, j, 0, r)
                    if r != b["born"][0]:
                        self.say("spawn r%d i=%d late %d" % (r, j, r - b["born"][0]))
                break
            if not due:
                self.inherit(ct, r)
        v = ct.get_global_voltium()
        if v > 0 and ct.can_convert_ammo(v):
            ct.convert_ammo(v)

    def announce(self, ct, j, k, r):
        free = [s for s in range(NSLOT) if s not in self.slots]
        s = free[0] if free else 15
        if free:
            self.slots[s] = {"j": j, "spawn": r, "seen": False, "k": k, "last": r}
        ct.write_store(NOTE, notice(j, k, s, r))

    def read_heartbeats(self, ct, r):
        for s, rec in list(self.slots.items()):
            v = ct.read_store(s)
            if v >> 31 and (v >> 24) & 63 == rec["j"] & 63:
                rr = r - ((r - ((v >> 14) & 1023)) % 1024)
                if rr >= rec["spawn"]:
                    if v & KDONE == KDONE:
                        self.done.add(rec["j"])
                        del self.slots[s]
                        continue
                    rec["seen"], rec["k"], rec["last"] = True, v & KDONE, rr
            rec["dead"] = (rec["seen"] and r - rec["last"] >= 3) or (not rec["seen"] and r - rec["spawn"] >= 6)

    def inherit(self, ct, r):
        """A scripted builder that died before its last build: a new builder takes its script from where it stopped."""
        for s, rec in sorted(self.slots.items()):
            if not rec.get("dead"):
                continue
            j, k = rec["j"], rec["k"]
            if j in self.done or self.resp.get(j, 0) >= 3 or not any(q[1] == "build" for q in BOTS[j]["steps"][k:]):
                del self.slots[s]
                continue
            b = BOTS[j]["born"]
            tiles = [(b[1], b[2])] + [(OWN[0] + x, OWN[1] + y) for x in range(-1, 3) for y in range(-1, 3)
                                      if not (0 <= x <= 1 and 0 <= y <= 1)]
            for t in tiles:
                if not (0 <= t[0] < MW and 0 <= t[1] < MH):
                    continue
                T = Position(t[0], t[1])
                if ct.can_spawn(T):
                    ct.spawn_builder(T)
                    del self.slots[s]
                    self.resp[j] = self.resp.get(j, 0) + 1
                    self.announce(ct, j, k, r)
                    self.say("inherit r%d i=%d k=%d" % (r, j, k))
                    return
            return

    # ---------------------------------------------------------------- turrets
    def turret(self, ct, r, et):
        me = ct.get_team()

        def enemy_at(t):
            b = ct.get_tile_builder_bot_id(t)
            if b is not None and ct.get_team(b) != me:
                return "bot"
            b = ct.get_tile_building_id(t)
            if b is not None and ct.get_team(b) != me:
                return "core" if (t.x, t.y) in ECORE else "bld"
            return None
        if et == EntityType.LAUNCHER:
            p = ct.get_position()
            if self.born_l is None:
                self.born_l = r
                self.life_l = next((t[1] - t[0] for t in LSD if (t[2], t[3]) == (p.x, p.y) and abs(t[0] - r) <= 30), None)
            if self.life_l is not None and r >= self.born_l + self.life_l:
                self.say("lsd r%d at=%d,%d life=%d" % (r, p.x, p.y, self.life_l))
                ct.self_destruct()
                return
            for j, th in enumerate(THROWS):
                if j in self.thrown or (th[1], th[2]) != (p.x, p.y) or not th[0] - 3 <= r <= th[0] + 10:
                    continue
                # the scripted bot tile first, then any friendly builder beside the launcher; the scripted target first,
                # then a tile next to it (ours may stand on it)
                me = ct.get_team()
                froms = [(th[3], th[4])] + [(p.x + a, p.y + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]
                tos = [(th[5], th[6])] + [(th[5] + a, th[6] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]
                for fx, fy in froms:
                    if not (0 <= fx < MW and 0 <= fy < MH):
                        continue
                    f = Position(fx, fy)
                    bid = ct.get_tile_builder_bot_id(f)
                    if bid is None or ct.get_team(bid) != me:
                        continue
                    for tx, ty in tos:
                        if not (0 <= tx < MW and 0 <= ty < MH):
                            continue
                        t = Position(tx, ty)
                        if ct.can_launch(f, t):
                            ct.launch(f, t)
                            self.thrown.add(j)
                            self.say("throw r%d from=%d,%d to=%d,%d" % (r, fx, fy, tx, ty))
                            return
                if r == th[0]:
                    self.say("nothrow r%d at=%d,%d bots=%s" % (r, p.x, p.y, [q for q in froms if 0 <= q[0] < MW and 0 <= q[1] < MH
                                                                         and ct.get_tile_builder_bot_id(Position(q[0], q[1])) is not None]))
            return
        if et == EntityType.SPIKE:
            for t in ct.get_attackable_tiles():
                if enemy_at(t) and ct.can_fire(t):
                    ct.fire(t)
                    return
            return
        if et == EntityType.GUNNER:
            t = ct.get_gunner_target()
            if t is not None and enemy_at(t) and ct.can_fire(t):
                ct.fire(t)
            return
        if et == EntityType.SENTINEL:
            best = None
            for t in ct.get_attackable_tiles():
                k = enemy_at(t) if ct.is_in_vision(t) else None
                if k is None or not ct.can_fire(t):
                    continue
                rank = {"bot": 0, "core": 1, "bld": 2}[k]
                if best is None or rank < best[0]:
                    best = (rank, t)
            if best is not None:
                ct.fire(best[1])

    # ---------------------------------------------------------------- sensing and moving
    def sense(self, ct):
        pos = ct.get_position()
        me = ct.get_id()
        rr = ct.get_vision_radius_sq()
        for t in [t for t in self.block if (t[0] - pos.x) ** 2 + (t[1] - pos.y) ** 2 <= rr]:
            del self.block[t]
        self.soft = {t for t in self.soft if (t[0] - pos.x) ** 2 + (t[1] - pos.y) ** 2 > rr}
        self.bots = set()
        self.threats = []
        for i in ct.get_nearby_entities():
            if i == me:
                continue
            k = ct.get_entity_type(i)
            p = ct.get_position(i)
            t = (p.x, p.y)
            if k == EntityType.BUILDER_BOT:
                self.bots.add(t)
            elif k == EntityType.CORE:
                continue
            elif k in SOFT:
                self.soft.add(t)
            elif k in (EntityType.SENTINEL, EntityType.GUNNER) and ct.get_team(i) != ct.get_team():
                self.block[t] = 1
                if aims_at(t, ct.get_direction(i), OCORE, 32 if k == EntityType.SENTINEL else 13):
                    self.threats.append(t)
            else:
                self.block[t] = 2 if (k == EntityType.SPIKE and ct.get_team(i) != ct.get_team()) else 1
        self.danger = {(s[0] + a, s[1] + b) for s, v in self.block.items() if v == 2 for a in (-1, 0, 1) for b in (-1, 0, 1)}

    def guard(self, ct, r):
        """An enemy sentinel / gunner aimed at our own core (the server game's team never let one stand: its core took
        no or few shots): a builder within 8 steps leaves its script to attack it. True when it used this turn."""
        if not self.threats:
            return False
        pos = ct.get_position()
        t = min(self.threats, key=lambda q: abs(q[0] - pos.x) + abs(q[1] - pos.y))
        if abs(t[0] - pos.x) + abs(t[1] - pos.y) > 8:
            return False
        if abs(t[0] - pos.x) + abs(t[1] - pos.y) == 1:
            T = Position(t[0], t[1])
            if ct.get_action_cooldown() == 0 and ct.can_fire(T):
                ct.fire(T)
                self.acted = True
                self.say("guard r%d attack %d,%d" % (r, t[0], t[1]))
            return True
        if ct.get_move_cooldown() > 0:
            return True
        stands = {(t[0] + a, t[1] + b) for a, b in N4 if self.passable((t[0] + a, t[1] + b))}
        return bool(stands) and self.step_to(ct, stands) == "moved"

    def react(self, ct, r):
        """v87 REACT: counter-spike an enemy spike on my own half (see REACT). True when it used this turn."""
        if not REACT:
            return False
        pos = ct.get_position()
        sp = [t for t, v in self.block.items() if v == 2 and OHALF(t[0]) and abs(t[0] - pos.x) + abs(t[1] - pos.y) <= REACT[0]]
        if not sp:
            return False
        me = ct.get_team()
        mine = set()
        for i in ct.get_nearby_entities():
            if ct.get_entity_type(i) == EntityType.SPIKE and ct.get_team(i) == me:
                p = ct.get_position(i)
                mine.add((p.x, p.y))
        # one counter-spike per enemy spike: skip a target that already has one of mine within r^2 2
        sp = [t for t in sp if not any((q[0] - t[0]) ** 2 + (q[1] - t[1]) ** 2 <= 2 for q in mine)]
        if not sp:
            return False
        s = min(sp, key=lambda q: abs(q[0] - pos.x) + abs(q[1] - pos.y))
        allsp = [t for t, v in self.block.items() if v == 2]
        cand = [(s[0] + a, s[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]
        cand = [c for c in cand if self.free_tile(c) and c not in ORES and
                sum(1 for q in allsp if (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2 <= 2) <= REACT[1]]
        if not cand:
            return False
        c = min(cand, key=lambda q: abs(q[0] - pos.x) + abs(q[1] - pos.y))
        res = self.do_build(ct, "spike", c, None)
        if res == "built":
            self.say("react r%d spike %d,%d vs %d,%d" % (r, c[0], c[1], s[0], s[1]))
        if res == "bad":
            self.wait = 0
            return False
        return True

    def dodge(self, ct):
        """Waiting next to an enemy spike: step to a side tile out of its reach (a script does not see the spike)."""
        pos = ct.get_position()
        if (pos.x, pos.y) not in self.danger or self.moved or ct.get_move_cooldown() > 0:
            return
        for a, b in N4:
            t = (pos.x + a, pos.y + b)
            if self.passable(t) and t not in self.danger:
                d = pos.cardinal_direction_to(Position(t[0], t[1]))
                if ct.can_move(d):
                    ct.move(d)
                    self.moved = True
                    if SPIKEAWARE:
                        self.say("spike r%d dodge %d,%d -> %d,%d" % (ct.get_current_round(), pos.x, pos.y, t[0], t[1]))
                    return

    def passable(self, t):
        return 0 <= t[0] < MW and 0 <= t[1] < MH and t not in WALLS and t not in ECORE and t not in self.block \
            and t not in self.bots and t not in AVOID

    def free_tile(self, t):
        return self.passable(t) and t not in OCORE and t not in self.soft

    def bfs(self, ct, goals, limit=2500):
        """First step toward the nearest goal tile: 'there' / Direction / None."""
        pos = ct.get_position()
        start = (pos.x, pos.y)
        if start in goals:
            return "there"
        prev = {start: None}
        q = deque([start])
        n = 0
        while q and n < limit:
            c = q.popleft()
            n += 1
            if c in goals:
                while prev[c] != start:
                    c = prev[c]
                return pos.cardinal_direction_to(Position(c[0], c[1]))
            for a, b in N4:
                m = (c[0] + a, c[1] + b)
                if m not in prev and ((self.passable(m) and m not in self.danger) or m in goals):
                    prev[m] = c
                    q.append(m)
        return None

    def hidden_mine(self, ct, d):
        """v108 MINEAWARE: the tile one step in direction d holds a hidden enemy mine (R-MIN-01)."""
        try:
            if ct.get_action_cooldown() > 0:
                return None
            pos = ct.get_position()
            P = pos.add(d)
            if not ct.is_tile_empty(P) or ct.get_tile_builder_bot_id(P) is not None:
                return None
            return P if ct.can_fire(P) else None
        except Exception:
            return None

    def step_to(self, ct, goals):
        d = self.bfs(ct, goals)
        if MINEAWARE and d not in (None, "there"):
            for _ in range(3):
                P = self.hidden_mine(ct, d)
                if P is None:
                    break
                if (P.x, P.y) in goals and len(goals) == 1:
                    if not self.acted:
                        ct.fire(P)
                        self.acted = True
                        self.say("mine r%d attack %d,%d" % (ct.get_current_round(), P.x, P.y))
                    return "wait"
                self.block[(P.x, P.y)] = 1
                self.say("mine r%d round %d,%d" % (ct.get_current_round(), P.x, P.y))
                d = self.bfs(ct, goals)
                if d in (None, "there"):
                    break
        if d == "there":
            return "there"
        if d is not None and ct.can_move(d):
            ct.move(d)
            return "moved"
        return "blocked"

    def heal_any(self, ct):
        if ct.get_action_cooldown() > 0 or ct.get_global_resources() < 2:
            return False
        pos = ct.get_position()
        me = ct.get_team()
        best = None
        for a, b in N4:
            if not (0 <= pos.x + a < MW and 0 <= pos.y + b < MH):
                continue
            t = Position(pos.x + a, pos.y + b)
            bid = ct.get_tile_building_id(t) if ct.is_in_vision(t) else None
            if bid is None or ct.get_team(bid) != me:
                continue
            if ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(t):
                k = ct.get_entity_type(bid)
                rank = 0 if k == EntityType.SENTINEL else 1 if k == EntityType.CORE else 2
                if best is None or rank < best[0]:
                    best = (rank, t)
        if best is not None:
            ct.heal(best[1])
            return True
        return False

    # ---------------------------------------------------------------- the script
    def turret_alt(self, t, d, near):
        """(tile, facing) for a turret whose tile is taken: nearest free tile to `near` with a free side tile."""
        core_line = d is not None and ray_hits(t, d)
        best = None
        for x in range(t[0] - 6, t[0] + 7):
            for y in range(t[1] - 6, t[1] + 7):
                u = (x, y)
                if u == t or not self.free_tile(u) or (SPIKEAWARE and u in self.danger):
                    continue
                if core_line:
                    f = facing_for(u, d)
                    if f is None:
                        continue
                else:
                    if (x - t[0]) ** 2 + (y - t[1]) ** 2 > 9:
                        continue
                    f = d
                if not any(self.passable((x + a, y + b)) for a, b in N4):
                    continue
                dd = (x - near[0]) ** 2 + (y - near[1]) ** 2
                if best is None or dd < best[0]:
                    best = (dd, u, f)
        return best

    def do_build(self, ct, kind, t, d):
        """'built' / 'wait' (walking or saving) / 'bad' (cannot be built there)."""
        pos = ct.get_position()
        T = Position(t[0], t[1])
        if SPIKEAWARE and kind in TURRETS and t in self.danger:
            return "bad"            # v121: a turret is not put in our spikes' reach (turret_alt finds another tile)
        if SPIKEAWARE and (pos.x, pos.y) in self.danger and abs(pos.x - t[0]) + abs(pos.y - t[1]) == 1:
            pos = None              # v121: do not build from a stand in reach while another stand is free
        if pos is None or abs(pos.x - t[0]) + abs(pos.y - t[1]) != 1:
            pos = ct.get_position()
            stands = {(t[0] + a, t[1] + b) for a, b in N4 if self.passable((t[0] + a, t[1] + b)) or
                      (t[0] + a, t[1] + b) == (pos.x, pos.y)}
            if SPIKEAWARE and any(s not in self.danger for s in stands):
                stands = {s for s in stands if s not in self.danger}
            if not stands:
                return "bad"
            if ct.get_move_cooldown() > 0 or self.moved:
                return "wait"
            res = self.step_to(ct, stands)
            if res == "blocked":
                self.wait += 1
                return "bad" if self.wait > 6 else "wait"
            self.moved = True
            pos = ct.get_position()
            if abs(pos.x - t[0]) + abs(pos.y - t[1]) != 1:
                return "wait"
        if self.acted:
            return "wait"
        et = KIND[kind]
        extra = d if kind in DIRECTED else None
        if ct.can_build(et, T, extra):
            ct.build(et, T, extra)
            self.acted = True
            if kind == "mine":
                self.soft.add(t)        # v126: own mine, walkable
            else:
                self.block[t] = 1
            if kind in TURRETS and d is not None and ray_hits(t, d):
                self.tourer = True
            if kind in TURRETS:
                self.say("%s r%d at=%d,%d d=%s" % (kind, ct.get_current_round(), t[0], t[1], d.name if d else "-"))
            return "built"
        cost = {"sentinel": ct.get_sentinel_cost, "harvester": ct.get_harvester_cost, "conveyor": ct.get_conveyor_cost,
                "spike": ct.get_spike_cost, "launcher": ct.get_launcher_cost, "gunner": ct.get_gunner_cost,
                "barrier": ct.get_barrier_cost, "mine": ct.get_mine_cost, "splitter": ct.get_splitter_cost}[kind]()
        if ct.get_global_resources() < cost or ct.get_action_cooldown() > 0:
            return "wait"
        self.wait += 1
        return "bad" if self.wait > (PATIENT if PATIENT and kind in ECO else 2) else "wait"

    def script(self, ct, r):
        steps = BOTS[self.i]["steps"]
        if SPIKEAWARE:
            self.dodge(ct)          # v121: out of our spikes' reach first
        while self.k < len(steps):
            s = steps[self.k]
            if s[0] > r and not (SPIKEAWARE and self.k == getattr(self, "hurry", -1) and s[1] == "move"):
                # (no unscripted heals here: they would spend Ti the server game did not)
                if s[0] > r + 1:
                    self.dodge(ct)
                return
            op = s[1]
            pos = ct.get_position()
            if op == "move":
                t = (s[2], s[3])
                if (pos.x, pos.y) == t:
                    self.k += 1
                    self.wait = 0
                    continue
                if SPIKEAWARE and t in self.danger:
                    # v121: skip every scripted move in our spikes' reach; walk on at once to the next tile out of
                    # reach (or to the next build's stand)
                    n = self.k
                    while n < len(steps) and steps[n][1] == "move" and (steps[n][2], steps[n][3]) in self.danger:
                        n += 1
                    if n < len(steps) and steps[n][1] == "build" and steps[n][0] > r:
                        # the next build is not due yet: walk now to its nearest stand out of reach (a step of this
                        # unit's own copy of the script)
                        bt = (steps[n][3], steps[n][4])
                        st = [(bt[0] + a, bt[1] + b) for a, b in N4]
                        st = [q for q in st if self.passable(q) and q not in self.danger]
                        if st:
                            q = min(st, key=lambda q: abs(q[0] - pos.x) + abs(q[1] - pos.y))
                            steps.insert(n, [r, "move", q[0], q[1]])
                    self.say("spike r%d skip %d,%d (%d steps)" % (r, t[0], t[1], n - self.k))
                    self.k = n
                    self.hurry = n
                    self.wait = 0
                    continue
                if s[0] < r - 3:  # late: when the next build is due, walk straight to it
                    n = self.k
                    while n < len(steps) and steps[n][1] == "move":
                        n += 1
                    if n < len(steps) and steps[n][1] == "build" and steps[n][0] <= r:
                        self.k = n
                        continue
                if self.moved or ct.get_move_cooldown() > 0:
                    return
                if not self.passable(t) and abs(pos.x - t[0]) + abs(pos.y - t[1]) <= 1:
                    self.wait += 1
                    if self.wait > 3:
                        self.k += 1
                        self.wait = 0
                    return
                res = self.step_to(ct, {t})
                if res == "blocked":
                    self.wait += 1
                    if self.wait > 3:
                        self.k += 1
                        self.wait = 0
                    return
                self.moved = True
                p2 = ct.get_position()
                if (p2.x, p2.y) == t:
                    self.k += 1
                    self.wait = 0
                    continue
                return
            if op == "selfdestruct":
                self.say("selfdestruct r%d i=%d" % (r, self.i))
                ct.self_destruct()
                return
            if op == "throw":
                if max(abs(pos.x - s[2]), abs(pos.y - s[3])) <= 1 or self.wait > 10:
                    self.k += 1
                    self.wait = 0
                    continue
                self.wait += 1
                return
            if op in ("heal", "attack", "destroy"):
                if self.acted and op != "destroy":  # destroy uses no action cooldown
                    return
                t = Position(s[2], s[3])
                self.k += 1
                far = op == "destroy" and len(s) > 4 and s[4] == "far"   # v86: a destroy of a non-adjacent own building
                if (abs(pos.x - s[2]) + abs(pos.y - s[3]) > 1 and not far) or not ct.is_in_vision(t):
                    continue
                if op == "heal" and ct.can_heal(t):
                    bid = ct.get_tile_building_id(t)
                    if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid):
                        ct.heal(t)
                        self.acted = True
                elif op == "attack" and ct.can_fire(t):
                    ct.fire(t)
                    self.acted = True
                elif op == "destroy" and ct.can_destroy(t):
                    ct.destroy(t)
                    self.block.pop((t.x, t.y), None)
                continue
            if op == "build":
                kind = s[2]
                d0 = getattr(Direction, s[5].upper()) if s[5] else None
                t, d = (tuple(s[3:5]), d0) if self.goal is None else self.goal
                res = self.do_build(ct, kind, t, d)
                if res == "built":
                    self.k += 1
                    self.wait = 0
                    self.goal = None
                    continue
                if res == "bad":
                    if kind in TURRETS and self.wait <= 30:
                        alt = self.turret_alt(tuple(s[3:5]), d0, (pos.x, pos.y))
                        if alt is not None and alt[1] != t:
                            self.goal = (alt[1], alt[2])
                            self.say("alt r%d %s %d,%d -> %d,%d" % (r, kind, s[3], s[4], alt[1][0], alt[1][1]))
                            return
                    if self.wait > 4 or kind not in TURRETS:
                        self.say("skip r%d %s %d,%d" % (r, kind, s[3], s[4]))
                        self.k += 1
                        self.wait = 0
                        self.goal = None
                    return
                return
            self.k += 1
        self.mode = "tour" if self.tourer else "real"
        self.goal = None
        self.say("end r%d i=%d -> %s" % (r, self.i, self.mode))
        if self.mode == "tour":
            self.tour(ct, r)
        else:
            self.base(ct)

    # ---------------------------------------------------------------- after the script: the sentinel tour
    def tour(self, ct, r):
        if self.goal is not None:
            t, d = self.goal
            if not self.free_tile(t):
                self.goal = None
            else:
                res = self.do_build(ct, "sentinel", t, d)
                if res in ("built", "bad"):
                    self.goal = None
                    self.wait = 0
                return
        if ct.get_global_resources() >= ct.get_sentinel_cost() + 10:
            p = ct.get_position()
            best = None
            for x in range(max(0, E[0] - 6), min(MW, E[0] + 8)):
                for y in range(max(0, E[1] - 6), min(MH, E[1] + 8)):
                    u = (x, y)
                    if not self.free_tile(u):
                        continue
                    f = facing_for(u)
                    if f is None or not any(self.passable((x + a, y + b)) for a, b in N4):
                        continue
                    dd = (x - p.x) ** 2 + (y - p.y) ** 2
                    if best is None or dd < best[0]:
                        best = (dd, u, f)
            if best is not None:
                self.goal = (best[1], best[2])
                self.say("tour r%d to=%d,%d" % (r, best[1][0], best[1][1]))
                return
        self.heal_any(ct)
